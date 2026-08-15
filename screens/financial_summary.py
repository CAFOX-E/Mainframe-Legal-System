# screens/financial_summary.py
from protocol3270.constants import *
from protocol3270.screen_builder import (
    get_address, get_cols, get_rows, make_header, make_sep,
    encode_ebcdic, format_currency
)

ROWS_PER_PAGE = 18

def create_financial_summary_screen(resumo: list, page_offset: int = 0) -> bytes:
    cols = get_cols()
    rows = get_rows()

    total     = len(resumo)
    total_pgs = max(1, (total + ROWS_PER_PAGE - 1) // ROWS_PER_PAGE)
    cur_pg    = (page_offset // ROWS_PER_PAGE) + 1
    page_items = resumo[page_offset: page_offset + ROWS_PER_PAGE]

    header  = make_header(f"GENERAL FINANCIAL SUMMARY - CONSOLIDATED BALANCES (PAGE {cur_pg}/{total_pgs})", width=cols)
    col_hdr = encode_ebcdic(f"  {'CASE':<12} {'CLIENT':<50} {'FEES/COSTS':>21} {'PAYMENTS RECEIVED':>21} {'BALANCE DUE':>21}")
    sep     = make_sep(width=cols, char='=')
    sep2    = make_sep(width=cols, char='-')
    hint    = encode_ebcdic("  PF3: Back to Main Menu  |  PF7: Prev Page  |  PF8: Next Page")

    pack = bytearray(
        CMD_ERASE_WRITE + WCC_UNLOCK_KB +
        ORDER_SBA + get_address(1, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + header +
        ORDER_SBA + get_address(2, 1) + ORDER_SF + ATTR_PROTECTED + sep +
        ORDER_SBA + get_address(3, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + col_hdr +
        ORDER_SBA + get_address(4, 1) + ORDER_SF + ATTR_PROTECTED + sep2
    )

    grand_saldo = 0.0
    for i, row in enumerate(page_items):
        proc_id    = row.get('proc_id', '')[:12]
        nome       = row.get('cliente_nome', '')[:50].ljust(50)
        honorarios = row.get('total_debito', 0.0)
        pagamentos = row.get('total_credito', 0.0)
        saldo      = row.get('saldo', 0.0)
        grand_saldo += saldo

        h_str = f"R$ {format_currency(honorarios):>14}"
        p_str = f"R$ {format_currency(pagamentos):>14}"
        s_str = f"R$ {format_currency(saldo):>14}"

        row_text = encode_ebcdic(f"  {proc_id:<12} {nome} {h_str:>21} {p_str:>21} {s_str:>21}")
        attr = ATTR_PROTECTED_INTENSE if saldo > 0 else ATTR_PROTECTED_NORMAL
        pack.extend(ORDER_SBA + get_address(5 + i, 1) + ORDER_SF + attr + row_text)

    if not page_items:
        empty = encode_ebcdic("  (No financial data registered)")
        pack.extend(ORDER_SBA + get_address(5, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + empty)

    prompt_row = min(rows - 3, 5 + ROWS_PER_PAGE)
    pack.extend(ORDER_SBA + get_address(prompt_row, 1) + ORDER_SF + ATTR_PROTECTED + sep2)
    grand_text = encode_ebcdic(f"PAGE TOTAL BALANCE: R$ {format_currency(grand_saldo):>14}")
    pack.extend(ORDER_SBA + get_address(prompt_row, 80) + ORDER_SF + ATTR_PROTECTED_INTENSE + grand_text)

    pack.extend(ORDER_SBA + get_address(prompt_row + 2, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + hint)
    pack.extend(TELNET_EOR)
    return bytes(pack)

create_financial_summary_screen.ROWS_PER_PAGE = ROWS_PER_PAGE
