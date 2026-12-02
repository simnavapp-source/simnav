"""PDF helpers for chart bundles.

Some states (e.g. Argentina's ANAC) publish *one* PDF per AIP section that
contains **many** charts inside - an "AD-2.M" document may hold a dozen
instrument approach plates. To give the pilot a per-chart experience the
SimNav extracts a single page from such a bundle on demand and streams it to
the viewer, without ever storing a copy.

The heavy dependencies (``pypdf`` and ``Pillow``) are imported lazily: if one
is unavailable the helpers return empty/None results and the caller falls back
to serving the whole document (or skips the image-based chart).
"""

import io
from typing import List, Optional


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


def extract_pages(data: bytes, pages: List[int]) -> Optional[bytes]:
    """Return a PDF containing the given 1-indexed pages, in order, or None."""
    if not pages:
        return None
    try:
        from pypdf import PdfWriter

        reader = _reader(data)
        total = len(reader.pages)
        writer = PdfWriter()
        for number in pages:
            if number < 1 or number > total:
                return None
            writer.add_page(reader.pages[number - 1])
        buffer = io.BytesIO()
        writer.write(buffer)
        return buffer.getvalue()
    except Exception:
        return None


def image_to_pdf(data: bytes) -> Optional[bytes]:
    """Wrap a public chart image (JPEG/PNG) in a one-page PDF.

    Ecuador's DGAC serves AD 2.24 charts as JPEG, while the SimNav viewer only
    opens PDFs. ``Pillow`` is imported on demand so the rest of the app keeps
    working when it is not installed.
    """
    try:
        from PIL import Image
    except Exception:
        return None
    try:
        with Image.open(io.BytesIO(data)) as image:
            if image.mode not in ("RGB", "L"):
                image = image.convert("RGB")
            buffer = io.BytesIO()
            image.save(buffer, format="PDF", resolution=150.0)
            return buffer.getvalue()
    except Exception:
        return None
