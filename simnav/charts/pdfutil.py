"""PDF helpers for chart bundles.

Some states (e.g. Argentina's ANAC) publish *one* PDF per AIP section that
contains **many** charts inside - an "AD-2.M" document may hold a dozen
instrument approach plates. To give the pilot a per-chart experience the
SimNav extracts a single page from such a bundle on demand and streams it to
the viewer, without ever storing a copy.

The heavy dependency (``pypdf``) is imported lazily: if it is unavailable the
helpers return empty/None results and the caller falls back to serving the
whole document.
"""

import io
from typing import Optional


def _reader(data: bytes):
    from pypdf import PdfReader

    return PdfReader(io.BytesIO(data))


def page_count(data: bytes) -> int:
    """Return the number of pages in a PDF byte string (0 when unreadable)."""
    try:
        return len(_reader(data).pages)
    except Exception:
        return 0


def extract_page(data: bytes, page: int) -> Optional[bytes]:
    """Return a new single-page PDF with ``page`` (1-indexed), or None on error."""
    if page < 1:
        return None
    try:
        from pypdf import PdfWriter

        reader = _reader(data)
        if page > len(reader.pages):
            return None
        writer = PdfWriter()
        writer.add_page(reader.pages[page - 1])
        buffer = io.BytesIO()
        writer.write(buffer)
        return buffer.getvalue()
    except Exception:
        return None
