# screens/reports_menu.py
from protocol3270.constants import *
from protocol3270.screen_builder import get_address, get_cols, get_rows, make_header, make_sep, encode_ebcdic

def create_reports_menu_screen(msg: str = "") -> bytes:
    cols = get_cols()

    header = make_header("MODULE: REPORTS, AUDIT & EXPORTS", width=cols)
    sep    = make_sep(width=cols, char='=')
    sep2   = make_sep(width=cols, char='-')

    op1    = encode_ebcdic("  1. CLIENTS WITHOUT ACTIVE CASE  - List registered clients with no pending case")
    op2    = encode_ebcdic("  2. CASES BY TYPE                - Quantitative breakdown of cases by legal area")
    op3    = encode_ebcdic("  3. MONTHLY FINANCIAL            - Payment confirmations and settlements for the month (PAY)")
    op4    = encode_ebcdic("  4. EXPORT CLIENT REGISTRY       - Generate CSV file (clients_YYYYMMDD.csv)")
    op5    = encode_ebcdic("  5. EXPORT LEGAL CASES           - Generate CSV file (cases_YYYYMMDD.csv)")
    op6    = encode_ebcdic("  6. EXPORT FINANCIAL STATEMENT   - Generate CSV file (financial_YYYYMMDD.csv)")
    hint   = encode_ebcdic("  PF3: Back to Main Menu")
    prompt = encode_ebcdic("  OPTION ===> ")
    msg_enc = encode_ebcdic(msg) if msg else b''

    pack = bytearray(
        CMD_ERASE_WRITE + WCC_UNLOCK_KB +
        ORDER_SBA + get_address(1, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + header +
        ORDER_SBA + get_address(2, 1) + ORDER_SF + ATTR_PROTECTED + sep +

        ORDER_SBA + get_address(4, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + op1 +
        ORDER_SBA + get_address(6, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + op2 +
        ORDER_SBA + get_address(8, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + op3 +
        ORDER_SBA + get_address(10, 1) + ORDER_SF + ATTR_PROTECTED + sep2 +

        ORDER_SBA + get_address(12, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + op4 +
        ORDER_SBA + get_address(14, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + op5 +
        ORDER_SBA + get_address(16, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + op6 +
        ORDER_SBA + get_address(18, 1) + ORDER_SF + ATTR_PROTECTED + sep2 +

        ORDER_SBA + get_address(20, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + hint +
        ORDER_SBA + get_address(22, 1) + ORDER_SF + ATTR_PROTECTED + prompt +
        ORDER_SBA + get_address(22, 16) + ORDER_SF + ATTR_UNPROTECTED + ORDER_IC +
        ORDER_SBA + get_address(22, 22) + ORDER_SF + ATTR_PROTECTED
    )

    if msg_enc:
        pack.extend(ORDER_SBA + get_address(24, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + msg_enc)

    pack.extend(TELNET_EOR)
    return bytes(pack)
