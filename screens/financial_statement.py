# screens/financial_statement.py
from protocol3270.constants import *
from protocol3270.screen_builder import (
    get_address, get_cols, get_rows, make_header, make_sep,
    encode_ebcdic, format_currency
)

ROWS_PER_PAGE = 17

def create_financial_statement_screen(titulo: str, lancamentos: list,
                                      saldo: float, page_offset: int = 0, msg: str = "") -> bytes:
    cols = get_cols()
    rows = get_rows()

    total      = len(lancamentos)
    total_pgs  = max(1, (total + ROWS_PER_PAGE - 1) // ROWS_PER_PAGE)
    cur_pg     = (page_offset // ROWS_PER_PAGE) + 1
    page_items = lancamentos[page_offset: page_offset + ROWS_PER_PAGE]

    header   = make_header(f"FINANCIAL STATEMENT: {titulo[:50]} (PAGE {cur_pg}/{total_pgs})", width=cols)
    col_hdr  = encode_ebcdic(
        f"  {'ID':<11} {'DATE':<10} {'CASE/CLIENT':<12} {'TYPE':<11} "
        f"{'INST':<6} {'ENTRY DESCRIPTION':<37} {'STATUS':<10} {'AMOUNT (R$)':>16}"
    )
    sep      = make_sep(width=cols, char='=')
    sep2     = make_sep(width=cols, char='-')
    hint     = encode_ebcdic("  PF3:Back | PF7:Prev | PF8:Next | PF4:View Payments | PF5:Settle/Pay | PF6:Receipt (ID) ===> ")
    msg_enc  = encode_ebcdic(msg) if msg else b''

    saldo_fmt = format_currency(saldo)
    saldo_str = encode_ebcdic(f"TOTAL OUTSTANDING (RECEIVABLE): R$ {saldo_fmt:>14}")

    pack = bytearray(
        CMD_ERASE_WRITE + WCC_UNLOCK_KB +
        ORDER_SBA + get_address(1, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + header +
        ORDER_SBA + get_address(2, 1) + ORDER_SF + ATTR_PROTECTED + sep +
        ORDER_SBA + get_address(3, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + col_hdr +
        ORDER_SBA + get_address(4, 1) + ORDER_SF + ATTR_PROTECTED + sep2
    )

    for i, lan in enumerate(page_items):
        lan_id   = str(lan.get('id', ''))[:11].ljust(11)
        data     = str(lan.get('data', ''))[:10].ljust(10)
        proc_ref = lan.get('processo_id') or lan.get('cliente_id') or 'MISC'
        proc_id  = str(proc_ref)[:12].ljust(12)
        tipo_raw = str(lan.get('tipo', ''))[:11].upper().ljust(11)
        status   = str(lan.get('status', 'PENDENTE')).upper()

        if status in ('PAGO', 'FECHADO', 'QUITADO'):
            situacao = "PAID".ljust(10)
            attr     = ATTR_PROTECTED_NORMAL
        else:
            situacao = "OPEN".ljust(10)
            attr     = ATTR_PROTECTED_INTENSE
        
        p_num = lan.get('parcela_num')
        t_num = lan.get('total_parcelas')
        parc_str = f"{p_num}/{t_num}"[:6].ljust(6) if p_num and t_num else "-".ljust(6)

        desc     = str(lan.get('descricao', ''))[:37].ljust(37)
        valor    = lan.get('valor', 0.0)
        valor_str = f"R$ {format_currency(valor):>12}"

        row_text = encode_ebcdic(f"  {lan_id} {data} {proc_id} {tipo_raw} {parc_str} {desc} {situacao} {valor_str:>16}")
        pack.extend(ORDER_SBA + get_address(5 + i, 1) + ORDER_SF + attr + row_text)

    if not page_items:
        empty = encode_ebcdic("  (No financial entries found)")
        pack.extend(ORDER_SBA + get_address(5, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + empty)

    prompt_row = min(rows - 4, 5 + ROWS_PER_PAGE)
    pack.extend(ORDER_SBA + get_address(prompt_row, 1) + ORDER_SF + ATTR_PROTECTED + sep2)
    pack.extend(ORDER_SBA + get_address(prompt_row + 1, 1) + ORDER_SF + ATTR_PROTECTED + encode_ebcdic("  "))
    pack.extend(ORDER_SBA + get_address(prompt_row + 1, 80) + ORDER_SF + ATTR_PROTECTED_INTENSE + saldo_str)

    if msg_enc:
        pack.extend(ORDER_SBA + get_address(prompt_row + 2, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + msg_enc)
        act_row = prompt_row + 3
    else:
        act_row = prompt_row + 2

    pack.extend(ORDER_SBA + get_address(act_row, 1) + ORDER_SF + ATTR_PROTECTED + hint)
    pack.extend(ORDER_SBA + get_address(act_row, 96) + ORDER_SF + ATTR_UNPROTECTED + ORDER_IC)
    pack.extend(ORDER_SBA + get_address(act_row, 111) + ORDER_SF + ATTR_PROTECTED)

    pack.extend(TELNET_EOR)
    return bytes(pack)

def get_input_sba():
    prompt_row = min(get_rows() - 4, 5 + ROWS_PER_PAGE)
    return get_address(prompt_row + 2, 97)

create_financial_statement_screen.ROWS_PER_PAGE = ROWS_PER_PAGE
create_financial_statement_screen.get_input_sba = get_input_sba
create_financial_statement_screen.INPUT_SBA = get_input_sba()
create_financial_statement_screen.RECIBO_SBA = get_input_sba()
