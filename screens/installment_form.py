# screens/installment_form.py
from datetime import date
from protocol3270.constants import *
from protocol3270.screen_builder import (
    get_address, get_cols, get_rows, make_header, make_sep,
    encode_ebcdic, format_currency
)

FIELDS = [
    ("NUMBER OF INSTALLMENTS ===> ", 10, 2, 28, 32,  2, "num_parcelas"),
    ("1ST INSTALLMENT DATE   ===> ", 12, 2, 28, 40, 10, "data_primeira"),
    ("1ST INSTALLMENT AMT(R$)===> ", 14, 2, 28, 46, 16, "valor_primeira"),
    ("INTERVAL (DAYS)        ===> ", 16, 2, 28, 33,  3, "intervalo"),
]

def create_installment_form_screen(lancamento_info: dict,
                                     prefill: dict | None = None,
                                     msg: str = "") -> bytes:
    cols = get_cols()

    prefill = dict(prefill) if prefill else {}
    if 'data_primeira' not in prefill or not prefill['data_primeira']:
        prefill['data_primeira'] = date.today().strftime('%d/%m/%Y')
    if 'intervalo' not in prefill or not prefill['intervalo']:
        prefill['intervalo'] = '30'
    if 'num_parcelas' not in prefill or not prefill['num_parcelas']:
        prefill['num_parcelas'] = '2'

    proc_id = lancamento_info.get('processo_id', '')[:16]
    cli_id  = lancamento_info.get('cliente_id', '')[:16]
    tipo    = lancamento_info.get('tipo', '')[:16]
    desc    = lancamento_info.get('descricao', '')[:40]
    val_raw = lancamento_info.get('valor', '0')
    try:
        val_f = float(str(val_raw).replace(',', '.').replace('R$', '').strip())
        val_str = f"R$ {format_currency(val_f)}"
    except (ValueError, TypeError):
        val_str = f"R$ {val_raw}"

    if proc_id:
        vinc_info = f"CASE     : {proc_id}"
    elif cli_id:
        vinc_info = f"CLIENT   : {cli_id} (STANDALONE)"
    else:
        vinc_info = "LINK     : STANDALONE"

    header   = make_header("INSTALLMENT PLAN WIZARD", width=cols)
    sep      = make_sep(width=cols, char='=')
    sep2     = make_sep(width=cols, char='-')
    info1    = encode_ebcdic(f"  {vinc_info:<36} TYPE : {tipo}")
    info2    = encode_ebcdic(f"  TOTAL AMOUNT       : {val_str:<20} DESCRIPTION : {desc}")
    tip1     = encode_ebcdic("  (Leave '1ST INSTALLMENT AMT' blank to split the amount equally across all installments)")
    tip2     = encode_ebcdic("  (INTERVAL: 30 = Monthly | 15 = Biweekly | 7 = Weekly | 60 = Bimonthly)")
    hint     = encode_ebcdic("  PF3: Cancel / Back    |    PF5: Confirm and Generate Installments")
    msg_enc  = encode_ebcdic(msg) if msg else b''

    pack = bytearray(
        CMD_ERASE_WRITE + WCC_UNLOCK_KB +
        ORDER_SBA + get_address(1, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + header +
        ORDER_SBA + get_address(2, 1) + ORDER_SF + ATTR_PROTECTED + sep +
        ORDER_SBA + get_address(4, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + info1 +
        ORDER_SBA + get_address(5, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + info2 +
        ORDER_SBA + get_address(7, 1) + ORDER_SF + ATTR_PROTECTED + sep2 +
        ORDER_SBA + get_address(8, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + encode_ebcdic("  Installment schedule configuration:")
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

    pack.extend(ORDER_SBA + get_address(18, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + tip1)
    pack.extend(ORDER_SBA + get_address(19, 2) + ORDER_SF + ATTR_PROTECTED_NORMAL + tip2)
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

create_installment_form_screen.FIELDS = FIELDS
create_installment_form_screen.get_field_sba = get_field_sba
