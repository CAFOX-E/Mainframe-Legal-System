# screens/clients_form.py
from protocol3270.constants import *
from protocol3270.screen_builder import get_address, get_cols, get_rows, make_header, make_sep, encode_ebcdic

# Field definitions: (label, row, label_col, field_col, field_end_col, max_len, key)
FIELDS = [
    ("FULL NAME     ===> ",  6, 2, 22,  84, 60, "nome"),
    ("CPF / CNPJ    ===> ",  8, 2, 22,  44, 20, "cpf_cnpj"),
    ("PHONE         ===> ", 10, 2, 22,  44, 20, "telefone"),
    ("E-MAIL        ===> ", 12, 2, 22,  74, 50, "email"),
    ("ADDRESS       ===> ", 14, 2, 22,  94, 70, "endereco"),
    ("NOTES         ===> ", 16, 2, 22, 104, 80, "obs"),
]

def create_clients_form_screen(title: str = "NEW CLIENT", prefill: dict | None = None, msg: str = "") -> bytes:
    prefill = prefill or {}
    cols = get_cols()

    header  = make_header(f"FORM: {title.upper()}", width=cols)
    hint    = encode_ebcdic("  PF3: Cancel / Back    |    PF5: Save Client Data")
    tip     = encode_ebcdic("  (TIP: CPF/CNPJ and Phone can be typed as digits only - auto-formatting applied)")
    sep     = make_sep(width=cols, char='=')
    sep2    = make_sep(width=cols, char='-')
    msg_enc = encode_ebcdic(msg) if msg else b''

    pack = bytearray(
        CMD_ERASE_WRITE + WCC_UNLOCK_KB +
        ORDER_SBA + get_address(1, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + header +
        ORDER_SBA + get_address(2, 1) + ORDER_SF + ATTR_PROTECTED + sep +
        ORDER_SBA + get_address(4, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + encode_ebcdic("  Fill in the fields below with the registration data:")
    )

    first = True
    for (label, row, lc, fc, fe, maxlen, key) in FIELDS:
        label_enc = encode_ebcdic(label)
        pack.extend(ORDER_SBA + get_address(row, lc) + ORDER_SF + ATTR_PROTECTED + label_enc)

        value = prefill.get(key, '') or ''
        value_enc = encode_ebcdic(value[:maxlen])

        pack.extend(ORDER_SBA + get_address(row, fc) + ORDER_SF + ATTR_UNPROTECTED)
        if first:
            pack.extend(ORDER_IC)
            first = False
        if value_enc:
            pack.extend(value_enc)
        pack.extend(ORDER_SBA + get_address(row, fe) + ORDER_SF + ATTR_PROTECTED)

    pack.extend(ORDER_SBA + get_address(18, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + tip)
    pack.extend(ORDER_SBA + get_address(19, 1) + ORDER_SF + ATTR_PROTECTED + sep2)

    if msg_enc:
        pack.extend(ORDER_SBA + get_address(20, 2) + ORDER_SF + ATTR_PROTECTED_INTENSE + msg_enc)

    pack.extend(ORDER_SBA + get_address(22, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + hint)
    pack.extend(TELNET_EOR)
    return bytes(pack)

def get_field_sba(key: str) -> bytes:
    for (label, row, lc, fc, fe, maxlen, k) in FIELDS:
        if k == key:
            return get_address(row, fc)
    return b''

create_clients_form_screen.FIELDS = FIELDS
create_clients_form_screen.get_field_sba = get_field_sba
