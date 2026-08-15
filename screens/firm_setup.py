# screens/firm_setup.py
from protocol3270.constants import *
from protocol3270.screen_builder import get_address, get_cols, get_rows, make_header, make_sep, encode_ebcdic

def create_firm_setup_screen(msg_error: str = "", current_name: str = "") -> bytes:
    cols = get_cols()
    
    header = make_header("INITIAL SETUP - LEGAL MANAGEMENT SYSTEM", width=cols)
    sep = make_sep(width=cols, char='=')
    
    prompt = encode_ebcdic("FIRM NAME          ===> ")
    msg_encode = encode_ebcdic(msg_error) if msg_error else b''
    
    box_top = encode_ebcdic("  +-------------------------------------------------------------+")
    box_sub = encode_ebcdic("  |  WELCOME! CONFIGURE YOUR LAW FIRM NAME                      |")
    box_bot = encode_ebcdic("  +-------------------------------------------------------------+")

    # Position in center-left area
    start_row = 6
    start_col = 8

    # Ensure the current name does not exceed the field length (assume max 40 chars)
    safe_name = current_name.strip()[:40].ljust(40)
    current_name_encode = encode_ebcdic(safe_name)

    pack = bytearray(
        CMD_ERASE_WRITE + WCC_UNLOCK_KB +
        ORDER_SBA + get_address(2, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + header +
        ORDER_SBA + get_address(3, 1) + ORDER_SF + ATTR_PROTECTED + sep +
        
        ORDER_SBA + get_address(start_row, start_col) + ORDER_SF + ATTR_PROTECTED_NORMAL + box_top +
        ORDER_SBA + get_address(start_row + 1, start_col) + ORDER_SF + ATTR_PROTECTED_INTENSE + box_sub +
        ORDER_SBA + get_address(start_row + 2, start_col) + ORDER_SF + ATTR_PROTECTED_NORMAL + box_top +
        
        ORDER_SBA + get_address(start_row + 5, start_col + 4) + ORDER_SF + ATTR_PROTECTED + prompt +
        ORDER_SF + ATTR_UNPROTECTED + current_name_encode +
        ORDER_SBA + get_address(start_row + 5, start_col + 4 + 24 + 40) + ORDER_SF + ATTR_PROTECTED +
        
        ORDER_SBA + get_address(start_row + 8, start_col) + ORDER_SF + ATTR_PROTECTED_NORMAL + box_bot
    )

    if msg_encode:
        pack.extend(ORDER_SBA + get_address(start_row + 10, start_col + 4) + ORDER_SF + ATTR_PROTECTED_INTENSE + msg_encode)

    hint = encode_ebcdic("Type the name and press ENTER to save. PF4 to Clear and restart.")
    pack.extend(ORDER_SBA + get_address(start_row + 12, start_col + 4) + ORDER_SF + ATTR_PROTECTED_NORMAL + hint)
    
    pack.extend(ORDER_SBA + get_address(start_row + 5, start_col + 4 + 24) + ORDER_IC)
    
    pack.extend(TELNET_EOR)
    return bytes(pack)
