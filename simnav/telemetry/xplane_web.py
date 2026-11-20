"""Fonte de telemetria usando a Web API local do X-Plane 12.

A Web API expõe REST em ``http://host:8086/api/v3`` e WebSocket em
``ws://host:8086/api/v3``. Os IDs dos datarefs mudam a cada sessão do
simulador, por isso são resolvidos pelo nome antes de assinar as atualizações.
"""

import collections
import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from .base import TelemetrySource, empty_state
from .common import M_TO_FT, finite_number, telemetry_state_from_raw, valid_position
from .xplane import DATAREFS

# A Web API não aceita o sufixo de índice usado pelo RREF/UDP. O dataref é
# um array e o primeiro elemento é lido por ``_merge_values``/REST.
WEB_DATAREFS = dict(DATAREFS)
WEB_DATAREFS["fuel_flow_kgs"] = "sim/cockpit2/engine/indicators/fuel_flow_kg_sec"

# Datarefs auxiliares lidos SOMENTE pelo painel de diagnóstico. Eles explicam
# o sistema de coordenadas local, mas nunca são usados como posição da aeronave.
DEBUG_DATAREFS = {
    "local_x_m": "sim/flightmodel/position/local_x",
    "local_y_m": "sim/flightmodel/position/local_y",
    "local_z_m": "sim/flightmodel/position/local_z",
    "lat_ref_deg": "sim/flightmodel/position/lat_ref",
    "lon_ref_deg": "sim/flightmodel/position/lon_ref",
}


class XPlaneWebSource(TelemetrySource):
    name = "xplane_web"

    def __init__(
        self,
        host="127.0.0.1",
        port=8086,
        ports=None,
        frequency_hz=10,
        rest_hz=5,
        timeout=0.8,
        stale_seconds=2.5,
        log_callback=None,
    ):
        self.host = host
        self.port = int(port)
        self.ports = [int(p) for p in (ports or []) if str(p).isdigit()]
        self.frequency_hz = max(1, int(frequency_hz))
        self.rest_hz = max(1, int(rest_hz))
        self.timeout = max(0.2, float(timeout))
        self.stale_seconds = max(1.0, float(stale_seconds))
        self._log = log_callback if callable(log_callback) else (lambda _msg: None)

        self._thread = None
        self._stop = threading.Event()
        self._lock = threading.RLock()
        self._raw = {}
        self._state = empty_state(self.name)
        self._last_rx = 0.0
        self._last_error = None
        self._transport = None
        self._active_port = None
        self._samples = collections.deque(maxlen=64)

        # Os IDs da Web API são por sessão do X-Plane. O mapa resolvido e o
        # timestamp ficam aqui apenas para diagnóstico; os valores crus vivem
        # em ``_raw`` e são descartados sempre que a sessão é invalidada.
        self._resolved = {}
        self._resolved_at = 0.0
        self._session_generation = 0
        self.rediscover_seconds = 5.0
        self._aux_cache = {"at": 0.0, "port": None, "rows": []}

    # ------------------------------------------------------------------ API
    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run, name="xplane-web-telemetry", daemon=True
        )
        self._thread.start()
        self._log("Web API:Varredura iniciada")

    def stop(self):
        self._stop.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)
        self._thread = None
        with self._lock:
            self._state["connected"] = False
            self._transport = None
            self._active_port = None

    def is_running(self):
        return bool(self._thread and self._thread.is_alive())

    def available(self):
        return True

    def get_state(self):
        with self._lock:
            state = dict(self._state)
            connected = bool(state.get("connected"))
            if connected and time.time() - self._last_rx > self.stale_seconds:
                state["connected"] = False
            state["last_update_at"] = self._last_rx
            state["update_rate_hz"] = self._rate_hz()
            state["transport"] = self._transport
            state["port"] = self._active_port
            state["error"] = self._last_error
            return state

    # -------------------------------------------------------------- helpers
    def _debug(self, message):
        self._log("Web API:" + str(message))

    def _rate_hz(self):
        now = time.time()
        while self._samples and now - self._samples[0] > 3.0:
            self._samples.popleft()
        if len(self._samples) < 2:
            return 0.0
        span = self._samples[-1] - self._samples[0]
        return round((len(self._samples) - 1) / span, 1) if span > 0 else 0.0

    def _name_to_key(self):
        """Mapeia o nome X-Plane para a chave curta usada em ``_raw``."""
        return {dataref: key for key, dataref in WEB_DATAREFS.items()}

    def _port_candidates(self):
        candidates = []
        for port in [self.port] + self.ports + list(range(8086, 8091)):
            if port not in candidates:
                candidates.append(port)
        return candidates

    def _http_json(self, port, path, params=None, timeout=None):
        url = "http://{}:{}{}".format(self.host, port, path)
        if params:
            url += "?" + urllib.parse.urlencode(params)
        request = urllib.request.Request(
            url,
            headers={"Accept": "application/json", "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=timeout or self.timeout) as response:
            return json.loads(response.read().decode("utf-8", "replace"))

    def _find_port(self):
        for port in self._port_candidates():
            if self._stop.is_set():
                return None
            try:
                payload = self._http_json(port, "/api/capabilities")
            except (OSError, urllib.error.URLError, ValueError, TimeoutError):
                continue
            versions = (((payload or {}).get("api") or {}).get("versions")) or []
            version = (((payload or {}).get("x-plane") or {}).get("version")) or ""
            if "v1" in versions or "v3" in versions:
                if version:
                    return port
        return None

    def _resolve_datarefs(self, port):
        """Resolve cada dataref separadamente.

        A Web API responde 404 para a consulta inteira quando um dos nomes
        filtrados não existe, então uma falha isolada não pode derrubar a fonte.
        """
        by_name = {}
        missing = []
        for key, name in WEB_DATAREFS.items():
            try:
                payload = self._http_json(
                    port, "/api/v3/datarefs", [("filter[name]", name)]
                )
            except (OSError, urllib.error.URLError, ValueError, TimeoutError):
                missing.append(key)
                continue
            records = (payload or {}).get("data") or []
            for record in records:
                dref_id = record.get("id")
                if record.get("name") == name and dref_id is not None:
                    by_name[name] = (int(dref_id), record.get("value_type"))
                    break
            else:
                missing.append(key)
        if missing:
            self._debug("datarefs indisponíveis: " + ", ".join(missing))
        if by_name:
            ids = ", ".join(
                "{}={}".format(name.split("/")[-1], v[0])
                for name, v in by_name.items()
            )
            self._debug("ids resolvidos: " + ids)
        if not by_name:
            self._debug("nenhum dataref disponível (voo ainda não carregado)")
        return by_name

    @staticmethod
    def _ids_signature(by_name):
        return tuple(sorted((name, int(info[0])) for name, info in by_name.items()))

    def _remember_resolved(self, by_name):
        with self._lock:
            old = self._ids_signature(self._resolved)
            self._resolved = dict(by_name)
            self._resolved_at = time.time()
            new = self._ids_signature(by_name)
            if old and new != old:
                self._session_generation += 1
                self._debug("IDs da Web API mudaram (nova sessão do simulador)")
            elif not old and new:
                self._session_generation += 1

    def _invalidate_session(self, reason):
        """Descarta valores e IDs da sessão anterior; nunca reaproveitá-los."""
        with self._lock:
            discarded = len(self._raw)
            self._raw.clear()
            self._resolved = {}
            self._resolved_at = 0.0
            self._state["connected"] = False
            self._state["telemetry_invalid"] = False
            self._state["telemetry_invalid_reasons"] = []
        self._announced = False
        self._debug("sessão invalidada: {} ({} valores descartados)".format(
            reason, discarded
        ))

    def _refresh_ids(self, port, by_name):
        """Re-resolve por nome e devolve (mapa, mudou)."""
        fresh = self._resolve_datarefs(port)
        if not fresh:
            return None, False
        changed = self._ids_signature(fresh) != self._ids_signature(by_name)
        self._remember_resolved(fresh)
        return fresh, changed

    def _debug_aux_rows(self, port):
        """Resolve/le os datarefs auxiliares só para o painel, com cache curto.

        São consultas separadas do fluxo de telemetria: uma falha aqui nunca
        afeta a posição publicada nem a conexão.
        """
        if port is None:
            return []
        now = time.time()
        with self._lock:
            cached = self._aux_cache
            if cached["port"] == port and now - cached["at"] < 4.0:
                return list(cached["rows"])

        rows = []
        for key, name in DEBUG_DATAREFS.items():
            row = {
                "key": key,
                "dataref": name,
                "dataref_id": None,
                "value_type": None,
                "raw": None,
                "used_as_aircraft_position": False,
                "diagnostic_only": True,
            }
            try:
                payload = self._http_json(
                    port, "/api/v3/datarefs", [("filter[name]", name)], timeout=0.35
                )
                record = None
                for item in (payload or {}).get("data") or []:
                    if item.get("name") == name and item.get("id") is not None:
                        record = item
                        break
                if record is not None:
                    dref_id = int(record["id"])
                    row["dataref_id"] = str(dref_id)
                    row["value_type"] = record.get("value_type")
                    value_payload = self._http_json(
                        port,
                        "/api/v3/datarefs/{}/value".format(dref_id),
                        timeout=0.35,
                    )
                    value = (value_payload or {}).get("data")
                    if isinstance(value, list):
                        value = value[0] if value else None
                    row["raw"] = value
            except Exception as exc:
                row["error"] = str(exc)
            rows.append(row)

        with self._lock:
            self._aux_cache = {"at": time.time(), "port": port, "rows": list(rows)}
        return rows

    @staticmethod
    def _row_conversion(key, raw, state):
        """Devolve (valor convertido, unidade) sem alterar o valor bruto."""
        if key == "elevation_m":
            return state.get("altitude_msl_ft"), "ft"
        if key == "y_agl_m":
            return state.get("altitude_agl_ft"), "ft"
        if key == "gs_ms":
            return state.get("groundspeed_kt"), "kt"
        if key == "tas_ms":
            return state.get("true_airspeed_kt"), "kt"
        if key == "vvi_ms":
            return state.get("vertical_speed_fpm"), "fpm"
        if key == "qnh_inhg":
            return state.get("qnh_hpa"), "hPa"
        if key == "fuel_flow_kgs":
            return state.get("fuel_flow_kg_h"), "kg/h"
        if key == "true_psi":
            return state.get("heading_true_deg"), "deg"
        if key == "mag_psi":
            return state.get("heading_mag_deg"), "deg"
        if key == "hpath":
            return state.get("track_deg"), "deg"
        if key in ("latitude", "longitude", "lat_ref_deg", "lon_ref_deg"):
            return raw, "deg"
        if key in ("local_x_m", "local_y_m", "local_z_m"):
            number = finite_number(raw)
            return (number * M_TO_FT) if number is not None else None, "ft"
        return raw, ""

    def debug_snapshot(self):
        """Valores brutos, IDs resolvidos e metadados para o painel de debug."""
        with self._lock:
            state = dict(self._state)
            telemetry = dict(state)
            transport = self._transport
            port = self._active_port
            rows = []
            for key, name in WEB_DATAREFS.items():
                info = self._resolved.get(name)
                rows.append({
                    "key": key,
                    "dataref": name,
                    "dataref_id": str(info[0]) if info else None,
                    "value_type": info[1] if info else None,
                    "raw": self._raw.get(key),
                    "used_as_aircraft_position": True,
                    "diagnostic_only": False,
                })
            snapshot = {
                "available": True,
                "source": self.name,
                "transport": transport,
                "port": port,
                "host": self.host,
                "last_update_at": self._last_rx,
                "resolved_at": self._resolved_at,
                "session_generation": self._session_generation,
                "rediscover_seconds": self.rediscover_seconds,
                "connected": bool(state.get("connected")),
                "error": self._last_error,
                "telemetry": telemetry,
                "datarefs": rows,
            }
        aux_rows = self._debug_aux_rows(port)
        source_label = "Web API" + (" " + str(transport) if transport else "")
        all_rows = list(rows) + aux_rows
        for row in all_rows:
            converted, unit = self._row_conversion(row["key"], row.get("raw"), state)
            row["converted"] = converted
            row["unit"] = unit
            row["source"] = source_label
            row["observed_at"] = self._last_rx
        snapshot["datarefs"] = all_rows
        snapshot["auxiliary_datarefs"] = aux_rows
        return snapshot

    def _merge_values(self, values, id_to_key):
        """Mescla valores e sinaliza IDs que não pertencem à sessão atual."""
        unknown_ids = False
        for raw_id, value in (values or {}).items():
            key = id_to_key.get(str(raw_id))
            if key is None:
                unknown_ids = True
                continue
            if isinstance(value, list):
                self._raw[key] = value[0] if value else None
            else:
                self._raw[key] = value
        return unknown_ids

    def _publish(self, connected, port, transport):
        now = time.time()
        has_position = valid_position(self._raw.get("latitude"), self._raw.get("longitude"))
        live = bool(connected and has_position)
        with self._lock:
            if live:
                self._last_rx = now
                self._samples.append(now)
                self._last_error = None
                self._transport = transport
                self._active_port = port
            elif connected and not has_position:
                self._last_error = "posição inválida"

            state = telemetry_state_from_raw(
                self._raw, self.name, connected=live, timestamp=now if live else self._last_rx
            )
            state["transport"] = transport
            state["port"] = port
            scheme = "ws" if transport == "WebSocket" else "http"
            state["source_detail"] = "Web API {} · {}:{}".format(
                transport or "-", self.host, port or self.port
            )
            state["endpoint"] = "{}://{}:{}/api/v3".format(
                scheme, self.host, port or self.port
            )
            state["last_update_at"] = self._last_rx
            state["update_rate_hz"] = self._rate_hz()
            self._state = state

        if live and not getattr(self, "_announced", False):
            self._announced = True
            self._debug("conectado via {} na porta {}".format(transport, port))
        if not live:
            self._announced = False
        return live

    def _mark_offline(self, message=None):
        if message:
            self._last_error = str(message)
            self._debug(str(message))
        with self._lock:
            self._transport = None
            self._active_port = None
            self._state["connected"] = False
            self._state["transport"] = None
            self._state["port"] = None
            self._state["source_detail"] = "Web API · procurando"
            self._state["error"] = self._last_error
            self._state["last_update_at"] = self._last_rx
            self._state["update_rate_hz"] = self._rate_hz()
        self._announced = False

    # ------------------------------------------------------------ transport
    def _websocket_loop(self, port, by_name):
        try:
            from websockets.sync.client import connect
        except ImportError:
            self._debug("biblioteca websockets indisponível; usando REST")
            return False

        uri = "ws://{}:{}/api/v3".format(self.host, port)
        name_to_key = self._name_to_key()
        id_to_key = {
            str(dref_id): name_to_key[name]
            for name, (dref_id, _value_type) in by_name.items()
            if name in name_to_key
        }
        subscribed = {}
        req_id = int(time.time() * 1000) % 2147483647
        try:
            with connect(
                uri,
                open_timeout=self.timeout,
                close_timeout=1,
                ping_interval=20,
                proxy=None,
                max_size=1048576,
            ) as ws:
                ws.send(json.dumps({
                    "req_id": req_id,
                    "type": "dataref_subscribe_values",
                    "params": {
                        "datarefs": [{"id": dref_id} for dref_id, _ in by_name.values()]
                    },
                }))
                deadline = time.monotonic() + max(2.0, self.timeout * 4)
                while time.monotonic() < deadline and not self._stop.is_set():
                    message = json.loads(
                        ws.recv(timeout=max(0.5, deadline - time.monotonic()))
                    )
                    if message.get("type") == "result" and message.get("req_id") == req_id:
                        if not message.get("success"):
                            self._debug("subscrição recusada: " + str(
                                message.get("error_message") or message.get("error_code")
                            ))
                            return False
                        subscribed = {"ok": True}
                        break
                if not subscribed:
                    return False

                self._publish(True, port, "WebSocket")
                last_unknown_resolve = 0.0
                while not self._stop.is_set():
                    try:
                        message = json.loads(ws.recv(timeout=1.0))
                    except TimeoutError:
                        if time.time() - self._last_rx > self.stale_seconds:
                            self._mark_offline("sem atualizações WebSocket")
                            return False
                        continue
                    kind = message.get("type")
                    if kind == "dataref_update_values":
                        unknown_ids = self._merge_values(message.get("data"), id_to_key)
                        if unknown_ids and time.time() - last_unknown_resolve >= self.rediscover_seconds:
                            # ID novo na sessão: re-resolve por nome e reinicia.
                            # Nunca publica valores novos misturados com os antigos.
                            last_unknown_resolve = time.time()
                            fresh, changed = self._refresh_ids(port, by_name)
                            if changed or not fresh:
                                self._invalidate_session(
                                    "IDs mudaram durante o WebSocket" if changed
                                    else "datarefs indisponíveis no WebSocket"
                                )
                                return True
                        self._publish(True, port, "WebSocket")
                    elif kind == "result" and message.get("success") is False:
                        self._debug("erro WebSocket: " + str(message.get("error_message")))
                        return False
            return False
        except TimeoutError:
            return False
        except Exception as exc:  # websockets, JSON, socket etc.
            self._debug("WebSocket falhou: " + str(exc))
            return False

    def _rest_loop(self, port, by_name):
        """Poll REST, re-resolvendo os nomes periodicamente.

        Um ID antigo pode continuar respondendo HTTP 200 depois que o X-Plane
        troca de sessão, apontando para outro dataref. Por isso a assinatura
        dos IDs é revalidada por nome; qualquer mudança (ou 404) invalida o
        cache e força uma reconexão completa, sem reaproveitar IDs antigos.
        """
        period = 1.0 / self.rest_hz
        errors = 0
        name_to_key = self._name_to_key()
        next_resolve = time.time() + self.rediscover_seconds
        self._publish(True, port, "REST")
        while not self._stop.is_set():
            started = time.time()
            try:
                if time.time() >= next_resolve:
                    fresh, changed = self._refresh_ids(port, by_name)
                    next_resolve = time.time() + self.rediscover_seconds
                    if not fresh:
                        self._debug("REST: não foi possível re-resolver os datarefs")
                        return False
                    by_name = fresh
                    if changed:
                        self._invalidate_session("IDs mudaram durante o REST")
                        return True
                for name, (dref_id, _value_type) in by_name.items():
                    key = name_to_key.get(name)
                    if key is None:
                        continue
                    try:
                        payload = self._http_json(
                            port, "/api/v3/datarefs/{}/value".format(dref_id)
                        )
                    except urllib.error.HTTPError as exc:
                        if exc.code == 404:
                            self._invalidate_session("dataref 404 (sessão trocada)")
                            return True
                        raise
                    value = (payload or {}).get("data")
                    if isinstance(value, list):
                        value = value[0] if value else None
                    self._raw[key] = value
                errors = 0
                self._publish(True, port, "REST")
            except Exception as exc:
                errors += 1
                if errors >= 3:
                    self._debug("REST falhou: " + str(exc))
                    return False
            elapsed = time.time() - started
            if elapsed < period:
                self._stop.wait(period - elapsed)
        return False

    # ------------------------------------------------------------------ loop
    def _run(self):
        delays = (1.0, 2.0, 5.0)
        delay_index = -1
        while not self._stop.is_set():
            try:
                port = self._find_port()
                if port is None:
                    raise ConnectionError("Web API não encontrada")
                # Nova conexão = nova sessão: nada do que foi lido antes pode
                # ser reaproveitado, nem valores, nem IDs.
                self._invalidate_session("nova conexão")
                by_name = self._resolve_datarefs(port)
                if not by_name:
                    raise ConnectionError("nenhum dataref disponível")
                self._remember_resolved(by_name)

                if self._websocket_loop(port, by_name):
                    delay_index = 0
                    continue
                if self._stop.is_set():
                    break
                if self._rest_loop(port, by_name):
                    delay_index = 0
                    continue
                delay_index = 0
            except Exception as exc:
                self._debug(str(exc))
                delay_index = min(delay_index + 1, len(delays) - 1)
            self._mark_offline()
            self._stop.wait(delays[delay_index])
