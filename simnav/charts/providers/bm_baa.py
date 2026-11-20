"""Bermuda eAIP charts (Bermuda Airport Authority).

Bermuda publishes its AIP as a public IDS/eAIS-style eAIP. The root history
page (``/eaip/history-en-GB.html``) lists the currently effective AIRAC
package. Each package lives under an issue folder named after the effective
date (``29-Oct-2026-A/<yyyy-mm-dd>-AIRAC/html/``), and the AD 2 page of the
single aerodrome (TXKF) links the official chart PDFs under
``graphics/eAIP/``.

No login is required, although the site's landing pages may reject automated
requests. SimNav serves the PDFs live through the proxy and never stores them.
"""

import re
import time
from typing import Dict, List, Optional
from urllib.parse import unquote, urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider

DEFAULT_URL = "https://www.airportauthority.bm/eaip/history-en-GB.html"
EFFECTIVE_RE = re.compile(
    r"Currently\s+Effective\s+Issue.*?(?=Next\s+Issues|Expired\s+Issues|</body>)",
    re.IGNORECASE | re.DOTALL,
)
ISSUE_RE = re.compile(
    r'href=["\']([^"\']*?(\d{4})-(\d{2})-(\d{2})-AIRAC/html/index\.html)["\']',
    re.IGNORECASE,
)
PDF_RE = re.compile(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', re.IGNORECASE)
DATE_PREFIX_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-")
RUNWAY_RE = re.compile(r"(?<![0-9])(\d{2})(?:[LRC]|[NS])?(?![0-9])")

MONTHS = {
    1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec",
}


def classify_bm(filename: str) -> Optional[str]:
    name = unquote(filename or "")
    low = name.lower()
    if low.endswith("-data.pdf") or "tabulation" in low:
        return None
    if "aerodrome chart" in low or re.search(r"\badc\b", low):
        return "ADC"
    if "parking" in low or "docking" in low or re.search(r"\bapdc\b", low):
        return "APDC"
    if "obstacle" in low or re.search(r"\baoc\b", low):
        return "AOC"
    if "sid" in low or "departure" in low:
        return "SID"
    if "star" in low or "arrival" in low:
        return "STAR"
    if re.search(r"\biac\b", low) or "instrument approach" in low or " ils" in low or " rnav" in low or " rnp" in low or " vor" in low:
        return "IAC"
    if re.search(r"\bvac\b", low) or "visual" in low:
        return "VAC"
    return "OTHER"


def pretty_name(filename: str) -> str:
    base = unquote(filename or "").rsplit("/", 1)[-1]
    stem = base[:-4] if base.lower().endswith(".pdf") else base
    stem = DATE_PREFIX_RE.sub("", stem)
    stem = re.sub(r"^AD-2\s+[A-Z]{4}\s+", "", stem, flags=re.IGNORECASE)
    stem = re.sub(r"^[A-Z]{4}\s+-\s+", "", stem)
    stem = re.sub(r"-1$", "", stem)
    stem = re.sub(r"[-_]+", " ", stem)
    stem = re.sub(r"\s+", " ", stem).strip(" -_")
    return stem or base


def runway_of(name: str) -> str:
    """Runway end covered by a named chart, or "" when several/none apply."""
    tokens = {
        m.group(1).upper()
        for m in RUNWAY_RE.finditer(name or "")
        if 1 <= int(m.group(1)) <= 36
    }
    return tokens.pop() if len(tokens) == 1 else ""


class BmBaaProvider(ChartProvider):
    name = "bm_baa"
    label = "eAIP Bermudas (Bermuda Airport Authority)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.history_url = str(self.config.get("index_url") or DEFAULT_URL)
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self._issue: Optional[str] = None
        self._issue_fetched = 0.0
        self._pages: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("TX")

    async def _get(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        try:
            r = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return None
        if r.status_code != 200:
            return None
        return r.text

    @staticmethod
    def _base_from_index(index_url: str) -> str:
        return index_url.split("/html/index.html", 1)[0] + "/html/"

    async def _issue_base(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._issue and (now - self._issue_fetched) < self.cache_seconds:
            return self._issue
        html = await self._get(client, self.history_url)
        if not html:
            return self._issue
        effective = EFFECTIVE_RE.search(html)
        block = effective.group(0) if effective else html
        match = ISSUE_RE.search(block) or ISSUE_RE.search(html)
        if not match:
            return self._issue
        href, year, month, day = match.group(1), match.group(2), match.group(3), match.group(4)
        folder = f"{day}-{MONTHS.get(int(month), month)}-{year}"
        candidates = [
            f"{folder}-{letter}/history-en-GB.html" for letter in ("A", "B", "C")
        ]
        for rel in candidates:
            issue_history = urljoin(self.history_url, rel)
            text = await self._get(client, issue_history)
            if not text:
                continue
            inner = ISSUE_RE.search(text)
            if not inner:
                continue
            index_url = urljoin(issue_history, inner.group(1))
            self._issue = self._base_from_index(index_url)
            self._issue_fetched = now
            return self._issue
        # Older packages were linked from the root history page with the issue
        # folder already included; use that as a last resort.
        index_url = urljoin(self.history_url, href)
        self._issue = self._base_from_index(index_url)
        self._issue_fetched = now
        return self._issue

    async def _page_cached(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        now = time.monotonic()
        cached = self._pages.get(url)
        if cached and (now - cached[0]) < self.cache_seconds:
            return cached[1]
        text = await self._get(client, url)
        if text is None:
            return None
        self._pages[url] = (now, text)
        return text

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        issue = await self._issue_base(client)
        if not issue:
            return []
        ad_url = urljoin(issue, f"eAIP/TX-AD-2.{icao}-en-GB.html")
        page = await self._page_cached(client, ad_url)
        if not page:
            return []
        charts: List[Chart] = []
        seen_docs = set()
        seen_urls = set()
        for href in PDF_RE.findall(page):
            url = urljoin(ad_url, href)
            if url in seen_urls:
                continue
            seen_urls.add(url)
            filename = href.split("?", 1)[0].rsplit("/", 1)[-1]
            chart_type = classify_bm(filename)
            if not chart_type:
                continue
            name = pretty_name(filename)
            key = (chart_type, name.upper())
            if key in seen_docs:
                continue
            seen_docs.add(key)
            charts.append(
                Chart(
                    id=f"{self.name}-{icao}-{unquote(filename)}",
                    name=name,
                    type=chart_type,
                    url=url,
                    source=self.name,
                    runway=runway_of(name) if chart_type in ("IAC", "SID", "STAR") else "",
                )
            )
        return charts
