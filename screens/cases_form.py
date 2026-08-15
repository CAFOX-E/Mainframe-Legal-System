# screens/cases_form.py
from protocol3270.constants import *
from protocol3270.screen_builder import get_address, get_cols, get_rows, make_header, make_sep, encode_ebcdic

FIELDS = [
    ("CNJ NUMBER   ===> ",  6, 2, 22,  56, 32, "numero_cnj"),
    ("CLIENT ID    ===> ",  8, 2, 22,  36, 12, "cliente_id"),
    ("COURT/JURISD ===> ", 10, 2, 22,  74, 50, "vara_comarca"),
    ("CASE TYPE    ===> ", 12, 2, 22,  56, 32, "tipo_acao"),
    ("DESCRIPTION  ===> ", 14, 2, 22,  94, 70, "descricao"),
    ("STATUS       ===> ", 16, 2, 22,  36, 12, "status"),
]

def create_cases_form_screen(title: str = "NEW CASE", prefill: dict | None = None, msg: str = "") -> bytes:
    prefill = prefill or {"status": "ATIVO"}
    cols = get_cols()

    header  = make_header(f"FORM: {title.upper()}", width=cols)
    hint    = encode_ebcdic("  PF3: Cancel / Back    |    PF5: Save Case")
    tip     = encode_ebcdic("  (TYPE: CIVEL | TRABALHISTA | FAMILIA | CRIMINAL | TRIBUTARIO | OUTRO)")
    sep     = make_sep(width=cols, char='=')
    sep2    = make_sep(width=cols, char='-')
    msg_enc = encode_ebcdic(msg) if msg else b''

    pack = bytearray(
        CMD_ERASE_WRITE + WCC_UNLOCK_KB +
        ORDER_SBA + get_address(1, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + header +
        ORDER_SBA + get_address(2, 1) + ORDER_SF + ATTR_PROTECTED + sep +
        ORDER_SBA + get_address(4, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + encode_ebcdic("  Fill in the fields below with the case details:")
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

create_cases_form_screen.FIELDS = FIELDS
create_cases_form_screen.get_field_sba = get_field_sba
