# utils/database.py
# SQLite-backed CRUD layer for the legal management system.
# All tables live in data/juridico.db — one file, zero extra dependencies.

import sqlite3
import os
import re
import threading
import calendar
from datetime import date, datetime, timedelta

DB_PATH = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', 'data', 'juridico.db'))
_LOCK   = threading.Lock()


def _conn() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    c = sqlite3.connect(DB_PATH, timeout=10, check_same_thread=False)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")   # safe concurrent reads
    c.execute("PRAGMA foreign_keys=ON")
    return c


def _convert_legacy_id(old_id: str | None) -> str | None:
    """Converts legacy IDs like 'CLI-001' or 'CLI-0001' to 'CLI-0001A'."""
    if not old_id:
        return old_id
    m = re.match(r'^([A-Z]+)-(\d+)$', str(old_id).strip().upper())
    if m:
        prefix = m.group(1)
        num = int(m.group(2))
        return f"{prefix}-{num:04d}A"
    return str(old_id).strip().upper()


def _migrate_ids_to_alphanumeric(conn: sqlite3.Connection):
    """Upgrades all legacy numeric IDs in all tables to the 4-digit + letter format (e.g. CLI-0001A)."""
    conn.execute("PRAGMA foreign_keys = OFF")
    try:
        # 1. Clientes
        cli_rows = conn.execute("SELECT id FROM clientes").fetchall()
        for r in cli_rows:
            old_id = r['id']
            new_id = _convert_legacy_id(old_id)
            if new_id and new_id != old_id:
                conn.execute("UPDATE OR IGNORE clientes SET id=? WHERE id=?", (new_id, old_id))
                conn.execute("UPDATE processos SET cliente_id=? WHERE cliente_id=?", (new_id, old_id))
                conn.execute("UPDATE agendamentos SET cliente_id=? WHERE cliente_id=?", (new_id, old_id))

        # 2. Processos
        proc_rows = conn.execute("SELECT id FROM processos").fetchall()
        for r in proc_rows:
            old_id = r['id']
            new_id = _convert_legacy_id(old_id)
            if new_id and new_id != old_id:
                conn.execute("UPDATE OR IGNORE processos SET id=? WHERE id=?", (new_id, old_id))
                conn.execute("UPDATE financeiro SET processo_id=? WHERE processo_id=?", (new_id, old_id))
                conn.execute("UPDATE agendamentos SET processo_id=? WHERE processo_id=?", (new_id, old_id))

        # 3. Financeiro
        fin_rows = conn.execute("SELECT id, ref_lancamento_id FROM financeiro").fetchall()
        for r in fin_rows:
            old_id = r['id']
            new_id = _convert_legacy_id(old_id)
            old_ref = r['ref_lancamento_id']
            new_ref = _convert_legacy_id(old_ref) if old_ref else old_ref
            if (new_id and new_id != old_id) or (new_ref and new_ref != old_ref):
                conn.execute("UPDATE OR IGNORE financeiro SET id=?, ref_lancamento_id=? WHERE id=?", (new_id, new_ref, old_id))

        # 4. Agendamentos
        age_rows = conn.execute("SELECT id FROM agendamentos").fetchall()
        for r in age_rows:
            old_id = r['id']
            new_id = _convert_legacy_id(old_id)
            if new_id and new_id != old_id:
                conn.execute("UPDATE OR IGNORE agendamentos SET id=? WHERE id=?", (new_id, old_id))
    finally:
        conn.execute("PRAGMA foreign_keys = ON")


def _migrate_prefixes_to_english(conn: sqlite3.Connection):
    """Migrates ID prefixes from Portuguese to English: PROC->CASE, PAG->PAY, AGE->SCH."""
    conn.execute("PRAGMA foreign_keys = OFF")
    try:
        # 1. Processos: PROC- -> CASE-
        proc_rows = conn.execute("SELECT id FROM processos WHERE id LIKE 'PROC-%'").fetchall()
        for r in proc_rows:
            old_id = r['id']
            new_id = 'CASE-' + old_id[5:]  # PROC- is 5 chars
            conn.execute("UPDATE OR IGNORE processos SET id=? WHERE id=?", (new_id, old_id))
            conn.execute("UPDATE financeiro SET processo_id=? WHERE processo_id=?", (new_id, old_id))
            conn.execute("UPDATE agendamentos SET processo_id=? WHERE processo_id=?", (new_id, old_id))

        # 2. Financeiro: PAG- -> PAY-
        pag_rows = conn.execute("SELECT id FROM financeiro WHERE id LIKE 'PAG-%'").fetchall()
        for r in pag_rows:
            old_id = r['id']
            new_id = 'PAY-' + old_id[4:]  # PAG- is 4 chars
            # Update ref_lancamento_id in other rows that reference this
            conn.execute("UPDATE financeiro SET ref_lancamento_id=? WHERE ref_lancamento_id=?", (new_id, old_id))
            conn.execute("UPDATE OR IGNORE financeiro SET id=? WHERE id=?", (new_id, old_id))

        # 3. Agendamentos: AGE- -> SCH-
        age_rows = conn.execute("SELECT id FROM agendamentos WHERE id LIKE 'AGE-%'").fetchall()
        for r in age_rows:
            old_id = r['id']
            new_id = 'SCH-' + old_id[4:]  # AGE- is 4 chars
            conn.execute("UPDATE OR IGNORE agendamentos SET id=? WHERE id=?", (new_id, old_id))
    finally:
        conn.execute("PRAGMA foreign_keys = ON")


def init_db():
    """Create all tables on first run and run migrations."""
    with _LOCK, _conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS clientes (
                id        TEXT PRIMARY KEY,
                nome      TEXT NOT NULL,
                cpf_cnpj  TEXT,
                telefone  TEXT,
                email     TEXT,
                endereco  TEXT,
                obs       TEXT,
                criado_em TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS processos (
                id            TEXT PRIMARY KEY,
                cliente_id    TEXT NOT NULL,
                numero_cnj    TEXT,
                vara_comarca  TEXT,
                tipo_acao     TEXT NOT NULL,
                data_abertura TEXT NOT NULL,
                descricao     TEXT,
                status        TEXT NOT NULL DEFAULT 'ATIVO',
                FOREIGN KEY (cliente_id) REFERENCES clientes(id)
            );

            CREATE TABLE IF NOT EXISTS financeiro (
                id             TEXT PRIMARY KEY,
                processo_id    TEXT,
                cliente_id     TEXT,
                tipo           TEXT NOT NULL,
                descricao      TEXT,
                valor          REAL NOT NULL,
                data           TEXT NOT NULL,
                parcela_num    INTEGER,
                total_parcelas INTEGER,
                FOREIGN KEY (processo_id) REFERENCES processos(id),
                FOREIGN KEY (cliente_id) REFERENCES clientes(id)
            );

            CREATE TABLE IF NOT EXISTS agendamentos (
                id          TEXT PRIMARY KEY,
                tipo        TEXT NOT NULL,
                titulo      TEXT NOT NULL,
                processo_id TEXT,
                cliente_id  TEXT,
                data_hora   TEXT NOT NULL,
                local       TEXT,
                obs         TEXT,
                status      TEXT NOT NULL DEFAULT 'PENDENTE'
            );
        """)
        # Safe migration for existing DB
        cols = [r['name'] for r in conn.execute("PRAGMA table_info(financeiro)").fetchall()]
        if 'cliente_id' not in cols:
            conn.execute("ALTER TABLE financeiro ADD COLUMN cliente_id TEXT")
        if 'parcela_num' not in cols:
            conn.execute("ALTER TABLE financeiro ADD COLUMN parcela_num INTEGER")
        if 'total_parcelas' not in cols:
            conn.execute("ALTER TABLE financeiro ADD COLUMN total_parcelas INTEGER")
        if 'status' not in cols:
            conn.execute("ALTER TABLE financeiro ADD COLUMN status TEXT DEFAULT 'PENDENTE'")
        if 'data_pagamento' not in cols:
            conn.execute("ALTER TABLE financeiro ADD COLUMN data_pagamento TEXT")
        if 'forma_pagto' not in cols:
            conn.execute("ALTER TABLE financeiro ADD COLUMN forma_pagto TEXT")
        if 'obs_pagto' not in cols:
            conn.execute("ALTER TABLE financeiro ADD COLUMN obs_pagto TEXT")
        if 'ref_lancamento_id' not in cols:
            conn.execute("ALTER TABLE financeiro ADD COLUMN ref_lancamento_id TEXT")

        # Auto-link cliente_id for existing financeiro entries with processo_id
        conn.execute("""
            UPDATE financeiro
            SET cliente_id = (
                SELECT p.cliente_id FROM processos p WHERE p.id = financeiro.processo_id
            )
            WHERE cliente_id IS NULL AND processo_id IS NOT NULL
        """)

        # Ensure processo_id allows NULL for avulso launches
        fin_info = conn.execute("PRAGMA table_info(financeiro)").fetchall()
        proc_col = [r for r in fin_info if r['name'] == 'processo_id']
        if proc_col and proc_col[0]['notnull'] == 1:
            conn.execute("PRAGMA foreign_keys = OFF")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS financeiro_migration_tmp (
                    id             TEXT PRIMARY KEY,
                    processo_id    TEXT,
                    tipo           TEXT NOT NULL,
                    descricao      TEXT,
                    valor          REAL NOT NULL,
                    data           TEXT NOT NULL,
                    parcela_num    INTEGER,
                    total_parcelas INTEGER,
                    status         TEXT DEFAULT 'PENDENTE',
                    data_pagamento TEXT,
                    forma_pagto    TEXT,
                    obs_pagto      TEXT,
                    ref_lancamento_id TEXT,
                    FOREIGN KEY (processo_id) REFERENCES processos(id)
                )
            """)
            conn.execute("""
                INSERT OR IGNORE INTO financeiro_migration_tmp
                SELECT id, processo_id, tipo, descricao, valor, data, parcela_num, total_parcelas,
                       status, data_pagamento, forma_pagto, obs_pagto, ref_lancamento_id
                FROM financeiro
            """)
            conn.execute("DROP TABLE financeiro")
            conn.execute("ALTER TABLE financeiro_migration_tmp RENAME TO financeiro")
            conn.execute("PRAGMA foreign_keys = ON")

        # Upgrade IDs to 4-digit + letter format (e.g. CLI-0001A)
        _migrate_ids_to_alphanumeric(conn)

        # Migrate prefixes from Portuguese to English
        _migrate_prefixes_to_english(conn)


def _next_letter(suffix: str) -> str:
    """Increments letter suffix: 'A' -> 'B', 'Z' -> 'AA', 'AA' -> 'AB', 'AZ' -> 'BA', etc."""
    if not suffix:
        return 'A'
    chars = list(suffix.upper())
    i = len(chars) - 1
    while i >= 0:
        if chars[i] < 'Z':
            chars[i] = chr(ord(chars[i]) + 1)
            return "".join(chars)
        else:
            chars[i] = 'A'
            i -= 1
    return 'A' + "".join(chars)


def _parse_id_seq(id_str: str) -> tuple[int, str]:
    """
    Parses an ID like 'CLI-001', 'CLI-0001', 'CLI-0001A', 'PROC-9999B' into (num, suffix).
    Returns (0, 'A') if invalid.
    """
    parts = str(id_str).split('-', 1)
    if len(parts) < 2:
        return (0, 'A')
    tail = parts[1].strip().upper()
    m = re.match(r'^(\d+)([A-Z]*)$', tail)
    if not m:
        return (0, 'A')
    num = int(m.group(1))
    suffix = m.group(2) or 'A'
    return (num, suffix)


def _next_id(conn: sqlite3.Connection, table: str, prefix: str) -> str:
    """
    Generates the next sequential alphanumeric ID in the format: PREFIX-0001A, PREFIX-0002A, ...
    When it reaches PREFIX-9999A, it advances to PREFIX-0001B, etc.
    """
    rows = conn.execute(
        f"SELECT id FROM {table} WHERE id LIKE ?",
        (f"{prefix}-%",)
    ).fetchall()
    if not rows:
        return f"{prefix}-0001A"

    parsed = []
    for r in rows:
        num, sfx = _parse_id_seq(r['id'])
        if num > 0:
            parsed.append((len(sfx), sfx, num))

    if not parsed:
        return f"{prefix}-0001A"

    parsed.sort()
    _, max_sfx, max_num = parsed[-1]

    if max_num < 9999:
        next_num = max_num + 1
        next_sfx = max_sfx
    else:
        next_num = 1
        next_sfx = _next_letter(max_sfx)

    return f"{prefix}-{next_num:04d}{next_sfx}"


# ─── CLIENTES ────────────────────────────────────────────────────────────────

def get_clientes() -> list[dict]:
    with _conn() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM clientes ORDER BY nome")]


def add_cliente(nome, cpf_cnpj, telefone, email, endereco, obs) -> dict:
    from protocol3270.screen_builder import format_cpf_cnpj, format_telefone
    cpf_fmt = format_cpf_cnpj(cpf_cnpj)
    tel_fmt = format_telefone(telefone)
    with _LOCK, _conn() as conn:
        cli_id = _next_id(conn, 'clientes', 'CLI')
        conn.execute(
            "INSERT INTO clientes VALUES (?,?,?,?,?,?,?,?)",
            (cli_id, nome.strip(), cpf_fmt.strip(), tel_fmt.strip(),
             email.strip(), endereco.strip(), obs.strip(), str(date.today()))
        )
        return dict(conn.execute("SELECT * FROM clientes WHERE id=?", (cli_id,)).fetchone())


def update_cliente(cli_id: str, **fields) -> bool:
    from protocol3270.screen_builder import format_cpf_cnpj, format_telefone
    allowed = {'nome','cpf_cnpj','telefone','email','endereco','obs'}
    if 'cpf_cnpj' in fields:
        fields['cpf_cnpj'] = format_cpf_cnpj(fields['cpf_cnpj'])
    if 'telefone' in fields:
        fields['telefone'] = format_telefone(fields['telefone'])

    sets  = [f"{k}=?" for k in fields if k in allowed]
    vals  = [v.strip() if isinstance(v, str) else v for k, v in fields.items() if k in allowed]
    if not sets:
        return False
    with _LOCK, _conn() as conn:
        conn.execute(f"UPDATE clientes SET {','.join(sets)} WHERE id=?", vals + [cli_id])
        return conn.execute("SELECT changes()").fetchone()[0] > 0


def find_cliente_by_id(cli_id: str) -> dict | None:
    with _conn() as conn:
        row = conn.execute("SELECT * FROM clientes WHERE id=? COLLATE NOCASE", (cli_id,)).fetchone()
        return dict(row) if row else None


def delete_cliente(cli_id: str) -> bool:
    """Remove a client and all linked processos/financeiro (cascade)."""
    with _LOCK, _conn() as conn:
        # Remove financeiro entries linked to this client's processes
        conn.execute("""
            DELETE FROM financeiro WHERE processo_id IN (
                SELECT id FROM processos WHERE cliente_id=?
            )
        """, (cli_id,))
        conn.execute("DELETE FROM processos WHERE cliente_id=?", (cli_id,))
        conn.execute("DELETE FROM clientes WHERE id=? COLLATE NOCASE", (cli_id,))
        return conn.execute("SELECT changes()").fetchone()[0] > 0


def search_clientes(query: str) -> list[dict]:
    if not query or not query.strip():
        return get_clientes()
    q_str = query.strip()
    q = f"%{q_str.upper()}%"
    q_digits = re.sub(r'\D', '', q_str)

    with _conn() as conn:
        rows = conn.execute(
            "SELECT * FROM clientes WHERE UPPER(id) LIKE ? OR UPPER(nome) LIKE ? OR cpf_cnpj LIKE ? OR telefone LIKE ? OR UPPER(email) LIKE ? ORDER BY nome",
            (q, q, q, q, q)
        ).fetchall()
        results = [dict(r) for r in rows]

        # If query has digits (e.g. searching raw CPF/CNPJ or phone), match stripped digits
        if q_digits and len(q_digits) >= 3:
            seen_ids = {r['id'] for r in results}
            all_clis = [dict(r) for r in conn.execute("SELECT * FROM clientes ORDER BY nome").fetchall()]
            for c in all_clis:
                if c['id'] not in seen_ids:
                    c_cpf_digits = re.sub(r'\D', '', c.get('cpf_cnpj') or '')
                    c_tel_digits = re.sub(r'\D', '', c.get('telefone') or '')
                    if q_digits in c_cpf_digits or q_digits in c_tel_digits:
                        results.append(c)
                        seen_ids.add(c['id'])

        return results


# ─── PROCESSOS ───────────────────────────────────────────────────────────────

def get_processos() -> list[dict]:
    with _conn() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM processos ORDER BY data_abertura DESC")]


def add_processo(cliente_id, numero_cnj, vara_comarca, tipo_acao, descricao, status='ATIVO') -> dict:
    from protocol3270.screen_builder import format_cnj
    cnj_fmt = format_cnj(numero_cnj)
    with _LOCK, _conn() as conn:
        proc_id = _next_id(conn, 'processos', 'CASE')
        conn.execute(
            "INSERT INTO processos VALUES (?,?,?,?,?,?,?,?)",
            (proc_id, cliente_id.strip(), cnj_fmt.strip(), vara_comarca.strip(),
             tipo_acao.strip().upper(), str(date.today()), descricao.strip(),
             status.strip().upper() or 'ATIVO')
        )
        return dict(conn.execute("SELECT * FROM processos WHERE id=?", (proc_id,)).fetchone())


def update_processo(proc_id: str, **fields) -> bool:
    from protocol3270.screen_builder import format_cnj
    allowed = {'numero_cnj','vara_comarca','tipo_acao','descricao','status','cliente_id'}
    if 'numero_cnj' in fields:
        fields['numero_cnj'] = format_cnj(fields['numero_cnj'])

    sets  = [f"{k}=?" for k in fields if k in allowed]
    vals  = [v.strip() if isinstance(v,str) else v for k, v in fields.items() if k in allowed]
    if not sets:
        return False
    with _LOCK, _conn() as conn:
        conn.execute(f"UPDATE processos SET {','.join(sets)} WHERE id=?", vals + [proc_id])
        return conn.execute("SELECT changes()").fetchone()[0] > 0


def find_processo_by_id(proc_id: str) -> dict | None:
    with _conn() as conn:
        row = conn.execute("SELECT * FROM processos WHERE id=? COLLATE NOCASE", (proc_id,)).fetchone()
        return dict(row) if row else None


def get_processos_by_cliente(cli_id: str) -> list[dict]:
    with _conn() as conn:
        return [dict(r) for r in conn.execute(
            "SELECT * FROM processos WHERE cliente_id=? ORDER BY data_abertura DESC", (cli_id,))]


def search_processos(query: str, status_filter: str = 'TODOS') -> list[dict]:
    if not query or not query.strip():
        q_str = ""
        q = "%"
        q_digits = ""
    else:
        q_str = query.strip()
        q = f"%{q_str.upper()}%"
        q_digits = re.sub(r'\D', '', q_str)

    sql = "SELECT * FROM processos WHERE (UPPER(id) LIKE ? OR UPPER(numero_cnj) LIKE ? OR UPPER(tipo_acao) LIKE ?)"
    params = [q, q, q]
    if status_filter != 'TODOS':
        sql += " AND status=?"
        params.append(status_filter)
    sql += " ORDER BY data_abertura DESC"
    with _conn() as conn:
        rows = conn.execute(sql, params).fetchall()
        results = [dict(r) for r in rows]

        if q_digits and len(q_digits) >= 4:
            seen_ids = {r['id'] for r in results}
            all_procs = [dict(r) for r in conn.execute(
                "SELECT * FROM processos" + (" WHERE status=?" if status_filter != 'TODOS' else "") + " ORDER BY data_abertura DESC",
                ([status_filter] if status_filter != 'TODOS' else [])
            ).fetchall()]
            for p in all_procs:
                if p['id'] not in seen_ids:
                    p_cnj_digits = re.sub(r'\D', '', p.get('numero_cnj') or '')
                    if q_digits in p_cnj_digits:
                        results.append(p)
                        seen_ids.add(p['id'])

        return results


# ─── FINANCEIRO ──────────────────────────────────────────────────────────────

def get_financeiro() -> list[dict]:
    with _conn() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM financeiro ORDER BY data DESC")]


def add_lancamento(processo_id=None, tipo="", descricao="", valor_str=0, data_str=None, parcela_num=None, total_parcelas=None, cliente_id=None) -> dict | None:
    try:
        valor = float(str(valor_str).replace(',', '.').replace('R$', '').strip())
    except ValueError:
        return None
    d_str = str(data_str).strip() if data_str else str(date.today())
    t_clean = tipo.strip().upper()
    # Always use FIN- prefix for new entries.
    # PAY- prefix is reserved exclusively for confirm_payment (payment confirmations).
    prefix = 'FIN'
    proc_val = str(processo_id).strip().upper() if processo_id and str(processo_id).strip() else None
    cli_val  = str(cliente_id).strip().upper() if cliente_id and str(cliente_id).strip() else None

    # If processo_id provided without cliente_id, auto-resolve client
    if proc_val and not cli_val:
        proc = find_processo_by_id(proc_val)
        if proc:
            cli_val = proc.get('cliente_id')

    with _LOCK, _conn() as conn:
        fin_id = _next_id(conn, 'financeiro', prefix)
        status_val = 'PAGO' if t_clean == 'PAGAMENTO' else 'PENDENTE'
        data_pagto_val = d_str if t_clean == 'PAGAMENTO' else None
        conn.execute(
            "INSERT INTO financeiro (id, processo_id, cliente_id, tipo, descricao, valor, data, parcela_num, total_parcelas, status, data_pagamento) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (fin_id, proc_val, cli_val, t_clean,
             descricao.strip(), valor, d_str, parcela_num, total_parcelas, status_val, data_pagto_val)
        )
        return dict(conn.execute("SELECT * FROM financeiro WHERE id=?", (fin_id,)).fetchone())


def add_parcelamento(processo_id: str | None, tipo: str, descricao: str, valor_total_val: float | str,
                     data_primeira_str: str, num_parcelas: int,
                     valor_primeira_val: float | str | None = None,
                     intervalo_dias: int = 30,
                     cliente_id: str | None = None) -> tuple[list[dict] | None, str]:
    """
    Creates N installment entries in the financeiro table.
    Returns (list_of_created_records, "") on success, or (None, error_msg) on failure.
    """
    # 1. Parse valor_total
    try:
        total = float(str(valor_total_val).replace(',', '.').replace('R$', '').strip())
        if total <= 0:
            return None, "ERROR: TOTAL AMOUNT MUST BE GREATER THAN ZERO"
    except (ValueError, TypeError):
        return None, "ERROR: INVALID TOTAL AMOUNT"

    # 2. Parse num_parcelas
    try:
        n = int(num_parcelas)
        if n < 2 or n > 99:
            return None, "ERROR: NUMBER OF INSTALLMENTS MUST BE BETWEEN 2 AND 99"
    except (ValueError, TypeError):
        return None, "ERROR: INVALID NUMBER OF INSTALLMENTS (2-99)"

    # 3. Parse data_primeira
    d_str = str(data_primeira_str).strip()
    dt_first = None
    for fmt in ('%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y', '%d/%m/%y'):
        try:
            dt_first = datetime.strptime(d_str, fmt).date()
            break
        except ValueError:
            pass
    if not dt_first:
        return None, "ERROR: INVALID 1ST INSTALLMENT DATE (USE DD/MM/YYYY)"

    # 4. Parse valor_primeira (optional)
    val_1 = None
    if valor_primeira_val is not None and str(valor_primeira_val).strip() != "":
        try:
            val_1 = float(str(valor_primeira_val).replace(',', '.').replace('R$', '').strip())
            if val_1 <= 0:
                return None, "ERROR: 1ST INSTALLMENT AMOUNT MUST BE GREATER THAN ZERO"
            if val_1 >= total:
                return None, "ERROR: 1ST INSTALLMENT CANNOT BE GREATER THAN OR EQUAL TO TOTAL"
        except (ValueError, TypeError):
            return None, "ERROR: INVALID 1ST INSTALLMENT AMOUNT"

    # 5. Calculate installment values
    parcela_valores = []
    if val_1 is not None:
        parcela_valores.append(round(val_1, 2))
        restante = round(total - val_1, 2)
        n_restantes = n - 1
        base_other = round(restante / n_restantes, 2)
        for i in range(n_restantes - 1):
            parcela_valores.append(base_other)
        # Adjust last installment for rounding cents
        last_val = round(total - sum(parcela_valores), 2)
        parcela_valores.append(last_val)
    else:
        base_val = round(total / n, 2)
        for i in range(n - 1):
            parcela_valores.append(base_val)
        last_val = round(total - sum(parcela_valores), 2)
        parcela_valores.append(last_val)

    # 6. Parse interval
    try:
        intervalo = int(intervalo_dias) if intervalo_dias else 30
        if intervalo <= 0:
            intervalo = 30
    except (ValueError, TypeError):
        intervalo = 30

    # 7. Calculate dates for each installment
    parcela_datas = []
    for i in range(n):
        if i == 0:
            parcela_datas.append(dt_first)
        else:
            if intervalo == 30:
                # Monthly interval: add 1 month per installment, preserving day of month
                tot_months = dt_first.month - 1 + i
                new_year = dt_first.year + (tot_months // 12)
                new_month = (tot_months % 12) + 1
                max_days = calendar.monthrange(new_year, new_month)[1]
                new_day = min(dt_first.day, max_days)
                parcela_datas.append(date(new_year, new_month, new_day))
            else:
                parcela_datas.append(dt_first + timedelta(days=intervalo * i))

    # 8. Insert in single transaction
    clean_desc = descricao.strip()
    proc_val = str(processo_id).strip().upper() if processo_id and str(processo_id).strip() else None
    cli_val  = str(cliente_id).strip().upper() if cliente_id and str(cliente_id).strip() else None

    # If processo_id provided without cliente_id, auto-resolve client
    if proc_val and not cli_val:
        proc = find_processo_by_id(proc_val)
        if proc:
            cli_val = proc.get('cliente_id')

    created = []
    with _LOCK, _conn() as conn:
        for i in range(n):
            fin_id = _next_id(conn, 'financeiro', 'FIN')
            p_num = i + 1
            p_val = parcela_valores[i]
            p_date = str(parcela_datas[i])
            if clean_desc:
                p_desc = f"{clean_desc} ({p_num}/{n})"
            else:
                p_desc = f"{tipo.strip().upper()} ({p_num}/{n})"

            conn.execute(
                "INSERT INTO financeiro (id, processo_id, cliente_id, tipo, descricao, valor, data, parcela_num, total_parcelas) VALUES (?,?,?,?,?,?,?,?,?)",
                (fin_id, proc_val, cli_val, tipo.strip().upper(),
                 p_desc, p_val, p_date, p_num, n)
            )
            created.append(dict(conn.execute("SELECT * FROM financeiro WHERE id=?", (fin_id,)).fetchone()))

    return created, ""


def find_lancamento_by_id(fin_id: str) -> dict | None:
    with _conn() as conn:
        row = conn.execute("SELECT * FROM financeiro WHERE id=? COLLATE NOCASE", (fin_id.strip(),)).fetchone()
        return dict(row) if row else None


def confirmar_pagamento(fin_id: str, data_pagamento: str, valor_pago: float | str,
                        forma_pagto: str, obs: str = "") -> tuple[dict | None, dict | None, str]:
    """
    Settles / confirms payment for a financial lancamento (honorario, custo, parcela).
    Updates original launch to status='PAGO' with payment info, and generates corresponding
    PAGAMENTO credit entry in financeiro.
    Returns (orig_lancamento_updated, new_pagamento_record, "") on success, or (None, None, error_msg).
    """
    orig = find_lancamento_by_id(fin_id)
    if not orig:
        return None, None, f"ERROR: ENTRY NOT FOUND: {fin_id}"

    # Parse date
    d_str = str(data_pagamento).strip()
    dt_pagto = None
    for fmt in ('%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y', '%d/%m/%y'):
        try:
            dt_pagto = datetime.strptime(d_str, fmt).date()
            break
        except ValueError:
            pass
    if not dt_pagto:
        return None, None, "ERROR: INVALID PAYMENT DATE (USE DD/MM/YYYY)"

    # Parse valor
    try:
        val = float(str(valor_pago).replace(',', '.').replace('R$', '').strip())
        if val <= 0:
            return None, None, "ERROR: PAID AMOUNT MUST BE GREATER THAN ZERO"
    except (ValueError, TypeError):
        return None, None, "ERROR: INVALID PAID AMOUNT"

    forma = str(forma_pagto).strip().upper() if forma_pagto else "OUTRO"
    obs_clean = str(obs).strip()

    with _LOCK, _conn() as conn:
        # Update original launch
        conn.execute("""
            UPDATE financeiro
            SET status='PAGO', data_pagamento=?, forma_pagto=?, obs_pagto=?
            WHERE id=?
        """, (str(dt_pagto), forma, obs_clean, orig['id']))

        # Insert PAGAMENTO credit record with PAG-XXX prefix
        pagto_id = _next_id(conn, 'financeiro', 'PAY')
        orig_desc = orig.get('descricao', '') or orig.get('tipo', '')
        pagto_desc = f"PAGTO REF {orig['id']}: {orig_desc} ({forma})"
        if obs_clean:
            pagto_desc += f" - {obs_clean}"

        conn.execute("""
            INSERT INTO financeiro (id, processo_id, cliente_id, tipo, descricao, valor, data, parcela_num, total_parcelas, status, data_pagamento, forma_pagto, obs_pagto, ref_lancamento_id)
            VALUES (?, ?, ?, 'PAGAMENTO', ?, ?, ?, ?, ?, 'PAGO', ?, ?, ?, ?)
        """, (
            pagto_id,
            orig.get('processo_id') or None,
            orig.get('cliente_id') or None,
            pagto_desc[:100],
            val,
            str(dt_pagto),
            orig.get('parcela_num'),
            orig.get('total_parcelas'),
            str(dt_pagto),
            forma,
            obs_clean,
            orig['id']
        ))

        updated_orig = dict(conn.execute("SELECT * FROM financeiro WHERE id=?", (orig['id'],)).fetchone())
        created_pagto = dict(conn.execute("SELECT * FROM financeiro WHERE id=?", (pagto_id,)).fetchone())

        return updated_orig, created_pagto, ""


def get_extrato_processo(proc_id: str, only_fin: bool = True) -> list[dict]:
    """
    Returns financial launches for a given process.
    By default (only_fin=True), returns only FIN-XXX launches (all types including PAGAMENTO),
    excluding payment confirmation receipts (PAG-XXX) generated by confirmar_pagamento.
    """
    sql = "SELECT * FROM financeiro WHERE processo_id=?"
    if only_fin:
        sql += " AND id NOT LIKE 'PAY-%'"
    sql += " ORDER BY data, id"
    with _conn() as conn:
        return [dict(r) for r in conn.execute(sql, (proc_id.strip().upper(),)).fetchall()]


def get_extrato_cliente(cli_id: str, only_fin: bool = True) -> list[dict]:
    """
    Returns financial launches for all processes of a client AND direct avulso launches for that client.
    By default (only_fin=True), returns only FIN-XXX launches (all types including PAGAMENTO),
    excluding payment confirmation receipts (PAG-XXX) generated by confirmar_pagamento.
    """
    c_clean = cli_id.strip().upper()
    sql = """
        SELECT DISTINCT f.* FROM financeiro f
        LEFT JOIN processos p ON f.processo_id = p.id
        WHERE (f.cliente_id = ? OR p.cliente_id = ?)
    """
    if only_fin:
        sql += " AND f.id NOT LIKE 'PAY-%'"
    sql += " ORDER BY f.data, f.id"
    with _conn() as conn:
        return [dict(r) for r in conn.execute(sql, (c_clean, c_clean)).fetchall()]


def get_pagamentos(processo_id: str = None, cliente_id: str = None) -> list[dict]:
    """
    Returns all payment confirmations (PAG-XXX entries generated by confirmar_pagamento),
    enriched with cliente_nome, ordered by data_pagamento DESC, data DESC, id DESC.
    Does NOT include direct PAGAMENTO launches (FIN- entries with tipo=PAGAMENTO).
    """
    sql = """
        SELECT f.*, COALESCE(f.cliente_id, p.cliente_id) AS cliente_id, c.nome AS cliente_nome
        FROM financeiro f
        LEFT JOIN processos p ON f.processo_id = p.id
        LEFT JOIN clientes c ON COALESCE(f.cliente_id, p.cliente_id) = c.id
        WHERE f.id LIKE 'PAY-%'
    """
    params = []
    if processo_id:
        sql += " AND f.processo_id = ?"
        params.append(processo_id.strip().upper())
    if cliente_id:
        c_clean = cliente_id.strip().upper()
        sql += " AND (f.cliente_id = ? OR p.cliente_id = ?)"
        params.extend([c_clean, c_clean])
    sql += " ORDER BY COALESCE(f.data_pagamento, f.data) DESC, f.id DESC"
    with _conn() as conn:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]


def calc_saldo(lancamentos: list[dict]) -> float:
    """
    Calculates remaining balance to receive (total em aberto).
    - Debits: HONORARIO/CUSTO entries with status != 'PAGO' (still pending).
    - Credits: Not counted here — a PAGO status on a debit simply removes it from the open balance.
    - Direct PAGAMENTO entries (tipo=PAGAMENTO) are not counted as debits.
    - PAG- confirmation records are not counted as debits.
    Returns the sum of all unpaid non-PAGAMENTO entries.
    """
    total_em_aberto = 0.0
    for l in lancamentos:
        is_pagamento = (l.get('tipo') == 'PAGAMENTO' or str(l.get('id', '')).startswith('PAY-'))
        is_pago = str(l.get('status', 'PENDENTE')).upper() == 'PAGO'
        if not is_pagamento and not is_pago:
            total_em_aberto += abs(l.get('valor', 0.0))
    return total_em_aberto


# ─── AGENDAMENTOS ────────────────────────────────────────────────────────────

def get_agendamentos(status_filter: str = 'TODOS') -> list[dict]:
    with _conn() as conn:
        if status_filter == 'TODOS':
            rows = conn.execute("SELECT * FROM agendamentos ORDER BY data_hora").fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM agendamentos WHERE status=? ORDER BY data_hora",
                (status_filter,)
            ).fetchall()
        return [dict(r) for r in rows]


def get_agendamentos_proximos(dias: int = 30) -> list[dict]:
    """Returns PENDENTE agendamentos within the next N days."""
    with _conn() as conn:
        rows = conn.execute("""
            SELECT * FROM agendamentos
            WHERE status='PENDENTE'
              AND date(data_hora) >= date('now')
              AND date(data_hora) <= date('now', ?)
            ORDER BY data_hora
        """, (f'+{dias} days',)).fetchall()
        return [dict(r) for r in rows]


def add_agendamento(tipo, titulo, data_hora, local='', obs='',
                    processo_id='', cliente_id='') -> dict:
    with _LOCK, _conn() as conn:
        age_id = _next_id(conn, 'agendamentos', 'SCH')
        conn.execute(
            "INSERT INTO agendamentos VALUES (?,?,?,?,?,?,?,?,?)",
            (age_id, tipo.strip().upper(), titulo.strip(),
             processo_id.strip() or None, cliente_id.strip() or None,
             data_hora.strip(), local.strip(), obs.strip(), 'PENDENTE')
        )
        return dict(conn.execute("SELECT * FROM agendamentos WHERE id=?", (age_id,)).fetchone())


def update_agendamento(age_id: str, **fields) -> bool:
    allowed = {'tipo','titulo','data_hora','local','obs','processo_id','cliente_id','status'}
    sets  = [f"{k}=?" for k in fields if k in allowed]
    vals  = [v.strip() if isinstance(v,str) else v for k, v in fields.items() if k in allowed]
    if not sets:
        return False
    with _LOCK, _conn() as conn:
        conn.execute(f"UPDATE agendamentos SET {','.join(sets)} WHERE id=?", vals + [age_id])
        return conn.execute("SELECT changes()").fetchone()[0] > 0


def find_agendamento_by_id(age_id: str) -> dict | None:
    with _conn() as conn:
        row = conn.execute(
            "SELECT * FROM agendamentos WHERE id=? COLLATE NOCASE", (age_id,)
        ).fetchone()
        return dict(row) if row else None


# ─── DASHBOARD ───────────────────────────────────────────────────────────────

def get_dashboard_stats() -> dict:
    """Returns a dict with live counts for the main menu dashboard."""
    with _conn() as conn:
        n_clientes = conn.execute("SELECT COUNT(*) FROM clientes").fetchone()[0]

        n_proc_ativos = conn.execute(
            "SELECT COUNT(*) FROM processos WHERE status='ATIVO'"
        ).fetchone()[0]

        n_proc_enc = conn.execute(
            "SELECT COUNT(*) FROM processos WHERE status='ENCERRADO'"
        ).fetchone()[0]

        # Urgent: PENDENTE agendamentos within next 7 days
        n_urgentes = conn.execute("""
            SELECT COUNT(*) FROM agendamentos
            WHERE status='PENDENTE'
              AND date(data_hora) >= date('now')
              AND date(data_hora) <= date('now', '+7 days')
        """).fetchone()[0]

        # Financial balance for current month (HONORARIOS/PAGAMENTOS(+) e CUSTOS(-))
        mes = str(date.today())[:7]   # YYYY-MM
        row = conn.execute("""
            SELECT
                COALESCE(SUM(CASE
                    WHEN tipo = 'HONORARIO' THEN valor
                    WHEN tipo = 'CUSTO' THEN -valor
                    WHEN tipo = 'PAGAMENTO' AND (ref_lancamento_id IS NULL OR ref_lancamento_id = '') THEN valor
                    ELSE 0
                END), 0) AS saldo_mes
            FROM financeiro
            WHERE substr(data, 1, 7) = ?
        """, (mes,)).fetchone()
        saldo_mes = float(row['saldo_mes']) if row else 0.0

    return {
        'n_clientes':       n_clientes,
        'n_proc_ativos':    n_proc_ativos,
        'n_proc_enc':       n_proc_enc,
        'n_agenda_urgente': n_urgentes,
        'saldo_mes':        saldo_mes,
    }
