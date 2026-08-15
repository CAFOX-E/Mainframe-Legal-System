# screens/financial_form.py
from protocol3270.constants import *
from protocol3270.screen_builder import get_address, get_cols, get_rows, make_header, make_sep, encode_ebcdic

FIELDS = [
    ("CASE (OPT)    ===> ",  6, 2, 22,  36, 12, "processo_id"),
    ("CLIENT (OPT)  ===> ",  7, 2, 22,  36, 12, "cliente_id"),
    ("VALUE TYPE    ===> ",  9, 2, 22,  38, 14, "tipo"),
    ("DESCRIPTION   ===> ", 11, 2, 22,  94, 70, "descricao"),
    ("TOTAL AMOUNT  ===> ", 13, 2, 22,  44, 20, "valor"),
    ("INSTALLMENTS? ===> ", 15, 2, 22,  25,  1, "parcelado"),
]

def create_financial_form_screen(prefill: dict | None = None, msg: str = "") -> bytes:
    prefill = dict(prefill) if prefill else {}
    if 'parcelado' not in prefill:
        prefill['parcelado'] = 'N'

    cols = get_cols()

    header  = make_header("FORM: NEW FINANCIAL ENTRY", width=cols)
    hint    = encode_ebcdic("  PF3: Cancel / Back    |    PF5: Proceed / Save Entry")
    tip1    = encode_ebcdic("  (TYPE: HONORARIO | CUSTO | PAGAMENTO)")
    tip2    = encode_ebcdic("  (LINK: Enter the CASE or CLIENT for standalone, or leave both blank)")
    tip3    = encode_ebcdic("  (INSTALLMENTS: Only for HONORARIO/CUSTO - 'S' opens wizard | Ignored for PAGAMENTO)")
    sep     = make_sep(width=cols, char='=')
    sep2    = make_sep(width=cols, char='-')
    msg_enc = encode_ebcdic(msg) if msg else b''

    pack = bytearray(
        CMD_ERASE_WRITE + WCC_UNLOCK_KB +
        ORDER_SBA + get_address(1, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + header +
        ORDER_SBA + get_address(2, 1) + ORDER_SF + ATTR_PROTECTED + sep +
        ORDER_SBA + get_address(4, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + encode_ebcdic("  Enter the financial transaction details:")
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

    pack.extend(ORDER_SBA + get_address(17, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + tip1)
    pack.extend(ORDER_SBA + get_address(18, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + tip2)
    pack.extend(ORDER_SBA + get_address(19, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + tip3)
    pack.extend(ORDER_SBA + get_address(21, 1) + ORDER_SF + ATTR_PROTECTED + sep2)

    if msg_enc:
        pack.extend(ORDER_SBA + get_address(22, 2) + ORDER_SF + ATTR_PROTECTED_INTENSE + msg_enc)

    pack.extend(ORDER_SBA + get_address(24, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + hint)
    pack.extend(TELNET_EOR)
    return bytes(pack)

def get_field_sba(key: str) -> bytes:
    for (label, row, lc, fc, fe, maxlen, k) in FIELDS:
        if k == key:
            return get_address(row, fc)
    return b''

create_financial_form_screen.FIELDS = FIELDS
create_financial_form_screen.get_field_sba = get_field_sba
