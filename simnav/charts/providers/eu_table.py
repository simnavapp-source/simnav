"""Shared parser for Eurocontrol-style AD 2 chart tables.

Several European eAIP packages split a chart row into two ``<tr>`` elements:
the first carries the description and the second carries the PDF link. The
generic eAIP parser expects the type token in the file name, which these
packages do not use, so this helper classifies from the description instead.
"""

import html
import re
from typing import List, Optional
from urllib.parse import urljoin

from ..base import Chart, extract_runway

PDF_RE = re.compile(r"""href=["']([^"']+\.pdf)["']""", re.IGNORECASE)
TR_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.DOTALL | re.IGNORECASE)
TD_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL | re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")


def clean(text: str) -> str:
    return " ".join(html.unescape(TAG_RE.sub(" ", text or "")).split())


def classify_eu_table(text: str, filename: str = "") -> str:
    """Classify a chart from its AD 2 description or PDF name."""
    blob = " ".join([text or "", filename or ""]).lower()
    if not blob.strip():
        return ""
    if "obstacle" in blob or "aobc" in blob or re.search(r"\baoc\b", blob):
        return "AOC"
    if "ground movement" in blob or "taxi chart" in blob or re.search(r"\bagmc\b", blob):
        return "AGMC"
    if "parking" in blob or "docking" in blob or re.search(r"\bapdc\b", blob):
        return "PDC"
    if "aerodrome chart" in blob or re.search(r"\badc\b", blob):
        return "ADC"
    if "visual approach" in blob or re.search(r"\bvac\b", blob):
        return "VAC"
    if "approach" in blob or "ils" in blob or "vor" in blob or "rnp" in blob:
        return "IAC"
    if "arrival" in blob or re.search(r"\bstar\b", blob):
        return "STAR"
    if "departure" in blob or re.search(r"\bsid\b", blob):
        return "SID"
    if "minimum" in blob or "minima" in blob:
        return "MIN"
    token = re.search(r"(?<![A-Z])(ADC|APDC|AOC|AGMC|IAC|SID|STAR|VAC|MIN)(?![A-Z])", filename or "")
    return token.group(1) if token else ""


def _best_description(cells: List[str]) -> str:
    for cell in reversed(cells):
        if not cell or cell.lower().endswith(".pdf"):
            continue
        if re.match(r"^[A-Z]{0,4}\s*AD\s+2(?:[.\s-]|$)", cell, re.IGNORECASE):
            continue
        return cell
    for cell in reversed(cells):
        if cell and not cell.lower().endswith(".pdf"):
            return cell
    return ""


def parse_table(
    page: str,
    ad_url: str,
    source: str,
    icao: str,
    skip_markers=("AIP", "AMDT", "AIRAC"),
) -> List[Chart]:
    """Return charts found in an AD 2 table page."""
    charts: List[Chart] = []
    seen = set()
    previous: List[str] = []
    for block in TR_RE.findall(page or ""):
        cells = [clean(cell) for cell in TD_RE.findall(block)]
        cells = [cell for cell in cells if cell]
        match = PDF_RE.search(block)
        if not match:
            if cells:
                previous = cells
            continue
        href = match.group(1)
        filename = href.rsplit("/", 1)[-1]
        if any(marker in filename.upper() for marker in skip_markers):
            continue
        description = _best_description(cells) or _best_description(previous) or filename
        chart_type = classify_eu_table(description, filename)
        if not chart_type:
            continue
        url = urljoin(ad_url, href)
        if url in seen:
            continue
        seen.add(url)
        charts.append(
            Chart(
                id=filename,
                name=f"{description} — {filename}".strip(),
                type=chart_type,
                url=url,
                source=source,
                runway=extract_runway(description),
            )
        )
    return charts
