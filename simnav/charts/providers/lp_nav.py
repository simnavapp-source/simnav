"""NAV Portugal AIS eAIP chart provider.

NAV Portugal publishes the Portuguese AIP as an ICAO-standard eAIS HTML
package under ``ais.nav.pt/wp-content/uploads/AIS_Files/eAIP_Current/``. The
online package is a frameset (``…/eAIP_Online/eAIP/html/index.html``) whose
content lives in ``…/html/eAIP/``: each aerodrome has a page
``LP-AD-2.<ICAO>-en-PT.html`` (English content, PT-flagged menu) and the charts
are PDFs under ``…/html/graphics/eAIP/LP_AD_2_<ICAO>_<secção>-<n>_en.pdf``.

Unlike the WSSS-style eAIP rows handled by :mod:`eaip`, each Portugal chart
spans **two** table rows: a description cell followed by a row holding the PDF
link. The description is what identifies the chart (Aerodrome Chart, Aircraft
Parking/Docking, Standard Departure/Arrival Instrument, Instrument/VIsual
Approach, ATC Surveillance Minimum Altitude), so the type is derived from it.
``derive_runway`` stays on: the description carries the runway (``RWY 02``).
"""

import re
from typing import List
from urllib.parse import urljoin

import httpx

from ..base import Chart
from .eaip import EAIPProvider, clean, classify, pretty_name

HTML_ROOT = (
    "https://ais.nav.pt/wp-content/uploads/AIS_Files/eAIP_Current/"
    "eAIP_Online/eAIP/html/"
)

TR_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.DOTALL | re.IGNORECASE)
TD_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL | re.IGNORECASE)
PDF_RE = re.compile(r'href="([^"]+\.pdf)"', re.IGNORECASE)


def normalize_name(name: str) -> str:
    """Insert a space after ``RWY`` so the runway token is derivable.

    Portugal writes both "RWY 02" and "RWY17"; the latter has no word boundary
    before the digits, so the service runway extractor would miss it.
    """
    return re.sub(r"\bRWY(?=\d)", "RWY ", name or "")


def classify_lp(description: str, filename: str) -> str:
    """Chart type from a Portugal description, falling back to eaip.classify."""
    text = f"{description} {filename}".lower()
    if "minimum altitude" in text or "surveillance" in text:
        return "MIN"
    chart_type = classify(f"{description} {filename}")
    return chart_type or "OTHER"


def parse_ad_page(page: str, ad_url: str, source: str, icao: str = "") -> List[Chart]:
    """Parse a Portugal eAIP AD 2 page (description row + PDF row pairs)."""
    charts: List[Chart] = []
    seen = set()
    pending = ""
    for block in TR_RE.findall(page or ""):
        pdfs = [h for h in PDF_RE.findall(block) if "/old/" not in h]
        if not pdfs:
            cells = [clean(cell) for cell in TD_RE.findall(block)]
            cells = [cell for cell in cells if cell]
            if cells:
                pending = cells[0]
            continue
        href = pdfs[0]
        filename = href.rsplit("/", 1)[-1]
        description = pending
        pending = ""
        chart_type = classify_lp(description, filename)
        name = normalize_name(pretty_name(description, filename, icao))
        url = urljoin(ad_url, href)
        if url in seen:
            continue
        seen.add(url)
        charts.append(
            Chart(
                id=filename,
                name=name,
                type=chart_type,
                url=url,
                source=source,
            )
        )
    return charts


class LpNavProvider(EAIPProvider):
    name = "lp_nav"
    label = "AIP Portugal (NAV)"
    country_tag = "LP"
    # Portugal glues the AD 2 section with a dot: LP-AD-2.<ICAO>-en-PT.html.
    AD_SECTION = "AD-2"
    ad_glue = "."
    lang_suffix = "en-PT"

    def supports(self, icao: str) -> bool:
        return icao.upper().startswith(("LP", "LPLA"))

    def ad_page_url(self, root: str, icao: str) -> str:
        tag = self.country_tag or icao[:2]
        return f"{root}eAIP/{tag}-{self.AD_SECTION}{self.ad_glue}{icao}-{self.lang_suffix}.html"

    async def _discover_root(self, client: httpx.AsyncClient):
        return self.config.get("html_root") or HTML_ROOT

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = icao.upper()
        if not self.supports(icao):
            return []
        root = await self._root_cached(client)
        if not root:
            return []
        url = self.ad_page_url(root, icao)
        page = await self._page_cached(client, url)
        if not page:
            return []
        return parse_ad_page(page, url, self.name, icao)
