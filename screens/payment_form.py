# screens/payment_form.py
from datetime import date
from protocol3270.constants import *
from protocol3270.screen_builder import (
    get_address, get_cols, get_rows, make_header, make_sep,
    encode_ebcdic, format_currency
)

FIELDS = [
    ("PAYMENT DATE        ===> ",  9, 2, 28, 40, 10, "data_pagamento"),
    ("AMOUNT PAID (R$)    ===> ", 11, 2, 28, 46, 16, "valor_pago"),
    ("PAYMENT METHOD      ===> ", 13, 2, 28, 46, 16, "forma_pagto"),
    ("RECEIPT / NOTES     ===> ", 15, 2, 28, 98, 68, "obs"),
]

def create_payment_form_screen(lancamento: dict, processo: dict | None = None,
                                 cliente: dict | None = None,
                                 prefill: dict | None = None,
                                 msg: str = "") -> bytes:
    cols = get_cols()
    prefill = dict(prefill) if prefill else {}

    processo = processo or {}
    cliente  = cliente or {}

    fin_id    = lancamento.get('id', '')[:12]
    proc_id   = (lancamento.get('processo_id', '') or processo.get('id', ''))[:14]
    cli_nome  = cliente.get('nome', '')[:40] or 'N/A'
    tipo      = lancamento.get('tipo', '')[:12]
    desc      = lancamento.get('descricao', '')[:40]
    status    = lancamento.get('status', 'PENDENTE')[:12]
    orig_val  = lancamento.get('valor', 0.0)
    orig_data = lancamento.get('data', '')[:10]

    # Pre-fills
    if 'data_pagamento' not in prefill or not prefill['data_pagamento']:
        prefill['data_pagamento'] = date.today().strftime('%d/%m/%Y')
    if 'valor_pago' not in prefill or not prefill['valor_pago']:
        try:
            prefill['valor_pago'] = f"{orig_val:.2f}".replace('.', ',')
        except Exception:
            prefill['valor_pago'] = str(orig_val)
    if 'forma_pagto' not in prefill or not prefill['forma_pagto']:
        prefill['forma_pagto'] = 'PIX'

    header   = make_header("FORM: CONFIRM PAYMENT / SETTLE ENTRY", width=cols)
    sep      = make_sep(width=cols, char='=')
    sep2     = make_sep(width=cols, char='-')

    info1    = encode_ebcdic(f"  ENTRY ID     : {fin_id:<12} CASE: {proc_id:<14} CLIENT: {cli_nome}")
    info2    = encode_ebcdic(f"  VALUE TYPE   : {tipo:<12} DESCRIPTION: {desc:<40} STATUS : {status}")
    info3    = encode_ebcdic(f"  ENTRY AMOUNT : R$ {format_currency(orig_val):<14} ORIGINAL DATE: {orig_data}")

    tip1     = encode_ebcdic("  (METHOD: PIX | BOLETO | CASH | TRANSFER | CARD | CHECK)")
    tip2     = encode_ebcdic("  (Upon confirmation, the entry will be marked as PAID and the balance automatically deducted)")
    hint     = encode_ebcdic("  PF3: Cancel / Back    |    PF5: Confirm Payment (Record Settlement)")
    msg_enc  = encode_ebcdic(msg) if msg else b''

    pack = bytearray(
        CMD_ERASE_WRITE + WCC_UNLOCK_KB +
        ORDER_SBA + get_address(1, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + header +
        ORDER_SBA + get_address(2, 1) + ORDER_SF + ATTR_PROTECTED + sep +
        ORDER_SBA + get_address(4, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + info1 +
        ORDER_SBA + get_address(5, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + info2 +
        ORDER_SBA + get_address(6, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + info3 +
        ORDER_SBA + get_address(7, 1) + ORDER_SF + ATTR_PROTECTED + sep2 +
        ORDER_SBA + get_address(8, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + encode_ebcdic("  Payment details:")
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
    pack.extend(ORDER_SBA + get_address(20, 1) + ORDER_SF + ATTR_PROTECTED + sep2)

    if msg_enc:
        pack.extend(ORDER_SBA + get_address(21, 2) + ORDER_SF + ATTR_PROTECTED_INTENSE + msg_enc)

    pack.extend(ORDER_SBA + get_address(23, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + hint)
    pack.extend(TELNET_EOR)
    return bytes(pack)

def get_field_sba(key: str) -> bytes:
    for (label, row, lc, fc, fe, maxlen, k) in FIELDS:
        if k == key:
            return get_address(row, fc)
    return b''

create_payment_form_screen.FIELDS = FIELDS
create_payment_form_screen.get_field_sba = get_field_sba
