"""Bahamas AIP charts (Bahamas Air Navigation Services Authority / BANSA).

The Bahamas publishes its AIP openly at ``https://bansabahamas.com/aip.html``
without login. The menu is served as JSON by
``fileaipbansa.json?format=json``; under "Part 3 - Aerodromes (AD)" each
aerodrome has a "Charts" node whose ``publicId`` resolves to the list of
official chart PDFs through
``fileaipbansa.json?publicId=<id>&format=json``.

The PDF URLs returned there are short-lived signed S3 links, so the provider
re-resolves them on demand (``cache_seconds`` stays below the link lifetime)
and wraps each one in the portal's own ``filelinkaipbansa.txt?fileUrl=``
endpoint, which returns a ``data:application/pdf;base64,...`` payload. The
local proxy decodes that payload and serves the official PDF live; SimNav
stores no copies.
"""

import json
import re
import time
from typing import Dict, List, Optional, Tuple
from urllib.parse import quote, urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, ChartProvider
from .vn_vatm import runway_of

DEFAULT_URL = "https://bansabahamas.com/aip.html"
MENU_URL = "https://bansabahamas.com/fileaipbansa.json?format=json"
FILES_URL = "https://bansabahamas.com/fileaipbansa.json?publicId={pid}&format=json"
SHELL_URL = "https://bansabahamas.com/filelinkaipbansa.txt?fileUrl={url}"
AERODROME_RE = re.compile(r"^(MY[A-Z]{2})\s*-\s*(.+)$")
SAFE_URL_CHARS = "!'()*-._~"


def classify_bs(title: str) -> str:
    """Chart type for a Bahamas AIP chart title (AD 2 numbering + keywords)."""
    low = (title or "").lower().strip()
    if low.startswith("2.1") or ("aerodrome chart" in low and "obstacle" not in low):
        return "ADC"
    if low.startswith("2.2") or "parking" in low or "docking" in low or "apron" in low:
        return "APDC"
    if low.startswith("2.3") or "obstacle" in low:
        return "AOC"
    if low.startswith("4.") or "departure" in low or " sid" in " " + low:
        return "SID"
    if low.startswith("6.") or "arrival" in low or " star" in " " + low:
        return "STAR"
    if low.startswith("9.") or "visual" in low:
        return "VAC"
    if low.startswith("8.") or "approach" in low:
        return "IAC"
    if low.startswith("9.") or "visual" in low:
        return "VAC"
    return "OTHER"


def runway_bs(title: str) -> str:
    if "obstacle" in (title or "").lower():
        return ""
    return runway_of(title)


class BsBansaProvider(ChartProvider):
    name = "bs_bansa"
    label = "AIP Bahamas (BANSA)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or DEFAULT_URL)
        self.menu_url = str(self.config.get("menu_url") or MENU_URL)
        # Signed S3 links expire after 10 minutes; keep the cache well below.
        self.cache_seconds = float(self.config.get("cache_seconds", 240))
        self._airports: Dict[str, Tuple[str, str, str]] = {}
        self._indexed_at = 0.0
        self._charts: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        return (icao or "").upper().startswith("MY")

    async def _get_json(self, client: httpx.AsyncClient, url: str):
        try:
            r = await client.get(url, headers=DEFAULT_HEADERS, timeout=60)
        except httpx.HTTPError:
            return None
        if r.status_code != 200:
            return None
        try:
            return r.json()
        except (ValueError, json.JSONDecodeError):
            return None

    @staticmethod
    def airports_from_menu(menu) -> Dict[str, Tuple[str, str, str]]:
        """Map ICAO to ``(airport title, charts publicId, menu publicId)``."""
        found: Dict[str, Tuple[str, str, str]] = {}
        stack = list(menu or [])
        while stack:
            item = stack.pop()
            title = str(item.get("title") or "").strip()
            match = AERODROME_RE.match(title)
            if match:
                icao = match.group(1).upper()
                charts_id = ""
                for child in item.get("children") or []:
                    if str(child.get("title") or "").strip().lower() == "charts":
                        charts_id = str(child.get("publicId") or "")
                        break
                if icao not in found:
                    found[icao] = (
                        title,
                        charts_id,
                        str(item.get("publicId") or ""),
                    )
            stack.extend(item.get("children") or [])
        return found

    async def _airport_map(self, client: httpx.AsyncClient):
        now = time.monotonic()
        if self._airports and (now - self._indexed_at) < self.cache_seconds:
            return self._airports
        menu = await self._get_json(client, self.menu_url)
        if not menu:
            return self._airports
        mapping = self.airports_from_menu(menu)
        if mapping:
            self._airports = mapping
            self._indexed_at = now
        return mapping

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        now = time.monotonic()
        cached = self._charts.get(icao)
        if cached and (now - cached[0]) < self.cache_seconds:
            return cached[1]
        airports = await self._airport_map(client)
        entry = airports.get(icao)
        if not entry:
            return []
        title, charts_id, _airport_id = entry
        if not charts_id:
            return []
        files = await self._get_json(client, FILES_URL.format(pid=charts_id))
        if not isinstance(files, list):
            return []
        charts: List[Chart] = []
        seen = set()
        for index, item in enumerate(files, 1):
            if not isinstance(item, dict):
                continue
            file_url = str(item.get("archives_file") or "").strip()
            name = str(item.get("archives_title") or "").strip()
            if not file_url or not name:
                continue
            key = (name.upper(), file_url.split("?", 1)[0])
            if key in seen:
                continue
            seen.add(key)
            chart_type = classify_bs(name)
            shell = SHELL_URL.format(url=quote(file_url, safe=SAFE_URL_CHARS))
            charts.append(
                Chart(
                    id=f"{self.name}-{icao}-{index}",
                    name=name,
                    type=chart_type,
                    url=shell,
                    source=self.name,
                    runway=runway_bs(name),
                )
            )
        self._charts[icao] = (now, charts)
        return charts
