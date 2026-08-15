# screens/deadline_alert.py
# Critical-deadline alert screen shown when urgent deadlines exist within N days.
from datetime import date, datetime
from protocol3270.constants import *
from protocol3270.screen_builder import get_address, get_cols, get_rows, make_header, make_sep, encode_ebcdic

ROWS_FOR_ITEMS = 16

def create_deadline_alert_screen(agendamentos: list) -> bytes:
    cols = get_cols()
    rows = get_rows()

    header  = make_header("*** ALERT: URGENT COURT DEADLINES & HEARINGS (NEXT 3 DAYS) ***", width=cols)
    sep     = make_sep(width=cols, char='=')
    sep2    = make_sep(width=cols, char='-')
    col_hdr = encode_ebcdic("  ID          DATE/TIME           TYPE           TITLE / SUBJECT                       CASE / CLIENT            URGENCY")
    rodape  = encode_ebcdic("  (PRESS ENTER TO CONTINUE TO THE MAIN MENU)")

    pack = bytearray(
        CMD_ERASE_WRITE + WCC_UNLOCK_KB +
        ORDER_SBA + get_address(1, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + header +
        ORDER_SBA + get_address(2, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + sep +
        ORDER_SBA + get_address(3, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL  + col_hdr +
        ORDER_SBA + get_address(4, 1) + ORDER_SF + ATTR_PROTECTED          + sep2
    )

    items = agendamentos[:ROWS_FOR_ITEMS]
    today = date.today()

    for i, age in enumerate(items):
        age_id    = age.get('id', '')[:11]
        dh_raw    = age.get('data_hora', '')
        tipo      = age.get('tipo', '')[:14].ljust(14)
        titulo    = age.get('titulo', '')[:36].ljust(36)
        proc_cli  = f"{age.get('processo_id','') or age.get('cliente_id','') or '-'}"[:22].ljust(22)

        try:
            dh_date = datetime.strptime(dh_raw[:10], '%Y-%m-%d').date()
            delta   = (dh_date - today).days
            if delta == 0:
                urgencia = "<<TODAY>>"
            elif delta == 1:
                urgencia = "<<TOMORROW>>"
            else:
                urgencia = f"in {delta} days"
        except Exception:
            urgencia = ""

        dh_fmt  = dh_raw[:16].ljust(16)
        row_txt = encode_ebcdic(f"  {age_id:<11} {dh_fmt:<19} {tipo} {titulo} {proc_cli} {urgencia:<12}")
        attr = ATTR_PROTECTED_INTENSE if urgencia in ("<<TODAY>>", "<<TOMORROW>>") else ATTR_PROTECTED_NORMAL
        pack.extend(ORDER_SBA + get_address(5 + i, 1) + ORDER_SF + attr + row_txt)

    if not items:
        empty = encode_ebcdic("  (No urgent deadlines found in the next 3 days)")
        pack.extend(ORDER_SBA + get_address(5, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + empty)

    bot_row = min(rows - 3, 5 + len(items) + 1)
    total_txt = encode_ebcdic(f"  Total: {len(agendamentos)} urgent appointment(s) found")
    pack.extend(ORDER_SBA + get_address(bot_row, 1) + ORDER_SF + ATTR_PROTECTED_NORMAL + total_txt)
    pack.extend(ORDER_SBA + get_address(bot_row + 1, 1) + ORDER_SF + ATTR_PROTECTED + sep2)
    pack.extend(ORDER_SBA + get_address(bot_row + 2, 1) + ORDER_SF + ATTR_PROTECTED_INTENSE + rodape)

    # Dummy unprotected field
    pack.extend(ORDER_SBA + get_address(bot_row + 2, 60) + ORDER_SF + ATTR_UNPROTECTED + ORDER_IC)
    pack.extend(ORDER_SBA + get_address(bot_row + 2, 61) + ORDER_SF + ATTR_PROTECTED)
    pack.extend(TELNET_EOR)
    return bytes(pack)
