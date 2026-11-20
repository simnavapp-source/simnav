import threading
import time
from collections import deque

from .base import TelemetrySource, empty_state
from .common import valid_position
from .mock import MockSource
from .msfs import MSFSSource
from .xplane import XPlaneSource
from .xplane_web import XPlaneWebSource

PHASE_SEARCHING = "procurando"
PHASE_CONNECTED = "conectado"
PHASE_NO_SIGNAL = "sem sinal"
NO_SIGNAL_GRACE_S = 8.0


def _source_running(source):
    if source is None:
        return False
    checker = getattr(source, "is_running", None)
    if callable(checker):
        return bool(checker())
    thread = getattr(source, "_thread", None)
    return bool(thread and thread.is_alive())


class TelemetryManager:
    def __init__(self, config):
        self.config = config
        self.xplane_web = None
        self.xplane = None
        self.msfs = None
        self.mock = None
        telemetry_cfg = config.get("telemetry", {})
        self.source_name = telemetry_cfg.get("source", "auto")
        self.debug_enabled = bool(telemetry_cfg.get("debug"))
        self._debug = deque(maxlen=120)

        self._lock = threading.RLock()
        self._stop = threading.Event()
        self._supervisor = None
        self._phase = PHASE_SEARCHING
        self._ever_connected = False
        self._last_live = 0.0
        self._active_name = None
        self._web_lost_at = time.time()

        xplane_cfg = config.get("xplane", {})
        if xplane_cfg.get("enabled", True):
            log = self._debug_log
            self.xplane_web = XPlaneWebSource(
                host=xplane_cfg.get("host", "127.0.0.1"),
                port=xplane_cfg.get("web_port", 8086),
                ports=xplane_cfg.get("web_ports"),
                frequency_hz=xplane_cfg.get("frequency_hz", 10),
                rest_hz=xplane_cfg.get("web_rest_hz", 5),
                log_callback=log,
            )
            self.xplane = XPlaneSource(
                host=xplane_cfg.get("host", "127.0.0.1"),
                port=xplane_cfg.get("port", 49000),
                frequency_hz=xplane_cfg.get("frequency_hz", 10),
            )

        msfs_cfg = config.get("msfs", {})
        if msfs_cfg.get("enabled", True):
            self.msfs = MSFSSource(poll_hz=msfs_cfg.get("poll_hz", 10))

        if telemetry_cfg.get("mock"):
            self.mock = MockSource()

    # ---------------------------------------------------------------- logging
    def _debug_log(self, message):
        if not self.debug_enabled:
            return
        with self._lock:
            self._debug.append({"at": time.time(), "message": str(message)})

    def set_debug(self, enabled):
        self.debug_enabled = bool(enabled)
        self.config.setdefault("telemetry", {})["debug"] = self.debug_enabled
        if self.debug_enabled:
            self._debug_log("debug habilitado")

    def debug_entries(self):
        with self._lock:
            return list(self._debug)

    # -------------------------------------------------------------- lifecycle
    def start(self):
        with self._lock:
            if _source_running(self._supervisor):
                return
            self._stop.clear()
            self._web_lost_at = time.time()

        name = self.source_name
        if name == "mock":
            self._ensure_mock()
        elif name == "xplane_web" and self.xplane_web:
            self.xplane_web.start()
        elif name == "xplane" and self.xplane:
            self.xplane.start()
        elif name == "msfs" and self.msfs:
            self.msfs.start()
        else:
            if self.xplane_web:
                self.xplane_web.start()
            if self.msfs:
                self.msfs.start()

        self._supervisor = threading.Thread(
            target=self._supervisor_loop, name="telemetry-manager", daemon=True
        )
        self._supervisor.start()

    def stop(self):
        self._stop.set()
        supervisor = self._supervisor
        if supervisor and supervisor.is_alive():
            supervisor.join(timeout=2.0)
        self._supervisor = None
        for source in self._all_sources():
            try:
                source.stop()
            except Exception:
                pass

    def _all_sources(self):
        return [s for s in (self.xplane_web, self.xplane, self.msfs, self.mock) if s]

    def _stop_sources(self):
        for source in self._all_sources():
            try:
                source.stop()
            except Exception:
                pass

    def set_source(self, name):
        allowed = {"auto", "xplane_web", "xplane", "msfs", "mock"}
        if name not in allowed:
            return
        was_running = _source_running(self._supervisor)
        if was_running:
            self.stop()
        self.source_name = name
        self.config.setdefault("telemetry", {})["source"] = name
        with self._lock:
            self._phase = PHASE_SEARCHING
            self._ever_connected = False
            self._last_live = 0.0
            self._active_name = None
        if name == "mock":
            self._ensure_mock()
        if was_running:
            self.start()

    def _ensure_mock(self):
        if self.mock is None:
            self.mock = MockSource()
        if not _source_running(self.mock):
            self.mock.start()
        return self.mock

    # ------------------------------------------------------------- supervisor
    def _supervisor_loop(self):
        while not self._stop.is_set():
            try:
                if self.source_name == "auto":
                    self._auto_tick()
                else:
                    self._explicit_tick()
            except Exception as exc:
                self._debug_log("manager: " + str(exc))
            self._stop.wait(0.25)

    def _auto_tick(self):
        web_state = self.xplane_web.get_state() if self.xplane_web else empty_state("xplane_web")
        udp_state = self.xplane.get_state() if self.xplane else empty_state("xplane")
        msfs_state = self.msfs.get_state() if self.msfs else empty_state("msfs")

        web_live = bool(web_state.get("connected")) and valid_position(
            web_state.get("latitude"), web_state.get("longitude")
        )
        udp_live = bool(udp_state.get("connected")) and valid_position(
            udp_state.get("latitude"), udp_state.get("longitude")
        )
        msfs_live = bool(msfs_state.get("connected")) and valid_position(
            msfs_state.get("latitude"), msfs_state.get("longitude")
        )
        now = time.time()

        if web_live:
            self._web_lost_at = now
            if self.xplane and _source_running(self.xplane):
                self.xplane.stop()
                self._debug_log("UDP desativado: Web API ativa")
        else:
            if self._web_lost_at == 0.0 or self._web_lost_at > now:
                self._web_lost_at = now
            if (
                self.xplane
                and not _source_running(self.xplane)
                and now - self._web_lost_at >= 1.5
            ):
                self.xplane.start()
                self._debug_log("UDP ativado como fonte secundária")

        if not (web_live or udp_live) and self.msfs and not _source_running(self.msfs):
            self.msfs.start()

        state = None
        active = None
        if web_live:
            active, state = self.xplane_web, web_state
        elif udp_live:
            active, state = self.xplane, udp_state
        elif msfs_live:
            active, state = self.msfs, msfs_state
        elif self.xplane_web:
            active, state = self.xplane_web, web_state
        elif self.xplane:
            active, state = self.xplane, udp_state
        elif self.msfs:
            active, state = self.msfs, msfs_state

        with self._lock:
            self._active_name = active.name if active else None
        self._update_phase(state, bool(web_live or udp_live or msfs_live))

    def _explicit_tick(self):
        source = self._source_for(self.source_name)
        state = source.get_state() if source else empty_state(self.source_name)
        if self.source_name == "mock":
            source = self._ensure_mock()
            state = source.get_state()
        live = bool(state.get("connected")) and valid_position(
            state.get("latitude"), state.get("longitude")
        )
        with self._lock:
            self._active_name = source.name if source else self.source_name
        self._update_phase(state, live)

    def _source_for(self, name):
        return {
            "xplane_web": self.xplane_web,
            "xplane": self.xplane,
            "msfs": self.msfs,
            "mock": self.mock,
        }.get(name)

    def _update_phase(self, state, live):
        now = time.time()
        with self._lock:
            was_live = self._ever_connected
            if live:
                self._ever_connected = True
                self._last_live = now
                self._phase = PHASE_CONNECTED
            elif self._ever_connected:
                if now - self._last_live <= NO_SIGNAL_GRACE_S:
                    self._phase = PHASE_NO_SIGNAL
                else:
                    self._ever_connected = False
                    self._phase = PHASE_SEARCHING
            else:
                self._phase = PHASE_SEARCHING
            if was_live and not self._ever_connected:
                self._debug_log("sem sinal: voltando à procura")

    # ------------------------------------------------------------------- state
    def get_state(self):
        name = self.source_name
        if name == "auto":
            with self._lock:
                active_name = self._active_name
            source = self._source_for(active_name) if active_name else self.xplane_web
            if source is None:
                source = self.xplane or self.msfs
            state = source.get_state() if source else empty_state(None)
        else:
            source = self._source_for(name)
            if name == "mock":
                source = self._ensure_mock()
            state = source.get_state() if source else empty_state(name)

        state = dict(state)
        with self._lock:
            phase = self._phase
            active_name = self._active_name or state.get("source") or name
        state["configured_source"] = name
        state["source"] = state.get("source") or active_name
        state["active_source"] = active_name
        state["connection_phase"] = phase
        state["phase"] = phase
        return state

    def status(self):
        state = self.get_state()
        result = {
            "source": state.get("active_source") or self.source_name,
            "configured_source": self.source_name,
            "phase": self._phase,
            "active_source": state.get("active_source"),
            "transport": state.get("transport"),
            "port": state.get("port"),
            "update_rate_hz": state.get("update_rate_hz", 0.0),
            "last_update_at": state.get("last_update_at", 0.0),
            "error": state.get("error"),
            "telemetry_invalid": bool(state.get("telemetry_invalid")),
            "telemetry_invalid_reasons": list(state.get("telemetry_invalid_reasons") or []),
            "debug_enabled": self.debug_enabled,
            "sources": {},
        }
        for key, source in (
            ("xplane_web", self.xplane_web),
            ("xplane", self.xplane),
            ("msfs", self.msfs),
        ):
            if source is None:
                result["sources"][key] = {"enabled": False}
                continue
            source_state = source.get_state()
            result["sources"][key] = {
                "enabled": True,
                "available": source.available(),
                "connected": bool(source_state.get("connected")),
                "error": source_state.get("error"),
                "worker_alive": _source_running(source),
                "transport": source_state.get("transport"),
                "port": source_state.get("port"),
            }
        result["sources"]["mock"] = {"enabled": self.mock is not None}
        return result

    def debug_snapshot(self):
        """Reúne o estado agregado e os detalhes brutos de cada fonte."""
        state = self.get_state()
        with self._lock:
            active_name = self._active_name
            phase = self._phase
        sources = {}
        for key, source in (
            ("xplane_web", self.xplane_web),
            ("xplane", self.xplane),
            ("msfs", self.msfs),
            ("mock", self.mock),
        ):
            if source is None:
                continue
            try:
                sources[key] = source.debug_snapshot()
            except Exception as exc:
                sources[key] = {
                    "available": False,
                    "source": key,
                    "telemetry": source.get_state(),
                    "datarefs": [],
                    "error": str(exc),
                }
        active = active_name or state.get("source")
        result = {
            "at": time.time(),
            "phase": phase,
            "configured_source": self.source_name,
            "active_source": active,
            "sources": sources,
            "telemetry": state,
        }
        # Espelha os metadados da fonte ativa no topo para o painel não precisar
        # saber qual transporte está selecionado.
        active_snapshot = sources.get(active) or {}
        for key in (
            "available", "source", "transport", "port", "host", "last_update_at",
            "resolved_at", "session_generation", "rediscover_seconds", "connected",
            "error", "datarefs", "auxiliary_datarefs",
        ):
            if key in active_snapshot:
                result[key] = active_snapshot[key]
        return result
