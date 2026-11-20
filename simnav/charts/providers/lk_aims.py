"""Sri Lanka charts (AIMS Sri Lanka eAIP).

The Aeronautical Information Management Service of Sri Lanka publishes the AIP
as an ICAO-standard eAIP package. A stable "current" pointer is available at:
    https://www.aimibsrilanka.lk/eaip/current/index.html

which resolves to the effective eAIP package (frameset index). Aerodrome AD 2
pages are eAIP/EN-AD-2.<ICAO>-en-EN.html and chart plates are linked PDFs.
Public access, no login required (verified).
"""

import re
import time
from typing import List, Optional
from urllib.parse import urljoin, urlsplit

import httpx

from ..base import DEFAULT_HEADERS, Chart
from .eaip import EAIPProvider, parse_ad_page as parse_generic_ad_page

CURRENT_URL = "https://www.aimibsrilanka.lk/eaip/current/index.html"
INDEX_RE = re.compile(r'href=["\']([^"\']*(?:index-[a-zA-Z-]+\.html|/html/index\.html|index\.html))["\']', re.IGNORECASE)
HREF_RE = re.compile(r'href=["\']([^"\']+\.html?)["\']', re.IGNORECASE)


class LkAimsProvider(EAIPProvider):
    name = "lk_aims"
    label = "AIP Sri Lanka (AIMS)"
    country_tag = "VC"
    AD_SECTION = "AD-2"
    ad_glue = "."
    index_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.current_url = str(self.config.get("current_url") or CURRENT_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or ["VC"])]
        self._root_fetched = 0.0
        self._page_cache: dict = {}

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("VC")

    @staticmethod
    def _root_from_index(index_url: str) -> Optional[str]:
        # .../html/index-en-EN.html or .../html/index.html -> .../html/
        if "index-" in index_url:
            return index_url.rsplit("index-", 1)[0]
        if index_url.rstrip("/").endswith("/index.html"):
            return index_url.rsplit("/", 1)[0] + "/"
        if "/html/" in index_url and index_url.endswith(".html"):
            base = index_url.rsplit("/html/", 1)[0] + "/html/"
            return base
        return None

    async def _get_text(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        try:
            r = await client.get(url, headers=DEFAULT_HEADERS, timeout=45, follow_redirects=True)
            if r.status_code == 200:
                return r.text
        except httpx.HTTPError:
            pass
        try:
            async with httpx.AsyncClient(
                verify=False, follow_redirects=True, headers=DEFAULT_HEADERS
            ) as c2:
                r = await c2.get(url, timeout=45)
                if r.status_code == 200:
                    # cache on the passed client's context isn't possible; return text
                    return r.text
        except httpx.HTTPError:
            return None
        return None

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        text = await self._get_text(client, self.current_url)
        if not text:
            return None
        # Resolve candidate index hrefs from the current pointer page.
        base_url = self.current_url
        candidates = [m.group(1) for m in INDEX_RE.findall(text) and []]  # unused
        candidates = []
        for m in INDEX_RE.finditer(text):
            candidates.append(urljoin(base_url, m.group(1)))
        if not candidates:
            for m in HREF_RE.finditer(text):
                href = m.group(1)
                if "eaip" in href.lower() or "/html/" in href.lower() or "index" in href.lower():
                    candidates.append(urljoin(base_url, href))
        for href in candidates:
            root = self._root_from_index(href)
            if root:
                return root
        # Fallback: fetch first candidate and derive from its final/index content.
        for href in candidates[:2]:
            sub = await self._get_text(client, href)
            if not sub:
                continue
            final_root = self._root_from_index(href)
            if final_root:
                return final_root
        return None

    async def _root_cached(self, client: httpx.AsyncClient) -> Optional[str]:
        now = time.monotonic()
        if self._root and (now - self._root_fetched) < self.index_ttl:
            return self._root
        try:
            root = await self._discover_root(client)
        except httpx.HTTPError:
            return self._root
        if root:
            self._root = root
            self._root_fetched = now
        return self._root

    async def _page_cached(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        now = time.monotonic()
        cached = self._page_cache.get(url)
        if cached and (now - cached[0]) < self.index_ttl:
            return cached[1]
        response = None
        try:
            response = await client.get(url, headers=DEFAULT_HEADERS, timeout=45, follow_redirects=True)
            if response.status_code != 200:
                response = None
        except httpx.HTTPError:
            response = None
        if response is None:
            try:
                async with httpx.AsyncClient(
                    verify=False, follow_redirects=True, headers=DEFAULT_HEADERS
                ) as c2:
                    response = await c2.get(url, timeout=45)
                    if response.status_code != 200:
                        response = None
            except httpx.HTTPError:
                response = None
        if response is None:
            return cached[1] if cached else None
        self._page_cache[url] = (now, response.text)
        return response.text

    def ad_page_url(self, root: str, icao: str) -> str:
        return urljoin(root, f"eAIP/EN-{self.AD_SECTION}{self.ad_glue}{icao}-en-EN.html")

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        root = await self._root_cached(client)
        if not root:
            return []
        url = self.ad_page_url(root, icao)
        page = await self._page_cached(client, url)
        if not page:
            return []
        return parse_generic_ad_page(page, url, self.name, icao)
