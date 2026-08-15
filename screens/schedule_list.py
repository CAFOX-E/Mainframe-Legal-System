# screens/schedule_list.py
from protocol3270.constants import *
from protocol3270.screen_builder import get_address, get_cols, get_rows, make_header, make_sep, encode_ebcdic

ITEMS_PER_PAGE = 18

def create_schedule_list_screen(agendamentos: list, page_offset: int = 0,
                                filter_label: str = "ALL", msg: str = "") -> bytes:
    cols = get_cols()
    rows = get_rows()

    total      = len(agendamentos)
    total_pgs  = max(1, (total + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE)
    cur_pg     = (page_offset // ITEMS_PER_PAGE) + 1
    page_items = agendamentos[page_offset: page_offset + ITEMS_PER_PAGE]

    header  = make_header(f"HEARINGS & DEADLINES SCHEDULE ({filter_label}) (PAGE {cur_pg}/{total_pgs} - TOTAL: {total})", width=cols)
    col_hdr = encode_ebcdic(f"  {'ID':<11} {'DATE / TIME':<16}   {'TYPE':<12} {'TITLE / SUBJECT':<34} {'LOCATION / COURT':<24} {'STATUS':<10}")
    sep     = make_sep(width=cols, char='=')
    sep2    = make_sep(width=cols, char='-')

    nav_hint = encode_ebcdic("  PF3:Back | PF7:Prev | PF8:Next | SELECT(ID) ===> ")
    act_hint = encode_ebcdic(" ACTION(R=Done C=Cancelled ENTER=View) ===> ")
    msg_enc  = encode_ebcdic(msg) if msg else b''

    pack = bytearray(
        CMD_ERASE_WRITE + WCC_UNLOCK_KB +
        ORDER_SBA + get_address(1, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + header +
        ORDER_SBA + get_address(2, 1) + ORDER_SF + ATTR_PROTECTED + sep +
        ORDER_SBA + get_address(3, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + col_hdr +
        ORDER_SBA + get_address(4, 1) + ORDER_SF + ATTR_PROTECTED + sep2
    )

    for i, age in enumerate(page_items):
        age_id    = age.get('id', '')[:11]
        data_hora = age.get('data_hora', '')[:16].ljust(16)
        tipo      = age.get('tipo', '')[:12].ljust(12)
        titulo    = age.get('titulo', '')[:34].ljust(34)
        local     = (age.get('local', '') or '-')[:24].ljust(24)
        status    = age.get('status', '')[:10]
        row_text  = encode_ebcdic(f"  {age_id:<11} {data_hora}   {tipo} {titulo} {local} {status}")
        attr      = ATTR_PROTECTED_INTENSE if status.strip() == 'PENDENTE' else ATTR_PROTECTED_NORMAL
        pack.extend(ORDER_SBA + get_address(5 + i, 1) + ORDER_SF + attr + row_text)

    if not page_items:
        empty = encode_ebcdic("  (No appointments found)")
        pack.extend(ORDER_SBA + get_address(5, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + empty)

    prompt_row = min(rows - 3, 5 + ITEMS_PER_PAGE)
    if msg_enc:
        pack.extend(ORDER_SBA + get_address(prompt_row, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + msg_enc)
        pack.extend(ORDER_SBA + get_address(prompt_row + 1, 1) + ORDER_SF + ATTR_PROTECTED + sep2)
        act_row = prompt_row + 2
    else:
        pack.extend(ORDER_SBA + get_address(prompt_row + 1, 1) + ORDER_SF + ATTR_PROTECTED + sep2)
        act_row = prompt_row + 2

    # Line act_row: ID field and Action field
    pack.extend(ORDER_SBA + get_address(act_row, 1) + ORDER_SF + ATTR_PROTECTED + nav_hint)
    pack.extend(ORDER_SBA + get_address(act_row, 59) + ORDER_SF + ATTR_UNPROTECTED + ORDER_IC)
    pack.extend(ORDER_SBA + get_address(act_row, 72) + ORDER_SF + ATTR_PROTECTED)

    pack.extend(ORDER_SBA + get_address(act_row, 73) + ORDER_SF + ATTR_PROTECTED + act_hint)
    pack.extend(ORDER_SBA + get_address(act_row, 120) + ORDER_SF + ATTR_UNPROTECTED)
    pack.extend(ORDER_SBA + get_address(act_row, 125) + ORDER_SF + ATTR_PROTECTED)

    pack.extend(TELNET_EOR)
    return bytes(pack)

def get_sel_sba():
    prompt_row = min(get_rows() - 3, 5 + ITEMS_PER_PAGE)
    return get_address(prompt_row + 2, 60)

def get_acao_sba():
    prompt_row = min(get_rows() - 3, 5 + ITEMS_PER_PAGE)
    return get_address(prompt_row + 2, 121)

create_schedule_list_screen.ITEMS_PER_PAGE = ITEMS_PER_PAGE
create_schedule_list_screen.get_sel_sba = get_sel_sba
create_schedule_list_screen.SEL_SBA = get_sel_sba()
create_schedule_list_screen.get_acao_sba = get_acao_sba
create_schedule_list_screen.ACAO_SBA = get_acao_sba()
