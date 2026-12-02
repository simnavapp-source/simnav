"""DGAC Ecuador IFIS3 AIP chart provider.

Ecuador publishes its AIP publicly at ``/ifis3/aip``. Each aerodrome has an
``AD 2 <ICAO>`` page whose AD 2.24 table lists every chart by page key, for
example ``AD 2 SEQM 15.1-1``.  The chart itself is an openly served JPEG at
``/ifis3/aip/download/s/<page key>?inline=true`` (no login, no PDF package).

Because the SimNav viewer is PDF-based, this provider converts each public
JPEG to a one-page PDF with Pillow and caches it in the local static tree.
Once cached, an aerodrome works without re-downloading the images.
"""

import asyncio
import html
import re
import time
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import quote

import httpx

from ..base import Chart, ChartProvider, extract_runway
from ..pdfutil import image_to_pdf

SOURCE = "ec_dgac_ifis3"
DEFAULT_INDEX_URL = "https://www.ais.aviacioncivil.gob.ec/ifis3/aip/"
DEFAULT_DOWNLOAD_URL = DEFAULT_INDEX_URL + "download/s/"
DEFAULT_CACHE_DIR = Path(__file__).resolve().parents[2] / "static" / "charts" / SOURCE
DEFAULT_PREFIXES = ["SE"]

TAG_RE = re.compile(r"<[^>]+>")
ROW_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.DOTALL | re.IGNORECASE)
CELL_RE = re.compile(r"<t[dh][^>]*>(.*?)</t[dh]>", re.DOTALL | re.IGNORECASE)
KEY_RE = re.compile(r"^AD\s*2\s+[A-Z]{4}\s+[\w.\-]+$", re.IGNORECASE)


def _clean(value: str) -> str:
    text = html.unescape(TAG_RE.sub(" ", value or ""))
    return " ".join(text.replace("\xa0", " ").split())


def classify_ec(description: str) -> str:
    """Map the Spanish AD 2.24 description to a SimNav chart type."""
    text = (description or "").lower()
    if "movimientos en tierra" in text or "ground movement" in text:
        return "AGMC"
    if "estacionamiento" in text or "atraque" in text:
        return "PDC"
    if "obst" in text:
        return "AOC"
    if "salida normalizada" in text or "sid" in text:
        return "SID"
    if "llegada normalizada" in text or "star" in text:
        return "STAR"
    if "aproximaci" in text and "visual" in text:
        return "VAC"
    if "aproximaci" in text or "ils" in text or "rnp" in text or "rnav" in text or "vor" in text:
        return "IAC"
    if "aer" in text and ("dromo" in text or "helipuerto" in text):
        return "ADC"
    if "rea" in text and "carta de" in text:
        return "AOC"
    return "OTHER"


def slugify(key: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "-", key).strip("-").upper()


def parse_ad_page(page: str, icao: str, download_url: str = DEFAULT_DOWNLOAD_URL) -> List[dict]:
    """Parse the AD 2.24 table into chart descriptors with image URLs."""
    start = page.find(f"AD 2 {icao} 2.24")
    if start < 0:
        start = page.find(f"{icao} AD 2.24")
    section = page[start:] if start >= 0 else page or ""
    entries: List[dict] = []
    seen = set()
    for row in ROW_RE.finditer(section):
        cells = [_clean(cell) for cell in CELL_RE.findall(row.group(1))]
        if len(cells) < 2:
            continue
        key = next((cell for cell in reversed(cells) if KEY_RE.match(cell)), "")
        if not key or key in seen:
            continue
        seen.add(key)
        description = next((cell for cell in cells if cell != key), key)
        entries.append(
            {
                "id": slugify(key),
                "name": description,
                "type": classify_ec(description),
                "runway": extract_runway(description),
                "key": key,
                "url": f"{download_url.rstrip('/')}/{quote(key)}?inline=true",
            }
        )
        if len(entries) > 400:
            break
    return entries


class EcDgacIfis3Provider(ChartProvider):
    name = SOURCE
    label = "AIP Equador (DGAC / IFIS3)"
    derive_runway = False

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url", DEFAULT_INDEX_URL)).rstrip("/") + "/"
        self.download_url = str(
            self.config.get("download_url", DEFAULT_DOWNLOAD_URL)
        ).rstrip("/") + "/"
        self.restrict_to = [
            str(p).upper() for p in self.config.get("restrict_to", DEFAULT_PREFIXES)
        ]
        raw_cache = self.config.get("cache_dir")
        self.cache_dir = Path(raw_cache) if raw_cache else DEFAULT_CACHE_DIR
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self._pages: Dict[str, tuple] = {}

    def supports(self, icao: str) -> bool:
        icao = (icao or "").strip().upper()
        return not self.restrict_to or any(
            icao.startswith(prefix) for prefix in self.restrict_to
        )

    async def _ad_page(self, client: httpx.AsyncClient, icao: str) -> str:
        cached = self._pages.get(icao)
        if cached and time.monotonic() - cached[0] < self.cache_seconds:
            return cached[1]
        url = f"{self.index_url}AD%202%20{icao}"
        try:
            response = await client.get(url, timeout=60)
        except httpx.HTTPError:
            return cached[1] if cached else ""
        if response.status_code != 200:
            return cached[1] if cached else ""
        page = response.text or ""
        self._pages[icao] = (time.monotonic(), page)
        return page

    def _charts_for(self, icao: str, entries: List[dict]) -> List[Chart]:
        folder = self.cache_dir / icao
        result: List[Chart] = []
        for item in entries:
            target = folder / f"{item['id']}.pdf"
            if not target.is_file() or target.stat().st_size == 0:
                continue
            result.append(
                Chart(
                    id=f"{SOURCE}-{icao}-{item['id']}",
                    name=item["name"],
                    type=item["type"],
                    url=f"/charts/{SOURCE}/{icao}/{target.name}",
                    source=SOURCE,
                    runway=item["runway"],
                )
            )
        return result

    async def _cache_chart(
        self, client: httpx.AsyncClient, icao: str, item: dict
    ) -> bool:
        folder = self.cache_dir / icao
        target = folder / f"{item['id']}.pdf"
        if target.is_file() and target.stat().st_size > 0:
            return True
        try:
            response = await client.get(item["url"], timeout=60)
        except httpx.HTTPError:
            return False
        if response.status_code != 200:
            return False
        body = response.content
        if not body.startswith(b"\xff\xd8"):
            return False
        try:
            pdf = await asyncio.to_thread(image_to_pdf, body)
        except Exception:
            return False
        if not pdf or not pdf.startswith(b"%PDF"):
            return False
        folder.mkdir(parents=True, exist_ok=True)
        temp = target.with_suffix(".pdf.part")
        await asyncio.to_thread(temp.write_bytes, pdf)
        temp.replace(target)
        return True

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").strip().upper()
        if not self.supports(icao):
            return []
        page = await self._ad_page(client, icao)
        if not page:
            return []
        entries = parse_ad_page(page, icao, self.download_url)
        if not entries:
            return []
        for item in entries:
            await self._cache_chart(client, icao, item)
        return await asyncio.to_thread(self._charts_for, icao, entries)


parse = parse_ad_page
