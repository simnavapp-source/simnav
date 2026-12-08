"""Separação entre o código instalado e os dados do usuário.

O SimNav pode rodar de duas formas:

* **desenvolvimento** — direto do repositório (``python run.py`` ou
  ``start.bat``). Nesse caso a pasta de dados é a própria raiz do projeto,
  exatamente como sempre foi.
* **instalado** — o launcher aponta ``SIMNAV_DATA_DIR`` para
  ``%LOCALAPPDATA%\\SimNav`` e ``SIMNAV_CODE_DIR`` para a versão ativa em
  ``app\\versions\\<versao>``. Os dados do piloto nunca ficam dentro da pasta
  versionada, então atualizar o app não sobrescreve configuração, navdata,
  cache, gravações nem banco.

Todos os caminhos relativos usados em tempo de execução (``config.json``,
``cache/``, ``navdata/``, ``recordings/``, ``simnav.db``) são resolvidos a
partir da pasta de dados. Arquivos que fazem parte do pacote (``static/``,
``catalog/``) continuam sendo lidos da pasta de código.
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

APP_NAME = "SimNav"

# Pastas criadas na primeira execução. Nenhuma delas faz parte do pacote.
_DATA_SUBDIRS = (
    "cache",
    "logs",
    "navdata",
    "navdata/imported",
    "recordings",
    "updates",
    "updates/staging",
    "updates/backup",
)

_CONFIG_NAME = "config.json"
_CONFIG_EXAMPLE = "config.example.json"


def _env_dir(name: str) -> Path | None:
    value = os.environ.get(name, "").strip()
    if not value:
        return None
    return Path(value).expanduser()


def code_dir() -> Path:
    """Pasta onde o código da versão ativa está instalado."""
    override = _env_dir("SIMNAV_CODE_DIR")
    if override is not None:
        return override.resolve()
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    # simnav/paths.py -> simnav/ -> raiz do projeto
    return Path(__file__).resolve().parents[1]


def data_dir() -> Path:
    """Pasta gravável com os dados do piloto."""
    override = _env_dir("SIMNAV_DATA_DIR")
    if override is not None:
        return override.resolve()
    if getattr(sys, "frozen", False):
        # Executável sem launcher (caso raro): nunca gravar ao lado do .exe.
        base = os.environ.get("LOCALAPPDATA")
        return (Path(base) / APP_NAME if base else Path.home() / ".simnav")
    return code_dir()


def bundle_dir() -> Path:
    """Pasta de recursos do executável PyInstaller (``_MEIPASS``/``_internal``)."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)).resolve()
    return code_dir()


def data_path(*parts: str) -> Path:
    return data_dir().joinpath(*parts)


def code_path(*parts: str) -> Path:
    return code_dir().joinpath(*parts)


def resource_path(*parts: str) -> Path:
    """Arquivo que acompanha o código (catálogo, exemplos, documentação).

    No executável PyInstaller os recursos ficam em ``sys._MEIPASS``. No modo
    fonte, prefere a pasta da versão instalada e cai para a pasta de dados.
    """
    relative = Path(*parts)
    for base in (bundle_dir(), code_dir(), data_dir()):
        candidate = base / relative
        if candidate.exists():
            return candidate
    return code_dir() / relative


def install_root() -> Path:
    """Raiz da instalação que contém ``app/versions``.

    Em desenvolvimento é a própria raiz do repositório. Instalado, sobe de
    ``app/versions/<versao>`` até a pasta do ``SimNav.exe``.
    """
    code = code_dir()
    if code.parent.name == "versions" and code.parent.parent.name == "app":
        return code.parents[2]
    return code


def versions_dir() -> Path:
    return install_root() / "app" / "versions"


def current_version() -> str:
    """Versão ativa, lida de ``simnav.__version__`` sem importar o pacote todo."""
    try:
        from . import __version__

        return __version__
    except Exception:  # pragma: no cover - apenas robustez do launcher
        return "0.0.0"


def ensure_data_dirs() -> Path:
    """Cria a pasta de dados e as subpastas usadas em execução."""
    root = data_dir()
    root.mkdir(parents=True, exist_ok=True)
    for name in _DATA_SUBDIRS:
        (root / name).mkdir(parents=True, exist_ok=True)
    return root


def prepare_runtime() -> Path:
    """Prepara o processo para rodar com dados fora da pasta de código.

    Deve ser chamado uma única vez, antes de carregar a configuração. Define
    ``SIMNAV_DATA_DIR``, muda o diretório de trabalho (todos os caminhos
    relativos passam a apontar para os dados) e instala um ``config.json``
    inicial a partir de ``config.example.json`` quando necessário.
    """
    root = ensure_data_dirs()
    code = code_dir()
    os.environ.setdefault("SIMNAV_DATA_DIR", str(root))
    if root != code:
        os.chdir(root)
        config = root / _CONFIG_NAME
        example = code / _CONFIG_EXAMPLE
        if not example.is_file():
            example = bundle_dir() / _CONFIG_EXAMPLE
        if not config.exists() and example.is_file():
            shutil.copyfile(example, config)
    else:
        os.chdir(code)
    return root


__all__ = [
    "APP_NAME",
    "bundle_dir",
    "code_dir",
    "code_path",
    "current_version",
    "data_dir",
    "data_path",
    "ensure_data_dirs",
    "install_root",
    "prepare_runtime",
    "resource_path",
    "versions_dir",
]
