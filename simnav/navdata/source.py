"""Resolve a fonte efetiva da base de navegação.

A regra do produto é simples:

* o servidor na rede (PC) é a fonte padrão;
* se o servidor não tiver base, ou se o dispositivo estiver sozinho, a base
  importada pelo usuário é usada como fallback;
* a base importada vence no fim do ciclo AIRAC e o app avisa.

O modo ``lan`` é o padrão de quem abre o endereço do PC no tablet. O modo
``auto`` é o que o servidor usa: base do simulador se existir, senão a base
importada. ``imported`` força a base local, útil para testar o modo offline.
"""
from __future__ import annotations

from pathlib import Path

from .imported import current_cycle, import_dir_for, imported_state

SIM_NAV_FILES = ("earth_nav.dat", "earth_fix.dat", "earth_awy.dat")
LOOPBACK = {"127.0.0.1", "::1", "localhost", "0.0.0.0", ""}


def _safe_is_file(path):
    try:
        return Path(path).is_file()
    except OSError:
        return False


def _safe_is_dir(path):
    try:
        return Path(path).is_dir()
    except OSError:
        return False


def has_simulator_base(nav_section):
    """Há uma base carregável do simulador configurada neste dispositivo?"""
    section = nav_section or {}
    custom = section.get("custom_data_path")
    if custom:
        root = Path(custom)
        if any(_safe_is_file(root / name) for name in SIM_NAV_FILES):
            return True
    apt = section.get("apt_dat_path")
    if apt and _safe_is_file(apt):
        return True
    bgl_paths = section.get("bgl_paths") or []
    if isinstance(bgl_paths, (str, Path)):
        bgl_paths = [bgl_paths]
    return any(_safe_is_dir(p) for p in bgl_paths)


def load_effective(navdb, config):
    """Carrega a melhor base disponível e marca a origem em ``navdb``."""
    nav = (config or {}).get("navdata", {}) or {}
    mode = str(nav.get("source") or "auto").strip().lower()
    imported_dir = import_dir_for(nav)
    info = imported_state(imported_dir)
    simulator = has_simulator_base(nav)
    bgl_paths = nav.get("bgl_paths") or []

    if mode == "imported":
        if info["present"]:
            return navdb.load_imported(imported_dir)
        return navdb.load(
            custom_data_path=nav.get("custom_data_path"),
            apt_dat_path=nav.get("apt_dat_path"),
            source_kind="simulator",
            bgl_path=bgl_paths,
        )

    # auto e lan: a base do simulador/servidor tem precedência. O tablet que
    # abre o endereço do PC já está usando essa base via LAN.
    if simulator:
        stats = navdb.load(
            custom_data_path=nav.get("custom_data_path"),
            apt_dat_path=nav.get("apt_dat_path"),
            source_kind="simulator",
            bgl_path=bgl_paths,
        )
        # Caminho configurado mas nenhum arquivo legível: a base importada
        # ainda pode salvar o planejamento offline.
        if getattr(navdb, "source_kind", "none") == "none" and info["present"]:
            return navdb.load_imported(imported_dir)
        return stats
    if info["present"]:
        return navdb.load_imported(imported_dir)
    return navdb.load(
        custom_data_path=nav.get("custom_data_path"),
        apt_dat_path=nav.get("apt_dat_path"),
        source_kind="simulator",
        bgl_path=bgl_paths,
    )


def needs_reload_after_import(navdb, config):
    """Importar/remover a base local só recarrega se ela for a fonte efetiva."""
    nav = (config or {}).get("navdata", {}) or {}
    mode = str(nav.get("source") or "auto").strip().lower()
    return mode == "imported" or getattr(navdb, "source_kind", "none") != "simulator"


def source_status(navdb, config, host=None, now=None):
    nav = (config or {}).get("navdata", {}) or {}
    imported = imported_state(import_dir_for(nav), now=now)
    effective = str(getattr(navdb, "source_kind", "") or "none")
    remote = str(host or "").lower() not in LOOPBACK
    if effective == "simulator":
        label = f"LAN · servidor {host}" if remote else "Este computador · simulador"
    elif effective == "imported":
        label = (
            f"LAN · base importada no servidor {host}"
            if remote else "Base importada neste dispositivo"
        )
    else:
        label = "Base de navegação indisponível"

    warning = ""
    if effective == "imported":
        warning = imported.get("message") or ""
    elif imported.get("expired"):
        # A base importada existe, mas não está em uso porque o servidor tem
        # uma base melhor. O aviso muda para não sugerir que o voo atual está
        # sem dados: o fallback offline é que está vencido.
        cycle = imported.get("cycle") or "--"
        current = imported.get("current_cycle") or current_cycle(now)
        warning = (
            f"Base importada vencida (AIRAC {cycle}; vigente {current}). "
            "O servidor na rede está em uso. Atualize a base offline se precisar "
            "usá-la sem o PC."
        )

    return {
        "mode": str(nav.get("source") or "auto"),
        "effective": effective,
        "label": label,
        "host": host or "",
        "remote": remote,
        "loaded": bool(getattr(navdb, "loaded", False)),
        "cycle": str(getattr(navdb, "cycle", "") or ""),
        "current_cycle": current_cycle(now),
        "imported": imported,
        "imported_active": effective == "imported",
        "expired": bool(effective == "imported" and imported.get("expired")),
        "warning": warning,
        "can_import": True,
    }
