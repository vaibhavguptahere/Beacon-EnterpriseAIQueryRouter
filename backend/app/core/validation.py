import re

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_SESSION_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,128}$")


def sanitize_query_text(text: str) -> str:
    """Strip non-printable control characters while preserving normal whitespace."""
    if not isinstance(text, str):
        return ""
    return _CONTROL_CHARS_RE.sub("", text).strip()


def is_valid_session_id(session_id: str) -> bool:
    return isinstance(session_id, str) and bool(_SESSION_ID_RE.match(session_id))


def escape_odata_string(value: str) -> str:
    """Escape single quotes for OData filter expressions."""
    return str(value).replace("'", "''")
