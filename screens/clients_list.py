# screens/clients_list.py
from protocol3270.constants import *
from protocol3270.screen_builder import (
    get_address, get_cols, get_rows, make_header, make_sep,
    encode_ebcdic, format_cpf_cnpj, format_telefone
)

ITEMS_PER_PAGE = 18

def create_clients_list_screen(clientes: list, page_offset: int = 0, msg: str = "") -> bytes:
    cols = get_cols()
    rows = get_rows()

    total      = len(clientes)
    total_pgs  = max(1, (total + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE)
    cur_pg     = (page_offset // ITEMS_PER_PAGE) + 1
    page_items = clientes[page_offset: page_offset + ITEMS_PER_PAGE]

    header  = make_header(f"CLIENT REGISTRY (PAGE {cur_pg}/{total_pgs} - TOTAL: {total})", width=cols)
    col_hdr = encode_ebcdic(f"  {'ID':<11} {'FULL NAME / COMPANY NAME':<42} {'CPF / CNPJ':<18} {'PHONE':<16} {'E-MAIL':<28}")
    sep     = make_sep(width=cols, char='=')
    sep2    = make_sep(width=cols, char='-')
    nav_hint = encode_ebcdic("  PF3:Back | PF7:Prev | PF8:Next | SELECT CLIENT (ID) ===> ")
    msg_enc  = encode_ebcdic(msg) if msg else b''

    pack = bytearray(
        CMD_ERASE_WRITE + WCC_UNLOCK_KB +
        ORDER_SBA + get_address(1, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + header +
        ORDER_SBA + get_address(2, 1) + ORDER_SF + ATTR_PROTECTED + sep +
        ORDER_SBA + get_address(3, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + col_hdr +
        ORDER_SBA + get_address(4, 1) + ORDER_SF + ATTR_PROTECTED + sep2
    )

    for i, cli in enumerate(page_items):
        cid   = cli.get('id', '')[:11]
        nome  = cli.get('nome', '')[:42].ljust(42)
        cpf   = (format_cpf_cnpj(cli.get('cpf_cnpj', '')) or '-')[:18].ljust(18)
        tel   = (format_telefone(cli.get('telefone', '')) or '-')[:16].ljust(16)
        email = (cli.get('email', '') or '-')[:28]
        row_text = encode_ebcdic(f"  {cid:<11} {nome} {cpf} {tel} {email}")
        pack.extend(ORDER_SBA + get_address(5 + i, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + row_text)

    if not page_items:
        empty = encode_ebcdic("  (No clients registered)")
        pack.extend(ORDER_SBA + get_address(5, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + empty)

    prompt_row = min(rows - 3, 5 + ITEMS_PER_PAGE)
    if msg_enc:
        pack.extend(ORDER_SBA + get_address(prompt_row, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + msg_enc)
        pack.extend(ORDER_SBA + get_address(prompt_row + 1, 1) + ORDER_SF + ATTR_PROTECTED + sep2)
        act_row = prompt_row + 2
    else:
        pack.extend(ORDER_SBA + get_address(prompt_row + 1, 1) + ORDER_SF + ATTR_PROTECTED + sep2)
        act_row = prompt_row + 2

    pack.extend(ORDER_SBA + get_address(act_row, 1) + ORDER_SF + ATTR_PROTECTED + nav_hint)
    pack.extend(ORDER_SBA + get_address(act_row, 63) + ORDER_SF + ATTR_UNPROTECTED + ORDER_IC)
    pack.extend(ORDER_SBA + get_address(act_row, 78) + ORDER_SF + ATTR_PROTECTED)

    pack.extend(TELNET_EOR)
    return bytes(pack)

def get_sel_sba():
    prompt_row = min(get_rows() - 3, 5 + ITEMS_PER_PAGE)
    return get_address(prompt_row + 2, 64)

create_clients_list_screen.ITEMS_PER_PAGE = ITEMS_PER_PAGE
create_clients_list_screen.get_sel_sba = get_sel_sba
create_clients_list_screen.SEL_SBA = get_sel_sba()
