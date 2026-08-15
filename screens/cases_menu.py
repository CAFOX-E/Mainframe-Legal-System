# screens/cases_menu.py
from protocol3270.constants import *
from protocol3270.screen_builder import get_address, get_cols, get_rows, make_header, make_sep, encode_ebcdic

def create_cases_menu_screen(msg: str = "") -> bytes:
    cols = get_cols()

    header = make_header("MODULE: LEGAL CASE MANAGEMENT", width=cols)
    sep    = make_sep(width=cols, char='=')
    sep2   = make_sep(width=cols, char='-')

    op1    = encode_ebcdic("  1. NEW CASE            - Register new judicial case linked to an existing client")
    op2    = encode_ebcdic("  2. SEARCH / EDIT       - Look up case by Number, ID or Case Type for details/editing")
    op3    = encode_ebcdic("  3. LIST ALL CASES      - Display all registered cases with pagination")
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

        ORDER_SBA + get_address(12, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + hint +
        ORDER_SBA + get_address(14, 1) + ORDER_SF + ATTR_PROTECTED + prompt +
        ORDER_SBA + get_address(14, 16) + ORDER_SF + ATTR_UNPROTECTED + ORDER_IC +
        ORDER_SBA + get_address(14, 22) + ORDER_SF + ATTR_PROTECTED
    )

    if msg_enc:
        pack.extend(ORDER_SBA + get_address(16, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + msg_enc)

    pack.extend(TELNET_EOR)
    return bytes(pack)
