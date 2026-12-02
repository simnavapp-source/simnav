"""North Macedonia eAIP charts (M-NAV).

M-NAV publishes a JavaScript menu with one tuple per chart: description and
relative PDF path. The current package is a stable ``/eAIP/current/`` URL, so
the provider reads that menu directly and exposes the chart PDFs by aerodrome.
"""

import re
import time
from typing import List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider, extract_runway
from .eu_table import classify_eu_table

DEFAULT_TREE = "https://ais.m-nav.info/eAIP/current/en/tree_items.js"
ENTRY_RE = re.compile(r"\[\s*'([^']+)'\s*,\s*'([^']+\.pdf)'\s*\]")


def parse_tree(text: str, tree_url: str, icao: str, source: str) -> List[Chart]:
    charts: List[Chart] = []
    seen = set()
    for label, href in ENTRY_RE.findall(text or ""):
        upper = label.upper()
        if icao not in upper or "TEXTPAGES" in upper:
            continue
        if f"aipcharts/{icao.lower()}/" not in href.lower():
            continue
        chart_type = classify_eu_table(label, href)
        if not chart_type:
            continue
        url = urljoin(tree_url, href)
        if url in seen:
            continue
        seen.add(url)
        charts.append(
            Chart(
                id=href.rsplit("/", 1)[-1],
                name=label,
                type=chart_type,
                url=url,
                source=source,
                runway=extract_runway(label),
            )
        )
    return charts


class MkMnavProvider(ChartProvider):
    name = "mk_mnav"
    label = "eAIP North Macedonia (M-NAV)"
    country_tag = "LW"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.tree_url = str(self.config.get("tree_url") or DEFAULT_TREE)
        self.cache_seconds = float(self.config.get("cache_seconds") or 21600)
        self._tree: Optional[str] = None
        self._fetched = 0.0

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("LW")

    async def _tree_cached(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._tree and (now - self._fetched) < self.cache_seconds:
            return self._tree
        try:
            response = await client.get(
                self.tree_url, headers=DEFAULT_HEADERS, timeout=60
            )
        except httpx.HTTPError:
            return self._tree
        if response.status_code != 200:
            return self._tree
        self._tree = response.text
        self._fetched = now
        return self._tree

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        tree = await self._tree_cached(client)
        if not tree:
            return []
        return parse_tree(tree, self.tree_url, icao, self.name)
