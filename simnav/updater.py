"""Atualização automática do SimNav (Fase 2).

Responsabilidades:

* baixar o pacote da versão nova com progresso e SHA-256;
* validar a assinatura Ed25519 do manifesto;
* extrair o zip com proteção contra path traversal e zip bomb;
* instalar em ``app/versions/<versao>`` sem tocar na versão em uso;
* deixar um ``pending.json`` para o launcher ativar e reiniciar;
* aplicar de forma atômica, com ``current.json`` e rollback para a anterior.

O backend nunca substitui a si mesmo. Ele baixa, valida e prepara a nova
versão; o launcher (ou a próxima abertura) ativa e reinicia.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import re
import shutil
import sys
import threading
import time
import urllib.parse
import urllib.request
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from . import __version__, paths, updates

LOG = logging.getLogger(__name__)

CHUNK_BYTES = 1024 * 1024
MAX_EXTRACT_BYTES = 4 * 1024**3
MAX_ZIP_ENTRIES = 200_000
DOWNLOAD_TIMEOUT_S = 60
VERSION_RE = re.compile(r"^\d+(?:\.\d+)*$")


class UpdateError(RuntimeError):
    """Falha controlada do updater (mensagem exibida na interface)."""


class UpdateCancelled(UpdateError):
    pass


# ---------------------------------------------------------------------------
# Utilidades de arquivo
# ---------------------------------------------------------------------------


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def read_json(path: Path, default: Any = None) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write_json_atomic(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    os.replace(temp, path)


def current_path(root: Optional[Path] = None) -> Path:
    return Path(root or paths.install_root()) / "app" / "current.json"


def read_current(root: Optional[Path] = None) -> Dict[str, Any]:
    data = read_json(current_path(root), {})
    return data if isinstance(data, dict) else {}


def write_current(
    version: str,
    previous: Optional[str] = None,
    root: Optional[Path] = None,
    *,
    mode: str = "python",
    entry: str = "run.py",
) -> Dict[str, Any]:
    payload = {
        "version": version,
        "previous": previous,
        "mode": mode,
        "entry": entry,
        "updated_at": now_iso(),
    }
    write_json_atomic(current_path(root), payload)
    return payload


def pending_path() -> Path:
    return paths.data_path("updates", "pending.json")


def versions_root(root: Optional[Path] = None) -> Path:
    return Path(root or paths.install_root()) / "app" / "versions"


def _remove_tree(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path, ignore_errors=True)


# ---------------------------------------------------------------------------
# Download
# ---------------------------------------------------------------------------


def _validate_download_url(url: str, allow_http: bool = False) -> None:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme == "https":
        return
    if parsed.scheme == "http" and (
        allow_http or (parsed.hostname or "").lower() in ("127.0.0.1", "localhost", "::1")
    ):
        return
    raise UpdateError(f"URL de download insegura: {url!r} (use HTTPS)")


def download_package(
    url: str,
    destination: Path,
    *,
    expected_sha256: Optional[str] = None,
    expected_size: Optional[int] = None,
    progress: Optional[Callable[[int, int], None]] = None,
    cancel: Optional[threading.Event] = None,
    allow_http: bool = False,
) -> Dict[str, Any]:
    """Baixa em streaming, confere tamanho e SHA-256 e grava de forma atômica."""
    _validate_download_url(url, allow_http=allow_http)
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_name(destination.name + ".part")
    digest = hashlib.sha256()
    done = 0
    total = int(expected_size or 0)
    request = urllib.request.Request(
        url, headers={"User-Agent": f"SimNav-Updater/{__version__}"}
    )
    try:
        with urllib.request.urlopen(request, timeout=DOWNLOAD_TIMEOUT_S) as response:
            header_size = response.headers.get("Content-Length")
            if header_size and header_size.isdigit():
                total = int(header_size)
            with open(partial, "wb") as handle:
                while True:
                    if cancel is not None and cancel.is_set():
                        raise UpdateCancelled("atualização cancelada")
                    chunk = response.read(CHUNK_BYTES)
                    if not chunk:
                        break
                    done += len(chunk)
                    if expected_size and done > int(expected_size):
                        raise UpdateError("pacote maior que o tamanho informado no manifesto")
                    handle.write(chunk)
                    digest.update(chunk)
                    if progress is not None:
                        progress(done, total)
    except UpdateError:
        partial.unlink(missing_ok=True)
        raise
    except Exception as exc:  # noqa: BLE001 - mensagem amigável
        partial.unlink(missing_ok=True)
        raise UpdateError(f"falha ao baixar o pacote ({exc})") from exc

    if expected_size and done != int(expected_size):
        partial.unlink(missing_ok=True)
        raise UpdateError(
            f"tamanho do pacote divergente: {done} bytes (esperado {expected_size})"
        )
    actual = digest.hexdigest()
    if expected_sha256 and actual.lower() != str(expected_sha256).lower():
        partial.unlink(missing_ok=True)
        raise UpdateError("SHA-256 do pacote não confere")
    os.replace(partial, destination)
    return {"path": destination, "sha256": actual, "size": done}


# ---------------------------------------------------------------------------
# Extração segura
# ---------------------------------------------------------------------------


def _member_path(destination: Path, name: str) -> Path:
    normalized = name.replace("\\", "/")
    if not normalized or normalized.startswith("/"):
        raise UpdateError(f"caminho inválido no pacote: {name!r}")
    if ":" in normalized.split("/")[0]:
        raise UpdateError(f"caminho absoluto no pacote: {name!r}")
    parts = normalized.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise UpdateError(f"caminho inseguro no pacote: {name!r}")
    target = destination.joinpath(*parts)
    try:
        target.resolve().relative_to(destination.resolve())
    except ValueError as exc:
        raise UpdateError(f"arquivo fora da pasta de destino: {name!r}") from exc
    return target


def _is_symlink(info: zipfile.ZipInfo) -> bool:
    return (info.external_attr >> 16) & 0o170000 == 0o120000


def extract_package(zip_path: Path, destination: Path) -> None:
    """Extrai o zip recusando caminhos absolutos, ``..``, links e excessos."""
    if destination.exists():
        _remove_tree(destination)
    destination.mkdir(parents=True, exist_ok=True)
    total = 0
    try:
        with zipfile.ZipFile(zip_path) as archive:
            infos = archive.infolist()
            if len(infos) > MAX_ZIP_ENTRIES:
                raise UpdateError("pacote com arquivos demais")
            for info in infos:
                if _is_symlink(info):
                    raise UpdateError(f"link simbólico não permitido: {info.filename!r}")
                if info.flag_bits & 0x1:
                    raise UpdateError("pacote criptografado não é suportado")
                target = _member_path(destination, info.filename)
                if info.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                total += info.file_size
                if total > MAX_EXTRACT_BYTES:
                    raise UpdateError("pacote grande demais após extrair")
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info) as source, open(target, "wb") as handle:
                    shutil.copyfileobj(source, handle)
    except zipfile.BadZipFile as exc:
        raise UpdateError("pacote zip inválido") from exc
    except Exception:
        _remove_tree(destination)
        raise


def _link_tree(source: Path, destination: Path) -> None:
    """Cria a versão nova reaproveitando os arquivos da anterior por hardlink.

    O pacote de cartas (~1,5 GB) não muda entre versões. Em vez de copiar tudo,
    o staging aponta para os mesmos arquivos no disco; só o que o delta
    substituir ganha um arquivo novo. Se o disco não permitir hardlink, copia.
    """
    destination.mkdir(parents=True, exist_ok=True)
    linked = 0
    copied = 0
    for item in source.rglob("*"):
        rel = item.relative_to(source)
        target = destination / rel
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.link(item, target)
            linked += 1
        except OSError:
            shutil.copy2(item, target)
            copied += 1
    LOG.info("staging por hardlink: %d arquivos reaproveitados, %d copiados", linked, copied)


def apply_incremental(
    base_dir: Path,
    delta_zip: Path,
    staging: Path,
    *,
    version: str,
    mode: str,
    entry: str,
    delete: Optional[list] = None,
) -> None:
    """Monta o staging a partir da versão atual e aplica o delta assinado."""
    if not base_dir.is_dir():
        raise UpdateError("versão de origem da atualização incremental não encontrada")
    if staging.exists():
        _remove_tree(staging)
    _link_tree(base_dir, staging)
    delta_dir = staging.parent / f".delta-{version}-{uuid.uuid4().hex[:8]}"
    try:
        extract_package(delta_zip, delta_dir)
        for item in delta_dir.rglob("*"):
            if item.is_dir():
                continue
            target = staging / item.relative_to(delta_dir)
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.is_dir() and not target.is_symlink():
                _remove_tree(target)
            elif target.exists() or target.is_symlink():
                target.unlink()
            os.replace(item, target)
        for name in delete or []:
            target = _member_path(staging, str(name))
            if target.is_dir() and not target.is_symlink():
                _remove_tree(target)
            elif target.exists() or target.is_symlink():
                target.unlink()
        validate_package(staging, version, mode, entry)
    except Exception:
        _remove_tree(staging)
        raise
    finally:
        _remove_tree(delta_dir)


def validate_package(
    root: Path, version: str, mode: str, entry: str
) -> Dict[str, Any]:
    """Confere o mínimo para a versão poder ser iniciada."""
    if mode == "frozen":
        if not (root / "_internal").is_dir():
            raise UpdateError("pacote empacotado sem a pasta _internal")
    else:
        init = root / "simnav" / "__init__.py"
        if not init.is_file():
            raise UpdateError("pacote não contém simnav/__init__.py")
    if not entry or Path(entry).is_absolute() or ".." in Path(entry).parts:
        raise UpdateError("ponto de entrada inválido no manifesto")
    if not (root / entry).is_file():
        raise UpdateError(f"ponto de entrada não encontrado no pacote: {entry}")
    version_file = root / "version.json"
    if version_file.is_file():
        data = read_json(version_file, {})
        found = str((data or {}).get("version") or "").strip()
        if found and found != version:
            raise UpdateError(
                f"versão do pacote ({found}) não confere com o manifesto ({version})"
            )
    return {"mode": mode, "entry": entry}


# ---------------------------------------------------------------------------
# Manifesto e assinatura
# ---------------------------------------------------------------------------


def _public_key(config: Dict[str, Any], payload: Optional[Dict[str, Any]] = None) -> str:
    env = os.environ.get("SIMNAV_UPDATE_PUBLIC_KEY", "").strip()
    if env:
        return env
    configured = str(((config or {}).get("updates") or {}).get("public_key") or "").strip()
    if configured:
        return configured
    try:
        from .update_keys import PUBLIC_KEYS
    except Exception:  # pragma: no cover - build antigo sem o módulo
        return ""
    signature = (payload or {}).get("signature")
    key_id = str((signature or {}).get("key_id") or "").strip() if isinstance(signature, dict) else ""
    if key_id and key_id in PUBLIC_KEYS:
        return str(PUBLIC_KEYS[key_id] or "").strip()
    return str(next(iter(PUBLIC_KEYS.values()), "") or "").strip()


def _verify_required(config: Dict[str, Any]) -> bool:
    value = ((config or {}).get("updates") or {}).get("verify_signature")
    if value is None:
        return updates.is_frozen()
    return bool(value)


def verify_manifest(payload: Dict[str, Any], config: Dict[str, Any]) -> bool:
    """Valida a assinatura conforme a configuração. Devolve True se validou."""
    key = _public_key(config, payload)
    signature = payload.get("signature")
    has_signature = isinstance(signature, dict) and bool(signature.get("value"))
    if key and has_signature:
        try:
            updates.verify_signature(payload, key)
        except ValueError as exc:
            raise UpdateError(str(exc)) from exc
        return True
    required = _verify_required(config)
    if required and not has_signature:
        raise UpdateError("o manifesto não tem assinatura; atualização recusada")
    if required and not key:
        raise UpdateError(
            "chave pública de atualização não configurada; atualização recusada"
        )
    return False


def _sha_looks_valid(value: str) -> bool:
    return bool(re.fullmatch(r"[0-9a-fA-F]{64}", value or ""))


def _package_name(url: str, version: str) -> str:
    name = Path(urllib.parse.urlparse(url).path).name
    if name and name.lower().endswith(".zip") and "/" not in name and "\\" not in name:
        return name
    return f"SimNav-{version}-{updates.platform_key()}.zip"


# ---------------------------------------------------------------------------
# Instalação
# ---------------------------------------------------------------------------


def apply_pending(pending_file: Optional[Path] = None) -> Dict[str, Any]:
    """Ativa a versão preparada, atualizando ``current.json`` de forma atômica."""
    path = Path(pending_file) if pending_file else pending_path()
    data = read_json(path, None)
    if not isinstance(data, dict):
        raise UpdateError("arquivo de atualização pendente inválido")
    version = str(data.get("version") or "").strip()
    if not VERSION_RE.match(version):
        raise UpdateError(f"versão inválida no pendente: {version!r}")
    root = Path(data.get("install_root") or paths.install_root())
    staging = Path(data.get("staging") or "")
    target = versions_root(root) / version
    if not staging.is_dir():
        raise UpdateError("pacote preparado não existe mais; baixe novamente")
    try:
        staging.resolve().relative_to(versions_root(root).resolve())
    except ValueError as exc:
        raise UpdateError("pasta de staging fora da instalação") from exc
    if target.exists():
        current = read_current(root)
        if str(current.get("version") or "") == version:
            _remove_tree(staging)
            path.unlink(missing_ok=True)
            return {"applied": False, "already": True, "version": version}
        _remove_tree(target)
    versions_root(root).mkdir(parents=True, exist_ok=True)
    os.replace(staging, target)
    previous = str(data.get("previous") or "").strip() or None
    mode = str(data.get("mode") or ("frozen" if updates.is_frozen() else "python"))
    entry = str(
        data.get("entry") or ("SimNavApp.exe" if mode == "frozen" else "run.py")
    )
    write_current(version, previous, root, mode=mode, entry=entry)
    path.unlink(missing_ok=True)
    cleanup_versions(root, current=version, previous=previous)
    LOG.info("Versão %s ativada (anterior: %s)", version, previous)
    return {
        "applied": True,
        "version": version,
        "previous": previous,
        "mode": mode,
        "entry": entry,
        "target": str(target),
    }


def apply_if_pending() -> Optional[Dict[str, Any]]:
    """Aplica um pacote já preparado; usado na abertura do launcher."""
    path = pending_path()
    if not path.is_file():
        return None
    try:
        return apply_pending(path)
    except Exception as exc:  # noqa: BLE001 - launcher continua na versão atual
        LOG.exception("Falha ao aplicar atualização pendente")
        try:
            path.replace(path.with_name("pending.failed.json"))
        except OSError:
            pass
        return {"applied": False, "error": str(exc)}


def rollback(root: Optional[Path] = None) -> Optional[str]:
    """Volta o ``current.json`` para a versão anterior, se ela existir."""
    current = read_current(root)
    previous = str(current.get("previous") or "").strip()
    if not previous:
        return None
    if not (versions_root(root) / previous).is_dir():
        return None
    mode = str(current.get("mode") or ("frozen" if updates.is_frozen() else "python"))
    entry = str(
        current.get("entry") or ("SimNavApp.exe" if mode == "frozen" else "run.py")
    )
    write_current(previous, None, root, mode=mode, entry=entry)
    LOG.warning("Rollback para a versão %s", previous)
    return previous


def cleanup_versions(
    root: Optional[Path] = None,
    *,
    current: Optional[str] = None,
    previous: Optional[str] = None,
) -> None:
    """Mantém no máximo as duas versões conhecidas e limpa staging antigo."""
    base = versions_root(root)
    if not base.is_dir():
        return
    data = read_current(root)
    keep = {str(data.get("version") or ""), str(data.get("previous") or "")}
    if current:
        keep.add(current)
    if previous:
        keep.add(previous)
    keep.discard("")
    for entry in base.iterdir():
        if not entry.is_dir():
            continue
        name = entry.name
        if name.startswith(".staging-"):
            try:
                age = time.time() - entry.stat().st_mtime
            except OSError:
                continue
            if age > 24 * 3600:
                _remove_tree(entry)
            continue
        if VERSION_RE.match(name) and name not in keep:
            _remove_tree(entry)


# ---------------------------------------------------------------------------
# Gerenciador usado pela API
# ---------------------------------------------------------------------------


class UpdateManager:
    """Executa uma atualização por vez e expõe o progresso para a interface."""

    def __init__(self, config: Dict[str, Any], restart_cb: Optional[Callable[[], None]] = None):
        self.config = config
        self.restart_cb = restart_cb
        self._lock = threading.Lock()
        self._cancel = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._status: Dict[str, Any] = self._idle()
        self._status["can_restart"] = bool(restart_cb)

    @staticmethod
    def _idle() -> Dict[str, Any]:
        return {
            "phase": "idle",
            "current": __version__,
            "version": None,
            "progress": 0,
            "downloaded": 0,
            "total": 0,
            "message": "",
            "error": None,
            "pending": pending_path().is_file(),
            "signature_verified": False,
            "kind": None,
            "can_restart": False,
            "started_at": None,
            "finished_at": None,
        }

    def status(self) -> Dict[str, Any]:
        with self._lock:
            data = dict(self._status)
            data["pending"] = pending_path().is_file()
            return data

    def busy(self) -> bool:
        with self._lock:
            return self._thread is not None and self._thread.is_alive()

    def _set(self, **values: Any) -> None:
        with self._lock:
            self._status.update(values)

    def check(self, force: bool = False) -> Dict[str, Any]:
        info = updates.check_update(self.config, force=force)
        info["can_restart"] = bool(self.restart_cb)
        return info

    def start(self, force: bool = True) -> Dict[str, Any]:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return dict(self._status)
            info = updates.check_update(self.config, force=force)
            error = self._validate(info)
            if error:
                raise UpdateError(error)
            self._cancel.clear()
            self._status = {
                **self._idle(),
                "phase": "checking",
                "version": info["latest"],
                "message": "Preparando atualização…",
                "started_at": now_iso(),
                "can_restart": bool(self.restart_cb),
            }
            self._thread = threading.Thread(
                target=self._run,
                args=(info,),
                name="simnav-updater",
                daemon=True,
            )
            self._thread.start()
            return dict(self._status)

    def _validate(self, info: Dict[str, Any]) -> Optional[str]:
        if not info.get("configured"):
            return "servidor de atualizações não configurado"
        if info.get("error"):
            return str(info["error"])
        if not info.get("update_available"):
            return "nenhuma versão nova disponível"
        if not info.get("download_url"):
            return "manifesto sem URL de download para esta plataforma"
        if str(info.get("format") or "zip").lower() != "zip":
            return "formato de pacote não suportado (use zip)"
        if not _sha_looks_valid(str(info.get("sha256") or "")):
            return "manifesto sem SHA-256 válido do pacote"
        return None

    def cancel(self) -> Dict[str, Any]:
        if self.busy():
            self._cancel.set()
            self._set(message="Cancelando…")
        return self.status()

    def _run(self, info: Dict[str, Any]) -> None:
        try:
            payload = updates.fetch_manifest(self.config, force=True)
            verified = verify_manifest(payload, self.config)
            version = str(info["latest"])
            mode = str(info.get("mode") or "python")
            entry = str(info.get("entry") or "run.py")
            root = paths.install_root()
            versions_root(root).mkdir(parents=True, exist_ok=True)
            allow_http = bool((self.config.get("updates") or {}).get("allow_http"))

            delta = updates.resolve_incremental(payload, __version__)
            base_dir = versions_root(root) / __version__
            use_delta = bool(
                delta
                and delta.get("url")
                and base_dir.is_dir()
                and str(read_current(root).get("version") or "") == __version__
                and str(delta.get("format") or "zip").lower() == "zip"
                and _sha_looks_valid(str(delta.get("sha256") or ""))
            )
            staging: Optional[Path] = None
            result: Optional[Dict[str, Any]] = None
            used_kind = "full"

            if use_delta:
                try:
                    package = paths.data_path(
                        "updates", _package_name(str(delta["url"]), version)
                    )
                    kind_now = "incremental"
                    self._set(
                        phase="downloading",
                        kind=kind_now,
                        signature_verified=verified,
                        message="Baixando atualização incremental…",
                    )

                    def delta_progress(done: int, total: int) -> None:
                        percent = int(done * 100 / total) if total else 0
                        self._set(
                            phase="downloading",
                            kind=kind_now,
                            downloaded=done,
                            total=total or 0,
                            progress=percent,
                            message=f"Baixando atualização incremental… {percent}%",
                        )

                    result = download_package(
                        str(delta["url"]),
                        package,
                        expected_sha256=str(delta.get("sha256") or ""),
                        expected_size=int(delta.get("size") or 0) or None,
                        progress=delta_progress,
                        cancel=self._cancel,
                        allow_http=allow_http,
                    )
                    self._set(
                        phase="extracting",
                        progress=100,
                        message="Aplicando atualização incremental…",
                    )
                    staging = versions_root(root) / f".staging-{version}-{uuid.uuid4().hex[:8]}"
                    apply_incremental(
                        base_dir,
                        Path(result["path"]),
                        staging,
                        version=version,
                        mode=mode,
                        entry=entry,
                        delete=delta.get("delete") or [],
                    )
                    used_kind = "incremental"
                except UpdateCancelled:
                    raise
                except Exception as exc:  # noqa: BLE001 - cai no pacote completo
                    LOG.warning("Atualização incremental falhou; usando pacote completo: %s", exc)
                    if staging is not None:
                        _remove_tree(staging)
                    staging = None
                    result = None
                    use_delta = False
                    self._set(
                        phase="downloading",
                        kind="full",
                        message="Atualização incremental indisponível; baixando pacote completo…",
                    )

            if not use_delta:
                kind_now = "full"
                url = str(info["download_url"])
                package = paths.data_path("updates", _package_name(url, version))
                expected_size = int(info.get("size") or 0) or None
                self._set(
                    phase="downloading",
                    kind=kind_now,
                    signature_verified=verified,
                    message="Baixando atualização…",
                )

                def progress(done: int, total: int) -> None:
                    percent = int(done * 100 / total) if total else 0
                    self._set(
                        phase="downloading",
                        kind=kind_now,
                        downloaded=done,
                        total=total or 0,
                        progress=percent,
                        message=f"Baixando atualização… {percent}%",
                    )

                result = download_package(
                    url,
                    package,
                    expected_sha256=str(info.get("sha256") or ""),
                    expected_size=expected_size,
                    progress=progress,
                    cancel=self._cancel,
                    allow_http=allow_http,
                )
                self._set(
                    phase="extracting",
                    progress=100,
                    message="Verificando e extraindo o pacote…",
                )
                staging = versions_root(root) / f".staging-{version}-{uuid.uuid4().hex[:8]}"
                extract_package(Path(result["path"]), staging)
                validate_package(staging, version, mode, entry)
                used_kind = "full"

            pending = {
                "version": version,
                "previous": __version__,
                "install_root": str(root),
                "staging": str(staging),
                "target": str(versions_root(root) / version),
                "package": str(result["path"]),
                "sha256": result["sha256"],
                "size": result["size"],
                "kind": used_kind,
                "base": __version__ if used_kind == "incremental" else None,
                "mode": mode,
                "entry": entry,
                "created_at": now_iso(),
            }
            write_json_atomic(pending_path(), pending)

            if self.restart_cb:
                self._set(
                    phase="restarting",
                    progress=100,
                    message="Reiniciando para aplicar a atualização…",
                    finished_at=now_iso(),
                )
                try:
                    self.restart_cb()
                except Exception:  # noqa: BLE001 - fica pronto para próxima abertura
                    LOG.exception("Falha ao solicitar reinício")
                    self._set(
                        phase="ready",
                        message="Atualização preparada. Abra o SimNav novamente para aplicar.",
                    )
            else:
                self._set(
                    phase="ready",
                    progress=100,
                    message="Atualização preparada. Abra o SimNav novamente para aplicar.",
                    finished_at=now_iso(),
                )
        except UpdateCancelled as exc:
            self._set(
                phase="cancelled",
                message="Atualização cancelada.",
                error=str(exc),
                finished_at=now_iso(),
            )
        except Exception as exc:  # noqa: BLE001 - erro vai para a interface
            LOG.exception("Falha na atualização")
            self._set(
                phase="error",
                message="Não foi possível atualizar.",
                error=str(exc),
                finished_at=now_iso(),
            )


# ---------------------------------------------------------------------------
# CLI (aplicação manual/por helpers)
# ---------------------------------------------------------------------------


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(description="Updater do SimNav")
    parser.add_argument(
        "command",
        nargs="?",
        default="status",
        choices=("status", "apply", "rollback", "cleanup"),
    )
    parser.add_argument("--pending", default=None)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    if args.command == "apply":
        result = apply_pending(Path(args.pending) if args.pending else None)
    elif args.command == "rollback":
        result = {"rolled_back_to": rollback()}
    elif args.command == "cleanup":
        cleanup_versions()
        result = {"ok": True}
    else:
        result = {
            "current": read_current(),
            "pending": str(pending_path()),
            "pending_exists": pending_path().is_file(),
            "install_root": str(paths.install_root()),
        }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
