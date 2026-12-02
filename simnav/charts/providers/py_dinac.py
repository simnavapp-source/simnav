"""DINAC Paraguay AIP chart provider.

The Paraguayan AIS publishes the whole AIP as one public RAR bundle.  The
official AIP page (``rapy.dinac.gov.py``) links the current amendment, e.g.::

    <a href="/v3/../downloads/AMDT_AIRAC_02_2026.rar">AIP PARAGUAY</a>

Inside the bundle, ``PARTE AERODROMOS AD/AD 2.N_<ICAO>.pdf.pdf`` holds every
AD 2 chart of one aerodrome.  Each of those PDFs starts with an index page
("CARTAS RELATIVAS AL AERÓDROMO") listing chart names and their ``AD 2.1-N``
IDs, followed by the chart sheets.

This provider discovers the current bundle from the public page, caches it
locally, extracts only the requested aerodrome PDF and exposes one entry per
indexed chart.  Pages are served through the local ``/api/charts/py_dinac``
endpoint, which extracts the exact sheet with ``pypdf``; no proxy allow-list
entry or credentials are needed.  Extraction uses any available RAR tool
(7-Zip, unrar or bsdtar); once cached, the charts keep working offline.
"""

import asyncio
import html
import json
import os
import re
import shutil
import subprocess
import time
import unicodedata
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import quote, urljoin

import httpx

from ..base import Chart, ChartProvider, extract_runway

SOURCE = "py_dinac"
DEFAULT_INDEX_URL = "https://rapy.dinac.gov.py/v3/index.php/ais/aip-paraguay"
DEFAULT_CACHE_DIR = Path(__file__).resolve().parents[2] / "static" / "charts" / SOURCE
DEFAULT_PREFIXES = ["SG"]

RAR_LINK_RE = re.compile(
    r"""href\s*=\s*["']([^"']+\.rar(?:\?[^"']*)?)["']""", re.IGNORECASE
)
AD_FILE_RE = re.compile(r"AD\s*2\.\d+_([A-Z]{4})\.pdf(?:\.pdf)?$", re.IGNORECASE)
CHART_ID_RE = re.compile(r"AD\s*2\.\s*(\d+)\s*-\s*(\d+(?:\.\d+)?)", re.IGNORECASE)
# pypdf sometimes splits the word ("CAR TAS RELATIVAS") in these scanned AIPs.
INDEX_MARK_RE = re.compile(r"CAR\s*TAS\s+RELATIVAS", re.IGNORECASE)
ICAO_RE = re.compile(r"^[A-Z]{4}$")
RAR_SIGNATURES = (b"Rar!\x1a\x07\x01\x00", b"Rar!\x1a\x07\x00")


def _clean(text: str) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", "", text or ""))
    return " ".join(text.split())


def _fold(text: str) -> str:
    """ASCII-fold Spanish labels for reliable keyword matching."""
    normalized = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in normalized if not unicodedata.combining(c)).upper()


def parse_index_url(page: str, base: str = DEFAULT_INDEX_URL) -> str:
    """Return the absolute URL of the current AIP RAR bundle."""
    for match in RAR_LINK_RE.finditer(page or ""):
        href = html.unescape(match.group(1)).strip()
        if href.lower().endswith(".rar"):
            resolved = urljoin(base, href)
            # The public AIP mirror uses the `rapy` hostname, but the download
            # directory is served by `www.dinac.gov.py`.
            return re.sub(
                r"^(https?://)rapy\.dinac\.gov\.py",
                r"\1www.dinac.gov.py",
                resolved,
                count=1,
            )
    return ""


def airac_label(url: str) -> str:
    """Read the AMDT/AIRAC label from the bundle filename."""
    name = (url or "").rsplit("/", 1)[-1].split("?", 1)[0]
    match = re.search(r"AMDT[_\s-]*AIRAC[_\s-]*(\d+)[_\s-]*(\d{4})", name, re.I)
    if match:
        return f"AMDT AIRAC {int(match.group(1)):02d}/{match.group(2)}"
    return Path(name).stem or ""


def classify_chart(name: str) -> str:
    """Map the Spanish AD 2 index description to a SimNav chart type."""
    text = _fold(name)
    if "PLANO DE AERODROMO" in re.sub(r"\s+", " ", text):
        return "ADC"
    if "ESTACIONAMIENTO" in text or "ATRAQUE" in text:
        return "PDC"
    if "APROXIMACION POR INSTRUMENTOS" in text:
        return "IAC"
    if "APROXIMACION VISUAL" in text or "(VAC)" in text:
        return "VAC"
    if "SALIDA NORMALIZADA" in text or re.search(r"\bSID\b", text):
        return "SID"
    if "LLEGADA NORMALIZADA" in text or re.search(r"\bSTAR\b", text):
        return "STAR"
    if "OBSTACULOS" in text:
        return "AOC"
    if "AREA" in text or "TMA" in text:
        return "AOC"
    return "OTHER"


def parse_chart_index(text: str) -> List[dict]:
    """Parse the AD 2 chart index page into ordered chart descriptors."""
    entries: List[dict] = []
    seen = set()
    for raw_line in (text or "").splitlines():
        line = _clean(raw_line)
        if not line or INDEX_MARK_RE.search(line):
            continue
        matches = list(CHART_ID_RE.finditer(line))
        if not matches:
            continue
        match = matches[-1]
        section, chart_id = match.group(1), match.group(2)
        label = f"AD 2.{section}-{chart_id}"
        description = line[: match.start()].strip(" -\u2013\u2014")
        description = re.sub(
            r"^(?:[A-Z]{4}\s+)?AD\s*2\.\s*\d+\s*-\s*\d+(?:\.\d+)?\s*",
            "",
            description,
            flags=re.IGNORECASE,
        ).strip()
        folded = _fold(description)
        if (
            not description
            or "DINAC" in folded
            or "AIS PARAGUAY" in folded
            or folded.startswith("AIP")
            or folded.startswith("AMDT")
            or re.fullmatch(r"[A-Z]{4}", folded)
            or chart_id in seen
        ):
            continue
        seen.add(chart_id)
        entries.append(
            {
                "id": chart_id,
                "name": f"{label} {description}",
                "type": classify_chart(description),
                "runway": extract_runway(description),
            }
        )
    return entries


def assign_pages(texts: List[str], entries: List[dict], index_page: int) -> Dict[str, int]:
    """Best-effort page for each chart ID from index order + in-page IDs.

    Text sheets carry their ``AD 2.1-N`` label; graphic-only sheets do not.
    Known labels anchor the ordering and the gaps are filled following the
    official index order.
    """
    total = len(texts)
    if not entries or total == 0:
        return {}
    ids = [entry["id"] for entry in entries]
    position = {chart_id: i for i, chart_id in enumerate(ids)}
    anchors: Dict[str, int] = {}
    for page in range(index_page + 1, total + 1):
        text = texts[page - 1] or ""
        if len(text) < 20:
            continue
        for match in CHART_ID_RE.finditer(text):
            chart_id = match.group(2)
            if chart_id in position and chart_id not in anchors:
                anchors[chart_id] = page

    pages: Dict[str, int] = {}
    ordered = sorted((page, position[chart_id]) for chart_id, page in anchors.items())
    limits = [(index_page, -1)] + ordered + [(total + 1, len(ids))]
    for (start_page, start_pos), (end_page, end_pos) in zip(limits, limits[1:]):
        between = ids[start_pos + 1 : end_pos]
        slots = max(0, end_page - start_page - 1)
        for offset, chart_id in enumerate(between):
            page = start_page + 1 + offset if offset < slots else end_page
            pages[chart_id] = max(1, min(total, page))
    for chart_id, page in anchors.items():
        pages.setdefault(chart_id, page)
    if index_page and index_page + 1 <= total:
        # The first sheet follows the index directly; its label often appears
        # only on the next text page, so prefer the earlier sheet page.
        pages[ids[0]] = index_page + 1
    for chart_id in ids:
        if chart_id not in pages:
            pages[chart_id] = min(total, index_page + 1 + position[chart_id])
    return pages


def parse_pdf(path: Path) -> dict:
    """Read one AD 2 PDF and return its indexed charts and page mapping."""
    from pypdf import PdfReader

    icao_match = AD_FILE_RE.search(path.name)
    icao = icao_match.group(1).upper() if icao_match else "AD2"
    reader = PdfReader(str(path))
    texts = [(page.extract_text() or "") for page in reader.pages]
    index_page = 0
    entries: List[dict] = []
    for i, text in enumerate(texts, 1):
        if INDEX_MARK_RE.search(text):
            found = parse_chart_index(text)
            if not index_page or len(found) > len(entries):
                index_page, entries = i, found
            if len(found) >= 3:
                break
    if len(entries) < 3:
        # Some small aerodromes publish the index as vector artwork; pypdf then
        # sees only one or two labels.  Fall back to one entry per chart sheet.
        entries = [
            {
                "id": f"p{page}",
                "name": f"{icao} AD 2 carta (pág. {page}/{len(texts)})",
                "type": "OTHER",
                "runway": "",
            }
            for page in range(index_page + 1, len(texts) + 1)
        ]
        if not entries:
            return {"pages": len(texts), "charts": []}
    pages = assign_pages(texts, entries, index_page)
    charts = []
    for entry in entries:
        page = pages.get(entry["id"], 1)
        charts.append(
            {
                **entry,
                "page": max(1, min(page, len(texts))),
                "name": (
                    entry["name"]
                    if "pág." in entry["name"]
                    else f"{entry['name']} (pág. {page}/{len(texts)})"
                ),
            }
        )
    return {"pages": len(texts), "charts": charts}


class _RarTool:
    def __init__(self, exe: str, kind: str):
        self.exe = exe
        self.kind = kind

    def list(self, archive: Path) -> List[str]:
        if self.kind == "7z":
            args = ["l", "-ba", str(archive)]
        elif self.kind == "bsdtar":
            args = ["-tf", str(archive)]
        else:
            args = ["lb", str(archive)]
        result = subprocess.run(
            [self.exe, *args], capture_output=True, text=True, timeout=300
        )
        if result.returncode != 0:
            return []
        names = []
        for line in result.stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            if self.kind == "7z":
                # `7z l -ba` still prints date/attrs/size columns in some builds.
                match = re.match(
                    r"^\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\s+\S+\s+\d+\s+\d+\s+(.+)$",
                    line,
                )
                if match:
                    line = match.group(1)
            names.append(line)
        return names

    def extract(self, archive: Path, members: List[str], dest: Path) -> bool:
        ok = True
        for member in members:
            if self.kind == "7z":
                args = ["e", str(archive), member, f"-o{dest}", "-y"]
            elif self.kind == "bsdtar":
                args = ["-xf", str(archive), "-C", str(dest), member]
            else:
                args = ["e", "-o+", str(archive), member, str(dest)]
            result = subprocess.run(
                [self.exe, *args], capture_output=True, text=True, timeout=300
            )
            ok = ok and result.returncode == 0
        return ok


def find_rar_tool(configured: str = "") -> Optional[_RarTool]:
    """Locate a RAR-capable extractor without shell invocation."""
    candidates: List[Tuple[str, str]] = []
    if configured:
        candidates.append((configured, "7z"))
    for exe in ("7z", "7za", "7zr", "unrar", "bsdtar"):
        found = shutil.which(exe)
        if found:
            kind = "bsdtar" if exe == "bsdtar" else ("unrar" if exe == "unrar" else "7z")
            candidates.append((found, kind))
    for path in (
        r"C:\Program Files\7-Zip\7z.exe",
        r"C:\Program Files (x86)\7-Zip\7z.exe",
        "/usr/bin/bsdtar",
        "/usr/local/bin/bsdtar",
    ):
        if Path(path).is_file():
            kind = "bsdtar" if "bsdtar" in path else "7z"
            candidates.append((path, kind))
    for exe, kind in candidates:
        if Path(exe).is_file():
            return _RarTool(exe, kind)
    return None


class PyDinacProvider(ChartProvider):
    name = SOURCE
    label = "DINAC Paraguay (AIP / AIS)"

    # Names carry the runway in the official AD 2 index.
    derive_runway = True

    def __init__(self, config=None):
        super().__init__(config)
        self.index_url = str(self.config.get("index_url", DEFAULT_INDEX_URL)).strip()
        raw_cache = self.config.get("cache_dir")
        self.cache_dir = Path(raw_cache) if raw_cache else DEFAULT_CACHE_DIR
        self.restrict_to = [
            str(p).upper() for p in self.config.get("restrict_to", DEFAULT_PREFIXES)
        ]
        self.cache_seconds = float(self.config.get("cache_seconds", 21600))
        self.refresh_days = float(self.config.get("refresh_days", 7))
        self.extractor = str(self.config.get("extractor", "") or os.environ.get("SIMNAV_RAR_TOOL", ""))
        self._index_url = ""
        self._index_fetched = 0.0
        self._lock = asyncio.Lock()

    def available(self) -> bool:
        return self.enabled and bool(self.index_url)

    def supports(self, icao: str) -> bool:
        icao = (icao or "").strip().upper()
        if not self.restrict_to:
            return True
        return any(icao.startswith(prefix) for prefix in self.restrict_to)

    @property
    def bundle_path(self) -> Path:
        return self.cache_dir / "bundle.rar"

    def _meta_path(self) -> Path:
        return self.cache_dir / "bundle.json"

    def _meta(self) -> dict:
        try:
            return json.loads(self._meta_path().read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def pdf_path(self, icao: str, filename: str) -> Optional[Path]:
        if not ICAO_RE.match(icao or ""):
            return None
        name = Path(filename or "").name
        if name != filename or not name.lower().endswith(".pdf"):
            return None
        path = self.cache_dir / icao / name
        return path if path.is_file() and path.stat().st_size > 0 else None

    async def _bundle_url(self, client: httpx.AsyncClient) -> str:
        now = time.monotonic()
        if self._index_url and (now - self._index_fetched) < self.cache_seconds:
            return self._index_url
        try:
            response = await client.get(self.index_url, timeout=30)
        except httpx.HTTPError:
            return self._index_url
        if response.status_code != 200:
            return self._index_url
        found = parse_index_url(response.text, str(response.url))
        if found:
            self._index_url = found
            self._index_fetched = now
        return self._index_url

    async def _refresh(self, client: httpx.AsyncClient, url: str) -> dict:
        async with self._lock:
            meta = self._meta()
            if meta.get("url") == url:
                return meta
            tool = find_rar_tool(self.extractor)
            if tool is None:
                return meta
            try:
                response = await client.get(url, timeout=180)
            except httpx.HTTPError:
                return meta
            if response.status_code != 200:
                return meta
            body = response.content
            if not any(body.startswith(sig) for sig in RAR_SIGNATURES):
                return meta
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            temp = self.cache_dir / "bundle.rar.part"
            await asyncio.to_thread(temp.write_bytes, body)
            members = await asyncio.to_thread(tool.list, temp)
            pdfs = []
            for member in members:
                match = AD_FILE_RE.search(member.replace("/", "\\"))
                if match:
                    pdfs.append((match.group(1).upper(), member))
            if not pdfs:
                temp.unlink(missing_ok=True)
                return meta
            extracted = True
            for icao in sorted({icao for icao, _ in pdfs}):
                folder = self.cache_dir / icao
                folder.mkdir(parents=True, exist_ok=True)
                targets = [member for member_icao, member in pdfs if member_icao == icao]
                ok = await asyncio.to_thread(tool.extract, temp, targets, folder)
                present = all(
                    (folder / member.replace("\\", "/").rsplit("/", 1)[-1]).is_file()
                    for member in targets
                )
                extracted = extracted and ok and present
            if not extracted:
                temp.unlink(missing_ok=True)
                return meta
            temp.replace(self.bundle_path)
            files = {}
            for icao, member in pdfs:
                filename = member.replace("\\", "/").rsplit("/", 1)[-1]
                files[icao] = filename
            updated = {
                "url": url,
                "airac": airac_label(url),
                "downloaded_at": time.time(),
                "files": files,
            }
            await asyncio.to_thread(
                self._meta_path().write_text,
                json.dumps(updated, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            return updated

    def _charts_for(self, icao: str, filename: str) -> List[Chart]:
        pdf = self.pdf_path(icao, filename)
        if pdf is None:
            return []
        index_path = self.cache_dir / icao / "index.json"
        try:
            cached = json.loads(index_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cached = {}
        stamp = f"{pdf.stat().st_size}:{int(pdf.stat().st_mtime)}"
        charts = cached.get("charts") if cached.get("stamp") == stamp else None
        if charts is None:
            parsed = parse_pdf(pdf)
            charts = parsed.get("charts", [])
            payload = {"stamp": stamp, "pages": parsed.get("pages", 0), "charts": charts}
            index_path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        result: List[Chart] = []
        for entry in charts:
            page = int(entry.get("page", 1))
            url = (
                f"/api/charts/py_dinac?icao={icao}"
                f"&file={quote(filename)}&page={page}"
            )
            result.append(
                Chart(
                    id=f"py_dinac-{icao}-{entry['id']}-p{page}",
                    name=entry["name"],
                    type=entry.get("type") or "OTHER",
                    url=url,
                    source=SOURCE,
                    runway=entry.get("runway") or "",
                )
            )
        return result

    async def fetch(self, client: httpx.AsyncClient, icao: str) -> List[Chart]:
        icao = (icao or "").strip().upper()
        if not self.supports(icao):
            return []
        url = await self._bundle_url(client)
        meta = self._meta()
        stale = True
        if meta.get("url") == url and url:
            stale = (time.time() - float(meta.get("downloaded_at", 0))) > (
                self.refresh_days * 86400
            )
        if url and stale:
            refreshed = await self._refresh(client, url)
            if refreshed.get("files"):
                meta = refreshed
        filename = (meta.get("files") or {}).get(icao)
        if not filename:
            return []
        return await asyncio.to_thread(self._charts_for, icao, filename)


parse = parse_index_url
