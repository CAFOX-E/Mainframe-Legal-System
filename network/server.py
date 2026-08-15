import asyncio
import os
import csv
from datetime import date

# ── Auth ─────────────────────────────────────────────────────────────────────
from utils.auth import verify_password, ensure_default_admin

# ── Database ─────────────────────────────────────────────────────────────────
from utils.database import (
    init_db,
    # Clientes
    get_clientes, add_cliente, update_cliente, delete_cliente,
    find_cliente_by_id, search_clientes,
    # Processos
    get_processos, add_processo, update_processo, find_processo_by_id,
    get_processos_by_cliente, search_processos,
    # Financeiro
    get_financeiro, add_lancamento, add_parcelamento, get_extrato_processo, get_extrato_cliente, calc_saldo,
    find_lancamento_by_id, confirmar_pagamento, get_pagamentos,
    # Agendamentos
    get_agendamentos, get_agendamentos_proximos, add_agendamento,
    update_agendamento, find_agendamento_by_id,
    # Dashboard
    get_dashboard_stats,
)

# ── Receipt utility ───────────────────────────────────────────────────────────
from utils.receipt import generate_receipt

# ── Screens — core ───────────────────────────────────────────────────────────
from screens.login             import create_login_screen
from screens.main_menu         import create_main_menu_screen
from screens.deadline_alert    import create_deadline_alert_screen
from screens.firm_setup        import create_firm_setup_screen
from config                    import get_firm_name, set_firm_name

# ── Screens — Clientes ───────────────────────────────────────────────────────
from screens.clients_menu      import create_clients_menu_screen
from screens.clients_list      import create_clients_list_screen
from screens.clients_form      import create_clients_form_screen
from screens.client_detail     import create_client_detail_screen

# ── Screens — Processos ──────────────────────────────────────────────────────
from screens.cases_menu        import create_cases_menu_screen
from screens.cases_list        import create_cases_list_screen
from screens.cases_form        import create_cases_form_screen

# ── Screens — Financeiro ─────────────────────────────────────────────────────
from screens.financial_menu       import create_financial_menu_screen
from screens.financial_form       import create_financial_form_screen
from screens.financial_statement  import create_financial_statement_screen
from screens.financial_summary    import create_financial_summary_screen
from screens.installment_form     import create_installment_form_screen
from screens.payment_form         import create_payment_form_screen
from screens.payments_list        import create_payments_list_screen

# ── Screens — Agendamento ────────────────────────────────────────────────────
from screens.schedule_menu     import create_schedule_menu_screen
from screens.schedule_list     import create_schedule_list_screen
from screens.schedule_form     import create_schedule_form_screen

# ── Screens — Relatórios + Busca ─────────────────────────────────────────────
from screens.reports_menu      import create_reports_menu_screen
from screens.search_form       import create_search_form_screen, get_search_sba

# ── Protocol ─────────────────────────────────────────────────────────────────
from protocol3270.screen_builder import decode_address, get_address, decode_ebcdic, encode_ebcdic, format_currency

# AID byte for PF6
AID_PF6 = 0xf6


# ─────────────────────────────────────────────────────────────────────────────
# Helper: extract a typed field from the 3270 response packet
# ─────────────────────────────────────────────────────────────────────────────
def _extract_field(datas: bytes, sba: bytes | None = None) -> str:
    if callable(sba):
        sba = sba()
    if sba:
        marker = b'\x11' + sba
        if marker in datas:
            after = datas[datas.index(marker) + len(marker):]
            raw   = after.replace(b'\xff\xef', b'').replace(b'\x00', b'')
            nxt   = raw.find(b'\x11')
            if nxt != -1:
                raw = raw[:nxt]
            return decode_ebcdic(raw).strip()
    
    # Fallback: if single field or first field in packet
    areas = datas.split(b'\x11')
    if len(areas) > 1:
        raw = areas[1][2:].replace(b'\xff\xef', b'').replace(b'\x00', b'')
        return decode_ebcdic(raw).strip()
    return ''


def _extract_form(datas: bytes, fields_def) -> dict:
    result = {}
    for (label, row, lc, fc, fe, maxlen, key) in fields_def:
        # The ORDER_SF attribute occupies position (row, fc) on the screen.
        # The emulator reports data starting at (row, fc+1) — one position after the attribute.
        sba = get_address(row, fc + 1)
        result[key] = _extract_field(datas, sba)
    return result


def _build_resumo() -> list:
    clientes  = get_clientes()
    processos = get_processos()
    financeiro = get_financeiro()
    cli_map = {c['id']: c.get('nome', '') for c in clientes}
    rows = []
    for proc in processos:
        lans   = [f for f in financeiro if f.get('processo_id') == proc['id']]
        debito  = sum(f.get('valor', 0) for f in lans if f.get('tipo') != 'PAGAMENTO' and not str(f.get('id', '')).startswith('PAG-'))
        credito = sum(f.get('valor', 0) for f in lans if f.get('tipo') == 'PAGAMENTO' or str(f.get('id', '')).startswith('PAG-'))
        rows.append({
            'proc_id':       proc['id'],
            'cliente_nome':  cli_map.get(proc.get('cliente_id', ''), '???'),
            'tipo_acao':     proc.get('tipo_acao', ''),
            'total_debito':  debito,
            'total_credito': credito,
            'saldo':         debito - credito,
        })
    # Also include avulso launches (without linked process)
    avulsos = [f for f in financeiro if not f.get('processo_id')]
    if avulsos:
        # Group avulsos with cliente_id
        avulso_clis = sorted(set(f.get('cliente_id') for f in avulsos if f.get('cliente_id')))
        for cid in avulso_clis:
            c_lans = [f for f in avulsos if f.get('cliente_id') == cid]
            debito  = sum(f.get('valor', 0) for f in c_lans if f.get('tipo') != 'PAGAMENTO' and not str(f.get('id', '')).startswith('PAG-'))
            credito = sum(f.get('valor', 0) for f in c_lans if f.get('tipo') == 'PAGAMENTO' or str(f.get('id', '')).startswith('PAG-'))
            c_nome = cli_map.get(cid, cid)
            rows.append({
                'proc_id':       'AVULSO',
                'cliente_nome':  f"{c_nome} (AVULSO)",
                'tipo_acao':     'AVULSO',
                'total_debito':  debito,
                'total_credito': credito,
                'saldo':         debito - credito,
            })
        anon_avulsos = [f for f in avulsos if not f.get('cliente_id')]
        if anon_avulsos:
            debito  = sum(f.get('valor', 0) for f in anon_avulsos if f.get('tipo') != 'PAGAMENTO' and not str(f.get('id', '')).startswith('PAG-'))
            credito = sum(f.get('valor', 0) for f in anon_avulsos if f.get('tipo') == 'PAGAMENTO' or str(f.get('id', '')).startswith('PAG-'))
            rows.append({
                'proc_id':       'AVULSO',
                'cliente_nome':  '(LANCAMENTOS AVULSOS / SEM CLIENTE)',
                'tipo_acao':     'AVULSO',
                'total_debito':  debito,
                'total_credito': credito,
                'saldo':         debito - credito,
            })
    return rows


def _export_csv(name: str, rows: list, fieldnames: list) -> str:
    folder   = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', 'data'))
    os.makedirs(folder, exist_ok=True)
    filename = f"{name}_{date.today().strftime('%Y%m%d')}.csv"
    path     = os.path.join(folder, filename)
    try:
        with open(path, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(rows)
        return f"EXPORTADO: data/{filename}"
    except Exception as e:
        return f"ERRO: {str(e)[:50]}"


# ─────────────────────────────────────────────────────────────────────────────
# Startup: initialise DB and default admin
# ─────────────────────────────────────────────────────────────────────────────
init_db()
ensure_default_admin()


# ─────────────────────────────────────────────────────────────────────────────
# Main connection handler
# ─────────────────────────────────────────────────────────────────────────────
async def handle_client(reader, writer):
    addr = writer.get_extra_info('peername')
    print(f"[+] Connection received from {addr}")

    try:
        # ── Telnet handshake ──────────────────────────────────────────────────
        writer.write(b'\xff\xfd\x18')
        writer.write(b'\xff\xfd\x19\xff\xfb\x19')
        writer.write(b'\xff\xfd\x00\xff\xfb\x00')
        await writer.drain()
        await asyncio.sleep(0.5)
        telnet_answer = await reader.read(1024)
        print(f"[*] Telnet: {telnet_answer.hex()}")

        firm = get_firm_name()
        if not firm:
            screen = "FIRM_SETUP"
            writer.write(create_firm_setup_screen())
        else:
            screen = "LOGIN"
            writer.write(create_login_screen())
        await writer.drain()

        # Clientes
        cli_list        = []
        cli_page        = 0
        cli_edit_id     = None

        # Processos
        proc_list       = []
        proc_page       = 0
        proc_filter     = "TODOS"
        proc_edit_id    = None

        # Financeiro
        fin_lans        = []
        fin_titulo      = ""
        fin_lan_offset  = 0
        fin_resumo_list = []
        fin_resumo_page = 0
        fin_parcela_data = {}
        fin_pagamento_lan = {}
        fin_pagamento_proc = {}
        fin_pagamento_cli = {}
        fin_pagamentos_list = []
        fin_pagamentos_page = 0
        fin_pagamentos_origem = "FINANCEIRO_MENU"
        fin_pagamentos_titulo = "TODOS OS PROCESSOS"

        # Agendamento
        age_list        = []
        age_page        = 0
        age_filter      = "TODOS"
        age_edit_id     = None

        # Generic search
        busca_destino   = ""
        busca_label     = ""

        # ── Main event loop ───────────────────────────────────────────────────
        while True:
            datas = await reader.read(4096)
            if not datas:
                break

            print(f"[DEBUG] ({screen}): {datas.hex()}")
            aid = datas[0]

            # Only process keys we care about (0xf4 = PF4, 0xf9 = PF9)
            if aid not in (0x7d, 0xf3, 0xf4, 0xf5, 0xf6, 0xf7, 0xf8, 0xf9):
                continue

            # ── FIRM SETUP ────────────────────────────────────────────────────
            if screen == "FIRM_SETUP":
                if aid == 0xf4:  # PF4 - Apagar
                    set_firm_name("")
                    writer.write(create_firm_setup_screen("NOME APAGADO. DIGITE UM NOVO."))
                    await writer.drain()
                elif aid == 0x7d:  # ENTER
                    areas = datas.split(b'\x11')
                    new_name = decode_ebcdic(areas[1][2:].replace(b'\xff\xef', b'')).strip() if len(areas) > 1 else ''
                    if not new_name:
                        writer.write(create_firm_setup_screen("ERRO: NOME OBRIGATORIO."))
                    else:
                        set_firm_name(new_name)
                        screen = "LOGIN"
                        writer.write(create_login_screen())
                    await writer.drain()

            # ── LOGIN ─────────────────────────────────────────────────────────
            elif screen == "LOGIN":
                if aid == 0xf4:  # PF4 - Configurar Nome
                    screen = "FIRM_SETUP"
                    writer.write(create_firm_setup_screen(current_name=get_firm_name()))
                    await writer.drain()
                    continue

                areas    = datas.split(b'\x11')
                username = decode_ebcdic(areas[1][2:].replace(b'\xff\xef', b'')).strip() if len(areas) > 1 else ''
                password = decode_ebcdic(areas[2][2:].replace(b'\xff\xef', b'')).strip() if len(areas) > 2 else ''
                print(f"[!] Login -> '{username}'")
                if verify_password(username, password):
                    print(f"[+] Access granted: {username}")
                    # Check for urgent deadlines within next 3 days
                    urgentes = get_agendamentos_proximos(3)
                    if urgentes:
                        screen = "ALERTA_PRAZOS"
                        writer.write(create_deadline_alert_screen(urgentes))
                    else:
                        screen = "MAIN_MENU"
                        stats  = get_dashboard_stats()
                        writer.write(create_main_menu_screen(stats=stats))
                else:
                    print("[-] Access denied.")
                    writer.write(create_login_screen("ERRO: USUARIO OU SENHA INVALIDOS"))
                await writer.drain()

            # ── ALERTA PRAZOS ─────────────────────────────────────────────────
            elif screen == "ALERTA_PRAZOS":
                # Any key press advances to main menu
                stats  = get_dashboard_stats()
                screen = "MAIN_MENU"
                writer.write(create_main_menu_screen(stats=stats))
                await writer.drain()

            # ── MAIN MENU ─────────────────────────────────────────────────────
            elif screen == "MAIN_MENU":
                if aid == 0xf3:  # PF3 = Logoff
                    screen = "LOGIN"
                    writer.write(create_login_screen("SESSAO ENCERRADA. FACA LOGIN NOVAMENTE."))
                    await writer.drain()
                    continue

                cmd = ""
                if len(datas) > 6 and datas[3] == 0x11:
                    cmd = decode_ebcdic(datas[6:].replace(b'\xff\xef', b'')).strip()

                if cmd == "1":
                    screen = "CLIENTES_MENU"
                    writer.write(create_clients_menu_screen())
                elif cmd == "2":
                    screen = "PROCESSOS_MENU"
                    writer.write(create_cases_menu_screen())
                elif cmd == "3":
                    screen = "FINANCEIRO_MENU"
                    writer.write(create_financial_menu_screen())
                elif cmd == "4":
                    screen = "RELATORIOS_MENU"
                    writer.write(create_reports_menu_screen())
                elif cmd == "5":
                    proximos  = get_agendamentos_proximos(30)
                    screen    = "AGENDA_MENU"
                    writer.write(create_schedule_menu_screen(proximos=proximos))
                else:
                    stats = get_dashboard_stats()
                    writer.write(create_main_menu_screen(stats=stats))
                await writer.drain()

            # ── CLIENTES MENU ─────────────────────────────────────────────────
            elif screen == "CLIENTES_MENU":
                if aid == 0xf3:
                    screen = "MAIN_MENU"
                    stats = get_dashboard_stats()
                    writer.write(create_main_menu_screen(stats=stats))
                    await writer.drain()
                    continue

                cmd = ""
                if len(datas) > 6 and datas[3] == 0x11:
                    cmd = decode_ebcdic(datas[6:].replace(b'\xff\xef', b'')).strip()

                if cmd == "1":
                    cli_edit_id = None
                    screen = "CLIENTES_FORM"
                    writer.write(create_clients_form_screen())
                elif cmd == "2":
                    busca_destino = "CLIENTES_BUSCA_RESULT"
                    busca_label   = "NOME / CPF / CNPJ / ID ===> "
                    screen = "BUSCA_FORM"
                    writer.write(create_search_form_screen(
                        "CONSULTAR / EDITAR CLIENTE",
                        busca_label,
                        dica="Informe o Nome, CPF/CNPJ ou ID do cliente"))
                elif cmd == "3":
                    cli_list = get_clientes()
                    cli_page = 0
                    screen   = "CLIENTES_LISTA"
                    writer.write(create_clients_list_screen(cli_list, cli_page))
                else:
                    writer.write(create_clients_menu_screen())
                await writer.drain()

            # ── CLIENTES LISTA ────────────────────────────────────────────────
            elif screen == "CLIENTES_LISTA":
                ipp = create_clients_list_screen.ITEMS_PER_PAGE
                if aid == 0xf3:
                    screen = "CLIENTES_MENU"
                    writer.write(create_clients_menu_screen())
                    await writer.drain()
                    continue
                elif aid == 0xf7:
                    cli_page = max(0, cli_page - ipp)
                    writer.write(create_clients_list_screen(cli_list, cli_page))
                    await writer.drain()
                    continue
                elif aid == 0xf8:
                    if cli_page + ipp < len(cli_list):
                        cli_page += ipp
                    writer.write(create_clients_list_screen(cli_list, cli_page))
                    await writer.drain()
                    continue

                sel = _extract_field(datas, create_clients_list_screen.SEL_SBA)
                if sel:
                    cli = find_cliente_by_id(sel.upper())
                    if cli:
                        # Always go to detail screen — user can PF5=Editar, PF9=Excluir from there
                        procs = get_processos_by_cliente(cli['id'])
                        lans  = get_extrato_cliente(cli['id'])
                        cli_edit_id = cli['id']
                        screen = "CLI_DETALHE"
                        writer.write(create_client_detail_screen(cli, procs, lans))
                    else:
                        writer.write(create_clients_list_screen(
                            cli_list, cli_page, msg=f"ID NAO ENCONTRADO: {sel}"))
                else:
                    writer.write(create_clients_list_screen(cli_list, cli_page))
                await writer.drain()

            # ── CLIENTE DETALHE ───────────────────────────────────────────
            elif screen == "CLI_DETALHE":
                if aid == 0xf3:  # PF3 = back
                    screen = "CLIENTES_LISTA"
                    writer.write(create_clients_list_screen(cli_list, cli_page))
                    await writer.drain()
                    continue

                cli = find_cliente_by_id(cli_edit_id) if cli_edit_id else None

                if aid == 0xf5 and cli:  # PF5 = edit client
                    screen = "CLIENTES_FORM"
                    writer.write(create_clients_form_screen(
                        title=f"EDITAR: {cli['id']}", prefill=cli))
                elif aid == 0xf6 and cli:  # PF6 = new process for this client
                    proc_edit_id = None
                    screen = "PROCESSOS_FORM"
                    writer.write(create_cases_form_screen(
                        prefill={'cliente_id': cli['id'], 'status': 'ATIVO'}))
                elif aid == 0xf9 and cli:  # PF9 = delete client
                    deleted = delete_cliente(cli['id'])
                    if deleted:
                        cli_edit_id = None
                        cli_list = get_clientes()
                        cli_page = 0
                        screen = "CLIENTES_LISTA"
                        writer.write(create_clients_list_screen(
                            cli_list, cli_page,
                            msg=f"CLIENTE {cli['id']} EXCLUIDO COM SUCESSO!"))
                    else:
                        procs = get_processos_by_cliente(cli['id'])
                        lans  = get_extrato_cliente(cli['id'])
                        writer.write(create_client_detail_screen(
                            cli, procs, lans,
                            msg="ERRO: NAO FOI POSSIVEL EXCLUIR O CLIENTE"))
                else:
                    if cli:
                        procs = get_processos_by_cliente(cli['id'])
                        lans  = get_extrato_cliente(cli['id'])
                        writer.write(create_client_detail_screen(cli, procs, lans))
                    else:
                        screen = "CLIENTES_LISTA"
                        writer.write(create_clients_list_screen(cli_list, cli_page))
                await writer.drain()

            # ── CLIENTES FORM ─────────────────────────────────────────────────
            elif screen == "CLIENTES_FORM":
                if aid == 0xf3:
                    if cli_edit_id:
                        # Return to detail screen when cancelling edit
                        cli = find_cliente_by_id(cli_edit_id)
                        if cli:
                            procs = get_processos_by_cliente(cli['id'])
                            lans  = get_extrato_cliente(cli['id'])
                            screen = "CLI_DETALHE"
                            writer.write(create_client_detail_screen(cli, procs, lans))
                        else:
                            screen = "CLIENTES_MENU"
                            writer.write(create_clients_menu_screen())
                    else:
                        screen = "CLIENTES_MENU"
                        writer.write(create_clients_menu_screen())
                    await writer.drain()
                    continue

                from screens.clientes_form import FIELDS as CLI_FIELDS
                vals = _extract_form(datas, CLI_FIELDS)

                if aid == 0xf5:  # Save
                    nome     = vals.get('nome', '').strip()
                    cpf_cnpj = vals.get('cpf_cnpj', '').strip()
                    if not nome and not cpf_cnpj:
                        err_msg = "ERRO: NOME E CPF/CNPJ SAO OBRIGATORIOS"
                    elif not nome:
                        err_msg = "ERRO: CAMPO NOME E OBRIGATORIO"
                    elif not cpf_cnpj and not cli_edit_id:
                        err_msg = "ERRO: CAMPO CPF/CNPJ E OBRIGATORIO"
                    else:
                        err_msg = ""

                    if err_msg:
                        writer.write(create_clients_form_screen(
                            title="NOVO CLIENTE" if not cli_edit_id else f"EDITAR: {cli_edit_id}",
                            prefill=vals, msg=err_msg))
                    else:
                        if cli_edit_id:
                            update_cliente(cli_edit_id, **vals)
                            msg = f"CLIENTE {cli_edit_id} ATUALIZADO!"
                            # Return to detail screen after editing
                            cli = find_cliente_by_id(cli_edit_id)
                            if cli:
                                procs = get_processos_by_cliente(cli['id'])
                                lans  = get_extrato_cliente(cli['id'])
                                screen = "CLI_DETALHE"
                                writer.write(create_client_detail_screen(
                                    cli, procs, lans, msg=msg))
                            else:
                                screen = "CLIENTES_MENU"
                                writer.write(create_clients_menu_screen(msg=msg))
                        else:
                            novo = add_cliente(
                                nome     = vals.get('nome', ''),
                                cpf_cnpj = vals.get('cpf_cnpj', ''),
                                telefone = vals.get('telefone', ''),
                                email    = vals.get('email', ''),
                                endereco = vals.get('endereco', ''),
                                obs      = vals.get('obs', ''),
                            )
                            msg = f"CLIENTE {novo['id']} CADASTRADO COM SUCESSO!"
                            screen = "CLIENTES_MENU"
                            writer.write(create_clients_menu_screen(msg=msg))
                else:
                    title = "NOVO CLIENTE" if not cli_edit_id else f"EDITAR: {cli_edit_id}"
                    writer.write(create_clients_form_screen(title=title, prefill=vals))
                await writer.drain()

            # ── BUSCA FORM ────────────────────────────────────────────────────
            elif screen == "BUSCA_FORM":
                if aid == 0xf3:
                    if busca_destino.startswith("CLIENTES"):
                        screen = "CLIENTES_MENU"; writer.write(create_clients_menu_screen())
                    elif busca_destino.startswith("PROCESSOS"):
                        screen = "PROCESSOS_MENU"; writer.write(create_cases_menu_screen())
                    elif busca_destino.startswith("FIN"):
                        screen = "FINANCEIRO_MENU"; writer.write(create_financial_menu_screen())
                    else:
                        stats = get_dashboard_stats()
                        screen = "MAIN_MENU"; writer.write(create_main_menu_screen(stats=stats))
                    await writer.drain()
                    continue

                sba   = get_search_sba(busca_label)
                query = _extract_field(datas, sba)

                if busca_destino == "CLIENTES_BUSCA_RESULT":
                    results  = search_clientes(query) if query else get_clientes()
                    if len(results) == 1 and query and (query.upper() == results[0]['id'] or query.strip() == results[0].get('cpf_cnpj', '').strip()):
                        cli = results[0]
                        procs = get_processos_by_cliente(cli['id'])
                        lans  = get_extrato_cliente(cli['id'])
                        cli_edit_id = cli['id']
                        screen = "CLI_DETALHE"
                        writer.write(create_client_detail_screen(cli, procs, lans))
                    else:
                        cli_list = results
                        cli_page = 0
                        screen   = "CLIENTES_LISTA"
                        writer.write(create_clients_list_screen(
                            cli_list, cli_page,
                            msg=f"{len(results)} resultado(s) para '{query}'" if query else ""))

                elif busca_destino == "PROCESSOS_BUSCA_RESULT":
                    results   = search_processos(query, status_filter="TODOS")
                    proc_list = results
                    proc_page = 0
                    proc_filter = "BUSCA"
                    screen = "PROCESSOS_LISTA"
                    writer.write(create_cases_list_screen(
                        proc_list, get_clientes(), proc_page,
                        filter_label="BUSCA", msg=f"{len(results)} resultado(s)"))

                elif busca_destino == "FIN_EXTRATO_PROC":
                    proc = find_processo_by_id(query.upper())
                    if proc:
                        fin_lans       = get_extrato_processo(proc['id'])
                        fin_titulo     = proc['id']
                        fin_lan_offset = 0
                        screen = "FIN_EXTRATO"
                        writer.write(create_financial_statement_screen(
                            fin_titulo, fin_lans, calc_saldo(fin_lans), 0))
                    else:
                        writer.write(create_search_form_screen(
                            "EXTRATO POR PROCESSO", busca_label,
                            msg=f"PROCESSO NAO ENCONTRADO: {query}"))

                elif busca_destino == "FIN_EXTRATO_CLI":
                    results = search_clientes(query)
                    if results:
                        cli = results[0]
                        fin_lans       = get_extrato_cliente(cli['id'])
                        fin_titulo     = cli['nome']
                        fin_lan_offset = 0
                        screen = "FIN_EXTRATO"
                        writer.write(create_financial_statement_screen(
                            fin_titulo, fin_lans, calc_saldo(fin_lans), 0))
                    else:
                        writer.write(create_search_form_screen(
                            "EXTRATO POR CLIENTE", busca_label,
                            msg=f"CLIENTE NAO ENCONTRADO: {query}"))

                elif busca_destino == "FIN_PAGAMENTO_BUSCA":
                    lan = find_lancamento_by_id(query.upper())
                    if lan:
                        proc = find_processo_by_id(lan.get('processo_id', ''))
                        cli  = find_cliente_by_id(proc.get('cliente_id', '')) if proc else {}
                        fin_pagamento_lan  = lan
                        fin_pagamento_proc = proc or {}
                        fin_pagamento_cli  = cli or {}
                        screen = "PAGAMENTO_FORM"
                        writer.write(create_payment_form_screen(lan, proc, cli))
                    else:
                        writer.write(create_search_form_screen(
                            "CONFIRMAR PAGAMENTO", busca_label,
                            msg=f"LANCAMENTO NAO ENCONTRADO: {query}"))

                elif busca_destino == "PROCESSOS_ENCERRAR":
                    proc = find_processo_by_id(query.upper())
                    if proc:
                        update_processo(proc['id'], status='ENCERRADO')
                        screen = "PROCESSOS_MENU"
                        writer.write(create_cases_menu_screen(
                            msg=f"PROCESSO {proc['id']} ENCERRADO!"))
                    else:
                        writer.write(create_search_form_screen(
                            "ENCERRAR PROCESSO", busca_label,
                            msg=f"PROCESSO NAO ENCONTRADO: {query}"))

                elif busca_destino == "AGENDA_EDIT":
                    age = find_agendamento_by_id(query.upper())
                    if age:
                        age_edit_id = age['id']
                        screen = "AGENDA_FORM"
                        writer.write(create_schedule_form_screen(
                            title=f"EDITAR: {age['id']}", prefill=age))
                    else:
                        writer.write(create_search_form_screen(
                            "EDITAR AGENDAMENTO", busca_label,
                            msg=f"ID NAO ENCONTRADO: {query}"))
                else:
                    stats = get_dashboard_stats()
                    screen = "MAIN_MENU"
                    writer.write(create_main_menu_screen(stats=stats))
                await writer.drain()

            # ── PROCESSOS MENU ────────────────────────────────────────────────
            elif screen == "PROCESSOS_MENU":
                if aid == 0xf3:
                    screen = "MAIN_MENU"
                    stats = get_dashboard_stats()
                    writer.write(create_main_menu_screen(stats=stats))
                    await writer.drain()
                    continue

                cmd = ""
                if len(datas) > 6 and datas[3] == 0x11:
                    cmd = decode_ebcdic(datas[6:].replace(b'\xff\xef', b'')).strip()

                if cmd == "1":
                    proc_edit_id = None
                    screen = "PROCESSOS_FORM"
                    writer.write(create_cases_form_screen())
                elif cmd == "2":
                    busca_destino = "PROCESSOS_BUSCA_RESULT"
                    busca_label   = "ID ou TIPO ===> "
                    screen = "BUSCA_FORM"
                    writer.write(create_search_form_screen(
                        "BUSCAR PROCESSO", busca_label,
                        "Digite o ID (PROC-001) ou parte do tipo de acao"))
                elif cmd == "3":
                    proc_list   = search_processos("", status_filter="ATIVO")
                    proc_page   = 0
                    proc_filter = "ATIVO"
                    screen = "PROCESSOS_LISTA"
                    writer.write(create_cases_list_screen(
                        proc_list, get_clientes(), proc_page, filter_label="ATIVO"))
                elif cmd == "4":
                    proc_list   = get_processos()
                    proc_page   = 0
                    proc_filter = "TODOS"
                    screen = "PROCESSOS_LISTA"
                    writer.write(create_cases_list_screen(
                        proc_list, get_clientes(), proc_page, filter_label="TODOS"))
                elif cmd == "5":
                    busca_destino = "PROCESSOS_ENCERRAR"
                    busca_label   = "ID DO PROCESSO ===> "
                    screen = "BUSCA_FORM"
                    writer.write(create_search_form_screen(
                        "ENCERRAR PROCESSO", busca_label,
                        "Digite o ID do processo (ex: PROC-001)"))
                else:
                    writer.write(create_cases_menu_screen())
                await writer.drain()

            # ── PROCESSOS LISTA ───────────────────────────────────────────────
            elif screen == "PROCESSOS_LISTA":
                ipp = create_cases_list_screen.ITEMS_PER_PAGE
                clis = get_clientes()
                if aid == 0xf3:
                    screen = "PROCESSOS_MENU"
                    writer.write(create_cases_menu_screen())
                    await writer.drain()
                    continue
                elif aid == 0xf7:
                    proc_page = max(0, proc_page - ipp)
                    writer.write(create_cases_list_screen(
                        proc_list, clis, proc_page, filter_label=proc_filter))
                    await writer.drain()
                    continue
                elif aid == 0xf8:
                    if proc_page + ipp < len(proc_list):
                        proc_page += ipp
                    writer.write(create_cases_list_screen(
                        proc_list, clis, proc_page, filter_label=proc_filter))
                    await writer.drain()
                    continue

                sel = _extract_field(datas, create_cases_list_screen.SEL_SBA)
                if sel:
                    proc = find_processo_by_id(sel.upper())
                    if proc:
                        proc_edit_id = proc['id']
                        screen = "PROCESSOS_FORM"
                        writer.write(create_cases_form_screen(
                            title=f"EDITAR: {proc['id']}", prefill=proc))
                    else:
                        writer.write(create_cases_list_screen(
                            proc_list, clis, proc_page, filter_label=proc_filter,
                            msg=f"ID NAO ENCONTRADO: {sel}"))
                else:
                    writer.write(create_cases_list_screen(
                        proc_list, clis, proc_page, filter_label=proc_filter))
                await writer.drain()

            # ── PROCESSOS FORM ────────────────────────────────────────────────
            elif screen == "PROCESSOS_FORM":
                if aid == 0xf3:
                    screen = "PROCESSOS_MENU"
                    writer.write(create_cases_menu_screen())
                    await writer.drain()
                    continue

                from screens.processos_form import FIELDS as PROC_FIELDS
                vals = _extract_form(datas, PROC_FIELDS)

                if aid == 0xf5:
                    if not vals.get('cliente_id') or not vals.get('tipo_acao'):
                        writer.write(create_cases_form_screen(
                            title="NOVO PROCESSO" if not proc_edit_id else f"EDITAR: {proc_edit_id}",
                            prefill=vals,
                            msg="ERRO: CLIENTE ID e TIPO ACAO sao obrigatorios"))
                    else:
                        cli = find_cliente_by_id(vals['cliente_id'].upper())
                        if not cli:
                            writer.write(create_cases_form_screen(
                                title="NOVO PROCESSO" if not proc_edit_id else f"EDITAR: {proc_edit_id}",
                                prefill=vals,
                                msg=f"ERRO: CLIENTE NAO ENCONTRADO: {vals['cliente_id']}"))
                        else:
                            if proc_edit_id:
                                update_processo(proc_edit_id, **vals)
                                msg = f"PROCESSO {proc_edit_id} ATUALIZADO!"
                            else:
                                novo = add_processo(
                                    cliente_id   = vals.get('cliente_id', ''),
                                    numero_cnj   = vals.get('numero_cnj', ''),
                                    vara_comarca = vals.get('vara_comarca', ''),
                                    tipo_acao    = vals.get('tipo_acao', ''),
                                    descricao    = vals.get('descricao', ''),
                                    status       = vals.get('status', 'ATIVO'),
                                )
                                msg = f"PROCESSO {novo['id']} ABERTO!"
                            screen = "PROCESSOS_MENU"
                            writer.write(create_cases_menu_screen(msg=msg))
                else:
                    title = "NOVO PROCESSO" if not proc_edit_id else f"EDITAR: {proc_edit_id}"
                    writer.write(create_cases_form_screen(title=title, prefill=vals))
                await writer.drain()

            # ── FINANCEIRO MENU ───────────────────────────────────────────────
            elif screen == "FINANCEIRO_MENU":
                if aid == 0xf3:
                    screen = "MAIN_MENU"
                    stats = get_dashboard_stats()
                    writer.write(create_main_menu_screen(stats=stats))
                    await writer.drain()
                    continue

                cmd = ""
                if len(datas) > 6 and datas[3] == 0x11:
                    cmd = decode_ebcdic(datas[6:].replace(b'\xff\xef', b'')).strip()

                if cmd == "1":
                    screen = "FIN_FORM"
                    writer.write(create_financial_form_screen())
                elif cmd == "2":
                    busca_destino = "FIN_PAGAMENTO_BUSCA"
                    busca_label   = "ID DO LANCAMENTO ===> "
                    screen = "BUSCA_FORM"
                    writer.write(create_search_form_screen(
                        "CONFIRMAR PAGAMENTO", busca_label,
                        "Digite o ID do lancamento a quitar (ex: FIN-001)"))
                elif cmd == "3":
                    busca_destino = "FIN_EXTRATO_PROC"
                    busca_label   = "ID DO PROCESSO ===> "
                    screen = "BUSCA_FORM"
                    writer.write(create_search_form_screen(
                        "EXTRATO POR PROCESSO", busca_label,
                        "Digite o ID do processo (ex: PROC-001)"))
                elif cmd == "4":
                    busca_destino = "FIN_EXTRATO_CLI"
                    busca_label   = "NOME OU CLI-ID ===> "
                    screen = "BUSCA_FORM"
                    writer.write(create_search_form_screen(
                        "EXTRATO POR CLIENTE", busca_label,
                        "Digite parte do nome ou o ID do cliente"))
                elif cmd == "5":
                    fin_pagamentos_list = get_pagamentos()
                    fin_pagamentos_page = 0
                    fin_pagamentos_origem = "FINANCEIRO_MENU"
                    fin_pagamentos_titulo = "TODOS OS PROCESSOS"
                    screen = "PAGAMENTOS_LISTA"
                    writer.write(create_payments_list_screen(
                        fin_pagamentos_list, fin_pagamentos_titulo, fin_pagamentos_page))
                elif cmd == "6":
                    fin_resumo_list = _build_resumo()
                    fin_resumo_page = 0
                    screen = "FIN_RESUMO"
                    writer.write(create_financial_summary_screen(fin_resumo_list, fin_resumo_page))
                else:
                    writer.write(create_financial_menu_screen())
                await writer.drain()

            # ── FINANCEIRO FORM ───────────────────────────────────────────────
            elif screen == "FIN_FORM":
                if aid == 0xf3:
                    screen = "FINANCEIRO_MENU"
                    writer.write(create_financial_menu_screen())
                    await writer.drain()
                    continue

                from screens.financeiro_form import FIELDS as FIN_FIELDS
                vals = _extract_form(datas, FIN_FIELDS)

                if aid == 0xf5:
                    proc_id = vals.get('processo_id', '').upper().strip()
                    cli_id  = vals.get('cliente_id', '').upper().strip()
                    tipo    = vals.get('tipo', '').upper().strip()
                    desc    = vals.get('descricao', '').strip()
                    valor   = vals.get('valor', '').strip()
                    parc    = vals.get('parcelado', 'N').upper().strip()

                    if tipo not in {'HONORARIO','CUSTO','PAGAMENTO'} or not valor:
                        writer.write(create_financial_form_screen(
                            prefill=vals,
                            msg="ERRO: TIPO (HONORARIO|CUSTO|PAGAMENTO) e VALOR sao obrigatorios"))
                    else:
                        proc = None
                        if proc_id:
                            proc = find_processo_by_id(proc_id)
                            if not proc:
                                writer.write(create_financial_form_screen(
                                    prefill=vals,
                                    msg=f"PROCESSO NAO ENCONTRADO: {proc_id}"))
                                await writer.drain()
                                continue
                            if not cli_id:
                                cli_id = proc.get('cliente_id', '')

                        if cli_id:
                            cli = find_cliente_by_id(cli_id)
                            if not cli:
                                writer.write(create_financial_form_screen(
                                    prefill=vals,
                                    msg=f"CLIENTE NAO ENCONTRADO: {cli_id}"))
                                await writer.drain()
                                continue

                        # Validate value format
                        try:
                            v_test = float(valor.replace(',', '.').replace('R$', '').strip())
                            if v_test <= 0:
                                raise ValueError()
                        except ValueError:
                            writer.write(create_financial_form_screen(
                                prefill=vals,
                                msg="ERRO: VALOR INVALIDO (use 1500.00 ou 1500,00)"))
                            await writer.drain()
                            continue

                        # PAGAMENTO never allows parcelamento — always single entry
                        if tipo == 'PAGAMENTO':
                            parc = 'N'

                        if parc in ('S', 'SIM', 'Y', '1') and tipo != 'PAGAMENTO':
                            # Transition to parcelamento form
                            fin_parcela_data = {
                                'processo_id': proc_id if proc_id else '',
                                'cliente_id':  cli_id if cli_id else '',
                                'tipo': tipo,
                                'descricao': desc,
                                'valor': valor,
                                'parcelado': parc,
                            }
                            screen = "PARCELAMENTO_FORM"
                            writer.write(create_installment_form_screen(fin_parcela_data))
                        else:
                            res = add_lancamento(
                                processo_id=proc_id if proc_id else None,
                                tipo=tipo,
                                descricao=desc,
                                valor_str=valor,
                                cliente_id=cli_id if cli_id else None
                            )
                            if res is None:
                                writer.write(create_financial_form_screen(
                                    prefill=vals,
                                    msg="ERRO: VALOR INVALIDO (use 1500.00 ou 1500,00)"))
                            else:
                                screen = "FINANCEIRO_MENU"
                                if proc_id:
                                    tag = f" ({proc_id})"
                                elif cli_id:
                                    tag = f" ({cli_id} AVULSO)"
                                else:
                                    tag = " (AVULSO)"
                                writer.write(create_financial_menu_screen(
                                    msg=f"{res['id']}{tag} REGISTRADO! R$ {format_currency(res['valor'])}"))
                else:
                    writer.write(create_financial_form_screen(prefill=vals))
                await writer.drain()

            # ── PARCELAMENTO FORM ─────────────────────────────────────────────
            elif screen == "PARCELAMENTO_FORM":
                if aid == 0xf3:
                    screen = "FIN_FORM"
                    writer.write(create_financial_form_screen(prefill=fin_parcela_data))
                    await writer.drain()
                    continue

                from screens.parcelamento_form import FIELDS as PARC_FIELDS
                p_vals = _extract_form(datas, PARC_FIELDS)

                if aid == 0xf5:
                    num_parc = p_vals.get('num_parcelas', '')
                    data_1   = p_vals.get('data_primeira', '')
                    val_1    = p_vals.get('valor_primeira', '')
                    interval = p_vals.get('intervalo', '30')

                    created, err = add_parcelamento(
                        processo_id        = fin_parcela_data.get('processo_id') or None,
                        tipo               = fin_parcela_data.get('tipo', ''),
                        descricao          = fin_parcela_data.get('descricao', ''),
                        valor_total_val    = fin_parcela_data.get('valor', 0),
                        data_primeira_str  = data_1,
                        num_parcelas       = num_parc,
                        valor_primeira_val = val_1 if val_1 else None,
                        intervalo_dias     = interval if interval else 30,
                        cliente_id         = fin_parcela_data.get('cliente_id') or None,
                    )

                    if err or not created:
                        writer.write(create_installment_form_screen(
                            fin_parcela_data, prefill=p_vals, msg=err or "ERRO AO GERAR PARCELAS"))
                    else:
                        screen = "FINANCEIRO_MENU"
                        f_id = created[0]['id']
                        l_id = created[-1]['id']
                        tot  = sum(c['valor'] for c in created)
                        msg_succ = f"{len(created)} PARCELAS GERADAS ({f_id}..{l_id}) TOTAL R$ {format_currency(tot)}"
                        writer.write(create_financial_menu_screen(msg=msg_succ))
                else:
                    writer.write(create_installment_form_screen(fin_parcela_data, prefill=p_vals))
                await writer.drain()

            # ── PAGAMENTO FORM ────────────────────────────────────────────────
            elif screen == "PAGAMENTO_FORM":
                if aid == 0xf3:
                    screen = "FINANCEIRO_MENU"
                    writer.write(create_financial_menu_screen())
                    await writer.drain()
                    continue

                from screens.pagamento_form import FIELDS as PAGTO_FIELDS
                p_vals = _extract_form(datas, PAGTO_FIELDS)

                if aid == 0xf5:
                    d_pagto = p_vals.get('data_pagamento', '')
                    v_pagto = p_vals.get('valor_pago', '')
                    f_pagto = p_vals.get('forma_pagto', 'PIX')
                    obs_p   = p_vals.get('obs', '')

                    orig_up, pag_cr, err = confirmar_pagamento(
                        fin_id         = fin_pagamento_lan.get('id', ''),
                        data_pagamento = d_pagto,
                        valor_pago     = v_pagto,
                        forma_pagto    = f_pagto,
                        obs            = obs_p,
                    )

                    if err or not pag_cr:
                        writer.write(create_payment_form_screen(
                            fin_pagamento_lan, fin_pagamento_proc, fin_pagamento_cli,
                            prefill=p_vals, msg=err or "ERRO AO CONFIRMAR PAGAMENTO"
                        ))
                    else:
                        screen = "FINANCEIRO_MENU"
                        val_f = pag_cr.get('valor', 0)
                        msg_succ = f"PAGAMENTO {pag_cr['id']} REGISTRADO! BAIXA CONCLUIDA (R$ {format_currency(val_f)})"
                        writer.write(create_financial_menu_screen(msg=msg_succ))
                else:
                    writer.write(create_payment_form_screen(
                        fin_pagamento_lan, fin_pagamento_proc, fin_pagamento_cli, prefill=p_vals
                    ))
                await writer.drain()

            # ── FINANCEIRO EXTRATO ────────────────────────────────────────────
            elif screen == "FIN_EXTRATO":
                rpp   = create_financial_statement_screen.ROWS_PER_PAGE
                saldo = calc_saldo(fin_lans)
                if aid == 0xf3:
                    screen = "FINANCEIRO_MENU"
                    writer.write(create_financial_menu_screen())
                elif aid == 0xf7:
                    fin_lan_offset = max(0, fin_lan_offset - rpp)
                    writer.write(create_financial_statement_screen(
                        fin_titulo, fin_lans, saldo, fin_lan_offset))
                elif aid == 0xf8:
                    if fin_lan_offset + rpp < len(fin_lans):
                        fin_lan_offset += rpp
                    writer.write(create_financial_statement_screen(
                        fin_titulo, fin_lans, saldo, fin_lan_offset))
                elif aid == 0xf5:  # PF5 = Confirmar Pagamento do lançamento digitado
                    lan_id = _extract_field(datas, create_financial_statement_screen.INPUT_SBA).upper()
                    if lan_id:
                        lan_found = find_lancamento_by_id(lan_id)
                        if lan_found:
                            proc_r  = find_processo_by_id(lan_found.get('processo_id', ''))
                            cli_id  = lan_found.get('cliente_id') or (proc_r.get('cliente_id', '') if proc_r else '')
                            cli_r   = find_cliente_by_id(cli_id) if cli_id else {}
                            fin_pagamento_lan  = lan_found
                            fin_pagamento_proc = proc_r or {}
                            fin_pagamento_cli  = cli_r or {}
                            screen = "PAGAMENTO_FORM"
                            writer.write(create_payment_form_screen(lan_found, proc_r, cli_r))
                        else:
                            writer.write(create_financial_statement_screen(
                                fin_titulo, fin_lans, saldo, fin_lan_offset,
                                msg=f"LANCAMENTO NAO ENCONTRADO: {lan_id}"))
                    else:
                        writer.write(create_financial_statement_screen(
                            fin_titulo, fin_lans, saldo, fin_lan_offset,
                            msg="INFORME O ID DO LANCAMENTO NO CAMPO (ex: FIN-001)"))
                elif aid == AID_PF6:  # PF6 = generate receipt
                    rec_id = _extract_field(datas, create_financial_statement_screen.INPUT_SBA).upper()
                    if rec_id:
                        # Find the lancamento and its processo/cliente
                        lan_found = find_lancamento_by_id(rec_id)
                        if lan_found:
                            proc_r  = find_processo_by_id(lan_found.get('processo_id', ''))
                            cli_id  = lan_found.get('cliente_id') or (proc_r.get('cliente_id', '') if proc_r else '')
                            cli_r   = find_cliente_by_id(cli_id) if cli_id else {}
                            caminho = generate_receipt(lan_found, proc_r or {}, cli_r or {})
                            writer.write(create_financial_statement_screen(
                                fin_titulo, fin_lans, saldo, fin_lan_offset,
                                msg=f"RECIBO GERADO: {caminho}"))
                        else:
                            writer.write(create_financial_statement_screen(
                                fin_titulo, fin_lans, saldo, fin_lan_offset,
                                msg=f"LANCAMENTO NAO ENCONTRADO: {rec_id}"))
                    else:
                        writer.write(create_financial_statement_screen(
                            fin_titulo, fin_lans, saldo, fin_lan_offset,
                            msg="INFORME O ID DO LANCAMENTO NO CAMPO (ex: FIN-001)"))
                elif aid == 0xf4:  # PF4 = Ver somente pagamentos deste processo / cliente
                    if str(fin_titulo).startswith("PROC-"):
                        fin_pagamentos_list = get_pagamentos(processo_id=fin_titulo)
                    else:
                        fin_pagamentos_list = [p for p in get_pagamentos() if (p.get('cliente_nome') or '').upper() == str(fin_titulo).upper() or p.get('cliente_id') == fin_titulo]
                    fin_pagamentos_page = 0
                    fin_pagamentos_origem = "FIN_EXTRATO"
                    fin_pagamentos_titulo = fin_titulo
                    screen = "PAGAMENTOS_LISTA"
                    writer.write(create_payments_list_screen(
                        fin_pagamentos_list, fin_pagamentos_titulo, fin_pagamentos_page))
                else:
                    writer.write(create_financial_statement_screen(
                        fin_titulo, fin_lans, saldo, fin_lan_offset))
                await writer.drain()

            # ── PAGAMENTOS LISTA ──────────────────────────────────────────────
            elif screen == "PAGAMENTOS_LISTA":
                rpp = create_payments_list_screen.ROWS_PER_PAGE
                if aid == 0xf3:  # PF3 = Voltar
                    if fin_pagamentos_origem == "FIN_EXTRATO":
                        screen = "FIN_EXTRATO"
                        writer.write(create_financial_statement_screen(
                            fin_titulo, fin_lans, saldo, fin_lan_offset))
                    elif fin_pagamentos_origem == "RELATORIOS_MENU":
                        screen = "RELATORIOS_MENU"
                        writer.write(create_reports_menu_screen())
                    else:
                        screen = "FINANCEIRO_MENU"
                        writer.write(create_financial_menu_screen())
                elif aid == 0xf7:  # PF7 = Pagina anterior
                    fin_pagamentos_page = max(0, fin_pagamentos_page - rpp)
                    writer.write(create_payments_list_screen(
                        fin_pagamentos_list, fin_pagamentos_titulo, fin_pagamentos_page))
                elif aid == 0xf8:  # PF8 = Proxima pagina
                    if fin_pagamentos_page + rpp < len(fin_pagamentos_list):
                        fin_pagamentos_page += rpp
                    writer.write(create_payments_list_screen(
                        fin_pagamentos_list, fin_pagamentos_titulo, fin_pagamentos_page))
                elif aid == AID_PF6:  # PF6 = Gerar Recibo do pagamento digitado
                    pag_id = _extract_field(datas, create_payments_list_screen.INPUT_SBA).upper()
                    if pag_id:
                        pag_found = next((p for p in fin_pagamentos_list if str(p.get('id', '')).upper() == pag_id or str(p.get('ref_lancamento_id', '')).upper() == pag_id), None)
                        if not pag_found:
                            pag_found = find_lancamento_by_id(pag_id)
                        if pag_found:
                            proc_r  = find_processo_by_id(pag_found.get('processo_id', ''))
                            cli_id  = pag_found.get('cliente_id') or (proc_r.get('cliente_id', '') if proc_r else '')
                            cli_r   = find_cliente_by_id(cli_id) if cli_id else {}
                            caminho = generate_receipt(pag_found, proc_r or {}, cli_r or {})
                            writer.write(create_payments_list_screen(
                                fin_pagamentos_list, fin_pagamentos_titulo, fin_pagamentos_page,
                                msg=f"RECIBO GERADO: {caminho}"))
                        else:
                            writer.write(create_payments_list_screen(
                                fin_pagamentos_list, fin_pagamentos_titulo, fin_pagamentos_page,
                                msg=f"PAGAMENTO NAO ENCONTRADO: {pag_id}"))
                    else:
                        writer.write(create_payments_list_screen(
                            fin_pagamentos_list, fin_pagamentos_titulo, fin_pagamentos_page,
                            msg="INFORME O ID DO PAGAMENTO (ex: PAG-001)"))
                else:
                    writer.write(create_payments_list_screen(
                        fin_pagamentos_list, fin_pagamentos_titulo, fin_pagamentos_page))
                await writer.drain()

            # ── FINANCEIRO RESUMO ─────────────────────────────────────────────
            elif screen == "FIN_RESUMO":
                rpp = create_financial_summary_screen.ROWS_PER_PAGE
                if aid == 0xf3:
                    screen = "FINANCEIRO_MENU"
                    writer.write(create_financial_menu_screen())
                elif aid == 0xf7:
                    fin_resumo_page = max(0, fin_resumo_page - rpp)
                    writer.write(create_financial_summary_screen(fin_resumo_list, fin_resumo_page))
                elif aid == 0xf8:
                    if fin_resumo_page + rpp < len(fin_resumo_list):
                        fin_resumo_page += rpp
                    writer.write(create_financial_summary_screen(fin_resumo_list, fin_resumo_page))
                else:
                    writer.write(create_financial_summary_screen(fin_resumo_list, fin_resumo_page))
                await writer.drain()

            # ── AGENDA MENU ───────────────────────────────────────────────────
            elif screen == "AGENDA_MENU":
                if aid == 0xf3:
                    screen = "MAIN_MENU"
                    stats = get_dashboard_stats()
                    writer.write(create_main_menu_screen(stats=stats))
                    await writer.drain()
                    continue

                cmd = ""
                if len(datas) > 6 and datas[3] == 0x11:
                    cmd = decode_ebcdic(datas[6:].replace(b'\xff\xef', b'')).strip()

                if cmd == "1":
                    age_edit_id = None
                    screen = "AGENDA_FORM"
                    writer.write(create_schedule_form_screen())
                elif cmd == "2":
                    age_list   = get_agendamentos_proximos(30)
                    age_page   = 0
                    age_filter = "PROXIMOS 30D"
                    screen = "AGENDA_LISTA"
                    writer.write(create_schedule_list_screen(
                        age_list, age_page, filter_label="PROXIMOS 30D"))
                elif cmd == "3":
                    age_list   = get_agendamentos("TODOS")
                    age_page   = 0
                    age_filter = "TODOS"
                    screen = "AGENDA_LISTA"
                    writer.write(create_schedule_list_screen(age_list, age_page, filter_label="TODOS"))
                elif cmd == "4":
                    # Direct edit by AGE-ID via generic search
                    busca_destino = "AGENDA_EDIT"
                    busca_label   = "ID DO AGENDAMENTO ===> "
                    screen = "BUSCA_FORM"
                    writer.write(create_search_form_screen(
                        "EDITAR AGENDAMENTO", busca_label,
                        "Digite o ID (ex: AGE-001) para editar status ou dados"))
                else:
                    proximos = get_agendamentos_proximos(30)
                    writer.write(create_schedule_menu_screen(proximos=proximos))
                await writer.drain()

            # ── AGENDA LISTA ──────────────────────────────────────────────────
            elif screen == "AGENDA_LISTA":
                ipp = create_schedule_list_screen.ITEMS_PER_PAGE
                if aid == 0xf3:
                    proximos = get_agendamentos_proximos(30)
                    screen = "AGENDA_MENU"
                    writer.write(create_schedule_menu_screen(proximos=proximos))
                    await writer.drain()
                    continue
                elif aid == 0xf7:
                    age_page = max(0, age_page - ipp)
                    writer.write(create_schedule_list_screen(
                        age_list, age_page, filter_label=age_filter))
                    await writer.drain()
                    continue
                elif aid == 0xf8:
                    if age_page + ipp < len(age_list):
                        age_page += ipp
                    writer.write(create_schedule_list_screen(
                        age_list, age_page, filter_label=age_filter))
                    await writer.drain()
                    continue

                sel = _extract_field(datas, create_schedule_list_screen.SEL_SBA)
                if sel:
                    age = find_agendamento_by_id(sel.upper())
                    if age:
                        age_edit_id = age['id']
                        screen = "AGENDA_FORM"
                        writer.write(create_schedule_form_screen(
                            title=f"EDITAR: {age['id']}", prefill=age))
                    else:
                        writer.write(create_schedule_list_screen(
                            age_list, age_page, filter_label=age_filter,
                            msg=f"ID NAO ENCONTRADO: {sel}"))
                else:
                    writer.write(create_schedule_list_screen(
                        age_list, age_page, filter_label=age_filter))
                await writer.drain()

            # ── AGENDA FORM ───────────────────────────────────────────────────
            elif screen == "AGENDA_FORM":
                if aid == 0xf3:
                    proximos = get_agendamentos_proximos(30)
                    screen = "AGENDA_MENU"
                    writer.write(create_schedule_menu_screen(proximos=proximos))
                    await writer.drain()
                    continue

                from screens.agenda_form import FIELDS as AGE_FIELDS
                vals = _extract_form(datas, AGE_FIELDS)

                if aid == 0xf5:
                    tipo      = vals.get('tipo', '').upper()
                    titulo    = vals.get('titulo', '')
                    data_hora = vals.get('data_hora', '')
                    tipos_ok  = {'AUDIENCIA', 'PRAZO', 'REUNIAO', 'OUTRO'}
                    if not titulo or not data_hora or tipo not in tipos_ok:
                        writer.write(create_schedule_form_screen(
                            title="NOVO AGENDAMENTO" if not age_edit_id else f"EDITAR: {age_edit_id}",
                            prefill=vals,
                            msg="ERRO: TIPO, TITULO e DATA/HORA sao obrigatorios"))
                    else:
                        if age_edit_id:
                            update_agendamento(age_edit_id, **vals)
                            msg = f"AGENDAMENTO {age_edit_id} ATUALIZADO!"
                        else:
                            novo = add_agendamento(
                                tipo        = vals.get('tipo', ''),
                                titulo      = vals.get('titulo', ''),
                                data_hora   = vals.get('data_hora', ''),
                                local       = vals.get('local', ''),
                                obs         = vals.get('obs', ''),
                                processo_id = vals.get('processo_id', ''),
                                cliente_id  = vals.get('cliente_id', ''),
                            )
                            msg = f"AGENDAMENTO {novo['id']} CRIADO!"
                        proximos = get_agendamentos_proximos(30)
                        screen = "AGENDA_MENU"
                        writer.write(create_schedule_menu_screen(proximos=proximos, msg=msg))
                else:
                    title = "NOVO AGENDAMENTO" if not age_edit_id else f"EDITAR: {age_edit_id}"
                    writer.write(create_schedule_form_screen(title=title, prefill=vals))
                await writer.drain()

            # Handle AGENDA_EDIT busca destination
            elif screen == "BUSCA_FORM" and busca_destino == "AGENDA_EDIT":
                pass  # Handled in the BUSCA_FORM block above — fall-through

            # ── RELATORIOS MENU ───────────────────────────────────────────────
            elif screen == "RELATORIOS_MENU":
                if aid == 0xf3:
                    screen = "MAIN_MENU"
                    writer.write(create_main_menu_screen())
                    await writer.drain()
                    continue

                cmd = ""
                if len(datas) > 6 and datas[3] == 0x11:
                    cmd = decode_ebcdic(datas[6:].replace(b'\xff\xef', b'')).strip()

                if cmd == "1":
                    ativos_ids = {p.get('cliente_id') for p in get_processos() if p.get('status') == 'ATIVO'}
                    sem_proc   = [c for c in get_clientes() if c['id'] not in ativos_ids]
                    cli_list   = sem_proc
                    cli_page   = 0
                    screen     = "CLIENTES_LISTA"
                    writer.write(create_clients_list_screen(
                        cli_list, cli_page,
                        msg=f"{len(sem_proc)} cliente(s) sem processo ativo"))
                elif cmd == "2":
                    proc_list   = sorted(get_processos(), key=lambda p: p.get('tipo_acao', ''))
                    proc_page   = 0
                    proc_filter = "POR TIPO"
                    screen = "PROCESSOS_LISTA"
                    writer.write(create_cases_list_screen(
                        proc_list, get_clientes(), proc_page, filter_label="POR TIPO"))
                elif cmd == "3":
                    mes_atual             = str(date.today())[:7]
                    pagtos_mes            = [p for p in get_pagamentos() if (p.get('data_pagamento') or p.get('data') or '').startswith(mes_atual)]
                    fin_pagamentos_list   = pagtos_mes
                    fin_pagamentos_page   = 0
                    fin_pagamentos_origem = "RELATORIOS_MENU"
                    fin_pagamentos_titulo = f"PAGAMENTOS DO MES {mes_atual}"
                    screen = "PAGAMENTOS_LISTA"
                    writer.write(create_payments_list_screen(
                        fin_pagamentos_list, fin_pagamentos_titulo, fin_pagamentos_page,
                        msg=f"{len(pagtos_mes)} pagamento(s) confirmado(s) em {mes_atual}"))
                elif cmd == "4":
                    msg = _export_csv('clientes', get_clientes(),
                                      ['id','nome','cpf_cnpj','telefone','email','endereco','obs','criado_em'])
                    writer.write(create_reports_menu_screen(msg=msg))
                elif cmd == "5":
                    msg = _export_csv('processos', get_processos(),
                                      ['id','cliente_id','numero_cnj','vara_comarca',
                                       'tipo_acao','data_abertura','descricao','status'])
                    writer.write(create_reports_menu_screen(msg=msg))
                elif cmd == "6":
                    msg = _export_csv('financeiro', get_financeiro(),
                                      ['id','processo_id','cliente_id','tipo','descricao','valor','data','parcela_num','total_parcelas','status','data_pagamento','forma_pagto'])
                    writer.write(create_reports_menu_screen(msg=msg))
                else:
                    writer.write(create_reports_menu_screen())
                await writer.drain()

    except ConnectionResetError:
        pass
    finally:
        print(f"[-] Connection closed: {addr}")
        writer.close()
        await writer.wait_closed()
