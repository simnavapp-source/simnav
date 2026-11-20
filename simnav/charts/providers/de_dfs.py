"""Germany IFR charts (DFS BasicIFR).

The DFS publishes the German AIP IFR as a static HTML package reachable
without login::

    https://aip.dfs.de/BasicIFR/            -> redirects to /BasicIFR/<EDITION>/

The package is a tree of folder pages.  Under "AD Aerodromes" lives
"AD 2 Aerodromes" (civil), "AD 3 Heliports" and "MIL-AD 2" (military); each
lists one folder per aerodrome.  An aerodrome folder lists its documents, e.g.::

    <a class="document-link" href="../pages/BC897487....html">
      <span lang="en" class="document-name">AD 2 EDDF 2-5 Aerodrome Chart - ICAO</span>

Every document is rendered as HTML, but DFS also exposes a print endpoint that
returns the same page as a PDF; the page's ``myURL`` is
``AD/<hash>/<document name>``::

    https://aip.dfs.de/basicIFR/print/AD/BC897487..../AD%202%20EDDF%202-5%20...

The ICAO code is part of the document name, so the tree can be indexed once and
queried per aerodrome.
"""

import asyncio
import html
import re
import time
from typing import Dict, List, Optional, Tuple
from urllib.parse import quote

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider, extract_runway

INDEX_URL = "https://aip.dfs.de/BasicIFR/"
PRINT_BASE = "https://aip.dfs.de/basicIFR/print/AD/"

LINK_RE = re.compile(
    r'<a class="(?P<kind>folder|document)-link" href="(?P<href>[^"]+)">'
    r"(?P<body>.*?)</a>",
    re.DOTALL,
)
NAME_RE = re.compile(
    r'lang="en" class="document-name"[^>]*>(?P<name>[^<]*)', re.IGNORECASE
)
DOC_RE = re.compile(r"^(?:MIL-)?AD\s+([23])\s+([A-Z]{4})\s+(.+)$", re.IGNORECASE)

# Document name → SimNav chart type. Order matters.
_TYPE_RULES = (
    ("GROUND MOVEMENT", "AGMC"),
    ("PARKING", "PDC"),
    ("DOCKING", "PDC"),
    ("OBSTACLE", "AOC"),
    ("VISUAL APPROACH", "VAC"),
    ("INSTRUMENT APPROACH", "IAC"),
    ("ARRIVAL", "STAR"),
    ("DEPARTURE", "SID"),
    ("AERODROME CHART", "ADC"),
    ("HELIPORT CHART", "ADC"),
)


def _classify(name: str) -> str:
    upper = name.upper()
    for token, value in _TYPE_RULES:
        if token in upper:
            return value
    return "OTHER"


def _document_name(body: str) -> str:
    match = NAME_RE.search(body)
    if match:
        text = match.group("name")
        text = html.unescape(text)
        return " ".join(text.split())
    text = re.sub(r"<[^>]+>", "", body)
    text = html.unescape(text)
    return " ".join(text.split())


class DeDfsProvider(ChartProvider):
    name = "de_dfs"
    label = "AIP IFR Germany (DFS)"
    country_tag = "ED"

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or [])]
        self.ttl = float(self.config.get("cache_seconds") or 21600)
        self._index: Optional[Dict[str, List[Tuple[str, str]]]] = None
        self._indexed_at = 0.0
        self._lock = asyncio.Lock()

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(prefix) for prefix in self.restrict_to)
        return icao.startswith(("ED", "ET"))

    async def _get(self, client: httpx.AsyncClient, url: str) -> str:
        response = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
        response.raise_for_status()
        return response.text

    @staticmethod
    def _links(html: str, kind: str) -> List[Tuple[str, str]]:
        found = []
        for match in LINK_RE.finditer(html):
            if match.group("kind") != kind:
                continue
            name = _document_name(match.group("body"))
            found.append((match.group("href"), name))
        return found

    async def _airport_docs(
        self, client: httpx.AsyncClient, url: str, sem: asyncio.Semaphore
    ) -> List[Tuple[str, Tuple[str, str]]]:
        async with sem:
            try:
                html = await self._get(client, url)
            except httpx.HTTPError:
                return []
        docs = []
        for href, name in self._links(html, "document"):
            if not href.lower().endswith(".html"):
                continue
            docs.append((href, name))
        return docs

    async def _build_index(self, client: httpx.AsyncClient) -> Dict[str, List[Tuple[str, str]]]:
        root_page = await client.get(
            self.index_url, headers=DEFAULT_HEADERS, timeout=60
        )
        root_page.raise_for_status()
        root = str(root_page.url)
        base = root.split("/chapter/", 1)[0] + "/"
        ad_url = None
        for href, name in self._links(root_page.text, "folder"):
            if name.upper().startswith("AD"):
                ad_url = base + "chapter/" + href
                break
        if not ad_url:
            return {}

        ad_html = await self._get(client, ad_url)
        section_urls = []
        for href, name in self._links(ad_html, "folder"):
            upper = name.upper()
            if upper.startswith(("AD 2", "AD 3", "MIL-AD 2")):
                section_urls.append((base + "chapter/" + href, upper.startswith("MIL-AD")))

        sem = asyncio.Semaphore(8)

        async def section_folders(url: str) -> List[str]:
            try:
                html = await self._get(client, url)
            except httpx.HTTPError:
                return []
            return [base + "chapter/" + href for href, _ in self._links(html, "folder")]

        folder_lists = await asyncio.gather(
            *(section_folders(url) for url, _ in section_urls)
        )
        folders = [url for group in folder_lists for url in group]

        pages = await asyncio.gather(
            *(self._airport_docs(client, url, sem) for url in folders)
        )

        index: Dict[str, List[Tuple[str, str]]] = {}
        for docs in pages:
            for href, name in docs:
                match = DOC_RE.match(name)
                if not match:
                    continue
                icao = match.group(2).upper()
                page = re.sub(r"^.*/", "", href)
                page = re.sub(r"\.html$", "", page).upper()
                index.setdefault(icao, []).append((page, name))
        return index

    async def _index_cached(self, client: httpx.AsyncClient) -> Dict[str, List[Tuple[str, str]]]:
        now = time.monotonic()
        if self._index is not None and (now - self._indexed_at) < self.ttl:
            return self._index
        async with self._lock:
            now = time.monotonic()
            if self._index is not None and (now - self._indexed_at) < self.ttl:
                return self._index
            try:
                index = await self._build_index(client)
            except httpx.HTTPError:
                return self._index or {}
            if index:
                self._index = index
                self._indexed_at = now
            return self._index or {}

    @staticmethod
    def _chart_name(name: str) -> str:
        match = DOC_RE.match(name)
        if not match:
            return name
        tokens = match.group(3).split()
        while tokens and re.search(r"\d", tokens[0]) and re.fullmatch(
            r"[0-9A-Z]+(?:-[0-9A-Z]+)*", tokens[0]
        ):
            tokens.pop(0)
        cleaned = " ".join(tokens).strip()
        return html.unescape(cleaned) or name

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        index = await self._index_cached(client)
        charts: List[Chart] = []
        seen = set()
        for page, raw_name in index.get(icao, []):
            upper = raw_name.upper()
            if "CHART" not in upper:
                continue
            if any(skip in upper for skip in ("TABULAR", "FAS DATA", "WAY POINT")):
                continue
            name = self._chart_name(raw_name)
            if not name:
                continue
            url = PRINT_BASE + page + "/" + quote(name, safe="")
            if url in seen:
                continue
            seen.add(url)
            chart = Chart(
                id=page,
                name=name,
                type=_classify(raw_name),
                url=url,
                source=self.name,
            )
            runway = extract_runway(name)
            if runway:
                chart.runway = runway
            charts.append(chart)
        return charts
