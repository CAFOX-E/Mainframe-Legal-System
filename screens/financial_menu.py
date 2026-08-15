# screens/financial_menu.py
from protocol3270.constants import *
from protocol3270.screen_builder import get_address, get_cols, get_rows, make_header, make_sep, encode_ebcdic

def create_financial_menu_screen(msg: str = "") -> bytes:
    cols = get_cols()

    header = make_header("MODULE: FINANCIAL CONTROL & BILLING", width=cols)
    sep    = make_sep(width=cols, char='=')
    sep2   = make_sep(width=cols, char='-')

    op1    = encode_ebcdic("  1. NEW ENTRY               - Record Fee, Cost or Payment (Generates FIN-XXXXA)")
    op2    = encode_ebcdic("  2. CONFIRM PAYMENT         - Register/Settle Payment for an Entry (Generates PAY-XXXXA)")
    op3    = encode_ebcdic("  3. STATEMENT BY CASE       - Full statement with financial entries (FIN)")
    op4    = encode_ebcdic("  4. STATEMENT BY CLIENT     - Consolidated financials for all cases of a client")
    op5    = encode_ebcdic("  5. COMPLETED PAYMENTS      - Exclusive table of confirmed payment records (PAY)")
    op6    = encode_ebcdic("  6. GENERAL SUMMARY         - Overall balance map of all active cases")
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
        ORDER_SBA + get_address(10, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + op4 +
        ORDER_SBA + get_address(12, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + op5 +
        ORDER_SBA + get_address(14, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + op6 +
        ORDER_SBA + get_address(16, 1) + ORDER_SF + ATTR_PROTECTED + sep2 +

        ORDER_SBA + get_address(18, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + hint +
        ORDER_SBA + get_address(20, 1) + ORDER_SF + ATTR_PROTECTED + prompt +
        ORDER_SBA + get_address(20, 16) + ORDER_SF + ATTR_UNPROTECTED + ORDER_IC +
        ORDER_SBA + get_address(20, 22) + ORDER_SF + ATTR_PROTECTED
    )

    if msg_enc:
        pack.extend(ORDER_SBA + get_address(22, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + msg_enc)

    pack.extend(TELNET_EOR)
    return bytes(pack)
