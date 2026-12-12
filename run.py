import socket

import uvicorn

from simnav import paths
from simnav import win_accept
from simnav.config import load_config
from simnav.main import create_app


def local_ip():
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("8.8.8.8", 80))
        return probe.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        probe.close()


def main():
    win_accept.install()
    data_root = paths.prepare_runtime()
    config = load_config()
    app = create_app(config)
    host = config["server"]["host"]
    port = config["server"]["port"]
    print("=" * 56)
    print("  SimNav - servidor de voo para simulador")
    print("=" * 56)
    print(f"  No computador : http://127.0.0.1:{port}")
    print(f"  No tablet     : http://{local_ip()}:{port}")
    print(f"  Dados         : {data_root}")
    if not config["navdata"].get("custom_data_path"):
        print("  [aviso] Pasta de navdata (Custom Data) nao encontrada.")
        print("          Edite o config.json ou a rota do X-Plane.")
    print("=" * 56)
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
