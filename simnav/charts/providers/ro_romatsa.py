"""Romania charts (ROMATSA AIS).

ROMATSA publishes the AIP at ``https://www.aisro.ro/aip/<edition>/``.
The English TOC for aerodromes (``html/en/aip_toc_ad.html``) lists AD 2 charts
as PDF files under ``DOCS/AIP/AD/AD2/AD_2_<n>_<ICAO>/LR_AD_2_<ICAO>*.pdf``.
Charts are referenced directly (no HTML AD page) so the provider discovers
them by parsing the AD TOC for the relevant aerodrome directory.
"""

import re
from typing import List, Optional
from urllib.parse import urljoin

import httpx

from ..base import DEFAULT_HEADERS, Chart, extract_runway
from .eaip import EAIPProvider, classify, clean

INDEX_URL = "https://www.aisro.ro/aip/2026-10-01/html/en/index.html"
TOC_AD_URL = "https://www.aisro.ro/aip/2026-10-01/html/en/aip_toc_ad.html"
AIP_ROOT_RE = re.compile(
    r'href="([^\"]+/aip/[^\"/]+/html/en/index\.html)"', re.IGNORECASE
)
AD_DIR_RE = re.compile(r'(AD_2_\d+_' + re.escape("{icao}") + r'/)', re.IGNORECASE)
PDF_RE = re.compile(r'(LR_AD_2_' + re.escape("{icao}") + r'[^"\']*\.pdf)', re.IGNORECASE)


class RoRomatsaProvider(EAIPProvider):
    name = "ro_romatsa"
    label = "AIP Romania (ROMATSA AIS)"
    country_tag = "LR"
    root_ttl = 21600.0

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url") or INDEX_URL)
        self.toc_url = str(self.config.get("toc_url") or TOC_AD_URL)
        self.restrict_to = [p.upper() for p in (self.config.get("restrict_to") or [])]

    def supports(self, icao: str) -> bool:
        icao = (icao or "").upper()
        if self.restrict_to:
            return any(icao.startswith(p) for p in self.restrict_to)
        return icao.startswith("LR")

    async def _discover_root(self, client: httpx.AsyncClient) -> Optional[str]:
        # Try to find current edition from main page
        try:
            response = await client.get(
                self.index_url.replace("/html/en/index.html", "/aip.php"),
                headers=DEFAULT_HEADERS,
                timeout=45,
            )
            if response.status_code == 200 and "aip/" in response.text:
                m = re.search(r'href="([^"]+/aip/[^"/]+/)"', response.text)
                if m:
                    return urljoin(response.url, m.group(1))
        except Exception:
            pass
        # Fallback to configured edition
        base = self.toc_url.rsplit("/html/", 1)[0] + "/"
        return base

    async def _fetch_toc(self, client: httpx.AsyncClient) -> Optional[str]:
        try:
            response = await client.get(self.toc_url, headers=DEFAULT_HEADERS, timeout=45)
            if response.status_code == 200:
                return response.text
        except Exception:
            return None
        return None

    def _parse(self, toc: str, root: str, icao: str) -> List[Chart]:
        charts: List[Chart] = []
        seen = set()
        icao = icao.upper()
        # Find all PDF files for this ICAO in AD 2 section
        pattern = re.compile(
            r'((?:\.\./)+DOCS/AIP/AD/AD2/AD_2_\d+_' + re.escape(icao) + r'/LR_AD_2_' + re.escape(icao) + r'[^"\'\s]*\.pdf)',
            re.IGNORECASE,
        )
        # Build map of filename -> title from AD 2.24 section
        ad24 = re.search(r'AD 2\.24.*?(?=<div class="H2"|$)', toc, re.DOTALL | re.IGNORECASE)
        title_map = {}
        if ad24:
            for m in re.finditer(
                r'href=["\']([^"\']*(' + re.escape(icao) + r'[^"\']*?\.pdf))["\'].*?<span class="Number">([^<]+)</span>\s*([^<]+)',
                ad24.group(0),
                re.IGNORECASE | re.DOTALL,
            ):
                fname = m.group(2).split("/")[-1].lower()
                desc = clean(m.group(4) or "")
                if desc and len(desc) > 3:
                    title_map[fname] = desc
        for match in pattern.finditer(toc):
            href = match.group(1)
            url = urljoin(root + "html/en/aip_toc_ad.html", href)
            filename = url.rsplit("/", 1)[-1]
            if url in seen:
                continue
            seen.add(url)
            stem = filename.replace("_en.pdf", "").replace(".pdf", "")
            text = stem.replace("_", " ")
            label = title_map.get(filename.lower()) or text
            chart_type = classify(label) or classify(text)
            if not chart_type:
                if re.search(r"\bSID\b", label, re.I):
                    chart_type = "SID"
                elif re.search(r"\bSTAR\b", label, re.I):
                    chart_type = "STAR"
                elif re.search(r"\bIAC\b|ILS|VOR|NDB|RNAV|RNP\b", label, re.I):
                    chart_type = "IAC"
                elif re.search(r"ADC|AERODROME CHART|PARKING|GROUND MOVEMENT", label, re.I):
                    chart_type = "ADC" if "PARKING" not in label.upper() else "PDC"
                elif re.search(r"OBSTACLE|AOC", label, re.I):
                    chart_type = "AOC"
                else:
                    chart_type = "OTHER"
            chart = Chart(
                id=filename,
                name=label,
                type=chart_type,
                url=url,
                source=self.name,
            )
            runway = extract_runway(label) or extract_runway(text)
            if runway:
                chart.runway = runway
            charts.append(chart)
        # Remove generic duplicates keeping named ones
        out = []
        by_key = {}
        for c in charts:
            key = (c.type, c.runway, re.sub(r'\s+\d+-\d+\s*$', '', c.name).strip())
            if key not in by_key or len(c.name) > len(by_key[key].name):
                by_key[key] = c
            elif by_key[key].name == c.name and c.id.endswith('_en.pdf') and not by_key[key].id.endswith('_en.pdf'):
                pass
        # simpler: keep all unique urls, prefer titled
        out = []
        seen2 = set()
        for c in charts:
            if c.url in seen2:
                continue
            seen2.add(c.url)
            out.append(c)
        return out

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").upper()
        if not self.supports(icao):
            return []
        root = await self._root_cached(client)
        if not root:
            return []
        toc = await self._fetch_toc(client)
        if not toc:
            return []
        return self._parse(toc, root, icao)
