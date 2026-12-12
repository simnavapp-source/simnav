"""Ponto de entrada do backend empacotado (PyInstaller).

O launcher inicia este executável como processo separado, passando
``SIMNAV_DATA_DIR``, ``SIMNAV_CODE_DIR``, ``SIMNAV_HOST`` e
``SIMNAV_CONTROL_TOKEN``. Em desenvolvimento, ``python run.py`` continua sendo
o ponto de entrada usado no navegador.
"""

from __future__ import annotations

import logging
import os
import threading
import time

_STARTED_AT = time.perf_counter()

import uvicorn

from simnav import paths
from simnav import win_accept
from simnav.config import load_config
from simnav.main import create_app


def main() -> int:
    log = logging.getLogger("uvicorn.error")
    win_accept.install()
    paths.prepare_runtime()
    config = load_config()
    log.info(
        "Startup: imports + configuração em %.2fs",
        time.perf_counter() - _STARTED_AT,
    )
    host = os.environ.get("SIMNAV_HOST", "").strip() or config["server"]["host"]
    port = int(config["server"]["port"])
    token = os.environ.get("SIMNAV_CONTROL_TOKEN", "").strip() or None

    holder = {}

    def request_restart() -> None:
        server = holder.get("server")
        if server is None:
            return
        server.should_exit = True

        # A interface mantém WebSockets abertos; sem limite o uvicorn pode
        # esperar conexões fecharem para sempre. Dá alguns segundos para o
        # shutdown normal e força a saída para o launcher poder atualizar.
        def force_exit() -> None:
            try:
                server.force_exit = True
            except Exception:  # noqa: BLE001
                pass
            logging.info("Atualização: forçando o encerramento do servidor")

        def hard_exit() -> None:
            # Último recurso: o pending.json já está gravado em disco pelo
            # updater, então sair abruptamente é seguro e libera os arquivos
            # para o launcher aplicar a nova versão.
            logging.warning("Atualização: encerrando o processo à força")
            os._exit(0)

        threading.Timer(2.0, force_exit).start()
        threading.Timer(10.0, hard_exit).start()

    built_at = time.perf_counter()
    app = create_app(config, request_restart=request_restart, control_token=token)
    log.info(
        "Startup: create_app em %.2fs (total %.2fs)",
        time.perf_counter() - built_at,
        time.perf_counter() - _STARTED_AT,
    )
    uvicorn_config = uvicorn.Config(
        app,
        host=host,
        port=port,
        log_level="info",
    )
    server = uvicorn.Server(uvicorn_config)
    holder["server"] = server
    server.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
