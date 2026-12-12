"""Licença/ativação do SimNav (trial e comercial).

Modelo:
- O app gera um ID de instalação (fingerprint de hardware + id aleatório).
- O usuário envia o ID; o administrador emite uma licença assinada (Ed25519).
- O app valida a assinatura localmente e guarda a licença protegida por DPAPI.
- Sem licença válida o app fica em modo leitura (bloqueado para uso).

A chave privada NUNCA fica no app. Só a chave pública de verificação fica aqui.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import platform
import secrets
import subprocess
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from . import paths

# Chave pública Ed25519 (base64, raw 32 bytes) para VERIFICAR licenças.
# A chave privada correspondente fica fora do app (script admin / Render).
LICENSE_PUBLIC_KEY_B64 = "pzCSytp9feir5aagbyhEsieAI2jdtBCUjZHOkmupYiM="

LICENSE_FILE = "license.dat"
IDENTITY_FILE = "license_device.json"
TRIAL_DAYS_DEFAULT = 30


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: Optional[datetime]) -> str:
    if dt is None:
        return ""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _parse_iso(value: str) -> Optional[datetime]:
    if not value or not isinstance(value, str):
        return None
    try:
        v = value.strip().replace("Z", "+00:00")
        dt = datetime.fromisoformat(v)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def _b64u_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64u_decode(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode((text + pad).encode("ascii"))


def _b64_decode_any(text: str) -> bytes:
    t = (text or "").strip()
    try:
        return _b64u_decode(t)
    except Exception:
        pad = "=" * (-len(t) % 4)
        return base64.b64decode((t + pad).encode("ascii"))


def _dpapi_protect(data: bytes) -> bytes:
    if os.name != "nt":
        return data
    try:
        import ctypes
        from ctypes import wintypes

        class DATA_BLOB(ctypes.Structure):
            _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

        crypt32 = ctypes.windll.crypt32
        kernel32 = ctypes.windll.kernel32
        in_buf = ctypes.create_string_buffer(data, len(data))
        in_blob = DATA_BLOB(len(data), ctypes.cast(in_buf, ctypes.POINTER(ctypes.c_char)))
        out_blob = DATA_BLOB()
        if not crypt32.CryptProtectData(ctypes.byref(in_blob), "SimNav", None, None, None, 0, ctypes.byref(out_blob)):
            return data
        try:
            return ctypes.string_at(out_blob.pbData, out_blob.cbData)
        finally:
            kernel32.LocalFree(out_blob.pbData)
    except Exception:
        return data


def _dpapi_unprotect(data: bytes) -> bytes:
    if os.name != "nt":
        return data
    try:
        import ctypes
        from ctypes import wintypes

        class DATA_BLOB(ctypes.Structure):
            _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

        crypt32 = ctypes.windll.crypt32
        kernel32 = ctypes.windll.kernel32
        in_buf = ctypes.create_string_buffer(data, len(data))
        in_blob = DATA_BLOB(len(data), ctypes.cast(in_buf, ctypes.POINTER(ctypes.c_char)))
        out_blob = DATA_BLOB()
        if not crypt32.CryptUnprotectData(ctypes.byref(in_blob), None, None, None, None, 0, ctypes.byref(out_blob)):
            return data
        try:
            return ctypes.string_at(out_blob.pbData, out_blob.cbData)
        finally:
            kernel32.LocalFree(out_blob.pbData)
    except Exception:
        return data


def _machine_fingerprint_raw() -> str:
    parts = []
    # Windows MachineGuid (stable per install; good enough combined with hardware).
    if os.name == "nt":
        try:
            import winreg
            k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography")
            v, _ = winreg.QueryValueEx(k, "MachineGuid")
            parts.append("mg=" + str(v))
        except Exception:
            pass
        # BIOS/board UUID via PowerShell CIM (wmic may be absent).
        _no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        _si = None
        if os.name == "nt":
            try:
                _si = subprocess.STARTUPINFO()
                _si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                _si.wShowWindow = 0
            except Exception:
                _si = None
        def _run(cmd):
            return subprocess.check_output(cmd, text=True, timeout=6, stderr=subprocess.DEVNULL,
                                           creationflags=_no_window, startupinfo=_si)
        for cmd in (
            ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_ComputerSystemProduct).UUID"],
            ["wmic", "csproduct", "get", "uuid"],
        ):
            try:
                out = _run(cmd)
                for line in out.splitlines():
                    line = line.strip()
                    if line and line.lower() not in ("uuid",):
                        parts.append("uuid=" + line)
                        break
                if any(p.startswith("uuid=") for p in parts):
                    break
            except Exception:
                continue
        # Disk serial.
        for cmd in (
            ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_DiskDrive | Select-Object -First 1 -ExpandProperty SerialNumber)"],
            ["wmic", "diskdrive", "get", "SerialNumber"],
        ):
            try:
                out = _run(cmd)
                for line in out.splitlines():
                    line = line.strip()
                    if line and line.lower() not in ("serialnumber",):
                        parts.append("disk=" + line)
                        break
                if any(p.startswith("disk=") for p in parts):
                    break
            except Exception:
                continue
    # Fallbacks (always present).
    parts.append("node=" + str(uuid.getnode()))
    parts.append("plat=" + platform.platform())
    return "|".join(parts)


def _read_identity() -> Dict[str, Any]:
    path = paths.data_path(IDENTITY_FILE)
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("install_id"):
                return data
        except Exception:
            pass
    data = {
        "install_id": secrets.token_hex(8),
        "created_at": _iso(_utcnow()),
    }
    try:
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except Exception:
        pass
    return data


def machine_info() -> Dict[str, str]:
    ident = _read_identity()
    # O machine_id identifica o DISPOSITIVO, não a instalação: reinstalar o
    # app no mesmo PC precisa continuar valendo a mesma licença (a licença
    # vale para 2 dispositivos). O install_id é só um identificador auxiliar
    # exibido na tela e não entra no hash.
    raw = "simnav-v1|" + _machine_fingerprint_raw()
    machine_id = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    # Código curto para exibir/enviar por chat.
    short = "-".join(machine_id[i:i+4].upper() for i in range(0, 20, 4))
    return {
        "machine_id": machine_id,
        "machine_code": short,  # primeiros 20 chars agrupados
        "install_id": str(ident.get("install_id", "")),
    }


def machine_code() -> str:
    return machine_info()["machine_code"]


def machine_id() -> str:
    return machine_info()["machine_id"]


def _license_path() -> Path:
    return paths.data_path(LICENSE_FILE)


def _state_path() -> Path:
    return paths.data_path("license_state.json")


def _read_state() -> Dict[str, Any]:
    path = _state_path()
    if not path.is_file():
        return {}
    try:
        raw = _dpapi_unprotect(path.read_bytes())
        data = json.loads(raw.decode("utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _write_state(data: Dict[str, Any]) -> None:
    path = _state_path()
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    path.write_bytes(_dpapi_protect(raw))


def _read_license_blob() -> Optional[str]:
    path = _license_path()
    if not path.is_file():
        return None
    try:
        raw = _dpapi_unprotect(path.read_bytes())
        text = raw.decode("utf-8").strip()
        return text or None
    except Exception:
        return None


def _write_license_blob(text: str) -> None:
    path = _license_path()
    raw = (text or "").strip().encode("utf-8")
    path.write_bytes(_dpapi_protect(raw))


def _public_key():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    return Ed25519PublicKey.from_public_bytes(_b64_decode_any(LICENSE_PUBLIC_KEY_B64))


def verify_license_key(license_key: str) -> Dict[str, Any]:
    """Valida assinatura e retorna o payload. Levanta ValueError se inválida."""
    if not license_key or not isinstance(license_key, str):
        raise ValueError("Cole a chave de licença.")
    text = license_key.strip()
    # Formato: SIMNAV1.<payload_b64u>.<sig_b64u>
    parts = text.split(".")
    if len(parts) != 3 or parts[0] != "SIMNAV1":
        raise ValueError("Formato de licença inválido.")
    payload_raw = _b64u_decode(parts[1])
    sig = _b64u_decode(parts[2])
    try:
        _public_key().verify(sig, payload_raw)
    except Exception as exc:
        raise ValueError("Assinatura da licença inválida.") from exc
    try:
        payload = json.loads(payload_raw.decode("utf-8"))
    except Exception as exc:
        raise ValueError("Licença corrompida.") from exc
    if not isinstance(payload, dict):
        raise ValueError("Licença inválida.")
    return payload


def _check_payload(payload: Dict[str, Any], *, now: Optional[datetime] = None) -> Dict[str, Any]:
    now = now or _utcnow()
    mid = machine_id()
    lic_mid = str(payload.get("machine_id") or "").strip().lower()
    # machine_id no payload = licença por assentos (controle no servidor na ativação).
    # Se vier machine_id, fica vinculada a 1 máquina.
    if lic_mid and lic_mid != mid.lower():
        raise ValueError("Esta licença não pertence a este computador.")
    exp = _parse_iso(str(payload.get("expires_at") or ""))
    if not exp:
        raise ValueError("Licença sem data de expiração.")
    nbf = _parse_iso(str(payload.get("issued_at") or "")) or (exp - timedelta(days=3660))
    state = _read_state()
    last_seen = _parse_iso(str(state.get("last_seen_utc") or ""))
    if last_seen and now < (last_seen - timedelta(minutes=10)):
        raise ValueError("Relógio do computador voltou no tempo. Ajuste a data/hora e tente novamente.")
    if now < (nbf - timedelta(minutes=10)):
        raise ValueError("A licença ainda não é válida neste horário.")
    if now > exp:
        raise ValueError("A licença expirou.")
    if (not last_seen) or now > last_seen:
        state["last_seen_utc"] = _iso(now)
        state["last_machine_id"] = mid
        _write_state(state)
    return {
        "valid": True,
        "plan": str(payload.get("plan") or "trial"),
        "license_id": str(payload.get("license_id") or ""),
        "machine_id": mid,
        "issued_at": _iso(nbf),
        "expires_at": _iso(exp),
        "seats": int(payload.get("seats") or 1),
        "note": str(payload.get("note") or ""),
    }


def activate(license_key: str) -> Dict[str, Any]:
    payload = verify_license_key(license_key)
    info = _check_payload(payload)
    _write_license_blob(license_key.strip())
    state = _read_state()
    state["activated_at"] = _iso(_utcnow())
    state["last_seen_utc"] = _iso(_utcnow())
    state["license_id"] = info.get("license_id")
    _write_state(state)
    return status()


def clear_license() -> None:
    for p in (_license_path(), _state_path()):
        try:
            if p.exists():
                p.unlink()
        except Exception:
            pass


def status() -> Dict[str, Any]:
    mi = machine_info()
    base = {
        "machine_id": mi["machine_id"],
        "machine_code": mi["machine_code"],
        "install_id": mi["install_id"],
        "activated": False,
        "valid": False,
        "state": "locked",  # locked | active | expired | invalid
        "plan": None,
        "license_id": None,
        "issued_at": None,
        "expires_at": None,
        "days_left": None,
        "message": "Ative uma licença trial para usar o SimNav.",
        "can_use": False,
    }
    blob = _read_license_blob()
    if not blob:
        return base
    try:
        payload = verify_license_key(blob)
    except Exception as exc:
        base.update({"state": "invalid", "message": f"Licença inválida: {exc}"})
        return base

    # Check machine match and expiry explicitly for friendly states.
    now = _utcnow()
    lic_mid = str(payload.get("machine_id") or "").strip().lower()
    # Licença por assentos (sem machine_id) vale em qualquer dispositivo
    # ativado pelo servidor; com machine_id fica travada em 1 máquina.
    if lic_mid and lic_mid != mi["machine_id"].lower():
        base.update({"state": "invalid", "activated": True, "message": "Esta licença não pertence a este computador."})
        return base
    exp = _parse_iso(str(payload.get("expires_at") or ""))
    issued = _parse_iso(str(payload.get("issued_at") or ""))
    if not exp:
        base.update({"state": "invalid", "activated": True, "message": "Licença sem data de expiração."})
        return base

    # rollback guard
    state = _read_state()
    last_seen = _parse_iso(str(state.get("last_seen_utc") or ""))
    if last_seen and now < (last_seen - timedelta(minutes=10)):
        base.update({
            "activated": True, "state": "invalid", "plan": payload.get("plan"),
            "license_id": payload.get("license_id"), "issued_at": _iso(issued),
            "expires_at": _iso(exp), "days_left": 0,
            "message": "Relógio do computador voltou no tempo. Ajuste a data/hora do sistema.",
        })
        return base
    if (not last_seen) or now > last_seen:
        state["last_seen_utc"] = _iso(now)
        state["last_machine_id"] = mi["machine_id"]
        _write_state(state)

    days_left = max(0, int((exp - now).total_seconds() // 86400))
    common = {
        "activated": True,
        "plan": str(payload.get("plan") or "trial"),
        "license_id": str(payload.get("license_id") or ""),
        "issued_at": _iso(issued),
        "expires_at": _iso(exp),
        "days_left": days_left,
        "seats": int(payload.get("seats") or 1),
    }
    if now > exp:
        base.update(common)
        base.update({
            "state": "expired",
            "valid": False,
            "can_use": False,
            "message": "Seu período de teste expirou. Para continuar usando o SimNav, ative uma licença.",
        })
        return base
    base.update(common)
    base.update({
        "state": "active",
        "valid": True,
        "can_use": True,
        "message": f"Licença ativa. Expira em {_fmt_br(exp)} ({days_left} dia(s) restante(s)).",
    })
    return base


def _fmt_br(dt: datetime) -> str:
    # simple local-less BR format (UTC->naive display as date/time UTC-agnostic for now)
    try:
        return dt.astimezone().strftime("%d/%m/%Y %H:%M")
    except Exception:
        return _iso(dt)


def is_licensed() -> bool:
    try:
        return bool(status().get("can_use"))
    except Exception:
        return False


def license_guard_error() -> Dict[str, Any]:
    st = status()
    return {
        "ok": False,
        "error": "license_required",
        "message": st.get("message") or "Ative uma licença para usar o SimNav.",
        "license": st,
    }


# -------- emissão (usado pelo admin/bot, NÃO pelo app do usuário) --------

def _private_key_from_b64(seed_b64: str):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    seed = _b64_decode_any(seed_b64)
    if len(seed) == 32:
        return Ed25519PrivateKey.from_private_bytes(seed)
    # allow openssh/pem? no, keep simple
    raise ValueError("Chave privada inválida (esperado seed Ed25519 base64 de 32 bytes).")


def issue_license(
    *,
    machine_id_value: str = "",
    days: int = TRIAL_DAYS_DEFAULT,
    plan: str = "trial",
    seats: int = 2,
    note: str = "",
    email: str = "",
    private_key_b64: str,
    license_id: str = "",
    bind_machine: bool = False,
) -> Dict[str, Any]:
    """Gera uma licenca assinada. Requer chave privada (nunca vai para o app).

    bind_machine=False (padrao): licenca vale para ate `seats` dispositivos; o
    servidor controla as ativacoes. bind_machine=True: trava em 1 machine_id.
    """
    now = _utcnow()
    exp = now + timedelta(days=max(1, int(days)))
    payload = {
        "v": 1,
        "license_id": license_id or secrets.token_hex(8),
        "plan": (plan or "trial").strip().lower(),
        "seats": max(1, int(seats)),
        "email": (email or "").strip().lower()[:200],
        "note": (note or "").strip()[:300],
        "issued_at": _iso(now),
        "expires_at": _iso(exp),
    }
    mid = (machine_id_value or "").strip().lower()
    if bind_machine:
        if len(mid) < 16:
            raise ValueError("machine_id invalido.")
        payload["machine_id"] = mid
    elif mid:
        payload["issued_for"] = mid
    payload_raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    key = _private_key_from_b64(private_key_b64)
    sig = key.sign(payload_raw)
    token = "SIMNAV1." + _b64u_encode(payload_raw) + "." + _b64u_encode(sig)
    return {"license_key": token, "payload": payload}
