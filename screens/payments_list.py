# screens/payments_list.py
from protocol3270.constants import *
from protocol3270.screen_builder import (
    get_address, get_cols, get_rows, make_header, make_sep,
    encode_ebcdic, format_currency
)

ROWS_PER_PAGE = 15

# Column widths totaling <= 132
PAG_ID_W  = 11
DATA_W    = 10
ORIG_W    = 11
PROC_W    = 11
CLI_W     = 26
FORMA_W   = 10
VAL_W     = 16
OBS_W     = 28

def create_payments_list_screen(pagamentos: list, titulo_contexto: str = "ALL CASES",
                                   page_offset: int = 0, msg: str = "") -> bytes:
    cols = get_cols()
    rows = get_rows()

    total      = len(pagamentos)
    total_pgs  = max(1, (total + ROWS_PER_PAGE - 1) // ROWS_PER_PAGE)
    cur_pg     = (page_offset // ROWS_PER_PAGE) + 1
    page_items = pagamentos[page_offset: page_offset + ROWS_PER_PAGE]

    total_val  = sum(p.get('valor', 0.0) for p in pagamentos)
    tot_val_s  = format_currency(total_val)

    header_txt = f"PAYMENT HISTORY (PAY) - {titulo_contexto[:45]} ({cur_pg}/{total_pgs})"
    header     = make_header(header_txt, width=cols)
    sep_eq     = make_sep(width=cols, char='=')
    sep_dash   = make_sep(width=cols, char='-')

    resumo_txt = f"  TOTAL CONFIRMATIONS: {total:<5}                                            TOTAL SETTLED AMOUNT: R$ {tot_val_s:>14}"
    resumo_enc = encode_ebcdic(resumo_txt[:cols])

    col_hdr_str = (
        f"  {'PAY ID':<{PAG_ID_W}} {'DATE':<{DATA_W}} {'ORIG ENTRY':<{ORIG_W}} "
        f"{'CASE':<{PROC_W}} {'CLIENT':<{CLI_W}} {'METHOD':<{FORMA_W}} "
        f"{'AMOUNT PAID (R$)':>{VAL_W}}  {'RECEIPT / NOTES':<{OBS_W}}"
    )
    col_hdr = encode_ebcdic(col_hdr_str[:cols])

    hint = encode_ebcdic("  PF3:Back | PF7:Prev | PF8:Next | PF6:Receipt | ENTER ID (PAY-XXX) ===> ")
    msg_enc = encode_ebcdic(msg) if msg else b''

    pack = bytearray(
        CMD_ERASE_WRITE + WCC_UNLOCK_KB +
        ORDER_SBA + get_address(1, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + header +
        ORDER_SBA + get_address(2, 1) + ORDER_SF + ATTR_PROTECTED + sep_eq +
        ORDER_SBA + get_address(3, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + resumo_enc +
        ORDER_SBA + get_address(4, 1) + ORDER_SF + ATTR_PROTECTED + sep_dash +
        ORDER_SBA + get_address(5, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + col_hdr +
        ORDER_SBA + get_address(6, 1) + ORDER_SF + ATTR_PROTECTED + sep_dash
    )

    for i, pag in enumerate(page_items):
        pag_id   = str(pag.get('id', ''))[:PAG_ID_W].ljust(PAG_ID_W)
        dt_raw   = pag.get('data_pagamento') or pag.get('data') or ''
        data_s   = str(dt_raw)[:10].ljust(DATA_W)

        ref_orig = pag.get('ref_lancamento_id') or '-'
        orig_s   = str(ref_orig)[:ORIG_W].ljust(ORIG_W)

        proc_s   = str(pag.get('processo_id', ''))[:PROC_W].ljust(PROC_W)
        cli_s    = str(pag.get('cliente_nome', ''))[:CLI_W].ljust(CLI_W)
        forma_s  = str(pag.get('forma_pagto') or 'OTHER')[:FORMA_W].ljust(FORMA_W)

        val_num  = pag.get('valor', 0.0)
        val_str  = f"R$ {format_currency(val_num):>12}"

        obs_s    = str(pag.get('obs_pagto') or pag.get('descricao') or '')[:OBS_W].ljust(OBS_W)

        row_line = f"  {pag_id} {data_s} {orig_s} {proc_s} {cli_s} {forma_s} {val_str:>16}  {obs_s}"
        row_enc  = encode_ebcdic(row_line[:cols])
        pack.extend(ORDER_SBA + get_address(7 + i, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + row_enc)

    if not page_items:
        empty = encode_ebcdic("  (No payments recorded in history)")
        pack.extend(ORDER_SBA + get_address(7, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + empty)

    prompt_row = min(rows - 4, 7 + ROWS_PER_PAGE)
    pack.extend(ORDER_SBA + get_address(prompt_row, 1) + ORDER_SF + ATTR_PROTECTED + sep_dash)

    if msg_enc:
        pack.extend(ORDER_SBA + get_address(prompt_row + 1, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + msg_enc)
        act_row = prompt_row + 2
    else:
        act_row = prompt_row + 1

    input_col = 78
    pack.extend(ORDER_SBA + get_address(act_row, 1) + ORDER_SF + ATTR_PROTECTED + hint)
    pack.extend(ORDER_SBA + get_address(act_row, input_col) + ORDER_SF + ATTR_UNPROTECTED + ORDER_IC)
    pack.extend(ORDER_SBA + get_address(act_row, input_col + 15) + ORDER_SF + ATTR_PROTECTED)

    pack.extend(TELNET_EOR)
    return bytes(pack)

def get_input_sba():
    prompt_row = min(get_rows() - 4, 7 + ROWS_PER_PAGE)
    return get_address(prompt_row + 1, 79)

create_payments_list_screen.ROWS_PER_PAGE = ROWS_PER_PAGE
create_payments_list_screen.get_input_sba = get_input_sba
create_payments_list_screen.INPUT_SBA = get_input_sba()
create_payments_list_screen.RECIBO_SBA = get_input_sba()
