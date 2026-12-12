"""Verificação e leitura do manifesto de atualizações do SimNav.

O manifesto é um JSON publicado no GitHub Releases (ou em qualquer servidor
estático). O formato novo (schema 2) é::

    {
      "schema": 2,
      "version": "0.2.0",
      "channel": "stable",
      "published_at": "2026-12-20T12:00:00Z",
      "notes": "Correções e melhorias.",
      "min_version": "0.1.0",
      "platforms": {
        "windows-x64": {
          "package": {
            "url": "https://.../SimNav-0.2.0-win64.zip",
            "sha256": "<hex>",
            "size": 12345678,
            "format": "zip",
            "mode": "python",
            "entry": "run.py"
          }
        }
      },
      "signature": {"alg": "ed25519", "key_id": "simnav-2026", "value": "<base64>"}
    }

O formato antigo (``version`` + ``platforms.windows.url``) continua aceito para
os testes e para um manifesto simples de uma plataforma só.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import sys
import time
import urllib.request
from typing import Any, Dict, Optional

from . import __version__

MANIFEST_TIMEOUT_S = 10
MANIFEST_MAX_BYTES = 512 * 1024
CACHE_SECONDS = 300
_UA = "SimNav-Updater/2.0"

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


def platform_keys() -> list:
    """Chaves aceitas no manifesto, da mais específica para a mais genérica."""
    key = platform_key()
    if key == "windows":
        return ["windows-x64", "windows"] if sys.maxsize > 2**32 else ["windows-x86", "windows"]
    if key == "linux":
        return ["linux-x64", "linux"] if sys.maxsize > 2**32 else ["linux-arm64", "linux"]
    return [key]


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
        raw = response.read(MANIFEST_MAX_BYTES)
    payload = json.loads(raw.decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("manifesto inválido")
    _cache.update({"url": url, "at": now, "payload": payload})
    return payload


def fetch_manifest(
    config: Optional[Dict[str, Any]] = None,
    *,
    force: bool = False,
) -> Dict[str, Any]:
    """Baixa (com cache curto) o manifesto configurado.

    Diferente de :func:`check_update`, levanta exceção em caso de erro, para o
    updater poder abortar a instalação com uma mensagem clara.
    """
    url = _manifest_url(config)
    if not url:
        raise ValueError("servidor de atualizações não configurado")
    if force:
        _cache["at"] = 0.0
    return _download_manifest(url)


def _asset_for(payload: Dict[str, Any], key: str) -> Dict[str, Any]:
    platforms = payload.get("platforms")
    if not isinstance(platforms, dict):
        return {}
    asset = platforms.get(key)
    return asset if isinstance(asset, dict) else {}


def resolve_asset(
    payload: Dict[str, Any],
    platform: Optional[str] = None,
) -> Dict[str, Any]:
    """Resolve o pacote da plataforma atual.

    Aceita ``platforms.<chave>.package`` (schema 2) e os campos no nível da
    plataforma (``url``/``sha256``/``size``), usados pelo formato antigo.
    """
    asset = {}
    if platform:
        asset = _asset_for(payload, platform)
    if not asset:
        for key in platform_keys():
            asset = _asset_for(payload, key)
            if asset:
                break
    package = asset.get("package") if isinstance(asset.get("package"), dict) else asset
    if not package:
        package = payload
    default_mode = "frozen" if is_frozen() else "python"
    default_entry = "SimNavApp.exe" if is_frozen() else "run.py"
    return {
        "url": package.get("url") or payload.get("url"),
        "sha256": package.get("sha256") or payload.get("sha256"),
        "size": package.get("size") or payload.get("size"),
        "format": str(package.get("format") or "zip").lower(),
        "mode": str(package.get("mode") or default_mode),
        "entry": str(package.get("entry") or default_entry),
    }


def resolve_incremental(
    payload: Dict[str, Any],
    current: Optional[str] = None,
    platform: Optional[str] = None,
) -> Dict[str, Any]:
    """Resolve o pacote delta para a versão instalada, se o manifesto tiver um.

    O bloco ``incremental`` fica dentro da plataforma e é indexado pela versão
    de origem (a versão que o usuário está executando)::

        "incremental": {
          "0.1.29": {
            "url": "https://.../SimNav-0.1.30-from-0.1.29.zip",
            "sha256": "...",
            "size": 123456,
            "format": "zip",
            "delete": ["simnav/static/arquivo-antigo.js"]
          }
        }

    Também aceita uma lista de objetos com ``from``. Devolve ``{}`` quando não
    há delta aplicável, para o updater cair no pacote completo.
    """
    asset = {}
    if platform:
        asset = _asset_for(payload, platform)
    if not asset:
        for key in platform_keys():
            asset = _asset_for(payload, key)
            if asset:
                break
    incremental = asset.get("incremental") if isinstance(asset, dict) else None
    if not isinstance(incremental, dict):
        return {}
    current = str(current or __version__)
    entry = incremental.get(current)
    if not isinstance(entry, dict):
        entry = {}
        for item in incremental.values():
            if isinstance(item, dict) and str(item.get("from") or "") == current:
                entry = item
                break
    if not entry:
        return {}
    package = entry.get("package") if isinstance(entry.get("package"), dict) else entry
    default_mode = "frozen" if is_frozen() else "python"
    default_entry = "SimNavApp.exe" if is_frozen() else "run.py"
    delete = package.get("delete") or entry.get("delete") or []
    if not isinstance(delete, list):
        delete = []
    return {
        "from": current,
        "url": package.get("url") or entry.get("url"),
        "sha256": package.get("sha256") or entry.get("sha256"),
        "size": package.get("size") or entry.get("size"),
        "format": str(package.get("format") or "zip").lower(),
        "mode": str(package.get("mode") or default_mode),
        "entry": str(package.get("entry") or default_entry),
        "delete": [str(item) for item in delete if isinstance(item, str)],
    }


def signature_payload(payload: Dict[str, Any]) -> bytes:
    """JSON canônico assinado: sem o campo ``signature``, chaves ordenadas."""
    body = {key: value for key, value in payload.items() if key != "signature"}
    return json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def verify_signature(payload: Dict[str, Any], public_key_b64: str) -> bool:
    """Verifica a assinatura Ed25519 do manifesto.

    Levanta ``ValueError`` quando o manifesto não tem assinatura ou quando a
    chave/assinatura é inválida.
    """
    signature = payload.get("signature")
    if not isinstance(signature, dict):
        raise ValueError("manifesto sem assinatura")
    alg = str(signature.get("alg") or "").lower()
    if alg not in ("", "ed25519"):
        raise ValueError(f"algoritmo de assinatura não suportado: {alg}")
    value = str(signature.get("value") or "").strip()
    if not value:
        raise ValueError("assinatura vazia")
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    except Exception as exc:  # pragma: no cover - dependência ausente
        raise ValueError("cryptography não instalado; impossível validar a assinatura") from exc
    try:
        key = Ed25519PublicKey.from_public_bytes(base64.b64decode(public_key_b64))
        key.verify(base64.b64decode(value), signature_payload(payload))
    except Exception as exc:  # noqa: BLE001 - qualquer falha invalida o pacote
        raise ValueError("assinatura do manifesto inválida") from exc
    return True


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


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
        "mode": "frozen" if is_frozen() else "python",
        "entry": "SimNavApp.exe" if is_frozen() else "run.py",
        "format": "zip",
        "incremental": {},
        "incremental_size": None,
        "download_kind": "full",
        "schema": None,
        "channel": None,
        "min_version": None,
        "signature_present": False,
        "error": None,
    }
    if not url:
        return result
    try:
        payload = fetch_manifest(config, force=force)
        current = __version__
    except Exception as exc:  # noqa: BLE001 - a tela mostra o aviso
        result["error"] = f"Não foi possível verificar agora ({exc})."
        return result

    latest = str(payload.get("version") or "").strip()
    asset = resolve_asset(payload, result["platform"])
    signature = payload.get("signature")
    result.update(
        {
            "latest": latest or None,
            "notes": str(payload.get("notes") or "").strip(),
            "published_at": payload.get("published_at"),
            "download_url": asset.get("url"),
            "sha256": asset.get("sha256"),
            "size": asset.get("size"),
            "mode": asset.get("mode"),
            "entry": asset.get("entry"),
            "format": asset.get("format"),
            "schema": payload.get("schema"),
            "channel": payload.get("channel"),
            "min_version": payload.get("min_version"),
            "signature_present": isinstance(signature, dict) and bool(signature.get("value")),
            "update_available": bool(latest) and is_newer(latest, current),
        }
    )
    min_version = str(payload.get("min_version") or "").strip()
    incremental = resolve_incremental(payload, current, result["platform"])
    if incremental:
        result["incremental"] = incremental
        result["incremental_size"] = incremental.get("size")
        result["download_kind"] = "incremental"
    if result["update_available"] and min_version and is_newer(min_version, current):
        result["update_available"] = False
        result["error"] = (
            f"A versão {latest} exige a versão {min_version} ou superior. "
            "Instale esta atualização manualmente uma vez."
        )
    return result


__all__ = [
    "MANIFEST_MAX_BYTES",
    "check_update",
    "fetch_manifest",
    "is_newer",
    "platform_key",
    "platform_keys",
    "resolve_asset",
    "resolve_incremental",
    "sha256_bytes",
    "signature_payload",
    "verify_signature",
    "version_info",
]
