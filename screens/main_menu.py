# screens/main_menu.py
# Modern dynamic main menu with executive dashboard.
from protocol3270.constants import *
from protocol3270.screen_builder import (
    get_address, get_cols, get_rows, make_header, make_sep,
    encode_ebcdic, format_currency
)
from config import get_firm_name

def create_main_menu_screen(msg: str = "", stats: dict = None) -> bytes:
    s = stats or {}
    cols = get_cols()

    firm_name = get_firm_name() or "LEGAL MANAGEMENT SYSTEM"
    header = make_header(f"{firm_name.upper()} - MAINFRAME 3270", width=cols)
    sep = make_sep(width=cols, char='=')
    sep2 = make_sep(width=cols, char='-')

    op1 = encode_ebcdic("  1. CLIENTS       - Registration, search, editing and client history")
    op2 = encode_ebcdic("  2. CASES         - Filing, proceedings, CNJ tracking and closure")
    op3 = encode_ebcdic("  3. FINANCIAL     - Fees, costs, payments, installments and statements")
    op4 = encode_ebcdic("  4. REPORTS       - Consolidated queries, audit and data export (CSV)")
    op5 = encode_ebcdic("  5. SCHEDULE      - Court deadlines, hearings and team appointments")

    prompt = encode_ebcdic("  OPTION ===> ")
    msg_enc = encode_ebcdic(msg) if msg else b''

    pack = bytearray()
    pack.extend(CMD_ERASE_WRITE + WCC_UNLOCK_KB)
    pack.extend(ORDER_SBA + get_address(1, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + header)
    pack.extend(ORDER_SBA + get_address(2, 1) + ORDER_SF + ATTR_PROTECTED + sep)

    # ── Executive Dashboard Cards ─────────────────────────────────────────────
    if stats:
        n_cli     = s.get('n_clientes', 0)
        n_ativos  = s.get('n_proc_ativos', 0)
        n_enc     = s.get('n_proc_enc', 0)
        n_urg     = s.get('n_agenda_urgente', 0)
        saldo     = s.get('saldo_mes', 0.0)
        saldo_fmt = format_currency(saldo)
        status_tag = "(!ALERT!) " if n_urg > 0 else "(NORMAL)  "
        c_attr     = ATTR_PROTECTED_INTENSE if n_urg > 0 else ATTR_PROTECTED_NORMAL

        inner = f" Clients: {n_cli:<4} | Active Cases: {n_ativos:<4} | Closed: {n_enc:<4} | Month Bal: R$ {saldo_fmt:>12} | Deadlines(7d): {n_urg:<3} {status_tag} "
        box_w = len(inner)
        top_str = "  +" + " OPERATIONAL STATUS PANEL ".center(box_w, "-") + "+"
        mid_str = "  |" + inner + "|"
        bot_str = "  +" + ("-" * box_w) + "+"

        pack.extend(ORDER_SBA + get_address(3, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + encode_ebcdic(top_str))
        pack.extend(ORDER_SBA + get_address(4, 1) + ORDER_SF + c_attr + encode_ebcdic(mid_str))
        pack.extend(ORDER_SBA + get_address(5, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + encode_ebcdic(bot_str))
        menu_row = 7
    else:
        menu_row = 4

    pack.extend(ORDER_SBA + get_address(menu_row,     1) + ORDER_SF + ATTR_PROTECTED + encode_ebcdic("  SYSTEM MODULES:"))
    pack.extend(ORDER_SBA + get_address(menu_row + 1, 1) + ORDER_SF + ATTR_PROTECTED + sep2)
    pack.extend(ORDER_SBA + get_address(menu_row + 2, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + op1)
    pack.extend(ORDER_SBA + get_address(menu_row + 4, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + op2)
    pack.extend(ORDER_SBA + get_address(menu_row + 6, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + op3)
    pack.extend(ORDER_SBA + get_address(menu_row + 8, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + op4)
    pack.extend(ORDER_SBA + get_address(menu_row + 10, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + op5)
    pack.extend(ORDER_SBA + get_address(menu_row + 12, 1) + ORDER_SF + ATTR_PROTECTED + sep2)

    prompt_row = menu_row + 14
    pack.extend(ORDER_SBA + get_address(prompt_row, 1) + ORDER_SF + ATTR_PROTECTED + prompt)
    pack.extend(ORDER_SBA + get_address(prompt_row, 16) + ORDER_SF + ATTR_UNPROTECTED + ORDER_IC)
    pack.extend(ORDER_SBA + get_address(prompt_row, 22) + ORDER_SF + ATTR_PROTECTED)

    if msg_enc:
        pack.extend(ORDER_SBA + get_address(prompt_row + 2, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + msg_enc)

    nav = encode_ebcdic("  PF3: Exit System / Logoff")
    pack.extend(ORDER_SBA + get_address(26, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + nav)

    pack.extend(TELNET_EOR)
    return bytes(pack)