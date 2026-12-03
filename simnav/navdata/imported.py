"""Importação manual da base de navegação do usuário.

O SimNav não baixa, não embute e não redistribui bases licenciadas. Esta
camada apenas grava, no próprio dispositivo, os arquivos que o usuário
selecionou, detecta o ciclo AIRAC e avisa quando a base local vence.

Os arquivos reconhecidos são os mesmos que o X-Plane usa em ``Custom Data``::

    earth_nav.dat
    earth_fix.dat
    earth_awy.dat
    apt.dat
    CIFP/<ICAO>.dat

Também é aceito um ``.zip`` com esses arquivos (inclusive dentro de
``Custom Data`` ou ``Earth nav data``). Nada é enviado para servidores do
SimNav; a gravação é local.
"""
from __future__ import annotations

import io
import json
import math
import os
import re
import shutil
import time
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

# Mesmo marco usado pela interface (AIRAC 2601, vigente em 22/01/2026).
AIRAC_ANCHOR = datetime(2026, 1, 22, tzinfo=timezone.utc)
AIRAC_DAYS = 28
CORE_FILES = ("earth_nav.dat", "earth_fix.dat", "earth_awy.dat", "apt.dat")
CIFP_NAME_RE = re.compile(r"^[A-Za-z0-9]{3,4}\.dat$")
METADATA_NAME = "imported.json"
MAX_IMPORT_BYTES = 512 * 1024 * 1024
_CYCLE_RE = re.compile(r"data cycle\s+(\d{4})", re.IGNORECASE)


def _utcnow(now=None):
    if isinstance(now, datetime):
        return now.astimezone(timezone.utc)
    if isinstance(now, (int, float)):
        return datetime.fromtimestamp(float(now), timezone.utc)
    return datetime.now(timezone.utc)


def _iso(ts):
    if not ts:
        return ""
    return datetime.fromtimestamp(float(ts), timezone.utc).isoformat().replace("+00:00", "Z")


def _timestamp(value):
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        ).timestamp()
    except (TypeError, ValueError):
        return None


def _as_cycle(value):
    match = re.fullmatch(r"(\d{2})(\d{2})", str(value or "").strip())
    if not match:
        return ""
    year, order = int(match.group(1)), int(match.group(2))
    if order < 1 or order > 13:
        return ""
    return f"{year:02d}{order:02d}"


def current_cycle(now=None):
    """Ciclo AIRAC vigente na data, no mesmo cálculo da interface."""
    moment = _utcnow(now)
    days = (moment.date() - AIRAC_ANCHOR.date()).days
    index = max(0, days // AIRAC_DAYS)
    start = AIRAC_ANCHOR + timedelta(days=index * AIRAC_DAYS)
    order = (start.date() - date(start.year, 1, 1)).days // AIRAC_DAYS + 1
    return f"{start.year % 100:02d}{order:02d}"


def cycle_start(cycle):
    cycle = _as_cycle(cycle)
    if not cycle:
        return None
    year = 2000 + int(cycle[:2])
    order = int(cycle[2:])
    index = (year - 2026) * 13 + (order - 1)
    return AIRAC_ANCHOR + timedelta(days=index * AIRAC_DAYS)


def cycle_end(cycle):
    start = cycle_start(cycle)
    return start + timedelta(days=AIRAC_DAYS) if start else None


def _expiry_for(cycle, imported_ts):
    end = cycle_end(cycle)
    if end is not None:
        return end.timestamp()
    return float(imported_ts) + AIRAC_DAYS * 86400


def detect_cycle_text(text):
    match = _CYCLE_RE.search((text or "")[:4096])
    return match.group(1) if match else ""


def detect_cycle_file(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            return detect_cycle_text(handle.read(4096))
    except OSError:
        return ""


def _normalize_entry(name):
    """Aceita somente os arquivos de navegação conhecidos, sem path traversal."""
    raw = str(name or "").replace("\\", "/").strip()
    if not raw or raw.startswith("/") or re.match(r"^[A-Za-z]:", raw):
        return None
    parts = [part for part in raw.split("/") if part not in ("", ".")]
    if not parts or ".." in parts:
        return None
    base = parts[-1]
    lower = base.lower()
    if lower in CORE_FILES:
        return "apt.dat" if lower == "apt.dat" else lower
    if len(parts) >= 2 and parts[-2].lower() == "cifp" and CIFP_NAME_RE.match(base):
        return "CIFP/" + Path(base).stem.upper() + ".dat"
    return None


def _iter_uploads(uploads):
    """Entrega (nome normalizado, bytes) de arquivos soltos ou de um .zip."""
    total = 0
    for name, data in uploads:
        if not data:
            continue
        if str(name or "").lower().endswith(".zip"):
            try:
                archive = zipfile.ZipFile(io.BytesIO(data))
            except zipfile.BadZipFile as exc:
                raise ValueError("O arquivo .zip não é válido.") from exc
            with archive:
                for info in archive.infolist():
                    if info.is_dir():
                        continue
                    normalized = _normalize_entry(info.filename)
                    if not normalized:
                        continue
                    total += info.file_size
                    if total > MAX_IMPORT_BYTES:
                        raise ValueError("A base de navegação é grande demais para importar.")
                    yield normalized, archive.read(info)
            continue
        normalized = _normalize_entry(name)
        if not normalized:
            continue
        total += len(data)
        if total > MAX_IMPORT_BYTES:
            raise ValueError("A base de navegação é grande demais para importar.")
        yield normalized, data


def _read_meta(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _detect_cycle_from_dir(base):
    for name in ("earth_nav.dat", "earth_fix.dat", "earth_awy.dat"):
        cycle = detect_cycle_file(base / name)
        if cycle:
            return cycle
    return ""


def _message_for(expired, cycle, current, days_left):
    if not expired:
        if days_left is not None and days_left <= 3:
            return (
                f"Base local vence em {days_left} dia(s) (AIRAC {cycle}). "
                f"Conecte-se ao servidor da rede ou importe uma base atualizada."
            )
        return ""
    shown = cycle or "--"
    now = current or current_cycle()
    return (
        f"Base local vencida (AIRAC {shown}). O ciclo vigente é {now}. "
        "Conecte-se ao servidor da rede ou importe uma base atualizada."
    )


def imported_state(base_dir, now=None):
    """Estado da base importada, sem inventar ciclo ou validade."""
    base = Path(base_dir)
    moment = _utcnow(now)
    moment_ts = moment.timestamp()
    meta = _read_meta(base / METADATA_NAME)
    present = any((base / name).is_file() for name in CORE_FILES)
    if not present:
        return {
            "present": False,
            "base_dir": str(base),
            "cycle": "",
            "current_cycle": current_cycle(moment_ts),
            "imported_at": "",
            "imported_ts": None,
            "expires_at": "",
            "expires_ts": None,
            "days_left": None,
            "expired": False,
            "files": [],
            "size_bytes": 0,
            "provider": str(meta.get("provider") or "user"),
            "message": "",
        }

    cycle = _as_cycle(meta.get("cycle")) or _detect_cycle_from_dir(base)
    imported_ts = _timestamp(meta.get("imported_at"))
    if imported_ts is None:
        try:
            imported_ts = (base / METADATA_NAME).stat().st_mtime
        except OSError:
            imported_ts = moment_ts
    expires_ts = _timestamp(meta.get("expires_at"))
    if expires_ts is None:
        expires_ts = _expiry_for(cycle, imported_ts)

    current = current_cycle(moment_ts)
    expired = bool(expires_ts and moment_ts > expires_ts)
    if cycle and current and cycle < current:
        expired = True
    days_left = max(0, int(math.ceil((expires_ts - moment_ts) / 86400.0))) if expires_ts else None

    files = sorted(
        str(path.relative_to(base)).replace("\\", "/")
        for path in base.rglob("*")
        if path.is_file() and path.name != METADATA_NAME
    )
    size_bytes = 0
    for name in files:
        try:
            size_bytes += (base / name).stat().st_size
        except OSError:
            pass
    return {
        "present": True,
        "base_dir": str(base),
        "cycle": cycle,
        "current_cycle": current,
        "imported_at": _iso(imported_ts),
        "imported_ts": imported_ts,
        "expires_at": _iso(expires_ts),
        "expires_ts": expires_ts,
        "days_left": days_left,
        "expired": expired,
        "files": files,
        "size_bytes": size_bytes,
        "provider": str(meta.get("provider") or "user"),
        "message": _message_for(expired, cycle, current, days_left),
    }


def import_navdata(base_dir, uploads, now=None):
    """Grava a base selecionada pelo usuário e devolve o estado resultante.

    ``uploads`` é uma lista de ``(nome, bytes)``. O diretório é trocado de
    forma atômica: uma importação inválida não destrói a base anterior.
    """
    base = Path(base_dir)
    collected = {}
    for name, data in _iter_uploads(uploads):
        collected[name] = data
    if not any(name in collected for name in CORE_FILES):
        raise ValueError(
            "Nenhum arquivo de navegação reconhecido. Selecione earth_nav.dat, "
            "earth_fix.dat, earth_awy.dat, apt.dat ou um .zip com eles."
        )

    cycle = ""
    for name in ("earth_nav.dat", "earth_fix.dat", "earth_awy.dat"):
        if name in collected:
            cycle = detect_cycle_text(collected[name].decode("utf-8", errors="replace"))
            if cycle:
                break

    imported_ts = _utcnow(now).timestamp()
    expires_ts = _expiry_for(cycle, imported_ts)
    base.parent.mkdir(parents=True, exist_ok=True)
    staging = base.parent / f".{base.name}.import-{os.getpid()}-{int(time.time() * 1000)}"
    if staging.exists():
        shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir(parents=True, exist_ok=True)
    try:
        for name, data in collected.items():
            destination = staging / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
        meta = {
            "cycle": cycle,
            "imported_at": imported_ts,
            "expires_at": expires_ts,
            "provider": "user",
            "source": "manual",
            "files": sorted(collected),
        }
        (staging / METADATA_NAME).write_text(
            json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        if base.exists():
            shutil.rmtree(base)
        staging.rename(base)
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    return imported_state(base, now=imported_ts)


def clear_imported(base_dir):
    base = Path(base_dir)
    if base.exists():
        shutil.rmtree(base)
    return imported_state(base)


def import_dir_for(nav_section):
    return Path((nav_section or {}).get("import_dir") or "navdata/imported")
