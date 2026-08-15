import re
import unicodedata
import config

TABLE_3270 = [
    0x40, 0xc1, 0xc2, 0xc3, 0xc4, 0xc5, 0xc6, 0xc7,
    0xc8, 0xc9, 0x4a, 0x4b, 0x4c, 0x4d, 0x4e, 0x4f,
    0x50, 0xd1, 0xd2, 0xd3, 0xd4, 0xd5, 0xd6, 0xd7,
    0xd8, 0xd9, 0x5a, 0x5b, 0x5c, 0x5d, 0x5e, 0x5f,
    0x60, 0x61, 0xe2, 0xe3, 0xe4, 0xe5, 0xe6, 0xe7,
    0xe8, 0xe9, 0x6a, 0x6b, 0x6c, 0x6d, 0x6e, 0x6f,
    0xf0, 0xf1, 0xf2, 0xf3, 0xf4, 0xf5, 0xf6, 0xf7,
    0xf8, 0xf9, 0x7a, 0x7b, 0x7c, 0x7d, 0x7e, 0x7f
]


def get_cols() -> int:
    """Returns active screen columns."""
    return getattr(config, 'SCREEN_COLS', 132)


def get_rows() -> int:
    """Returns active screen rows."""
    return getattr(config, 'SCREEN_ROWS', 27)


def get_codepage() -> str:
    """Returns active EBCDIC codepage (default cp037 for pw3270)."""
    return getattr(config, 'DEFAULT_CODEPAGE', 'cp037')


def sanitize_text_for_3270(text: str) -> str:
    """
    Sanitizes text for 3270 display:
    - Normalizes accented characters (e.g. 'ç' -> 'c', 'ã' -> 'a', 'é' -> 'e').
    - Replaces EBCDIC code-page variant characters ('[' -> '(', ']' -> ')', '{' -> '(', '}' -> ')').
    - Retains clean ASCII printable characters.
    """
    if not text:
        return ""
    clean = text.replace('[', '(').replace(']', ')').replace('{', '(').replace('}', ')')
    normalized = unicodedata.normalize('NFKD', clean)
    return ''.join(c for c in normalized if not unicodedata.combining(c))


def encode_ebcdic(text: str) -> bytes:
    """Encodes a string to EBCDIC using the active codepage after sanitization."""
    sanitized = sanitize_text_for_3270(text)
    return sanitized.encode(get_codepage(), errors='replace')


def decode_ebcdic(data: bytes) -> str:
    """Decodes EBCDIC bytes to a string using the active codepage."""
    return data.decode(get_codepage(), errors='ignore')


def format_currency(val: float) -> str:
    """Formats numeric value to standard Brazilian currency (e.g. 2000.5 -> '2.000,50')."""
    return f"{val:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')


def format_cpf_cnpj(val: str | None) -> str:
    """
    Formats CPF (11 digits: 000.000.000-00) or CNPJ (14 digits: 00.000.000/0001-00).
    If val is None or empty, returns empty string.
    If already formatted or of custom length, returns trimmed string.
    """
    if not val:
        return ""
    s = str(val).strip()
    digits = re.sub(r'\D', '', s)
    if len(digits) == 11:
        return f"{digits[:3]}.{digits[3:6]}.{digits[6:9]}-{digits[9:]}"
    elif len(digits) == 14:
        return f"{digits[:2]}.{digits[2:5]}.{digits[5:8]}/{digits[8:12]}-{digits[12:]}"
    return s


def format_telefone(val: str | None) -> str:
    """
    Formats Brazilian telephone numbers:
    - 11 digits: (00) 00000-0000 (Mobile with DDD)
    - 10 digits: (00) 0000-0000 (Landline with DDD)
    - 9 digits: 00000-0000 (Mobile without DDD)
    - 8 digits: 0000-0000 (Landline without DDD)
    - 13 digits starting with 55: +55 (00) 00000-0000
    - 12 digits starting with 55: +55 (00) 0000-0000
    """
    if not val:
        return ""
    s = str(val).strip()
    digits = re.sub(r'\D', '', s)
    if len(digits) == 11:
        return f"({digits[:2]}) {digits[2:7]}-{digits[7:]}"
    elif len(digits) == 10:
        return f"({digits[:2]}) {digits[2:6]}-{digits[6:]}"
    elif len(digits) == 9:
        return f"{digits[:5]}-{digits[5:]}"
    elif len(digits) == 8:
        return f"{digits[:4]}-{digits[4:]}"
    elif len(digits) == 13 and digits.startswith('55'):
        return f"+55 ({digits[2:4]}) {digits[4:9]}-{digits[9:]}"
    elif len(digits) == 12 and digits.startswith('55'):
        return f"+55 ({digits[2:4]}) {digits[4:8]}-{digits[8:]}"
    return s


def format_cnj(val: str | None) -> str:
    """
    Formats Brazilian judicial process number (CNJ):
    20 digits: 0000000-00.0000.8.00.0000 (NNNNNNN-DD.AAAA.J.TR.OOOO)
    """
    if not val:
        return ""
    s = str(val).strip()
    digits = re.sub(r'\D', '', s)
    if len(digits) == 20:
        return f"{digits[:7]}-{digits[7:9]}.{digits[9:13]}.{digits[13]}.{digits[14:16]}.{digits[16:]}"
    return s


def format_cep(val: str | None) -> str:
    """
    Formats CEP (8 digits: 00000-000).
    """
    if not val:
        return ""
    s = str(val).strip()
    digits = re.sub(r'\D', '', s)
    if len(digits) == 8:
        return f"{digits[:5]}-{digits[5:]}"
    return s


def get_address(line: int, column: int, cols: int | None = None) -> bytes:
    """
    Converts a 1-based (line, column) to the 3270 2-byte SBA address.
    Uses active config.SCREEN_COLS if cols is None.
    """
    c = cols if cols is not None else get_cols()
    position = (line - 1) * c + (column - 1)

    byte1 = TABLE_3270[(position >> 6) & 0x3f]
    byte2 = TABLE_3270[position & 0x3f]
    return bytes([byte1, byte2])


def decode_address(byte1: int, byte2: int, cols: int | None = None) -> tuple[int, int]:
    """
    Translates two 3270 hexadecimal bytes back into 1-based (line, column).
    """
    c = cols if cols is not None else get_cols()
    try:
        idx1 = TABLE_3270.index(byte1)
        idx2 = TABLE_3270.index(byte2)
        position = (idx1 << 6) | idx2
        line = (position // c) + 1
        column = (position % c) + 1
        return line, column
    except (ValueError, IndexError):
        return 1, 1


def center_text(text: str, width: int | None = None) -> str:
    """Centers text within screen width (minus 1 for SF attribute byte at col 1)."""
    w = width if width is not None else get_cols()
    return text.center(w - 1)


def make_header(title: str, width: int | None = None, fill_char: str = '=') -> bytes:
    """Creates a centered header banner of (width - 1) characters to fit on a line with a 1-byte SF attribute at col 1."""
    w = width if width is not None else get_cols()
    clean_title = f" {title.strip()} "
    banner = clean_title.center(w - 1, fill_char)
    return encode_ebcdic(banner)


def make_sep(width: int | None = None, char: str = '-') -> bytes:
    """Creates a separator line of (width - 1) characters to fit on a line with a 1-byte SF attribute at col 1."""
    w = width if width is not None else get_cols()
    return encode_ebcdic(char * (w - 1))


def make_footer(hint: str, width: int | None = None) -> bytes:
    """Creates a footer line encoded in EBCDIC."""
    w = width if width is not None else get_cols()
    return encode_ebcdic(hint[:w - 1].ljust(w - 1))