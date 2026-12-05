#!/usr/bin/env python3
"""Registra os comandos do bot SimNav no Telegram (BotFather via Bot API).

O comando roda uma única vez e atualiza o menu de comandos do bot.
O token nunca é impresso.

Uso com arquivo (recomendado para não colar o token no chat):

    python scripts/set_telegram_commands.py --token-file E:\\opencode-temp\\simnav_bot_token.txt

Uso com variável de ambiente:

    $env:SIMNAV_TELEGRAM_BOT_TOKEN = "123456:ABC..."
    python scripts/set_telegram_commands.py

Para só conferir o que seria enviado, sem chamar o Telegram:

    python scripts/set_telegram_commands.py --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

COMMANDS: List[Dict[str, str]] = [
    {"command": "start", "description": "Abrir o atendimento e ver as opções"},
    {"command": "report", "description": "Reportar um problema ou sugestão"},
    {"command": "duvida", "description": "Tirar dúvida de uso com a AI"},
    {"command": "protocolo", "description": "Consultar um protocolo de atendimento"},
    {"command": "contato", "description": "Solicita um atendimento humano."},
    {"command": "manual", "description": "Receber o guia de uso do SimNav"},
    {"command": "privacidade", "description": "Como seus dados são tratados"},
]


def _read_token(token_file: Optional[str]) -> str:
    if token_file:
        path = Path(token_file)
        if not path.is_file():
            raise SystemExit(f"Arquivo de token não encontrado: {path}")
        token = path.read_text(encoding="utf-8").strip()
    else:
        token = os.environ.get("SIMNAV_TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit(
            "Token ausente. Use --token-file ou defina SIMNAV_TELEGRAM_BOT_TOKEN."
        )
    return token


def _call(
    token: str, method: str, api_base: str, payload: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    url = f"{api_base.rstrip('/')}/bot{token}/{method}"
    body = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            data = json.loads(exc.read().decode("utf-8"))
        except Exception:  # noqa: BLE001 - melhor mostrar o status do que falhar sem contexto
            data = {"ok": False, "description": f"HTTP {exc.code}"}
        return data
    except urllib.error.URLError as exc:
        return {"ok": False, "description": f"Falha de rede: {exc.reason}"}


def main() -> int:
    parser = argparse.ArgumentParser(description="Registra os comandos do bot SimNav.")
    parser.add_argument(
        "--token-file",
        help="Arquivo com o token do bot (uma linha). Evita colar o token no chat.",
    )
    parser.add_argument(
        "--api-base",
        default=os.environ.get("SIMNAV_TELEGRAM_API_BASE", "https://api.telegram.org"),
        help="Base da API do Telegram (padrão: https://api.telegram.org).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Mostra os comandos que seriam enviados, sem chamar a API.",
    )
    args = parser.parse_args()

    if args.dry_run:
        print(json.dumps({"commands": COMMANDS}, ensure_ascii=False, indent=2))
        return 0

    token = _read_token(args.token_file)
    result = _call(
        token,
        "setMyCommands",
        args.api_base,
        {"commands": COMMANDS, "scope": {"type": "default"}},
    )
    if not result.get("ok"):
        print(
            "Falha ao registrar comandos: "
            + str(result.get("description") or result.get("error_code") or "erro desconhecido")
        )
        return 1

    print("Comandos registrados com sucesso:")
    for item in COMMANDS:
        print(f"/{item['command']} - {item['description']}")

    current = _call(token, "getMyCommands", args.api_base, {})
    if current.get("ok"):
        print("\nMenu atual do bot:")
        for item in current.get("result", []):
            print(f"/{item.get('command')} - {item.get('description', '')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
