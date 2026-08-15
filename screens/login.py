# screens/login.py
from protocol3270.constants import *
from protocol3270.screen_builder import get_address, get_cols, get_rows, make_header, make_sep, encode_ebcdic
from config import get_firm_name

def create_login_screen(message_error: str = "") -> bytes:
    cols = get_cols()
    
    firm_name = get_firm_name() or "LEGAL MANAGEMENT SYSTEM"
    header = make_header(f"{firm_name.upper()} - MAINFRAME 3270", width=cols)
    sep = make_sep(width=cols, char='=')
    
    prompt_usr = encode_ebcdic("USERNAME ===> ")
    prompt_pwd = encode_ebcdic("PASSWORD ===> ")
    msg_encode = encode_ebcdic(message_error) if message_error else b''
    
    box_top = encode_ebcdic("  +-------------------------------------------------------------+")
    box_sub = encode_ebcdic("  |  LEGAL MAINFRAME ACCESS AUTHENTICATION                      |")
    box_bot = encode_ebcdic("  +-------------------------------------------------------------+")

    # Position in center-left area
    start_row = 6
    start_col = 8

    pack = bytearray(
        CMD_ERASE_WRITE + WCC_UNLOCK_KB +
        ORDER_SBA + get_address(2, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + header +
        ORDER_SBA + get_address(3, 1) + ORDER_SF + ATTR_PROTECTED + sep +
        
        ORDER_SBA + get_address(start_row, start_col) + ORDER_SF + ATTR_PROTECTED_NORMAL + box_top +
        ORDER_SBA + get_address(start_row + 1, start_col) + ORDER_SF + ATTR_PROTECTED_INTENSE + box_sub +
        ORDER_SBA + get_address(start_row + 2, start_col) + ORDER_SF + ATTR_PROTECTED_NORMAL + box_top +
        
        ORDER_SBA + get_address(start_row + 4, start_col + 4) + ORDER_SF + ATTR_PROTECTED + prompt_usr +
        ORDER_SF + ATTR_UNPROTECTED + ORDER_IC +
        ORDER_SBA + get_address(start_row + 4, start_col + 4 + 14 + 20) + ORDER_SF + ATTR_PROTECTED +
        
        ORDER_SBA + get_address(start_row + 6, start_col + 4) + ORDER_SF + ATTR_PROTECTED + prompt_pwd +
        ORDER_SF + ATTR_UNPROTECTED_HIDDEN +
        ORDER_SBA + get_address(start_row + 6, start_col + 4 + 14 + 20) + ORDER_SF + ATTR_PROTECTED +
        
        ORDER_SBA + get_address(start_row + 8, start_col) + ORDER_SF + ATTR_PROTECTED_NORMAL + box_bot
    )

    if msg_encode:
        pack.extend(ORDER_SBA + get_address(start_row + 10, start_col + 4) + ORDER_SF + ATTR_PROTECTED_INTENSE + msg_encode)

    hint = encode_ebcdic("Enter your credentials and press ENTER to connect.")
    hint2 = encode_ebcdic("PF4: Change/Configure Firm Name")
    
    pack.extend(ORDER_SBA + get_address(start_row + 12, start_col + 4) + ORDER_SF + ATTR_PROTECTED_NORMAL + hint)
    pack.extend(ORDER_SBA + get_address(start_row + 14, start_col + 4) + ORDER_SF + ATTR_PROTECTED_INTENSE + hint2)
    
    pack.extend(TELNET_EOR)
    return bytes(pack)