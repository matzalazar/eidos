import re
import unicodedata


def sanitize(name: str, *, max_length: int = 80, sep: str = "_") -> str:
    """Produce a clean, filesystem-safe name.

    - Decomposes unicode accents → ASCII equivalents (é→e, ñ→n, etc.)
    - Replaces non-alphanumeric characters with sep
    - Collapses consecutive separators and hyphens into a single sep
    - Strips leading/trailing separators
    - Truncates to max_length

    Examples::

        sanitize("Módulo Nº3: Introducción")   → "Modulo_No3_Introduccion"
        sanitize("hello  world")               → "hello_world"
        sanitize("Semana 16-03-2026 22-03")    → "Semana_16-03-2026_22-03"
    """
    if not name:
        return "untitled"

    # NFKD splits accented chars into base + combining mark;
    # encoding to ASCII then drops the combining marks.
    ascii_name = (
        unicodedata.normalize("NFKD", name).encode("ascii", errors="ignore").decode("ascii")
    )

    # Replace anything that isn't alphanumeric, hyphen, or underscore
    cleaned = re.sub(r"[^\w\-]", sep, ascii_name)

    # Collapse runs of sep/hyphens into a single sep
    collapsed = re.sub(rf"[{re.escape(sep)}\-]{{2,}}", sep, cleaned)

    stripped = collapsed.strip(f"{sep}-")
    return stripped[:max_length] if stripped else "untitled"
