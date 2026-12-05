"""Verificação de atualizações do SimNav.

O app não baixa nem instala nada sozinho: ele lê um manifesto JSON publicado
em qualquer servidor estático (GitHub Releases, Cloudflare R2, Backblaze B2,
S3...) e avisa o piloto quando há versão nova. O download é feito pelo link
informado no manifesto, que pode ser um instalador Windows ou um APK Android.

Formato do manifesto (``latest.json``)::

    {
      "version": "0.2.0",
      "published_at": "2026-12-10T12:00:00Z",
      "notes": "Correções e melhorias.",
      "platforms": {
        "windows": {
          "url": "https://.../SimNav-Setup-0.2.0.exe",
          "sha256": "...",
          "size": 12345678
        },
        "android": {"url": "https://.../SimNav-0.2.0.apk", "sha256": "..."}
      }
    }

O manifesto também pode trazer ``url``/``sha256`` no nível principal para
instalações de uma plataforma só.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.request
from typing import Any, Dict, Optional

from . import __version__

MANIFEST_TIMEOUT_S = 10
CACHE_SECONDS = 300
_UA = "SimNav-Updater/1.0"

_cache: Dict[str, Any] = {"url": None, "at": 0.0, "payload": None}


def platform_key() -> str:
    """Chave de plataforma usada no manifesto."""
    if sys.platform.startswith("win"):
        return "windows"
    if sys.platform.startswith("linux"):
        return "linux"
    if sys.platform.startswith("darwin"):
        return "macos"
    return sys.platform


def is_frozen() -> bool:
    """True quando o app roda empacotado (PyInstaller/executável)."""
    return bool(getattr(sys, "frozen", False))


def _parse_version(text: str):
    """Converte 'v0.2.1-beta' em (0, 2, 1). Ignora sufixos não numéricos."""
    if not text:
        return (0,)
    match = re.search(r"\d+(?:\.\d+)*", str(text))
    if not match:
        return (0,)
    return tuple(int(part) for part in match.group(0).split("."))


def is_newer(latest: str, current: str = __version__) -> bool:
    """Compara versões numericamente: 0.10.0 é maior que 0.9.0."""
    a, b = _parse_version(latest), _parse_version(current)
    length = max(len(a), len(b))
    a += (0,) * (length - len(a))
    b += (0,) * (length - len(b))
    return a > b


def version_info() -> Dict[str, Any]:
    return {
        "version": __version__,
        "platform": platform_key(),
        "frozen": is_frozen(),
        "python": sys.version.split()[0],
    }


def _manifest_url(config: Optional[Dict[str, Any]] = None) -> str:
    env = os.environ.get("SIMNAV_UPDATE_MANIFEST_URL", "").strip()
    if env:
        return env
    cfg = (config or {}).get("updates") or {}
    return str(cfg.get("manifest_url") or "").strip()


def _download_manifest(url: str) -> Dict[str, Any]:
    now = time.time()
    if (
        _cache.get("url") == url
        and _cache.get("payload") is not None
        and now - float(_cache.get("at") or 0) < CACHE_SECONDS
    ):
        return _cache["payload"]
    request = urllib.request.Request(url, headers={"User-Agent": _UA})
    with urllib.request.urlopen(request, timeout=MANIFEST_TIMEOUT_S) as response:
        raw = response.read(512 * 1024)
    payload = json.loads(raw.decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("manifesto inválido")
    _cache.update({"url": url, "at": now, "payload": payload})
    return payload


def _platform_asset(payload: Dict[str, Any], key: str) -> Dict[str, Any]:
    platforms = payload.get("platforms")
    if isinstance(platforms, dict):
        asset = platforms.get(key)
        if isinstance(asset, dict):
            return asset
    return {}


def check_update(
    config: Optional[Dict[str, Any]] = None,
    *,
    force: bool = False,
) -> Dict[str, Any]:
    """Lê o manifesto e devolve o estado da atualização.

    Nunca levanta exceção: erros de rede viram ``error`` no retorno, para a
    tela de Configurações apenas mostrar um aviso.
    """
    current = __version__
    url = _manifest_url(config)
    result: Dict[str, Any] = {
        "configured": bool(url),
        "current": current,
        "platform": platform_key(),
        "latest": None,
        "update_available": False,
        "notes": "",
        "published_at": None,
        "download_url": None,
        "sha256": None,
        "size": None,
        "error": None,
    }
    if not url:
        return result
    if force:
        _cache["at"] = 0.0
    try:
        payload = _download_manifest(url)
    except Exception as exc:  # noqa: BLE001 - a tela mostra o aviso
        result["error"] = f"Não foi possível verificar agora ({exc})."
        return result

    latest = str(payload.get("version") or "").strip()
    asset = _platform_asset(payload, result["platform"])
    result.update(
        {
            "latest": latest or None,
            "notes": str(payload.get("notes") or "").strip(),
            "published_at": payload.get("published_at"),
            "download_url": asset.get("url") or payload.get("url"),
            "sha256": asset.get("sha256") or payload.get("sha256"),
            "size": asset.get("size") or payload.get("size"),
            "update_available": bool(latest) and is_newer(latest, current),
        }
    )
    return result


__all__ = [
    "check_update",
    "is_newer",
    "platform_key",
    "version_info",
]
