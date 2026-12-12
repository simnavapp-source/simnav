"""Launcher do SimNav.

Abre o SimNav como aplicativo Windows, numa janela própria (WebView2 via
``pywebview``), sem depender do navegador.

Dois modos de execução:

* **fonte** (desenvolvimento): importa ``simnav`` da pasta atual e roda o
  uvicorn numa thread. É o modo de ``python launcher.py`` no repositório.
* **empacotado** (instalado): inicia ``app/versions/<versao>/SimNavApp.exe``
  como processo separado. O launcher fica pequeno e raramente muda; cada versão
  é um pacote PyInstaller completo.

Layout instalado::

    SimNav.exe                 (este launcher)
    app/current.json           {"version":"0.2.0","previous":"0.1.0",
                                "mode":"frozen","entry":"SimNavApp.exe"}
    app/versions/<versao>/     SimNavApp.exe + _internal
    %LOCALAPPDATA%/SimNav/     dados do piloto (config, navdata, cache, ...)

O launcher aplica ``updates/pending.json``, grava ``current.json`` de forma
atômica, reinicia e faz rollback se a versão nova não subir. Toda a aplicação
da atualização usa apenas a biblioteca padrão, para funcionar mesmo se o código
da versão nova estiver quebrado.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path
from typing import Any, Dict, Optional

APP_NAME = "SimNav"
DEFAULT_PORT = 8000
LOG_NAME = "simnav.log"
VERSION_RE = re.compile(r"^\d+(?:\.\d+)*$")
_BOOT_T0 = time.perf_counter()


def _boot_mark(label: str) -> None:
    """Registra quanto tempo o launcher levou até cada etapa da abertura."""
    logging.info("Boot: %s em %.2fs", label, time.perf_counter() - _BOOT_T0)


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------


def install_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def read_current(root: Optional[Path] = None) -> Dict[str, Any]:
    path = (root or install_dir()) / "app" / "current.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _default_local_appdata(environ: Optional[Dict[str, str]] = None) -> Path:
    environ = os.environ if environ is None else environ
    base = environ.get("LOCALAPPDATA")
    if base:
        return Path(base) / APP_NAME
    return Path.home() / ".simnav"


def _detect_mode(code: Path, frozen: bool, current: Dict[str, Any]) -> tuple:
    entry = str(current.get("entry") or "").strip()
    mode = str(current.get("mode") or "").strip()
    if not entry:
        if (code / "SimNavApp.exe").is_file():
            entry = "SimNavApp.exe"
        elif (code / "run.py").is_file():
            entry = "run.py"
        else:
            entry = "run.py"
    if not mode:
        mode = "frozen" if entry.lower().endswith(".exe") else "python"
    return mode, entry


def resolve_layout(
    root: Optional[Path] = None,
    *,
    frozen: Optional[bool] = None,
    environ: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Resolve a versão ativa, o modo de execução e a pasta de dados."""
    root = (root or install_dir()).resolve()
    frozen = bool(getattr(sys, "frozen", False)) if frozen is None else frozen
    environ = os.environ if environ is None else environ

    current = read_current(root)
    version = str(current.get("version") or "").strip()
    code = root
    versioned = False
    if version:
        candidate = root / "app" / "versions" / version
        if candidate.is_dir():
            code = candidate
            versioned = True
    mode, entry = _detect_mode(code, frozen, current)

    env_data = str(environ.get("SIMNAV_DATA_DIR") or "").strip()
    if env_data:
        data = Path(env_data).expanduser()
    elif frozen or versioned:
        data = _default_local_appdata(environ)
    else:
        # Desenvolvimento: mantém exatamente o perfil do navegador/start.bat.
        data = code

    return {
        "install_dir": root,
        "code_dir": code,
        "data_dir": data,
        "version": version or _read_version(code),
        "versioned": versioned,
        "frozen": frozen,
        "mode": mode,
        "entry": entry,
    }


def _read_version(code_dir: Path) -> str:
    try:
        text = (code_dir / "simnav" / "__init__.py").read_text(encoding="utf-8")
    except OSError:
        return "0.0.0"
    for line in text.splitlines():
        if line.startswith("__version__"):
            _, _, value = line.partition("=")
            return value.strip().strip("\"'")
    return "0.0.0"


def read_port(data_dir: Path) -> int:
    path = data_dir / "config.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return int((data.get("server") or {}).get("port") or DEFAULT_PORT)
    except (OSError, ValueError, TypeError):
        return DEFAULT_PORT


def layout_install_root() -> Path:
    code = Path(os.environ.get("SIMNAV_CODE_DIR") or install_dir()).resolve()
    if code.parent.name == "versions" and code.parent.parent.name == "app":
        return code.parents[2]
    return code


def _versions_dir(root: Path) -> Path:
    return Path(root) / "app" / "versions"


def _pending_path() -> Path:
    return Path(os.environ.get("SIMNAV_DATA_DIR") or install_dir()) / "updates" / "pending.json"


# ---------------------------------------------------------------------------
# Instância única e logs
# ---------------------------------------------------------------------------


class InstanceLock:
    """Trava exclusiva em arquivo; impede dois backends no mesmo perfil."""

    def __init__(self, path: Path):
        self.path = path
        self._handle = None

    def acquire(self) -> bool:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            handle = open(self.path, "a+", encoding="utf-8")
        except OSError:
            return True  # sem trava, mas não impede abrir o app
        try:
            if os.name == "nt":
                import msvcrt

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            return False
        self._handle = handle
        try:
            handle.seek(0)
            handle.truncate()
            handle.write(str(os.getpid()))
            handle.flush()
        except OSError:
            pass
        return True

    def release(self) -> None:
        handle = self._handle
        self._handle = None
        if handle is None:
            return
        try:
            if os.name == "nt":
                import msvcrt

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        finally:
            handle.close()


def configure_logging(data_dir: Path) -> Path:
    logs = data_dir / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    log_path = logs / LOG_NAME
    root = logging.getLogger()
    if not any(isinstance(h, logging.FileHandler) for h in root.handlers):
        handler = logging.FileHandler(log_path, encoding="utf-8")
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        )
        root.addHandler(handler)
        root.setLevel(logging.INFO)
    return log_path


# ---------------------------------------------------------------------------
# Backend
# ---------------------------------------------------------------------------


def server_url(port: int) -> str:
    return f"http://127.0.0.1:{port}"


def app_version(url: str, timeout: float = 1.5) -> Optional[dict]:
    try:
        request = urllib.request.Request(url + "/api/app/version")
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read(64 * 1024).decode("utf-8"))
        return payload if isinstance(payload, dict) else None
    except Exception:  # noqa: BLE001 - qualquer falha significa "não respondeu"
        return None


def wait_for_server(url: str, timeout: float = 30.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if app_version(url) is not None:
            return True
        time.sleep(0.25)
    return False


def wait_for_previous_instance(
    lock: "InstanceLock", url: str, timeout: float = 15.0
) -> Optional[str]:
    """Espera a instância anterior soltar a trava ou subir o servidor.

    Fechar a janela inicia o encerramento do backend; quem reabre em seguida
    ainda encontra a trava tomada e via um aviso de "já está aberto". Aqui a
    nova instância espera alguns segundos: ``"server"`` quando o servidor
    responde (anexa), ``"lock"`` quando assume a trava (inicia o backend) e
    ``None`` se nada mudar no prazo.
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if app_version(url) is not None:
            return "server"
        if lock.acquire():
            return "lock"
        time.sleep(0.25)
    return None


class Backend:
    """Roda o backend empacotado (subprocesso) ou importado (thread)."""

    def __init__(
        self,
        code_dir: Path,
        data_dir: Path,
        *,
        mode: str = "python",
        entry: str = "run.py",
    ):
        self.code_dir = code_dir
        self.data_dir = data_dir
        self.mode = mode
        self.entry = entry
        self.port = read_port(data_dir)
        self.url = server_url(self.port)
        self.thread: Optional[threading.Thread] = None
        self.server: Any = None
        self.process: Optional[subprocess.Popen] = None
        self.error: Optional[BaseException] = None
        self.exit_code: Optional[int] = None
        self.restart_event = threading.Event()
        self.control_token = secrets.token_urlsafe(24)
        self._log_handle = None
        self._stopping = False

    # -- início -------------------------------------------------------------

    def start(self) -> None:
        if self.mode == "frozen":
            self._start_process()
        else:
            self._start_inprocess()

    def _child_env(self) -> Dict[str, str]:
        env = os.environ.copy()
        env["SIMNAV_DATA_DIR"] = str(self.data_dir)
        env["SIMNAV_CODE_DIR"] = str(self.code_dir)
        env["SIMNAV_HOST"] = "127.0.0.1"
        env["SIMNAV_CONTROL_TOKEN"] = self.control_token
        return env

    def _start_process(self) -> None:
        executable = (self.code_dir / self.entry).resolve()
        if not executable.is_file():
            raise FileNotFoundError(f"executável não encontrado: {executable}")
        logs = self.data_dir / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        self._log_handle = open(logs / "app.log", "a", encoding="utf-8")
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        self.process = subprocess.Popen(
            [str(executable)],
            cwd=str(self.code_dir),
            env=self._child_env(),
            stdout=self._log_handle,
            stderr=subprocess.STDOUT,
            creationflags=flags,
        )
        self.thread = threading.Thread(
            target=self._watch_process, name="simnav-process-watch", daemon=True
        )
        self.thread.start()

    def _watch_process(self) -> None:
        assert self.process is not None
        code = self.process.wait()
        self.exit_code = code
        logging.info("Backend encerrado (código %s)", code)
        if not self._stopping:
            self.restart_event.set()

    def _start_inprocess(self) -> None:
        sys.path.insert(0, str(self.code_dir))
        from simnav import paths
        from simnav import win_accept
        from simnav.config import load_config
        from simnav.main import create_app
        import uvicorn

        win_accept.install()
        paths.prepare_runtime()
        config = load_config()
        config["server"]["host"] = "127.0.0.1"
        app = create_app(
            config,
            request_restart=self.request_restart,
            control_token=self.control_token,
        )
        uvicorn_config = uvicorn.Config(
            app,
            host="127.0.0.1",
            port=self.port,
            log_level="info",
            log_config=None,
        )
        self.server = uvicorn.Server(uvicorn_config)
        self.thread = threading.Thread(
            target=self._run, name="simnav-backend", daemon=True
        )
        self.thread.start()

    def _run(self) -> None:
        try:
            self.server.run()
        except BaseException as exc:  # noqa: BLE001 - repassado para a UI
            self.error = exc
            logging.exception("Falha ao iniciar o servidor do SimNav")

    # -- saúde / reinício ---------------------------------------------------

    def wait(self, timeout: float = 90.0) -> bool:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.mode == "frozen" and self.process is not None:
                code = self.process.poll()
                if code is not None:
                    self.exit_code = code
                    self.error = RuntimeError(f"backend encerrou com código {code}")
                    return False
            elif self.error is not None:
                return False
            if wait_for_server(self.url, timeout=0.5):
                return True
        return False

    def request_restart(self) -> None:
        """Usado no modo fonte: o updater prepara a versão e pede reinício."""
        logging.info("Reinício solicitado para aplicar atualização")
        self.restart_event.set()
        if self.server is not None:
            self.server.should_exit = True

            def force_exit() -> None:
                try:
                    self.server.force_exit = True
                except Exception:  # noqa: BLE001
                    pass

            threading.Timer(5.0, force_exit).start()

    def _post_shutdown(self) -> None:
        request = urllib.request.Request(
            self.url + "/api/app/shutdown",
            method="POST",
            headers={"X-SimNav-Control": self.control_token},
        )
        try:
            with urllib.request.urlopen(request, timeout=2.0) as response:
                response.read(1024)
        except Exception:  # noqa: BLE001 - o processo pode já estar saindo
            pass

    def stop(self) -> None:
        self._stopping = True
        if self.mode == "frozen" and self.process is not None:
            if self.process.poll() is None:
                self._post_shutdown()
                try:
                    self.process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    self.process.terminate()
                    try:
                        self.process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        self.process.kill()
                        self.process.wait(timeout=5)
            self.exit_code = self.process.returncode
            if self.thread is not None:
                self.thread.join(timeout=5)
            if self._log_handle is not None:
                self._log_handle.close()
                self._log_handle = None
            return
        if self.server is not None:
            self.server.should_exit = True
        if self.thread is not None:
            self.thread.join(timeout=15)


# ---------------------------------------------------------------------------
# Atualização (somente biblioteca padrão)
# ---------------------------------------------------------------------------


def _remove_tree(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path, ignore_errors=True)


def _write_json_atomic(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    os.replace(temp, path)


def _write_current(
    root: Path,
    version: str,
    previous: Optional[str],
    mode: str,
    entry: str,
) -> None:
    _write_json_atomic(
        root / "app" / "current.json",
        {
            "version": version,
            "previous": previous,
            "mode": mode,
            "entry": entry,
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        },
    )


def _apply_pending() -> Optional[Dict[str, Any]]:
    """Ativa ``pending.json`` sem importar o pacote simnav."""
    path = _pending_path()
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        path.replace(path.with_name("pending.failed.json"))
        return {"applied": False, "error": f"pending inválido: {exc}"}
    if not isinstance(data, dict):
        path.replace(path.with_name("pending.failed.json"))
        return {"applied": False, "error": "pending inválido"}

    version = str(data.get("version") or "").strip()
    if not VERSION_RE.match(version):
        path.replace(path.with_name("pending.failed.json"))
        return {"applied": False, "error": f"versão inválida: {version!r}"}

    root = Path(data.get("install_root") or layout_install_root())
    staging = Path(data.get("staging") or "")
    target = _versions_dir(root) / version
    if not staging.is_dir():
        path.replace(path.with_name("pending.failed.json"))
        return {"applied": False, "error": "pacote preparado não existe mais"}
    try:
        staging.resolve().relative_to(_versions_dir(root).resolve())
    except ValueError:
        path.replace(path.with_name("pending.failed.json"))
        return {"applied": False, "error": "staging fora da instalação"}

    current = read_current(root)
    if target.exists():
        if str(current.get("version") or "") == version:
            _remove_tree(staging)
            path.unlink(missing_ok=True)
            return {"applied": False, "already": True, "version": version}
        _remove_tree(target)

    previous = str(data.get("previous") or "").strip() or None
    mode = str(data.get("mode") or "frozen")
    entry = str(data.get("entry") or "SimNavApp.exe")
    _versions_dir(root).mkdir(parents=True, exist_ok=True)
    os.replace(staging, target)
    _write_current(root, version, previous, mode, entry)
    path.unlink(missing_ok=True)
    _cleanup_versions(root)
    logging.info("Versão %s ativada (anterior: %s)", version, previous)
    return {
        "applied": True,
        "version": version,
        "previous": previous,
        "mode": mode,
        "entry": entry,
        "target": str(target),
    }


def _cleanup_versions(root: Path) -> None:
    base = _versions_dir(root)
    if not base.is_dir():
        return
    current = read_current(root)
    keep = {
        str(current.get("version") or ""),
        str(current.get("previous") or ""),
    }
    keep.discard("")
    for entry in base.iterdir():
        if not entry.is_dir():
            continue
        if entry.name.startswith(".staging-"):
            try:
                age = time.time() - entry.stat().st_mtime
            except OSError:
                continue
            if age > 24 * 3600:
                _remove_tree(entry)
            continue
        if VERSION_RE.match(entry.name) and entry.name not in keep:
            _remove_tree(entry)


def _rollback() -> Optional[str]:
    try:
        root = layout_install_root()
        current = read_current(root)
        previous = str(current.get("previous") or "").strip()
        if not previous or not (_versions_dir(root) / previous).is_dir():
            return None
        _write_current(
            root,
            previous,
            None,
            str(current.get("mode") or "frozen"),
            str(current.get("entry") or "SimNavApp.exe"),
        )
        logging.warning("Rollback para a versão %s", previous)
        return previous
    except Exception:  # noqa: BLE001 - sem rollback disponível
        logging.exception("Falha no rollback")
        return None


# ---------------------------------------------------------------------------
# Interface
# ---------------------------------------------------------------------------


INTRO_MAX_WAIT_MS = 12000

# Vinheta de abertura: a janela já nasce tocando o vídeo, enquanto o backend
# carrega a base. Nada de splash com a marca antes do vídeo.
INTRO_HTML = """<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>SimNav</title>
<style>
  html,body{height:100%;margin:0;background:#000;overflow:hidden}
  #intro-video{position:absolute;inset:0;width:100%;height:100%;
    object-fit:contain;background:#000}
</style></head>
<body>
<video id="intro-video" src="__VIDEO__" preload="auto" playsinline></video>
<script>
(function () {
  var video = document.getElementById("intro-video");
  var done = false;
  function finish() {
    if (done) return;
    done = true;
    window.__simnavIntroDone = true;
  }
  function fallback() {
    var seconds = (isFinite(video.duration) && video.duration > 0) ? video.duration : 4;
    setTimeout(finish, Math.round(seconds * 1000) + 400);
  }
  function playMuted() {
    try { video.muted = true; } catch (e) {}
    var attempt = null;
    try { attempt = video.play(); } catch (e) {}
    if (attempt && typeof attempt.catch === "function") attempt.catch(finish);
    else if (!attempt) finish();
  }
  function play() {
    try { video.muted = false; video.volume = 1; } catch (e) {}
    var attempt = null;
    try { attempt = video.play(); } catch (e) {}
    if (attempt && typeof attempt.catch === "function") attempt.catch(playMuted);
    else if (!attempt) playMuted();
  }
  video.addEventListener("ended", finish, { once: true });
  video.addEventListener("error", finish, { once: true });
  if (video.readyState >= 2) play();
  else video.addEventListener("canplay", play, { once: true });
  setTimeout(finish, 20000);
})();
</script></body></html>"""

BLANK_HTML = (
    '<!doctype html><html><head><meta charset="utf-8"><title>SimNav</title>'
    '<style>html,body{height:100%;margin:0;background:#000}</style></head>'
    '<body><script>window.__simnavIntroDone=true;</script></body></html>'
)


def _intro_video_path(code_dir: Path) -> Optional[Path]:
    roots = [code_dir, install_dir()]
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        roots.append(Path(meipass))
    relative = (
        Path("_internal") / "simnav" / "static" / "assets" / "intro" / "intro.mp4",
        Path("simnav") / "static" / "assets" / "intro" / "intro.mp4",
    )
    for root in roots:
        for rel in relative:
            candidate = root / rel
            if candidate.is_file():
                return candidate
    return None


def _intro_page(data_dir: Path, code_dir: Path) -> Optional[str]:
    video = _intro_video_path(code_dir)
    page = data_dir / "launch-intro.html"
    try:
        if video is None:
            page.write_text(BLANK_HTML, encoding="utf-8")
        else:
            page.write_text(
                INTRO_HTML.replace("__VIDEO__", video.as_uri()), encoding="utf-8"
            )
        return page.as_uri()
    except OSError:
        logging.exception("Não foi possível preparar a vinheta de abertura")
        return None


def _configure_webview_environment() -> None:
    """Permite que a vinheta toque som sozinha dentro da janela do app.

    O Chromium bloqueia áudio sem gesto do usuário. No WebView2 dá para liberar
    por linha de comando; o navegador comum (modo desenvolvimento) continua
    sujeito à política padrão.
    """
    if os.name != "nt":
        return
    args = os.environ.get("WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS", "").strip()
    flag = "--autoplay-policy=no-user-gesture-required"
    if flag not in args:
        os.environ["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"] = (
            (args + " " + flag).strip() if args else flag
        )


def _start_window(
    url: str,
    *,
    debug: bool,
    restart_event: Optional[threading.Event] = None,
    boot: Optional[object] = None,
    intro_url: Optional[str] = None,
) -> str:
    try:
        import webview
    except Exception:  # noqa: BLE001 - segue no navegador
        logging.warning("pywebview indisponível; abrindo no navegador padrão")
        return "unavailable"
    _boot_mark("webview importado")
    try:
        _configure_webview_environment()
        if boot is None:
            window = webview.create_window(
                APP_NAME,
                url,
                width=1440,
                height=900,
                min_size=(1024, 600),
                maximized=True,
            )
        else:
            # Abertura: a base de navegação pode levar alguns segundos. A
            # janela já nasce tocando a vinheta e só então troca para o app;
            # o vídeo cobre o carregamento sem uma tela com a marca.
            window = webview.create_window(
                APP_NAME,
                intro_url or "about:blank",
                width=1440,
                height=900,
                min_size=(1024, 600),
                maximized=True,
            )
        stop_watch = threading.Event()
        _boot_mark("janela criada")

        def watch_restart():
            if restart_event is None:
                return
            while not stop_watch.wait(0.25):
                if restart_event.is_set():
                    try:
                        window.destroy()
                    except Exception:  # noqa: BLE001 - janela já fechada
                        logging.exception("Falha ao fechar a janela para atualizar")
                    return

        threading.Thread(
            target=watch_restart, name="simnav-restart-watch", daemon=True
        ).start()

        def run_boot():
            _boot_mark("loop da interface iniciado")
            ok = False
            started = time.monotonic()
            try:
                ok = bool(boot())
            except Exception:  # noqa: BLE001 - falha vai para o log
                logging.exception("Falha ao preparar o SimNav")
            if ok and intro_url:
                # Espera a vinheta terminar (ou o limite de segurança). Assim o
                # vídeo não é cortado no meio e o usuário nunca vê a marca
                # estática antes dele.
                deadline = started + INTRO_MAX_WAIT_MS / 1000.0
                bridge_errors = 0
                while time.monotonic() < deadline:
                    try:
                        if window.evaluate_js("window.__simnavIntroDone === true"):
                            break
                        bridge_errors = 0
                    except Exception:  # noqa: BLE001 - janela ainda carregando
                        bridge_errors += 1
                        if bridge_errors >= 12:
                            # Sem ponte JS na página: usa a duração conhecida da
                            # vinheta e segue, em vez de prender a abertura.
                            video_end = started + 4.6
                            while time.monotonic() < video_end:
                                time.sleep(0.1)
                            break
                    time.sleep(0.12)
            try:
                if ok:
                    target = url + ("&" if "?" in url else "?") + "intro=played"
                    window.load_url(target)
                else:
                    window.destroy()
            except Exception:  # noqa: BLE001 - janela já fechada
                logging.exception("Falha ao trocar a tela do SimNav")

        try:
            # private_mode=False preserva localStorage/preferências entre execuções.
            webview.start(run_boot if boot is not None else None,
                          debug=debug, private_mode=False)
        finally:
            stop_watch.set()
    except Exception:  # noqa: BLE001 - WebView2 ausente, driver etc.
        logging.exception("Falha ao abrir a janela; usando o navegador padrão")
        return "unavailable"
    return "restart" if restart_event is not None and restart_event.is_set() else "closed"


def _start_browser(
    url: str, restart_event: Optional[threading.Event] = None
) -> str:
    webbrowser.open(url)
    try:
        while True:
            if restart_event is not None and restart_event.is_set():
                return "restart"
            time.sleep(0.5)
    except KeyboardInterrupt:
        return "closed"


def _prepare_runtime():
    layout = resolve_layout()
    code_dir = layout["code_dir"]
    data_dir = layout["data_dir"]
    data_dir.mkdir(parents=True, exist_ok=True)
    os.environ["SIMNAV_CODE_DIR"] = str(code_dir)
    os.environ["SIMNAV_DATA_DIR"] = str(data_dir)
    if str(code_dir) not in sys.path:
        sys.path.insert(0, str(code_dir))
    log_path = configure_logging(data_dir)
    logging.info(
        "SimNav %s | mode=%s | code=%s | data=%s | log=%s",
        layout["version"],
        layout["mode"],
        code_dir,
        data_dir,
        log_path,
    )
    _boot_mark("runtime preparado")
    return layout, code_dir, data_dir, log_path


def _spawn_new(argv: list) -> None:
    """Reabre o launcher já com a versão ativa no ``current.json``."""
    if getattr(sys, "frozen", False):
        command = [sys.executable] + list(argv)
    else:
        command = [sys.executable, str(Path(__file__).resolve())] + list(argv)
    logging.info("Reabrindo o SimNav: %s", command)
    kwargs: Dict[str, Any] = {"close_fds": True, "cwd": str(install_dir())}
    if os.name == "nt":
        kwargs["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0)
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen(command, **kwargs)


def _fail_with_rollback(message: str, log_path: Path, argv: list) -> int:
    previous = _rollback()
    if previous:
        _message(f"{message}\n\nVoltando para a versão {previous}.")
        _spawn_new(argv)
        return 0
    _message(f"{message}\n\nConsulte o log em:\n{log_path}")
    return 1


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(description="Launcher do SimNav")
    parser.add_argument(
        "--browser",
        action="store_true",
        help="abre no navegador padrão em vez da janela própria",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="habilita o inspetor da janela (WebView2)",
    )
    raw_argv = list(argv) if argv is not None else sys.argv[1:]
    args = parser.parse_args(raw_argv)

    while True:
        layout, code_dir, data_dir, log_path = _prepare_runtime()
        lock = InstanceLock(data_dir / "simnav.lock")
        owns_lock = lock.acquire()
        port = read_port(data_dir)
        url = server_url(port)
        # Instância viva responde em milissegundos; não vale esperar 1,5 s
        # quando a porta está livre no início do launcher.
        running = app_version(url, timeout=0.3) is not None

        if not owns_lock or running:
            if not running:
                # Reabrir logo depois de fechar não pode falhar: a instância
                # anterior pode estar terminando de encerrar o backend.
                waited = wait_for_previous_instance(lock, url)
                if waited == "lock":
                    lock.release()
                    continue
                if waited == "server":
                    running = True
            logging.info("SimNav já está em execução em %s", url)
            if not running and not wait_for_server(url, timeout=5.0):
                _message(
                    "O SimNav já está aberto, mas o servidor não respondeu.\n"
                    "Feche as outras instâncias e tente novamente."
                )
                lock.release()
                return 1
            try:
                if args.browser:
                    _start_browser(url)
                elif _start_window(
                    url, debug=args.debug, restart_event=None
                ) == "unavailable":
                    _window_error()
            finally:
                lock.release()
            return 0

        # Uma atualização preparada na sessão anterior é ativada antes de abrir.
        pending = _apply_pending()
        if pending and pending.get("applied"):
            lock.release()
            _spawn_new(raw_argv)
            return 0
        if pending and pending.get("error"):
            logging.error("Atualização pendente ignorada: %s", pending["error"])

        backend = Backend(
            code_dir, data_dir, mode=layout["mode"], entry=layout["entry"]
        )
        try:
            backend.start()
        except Exception as exc:  # noqa: BLE001 - falha de instalação
            logging.exception("Não foi possível iniciar o SimNav")
            lock.release()
            return _fail_with_rollback(
                f"Não foi possível iniciar o SimNav:\n\n{exc}", log_path, raw_argv
            )
        _boot_mark("backend iniciado")

        boot_state: Dict[str, Any] = {"ok": None}
        start_error: Optional[str] = None
        try:
            if args.browser:
                if not backend.wait():
                    start_error = str(backend.error) if backend.error else "sem resposta"
                    reason = "closed"
                else:
                    reason = _start_browser(url, backend.restart_event)
            else:
                # Caso normal: o backend já respondeu e a janela abre direto.
                # Na primeira execução a base ainda está carregando; abre a
                # vinheta imediatamente em vez de esperar o servidor.
                # Uma única sonda rápida: se o backend já estiver pronto, abre
                # direto; senão a vinheta cobre o carregamento. Não usar o
                # laço de espera aqui, que sempre gastaria ~0,5 s.
                ready = app_version(url, timeout=0.15) is not None
                _boot_mark("sonda do backend")
                boot = None
                intro_url = None
                if not ready:
                    intro_url = _intro_page(data_dir, code_dir)

                    def boot() -> bool:
                        # Primeira execução com a base fria pode baixar dados;
                        # 180 s cobrem máquinas lentas sem travar para sempre.
                        ok = backend.wait(timeout=180.0)
                        boot_state["ok"] = ok
                        if not ok:
                            boot_state["error"] = (
                                str(backend.error) if backend.error else "sem resposta"
                            )
                        return ok

                _boot_mark("abrindo janela")
                reason = _start_window(
                    url,
                    debug=args.debug,
                    restart_event=backend.restart_event,
                    boot=boot,
                    intro_url=intro_url,
                )
                if reason == "unavailable":
                    _window_error()
                    reason = "closed"
                if boot is not None and boot_state.get("ok") is False:
                    start_error = str(boot_state.get("error") or "sem resposta")
        finally:
            backend.stop()
            # A limpeza de versões antigas pode remover gigabytes. Deixá-la para
            # o fechamento evita disputar disco com a abertura da vinheta.
            _cleanup_versions(layout_install_root())
            lock.release()

        if start_error:
            return _fail_with_rollback(
                f"O SimNav não iniciou ({start_error}).", log_path, raw_argv
            )

        if reason != "restart":
            return 0

        if _pending_path().is_file():
            applied = _apply_pending()
            if applied and applied.get("applied"):
                _spawn_new(raw_argv)
                return 0
            logging.error(
                "Falha ao aplicar a atualização: %s",
                (applied or {}).get("error") or "pendente inválido",
            )
            _message(
                "A atualização foi baixada, mas não pôde ser aplicada.\n\n"
                f"Consulte o log em:\n{log_path}"
            )
            return 1

        _message(
            "O SimNav foi encerrado inesperadamente.\n\n"
            f"Consulte o log em:\n{log_path}"
        )
        return 1


def _window_error() -> None:
    _message(
        "O SimNav não conseguiu abrir a janela.\n\n"
        "Isso normalmente acontece quando o Microsoft Edge WebView2 não está "
        "instalado ou está corrompido.\n\n"
        "Execute o instalador do SimNav novamente: ele instala o WebView2 "
        "automaticamente.\n\n"
        "Se o problema continuar, fale com o suporte."
    )


def _message(text: str) -> None:
    print(text, file=sys.stderr)
    if os.name == "nt":
        try:
            import ctypes

            ctypes.windll.user32.MessageBoxW(None, text, APP_NAME, 0x10)
        except Exception:  # noqa: BLE001 - sem interface, fica o stderr
            pass


if __name__ == "__main__":
    raise SystemExit(main())
