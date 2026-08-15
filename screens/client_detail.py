# screens/client_detail.py
# Comprehensive client dashboard: Client info + linked cases + full financial status.
from protocol3270.constants import *
from protocol3270.screen_builder import (
    get_address, get_cols, get_rows, make_header, make_sep,
    encode_ebcdic, format_currency, format_cpf_cnpj, format_telefone
)

def create_client_detail_screen(cliente: dict, processos: list,
                                   lancamentos: list, msg: str = "") -> bytes:
    cols = get_cols()

    cli_id   = cliente.get('id', '')
    nome     = cliente.get('nome', '')[:60]
    cpf      = format_cpf_cnpj(cliente.get('cpf_cnpj', ''))[:20]
    tel      = format_telefone(cliente.get('telefone', ''))[:20]
    email    = cliente.get('email', '')[:50]
    endereco = cliente.get('endereco', '')[:80]
    obs      = cliente.get('obs', '')[:80]

    # Financial summary
    honorarios = sum(l.get('valor', 0) for l in lancamentos
                     if l.get('tipo') != 'PAGAMENTO' and not str(l.get('id', '')).startswith('PAY-'))
    pagamentos = sum(l.get('valor', 0) for l in lancamentos
                     if (l.get('tipo') == 'PAGAMENTO' or str(l.get('id', '')).startswith('PAY-')
                         or (l.get('tipo') != 'PAGAMENTO' and not str(l.get('id', '')).startswith('PAY-')
                             and str(l.get('status', '')).upper() == 'PAGO')))
    saldo      = max(0.0, honorarios - pagamentos)

    header  = make_header(f"CLIENT DETAIL PANEL: {cli_id} - {nome[:40]}", width=cols)
    sep     = make_sep(width=cols, char='=')
    sep2    = make_sep(width=cols, char='-')
    msg_enc = encode_ebcdic(msg) if msg else b''

    pack = bytearray(
        CMD_ERASE_WRITE + WCC_UNLOCK_KB +
        ORDER_SBA + get_address(1, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + header +
        ORDER_SBA + get_address(2, 1) + ORDER_SF + ATTR_PROTECTED + sep
    )

    # ── Client Info Block ────────────────────────────────────────────────────
    c_info1 = encode_ebcdic(f"  FULL NAME     : {nome:<50} RECORD ID   : {cli_id}")
    c_info2 = encode_ebcdic(f"  CPF / CNPJ    : {cpf:<24} TEL: {tel:<16} E-MAIL : {email}")
    c_info3 = encode_ebcdic(f"  ADDRESS       : {endereco[:60]}  NOTES: {obs[:35]}")
    pack.extend(ORDER_SBA + get_address(3, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + c_info1)
    pack.extend(ORDER_SBA + get_address(4, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + c_info2)
    pack.extend(ORDER_SBA + get_address(5, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + c_info3)

    # ── Linked Cases Block ───────────────────────────────────────────────
    pack.extend(ORDER_SBA + get_address(6, 1) + ORDER_SF + ATTR_PROTECTED + sep2)
    proc_hdr_bar = encode_ebcdic(f"  >>> LINKED CASES ({len(processos)})")
    proc_col_hdr = encode_ebcdic(f"  {'ID':<11} {'CNJ NUMBER':<26} {'CASE TYPE':<18} {'COURT / JURISDICTION':<28} {'STATUS':<10} {'OPEN DATE':<12}")
    pack.extend(ORDER_SBA + get_address(7, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + proc_hdr_bar)
    pack.extend(ORDER_SBA + get_address(8, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL  + proc_col_hdr)
    pack.extend(ORDER_SBA + get_address(9, 1) + ORDER_SF + ATTR_PROTECTED          + sep2)

    max_procs = 7
    if processos:
        for i, proc in enumerate(processos[:max_procs]):
            pid    = proc.get('id', '')[:11]
            cnj    = (proc.get('numero_cnj', '') or '-')[:26].ljust(26)
            tipo   = proc.get('tipo_acao', '')[:18].ljust(18)
            vara   = proc.get('vara_comarca', '')[:28].ljust(28)
            status = proc.get('status', '')[:10].ljust(10)
            abert  = proc.get('data_abertura', '')[:12]
            attr   = ATTR_PROTECTED_INTENSE if status.strip() == 'ATIVO' else ATTR_PROTECTED_NORMAL
            row    = encode_ebcdic(f"  {pid:<11} {cnj} {tipo} {vara} {status} {abert}")
            pack.extend(ORDER_SBA + get_address(10 + i, 1) + ORDER_SF + attr + row)
    else:
        pack.extend(ORDER_SBA + get_address(10, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + encode_ebcdic("  (No cases linked to this client)"))

    # ── Financial Summary Block ──────────────────────────────────────────────
    fin_start = 18
    pack.extend(ORDER_SBA + get_address(fin_start, 1) + ORDER_SF + ATTR_PROTECTED + sep2)
    fin_hdr = encode_ebcdic("  >>> CLIENT FINANCIAL SUMMARY")
    pack.extend(ORDER_SBA + get_address(fin_start + 1, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + fin_hdr)
    
    h_str = format_currency(honorarios)
    p_str = format_currency(pagamentos)
    s_str = format_currency(saldo)
    fin_line = encode_ebcdic(
        f"  Fees/Costs: R$ {h_str:>12}  |  "
        f"Payments Rec.: R$ {p_str:>12}  |  "
        f"BALANCE DUE: R$ {s_str:>12}"
    )
    saldo_attr = ATTR_PROTECTED_INTENSE if saldo > 0 else ATTR_PROTECTED_NORMAL
    pack.extend(ORDER_SBA + get_address(fin_start + 2, 1) + ORDER_SF + saldo_attr + fin_line)

    # ── Footer Actions ───────────────────────────────────────────────────────
    footer_row = 22
    pack.extend(ORDER_SBA + get_address(footer_row, 1) + ORDER_SF + ATTR_PROTECTED + sep)
    footer = encode_ebcdic("  PF3:Back  |  PF5:Edit Data  |  PF6:New Case for Client  |  PF9:Delete Client")
    pack.extend(ORDER_SBA + get_address(footer_row + 1, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + footer)

    if msg_enc:
        pack.extend(ORDER_SBA + get_address(footer_row + 2, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + msg_enc)

    # Dummy input
    pack.extend(ORDER_SBA + get_address(footer_row + 1, 110) + ORDER_SF + ATTR_UNPROTECTED + ORDER_IC)
    pack.extend(ORDER_SBA + get_address(footer_row + 1, 116) + ORDER_SF + ATTR_PROTECTED)
    pack.extend(TELNET_EOR)
    return bytes(pack)
