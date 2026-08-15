# screens/schedule_menu.py
from protocol3270.constants import *
from protocol3270.screen_builder import get_address, get_cols, get_rows, make_header, make_sep, encode_ebcdic

def create_schedule_menu_screen(proximos: list | None = None, msg: str = "") -> bytes:
    cols = get_cols()

    header = make_header("MODULE: HEARINGS & DEADLINES SCHEDULING", width=cols)
    sep    = make_sep(width=cols, char='=')
    sep2   = make_sep(width=cols, char='-')

    op1    = encode_ebcdic("  1. NEW APPOINTMENT     - Schedule Hearing, Fatal Deadline, Meeting or Due Diligence")
    op2    = encode_ebcdic("  2. NEXT 30 DAYS        - Display appointments scheduled for the next month")
    op3    = encode_ebcdic("  3. ALL EVENTS          - List all appointments registered in the system")
    op4    = encode_ebcdic("  4. COMPLETE / EDIT     - Change status (DONE/CANCELLED) or edit details")
    hint   = encode_ebcdic("  PF3: Back to Main Menu")
    prompt = encode_ebcdic("  OPTION ===> ")
    msg_enc = encode_ebcdic(msg) if msg else b''

    pack = bytearray(
        CMD_ERASE_WRITE + WCC_UNLOCK_KB +
        ORDER_SBA + get_address(1, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + header +
        ORDER_SBA + get_address(2, 1) + ORDER_SF + ATTR_PROTECTED + sep +

        ORDER_SBA + get_address(3, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + op1 +
        ORDER_SBA + get_address(5, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + op2 +
        ORDER_SBA + get_address(7, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + op3 +
        ORDER_SBA + get_address(9, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + op4 +
        ORDER_SBA + get_address(11, 1) + ORDER_SF + ATTR_PROTECTED + sep2
    )

    # Preview of upcoming events
    if proximos:
        prev_hdr = encode_ebcdic("  >>> UPCOMING APPOINTMENTS IN THE NEXT DAYS:")
        pack.extend(ORDER_SBA + get_address(12, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + prev_hdr)
        for i, age in enumerate(proximos[:4]):
            data_hora = age.get('data_hora', '')[:16]
            titulo    = age.get('titulo', '')[:45]
            tipo      = age.get('tipo', '')[:12]
            proc_id   = (age.get('processo_id', '') or '-')[:10]
            row_text  = encode_ebcdic(f"    {data_hora:<18} ({tipo:<12}) {titulo:<48} Case: {proc_id}")
            pack.extend(ORDER_SBA + get_address(13 + i, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + row_text)
        next_row = 13 + len(proximos[:4]) + 1
    else:
        next_row = 12

    pack.extend(ORDER_SBA + get_address(next_row, 1) + ORDER_SF + ATTR_PROTECTED + sep2)
    pack.extend(ORDER_SBA + get_address(next_row + 1, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + hint)
    pack.extend(ORDER_SBA + get_address(next_row + 3, 1) + ORDER_SF + ATTR_PROTECTED + prompt)
    pack.extend(ORDER_SBA + get_address(next_row + 3, 16) + ORDER_SF + ATTR_UNPROTECTED + ORDER_IC)
    pack.extend(ORDER_SBA + get_address(next_row + 3, 22) + ORDER_SF + ATTR_PROTECTED)

    if msg_enc:
        pack.extend(ORDER_SBA + get_address(next_row + 5, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + msg_enc)

    pack.extend(TELNET_EOR)
    return bytes(pack)
