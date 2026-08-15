# screens/search_form.py
from protocol3270.constants import *
from protocol3270.screen_builder import get_address, get_cols, get_rows, make_header, make_sep, encode_ebcdic

def create_search_form_screen(titulo: str, label: str, dica: str = "", msg: str = "") -> bytes:
    cols = get_cols()

    header  = make_header(f"SEARCH: {titulo.upper()}", width=cols)
    sep     = make_sep(width=cols, char='=')
    sep2    = make_sep(width=cols, char='-')
    label_b = encode_ebcdic(f"  {label}")
    dica_b  = encode_ebcdic(f"  {dica}") if dica else b''
    hint    = encode_ebcdic("  PF3: Cancel / Back    |    ENTER: Execute Search")
    msg_enc = encode_ebcdic(msg) if msg else b''

    label_len = len(label) + 2
    field_col = label_len + 2
    field_end = field_col + 45

    pack = bytearray(
        CMD_ERASE_WRITE + WCC_UNLOCK_KB +
        ORDER_SBA + get_address(1, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + header +
        ORDER_SBA + get_address(2, 1) + ORDER_SF + ATTR_PROTECTED + sep +
        ORDER_SBA + get_address(4, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + encode_ebcdic("  Enter the search term to look up in the database:") +
        ORDER_SBA + get_address(6, 1) + ORDER_SF + ATTR_PROTECTED + label_b +
        ORDER_SBA + get_address(6, field_col) + ORDER_SF + ATTR_UNPROTECTED + ORDER_IC +
        ORDER_SBA + get_address(6, field_end) + ORDER_SF + ATTR_PROTECTED
    )

    if dica_b:
        pack.extend(ORDER_SBA + get_address(8, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + dica_b)

    pack.extend(ORDER_SBA + get_address(10, 1) + ORDER_SF + ATTR_PROTECTED + sep2)

    if msg_enc:
        pack.extend(ORDER_SBA + get_address(12, 2) + ORDER_SF + ATTR_PROTECTED_INTENSE + msg_enc)

    pack.extend(ORDER_SBA + get_address(14, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + hint)
    pack.extend(TELNET_EOR)
    return bytes(pack)

def get_search_sba(label: str) -> bytes:
    label_len = len(label) + 2
    field_col = label_len + 2
    return get_address(6, field_col)
