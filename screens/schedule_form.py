# screens/schedule_form.py
from protocol3270.constants import *
from protocol3270.screen_builder import get_address, get_cols, get_rows, make_header, make_sep, encode_ebcdic

FIELDS = [
    ("EVENT TYPE     ===> ",  5, 2, 22,  38, 14, "tipo"),
    ("TITLE / SUBJECT ===> ",  7, 2, 22,  84, 60, "titulo"),
    ("DATE AND TIME  ===> ",  9, 2, 22,  44, 20, "data_hora"),
    ("LOCATION / ROOM ===> ", 11, 2, 22,  74, 50, "local"),
    ("CASE ID        ===> ", 13, 2, 22,  36, 12, "processo_id"),
    ("CLIENT ID      ===> ", 15, 2, 22,  36, 12, "cliente_id"),
    ("ITEM STATUS    ===> ", 17, 2, 22,  36, 12, "status"),
    ("NOTES          ===> ", 19, 2, 22, 104, 80, "obs"),
]

def create_schedule_form_screen(title: str = "NEW APPOINTMENT",
                               prefill: dict | None = None, msg: str = "") -> bytes:
    prefill = prefill or {"status": "PENDENTE"}
    cols = get_cols()

    header  = make_header(f"FORM: {title.upper()}", width=cols)
    tip1    = encode_ebcdic("  (TYPE: AUDIENCIA | PRAZO | REUNIAO | DILIGENCIA | OUTRO)")
    tip2    = encode_ebcdic("  (DATE/TIME: Format YYYY-MM-DD HH:MM  - Example: 2026-09-15 09:30)")
    sep     = make_sep(width=cols, char='=')
    sep2    = make_sep(width=cols, char='-')
    hint    = encode_ebcdic("  PF3: Cancel / Back    |    PF5: Save Appointment")
    msg_enc = encode_ebcdic(msg) if msg else b''

    pack = bytearray(
        CMD_ERASE_WRITE + WCC_UNLOCK_KB +
        ORDER_SBA + get_address(1, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + header +
        ORDER_SBA + get_address(2, 1) + ORDER_SF + ATTR_PROTECTED + sep +
        ORDER_SBA + get_address(3, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + encode_ebcdic("  Fill in the appointment or deadline details:")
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

    pack.extend(ORDER_SBA + get_address(21, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + tip1)
    pack.extend(ORDER_SBA + get_address(22, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + tip2)
    pack.extend(ORDER_SBA + get_address(23, 1) + ORDER_SF + ATTR_PROTECTED + sep2)

    if msg_enc:
        pack.extend(ORDER_SBA + get_address(24, 2) + ORDER_SF + ATTR_PROTECTED_INTENSE + msg_enc)

    pack.extend(ORDER_SBA + get_address(25, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + hint)
    pack.extend(TELNET_EOR)
    return bytes(pack)

def get_field_sba(key: str) -> bytes:
    for (label, row, lc, fc, fe, maxlen, k) in FIELDS:
        if k == key:
            return get_address(row, fc)
    return b''

create_schedule_form_screen.FIELDS = FIELDS
create_schedule_form_screen.get_field_sba = get_field_sba
