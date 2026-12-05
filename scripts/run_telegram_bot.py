#!/usr/bin/env python3
"""Bot de suporte do SimNav via Telegram (long polling).

Roda em paralelo ao app, sem precisar de servidor público. Reaproveita o
``SupportService`` do SimNav para salvar relatos e responder dúvidas com a IA.

Comandos públicos:
    /start [protocolo]  boas-vindas ou vincula um protocolo a este chat
    /report             relato guiado (problema, sugestão, dúvida ou outro)
    /duvida [pergunta]  dúvida de uso respondida pela IA
    /protocolo [id]     consulta o andamento de um protocolo
    /contato [texto]    pede atendimento humano
    /manual             envia o guia de uso em anexo
    /privacidade        como os dados são tratados
    /cancelar           cancela a operação atual
    /ajuda              lista os comandos

Comandos de administração (somente para admin/support chat):
    /reply <protocolo> <texto>
    /fechar <protocolo>
    /fila
    /id
    /ping

Uso:
    python scripts/run_telegram_bot.py --token-file E:\\opencode-temp\\simnav_bot_token.txt \\
        --gemini-key-file E:\\opencode-temp\\simnav_gemini_key.txt \\
        --support-chat-id -5369725104 --admin-ids -5369725104

O token também pode vir de ``SIMNAV_TELEGRAM_BOT_TOKEN``. O chat de suporte vem
de ``SIMNAV_SUPPORT_CHAT_ID`` ou ``SIMNAV_TELEGRAM_CHAT_ID``. Os admins vêm de
``SIMNAV_TELEGRAM_ADMIN_IDS`` (lista separada por vírgula); por padrão, o próprio
chat de suporte é admin.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import mimetypes
import os
import re
import sys
import time
from contextlib import suppress
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from simnav.support import (  # noqa: E402
    KIND_LABELS,
    MAX_FILE_BYTES,
    MAX_TOTAL_BYTES,
    SupportError,
    SupportService,
)

DEFAULT_STATE = ROOT / "recordings" / "support" / "bot_state.json"
HELP_DOC = ROOT / "docs" / "AJUDA_SIMNAV.md"
MAX_TELEGRAM_TEXT = 3900
_PROTOCOL_RE = re.compile(r"^\d{8}-\d{6}-[0-9a-fA-F]{6}$")

WELCOME = """🛩️ SimNav — suporte

Olá! Eu sou o canal de suporte do SimNav.

Posso ajudar você a:
• relatar um problema ou enviar uma sugestão;
• tirar dúvidas de uso do app;
• acompanhar um protocolo de atendimento;
• falar com uma pessoa do suporte.

Como quer começar?
/report — problema ou sugestão
/duvida — pergunta sobre o uso
/protocolo — acompanhar atendimento
/manual — guia de uso

Se o app estiver aberto, o caminho mais rápido é Configurações → Suporte.
"""

PRIVACY = """🔒 Privacidade no SimNav

• Relatos e anexos são salvos no computador onde o app está rodando e enviados ao suporte quando você envia.
• Este bot guarda o protocolo, o chat_id e as mensagens necessárias para responder ao seu atendimento.
• Não pedimos senhas, tokens, dados de cartão ou documentos pessoais.
• Para pedir a exclusão de um relato, use /contato e informe o protocolo.
"""


def _chunks(text: str, limit: int = MAX_TELEGRAM_TEXT) -> List[str]:
    text = text or ""
    if not text.strip():
        return []
    if len(text) <= limit:
        return [text]
    chunks: List[str] = []
    while text:
        if len(text) <= limit:
            chunks.append(text)
            break
        cut = text.rfind("\n", 0, limit)
        if cut < limit // 2:
            cut = limit
        chunks.append(text[:cut].rstrip())
        text = text[cut:].lstrip("\n")
    return [c for c in chunks if c]


def _user_label(user: Dict[str, Any]) -> str:
    username = (user.get("username") or "").strip()
    name = " ".join(
        part for part in [user.get("first_name"), user.get("last_name")] if part
    ).strip()
    if username and name:
        return f"@{username} ({name})"
    if username:
        return f"@{username}"
    return name or "usuário do Telegram"


def _looks_like_protocol(value: str) -> bool:
    return bool(_PROTOCOL_RE.match((value or "").strip()))


def _kind_from_choice(value: str) -> Optional[str]:
    value = (value or "").strip().lower()
    aliases = {
        "1": "bug",
        "problema": "bug",
        "bug": "bug",
        "erro": "bug",
        "2": "sugestao",
        "sugestão": "sugestao",
        "sugestao": "sugestao",
        "3": "duvida",
        "dúvida": "duvida",
        "duvida": "duvida",
        "4": "outro",
        "outro": "outro",
    }
    return aliases.get(value)


class Upload:
    """Objeto mínimo que o SupportService espera de um upload."""

    def __init__(self, filename: str, content_type: str, data: bytes):
        self.filename = filename
        self.content_type = content_type
        self._data = data

    async def read(self) -> bytes:
        return self._data


class TelegramBot:
    def __init__(
        self,
        token: str,
        *,
        api_base: str,
        support_chat_id: Optional[int],
        admin_ids: List[int],
        state_path: Path,
        poll_timeout: int = 30,
    ):
        self.token = token
        self.api_base = api_base.rstrip("/")
        self.support_chat_id = support_chat_id
        self.admin_ids = set(admin_ids)
        self.state_path = state_path
        self.poll_timeout = poll_timeout
        self.offset: Optional[int] = None
        self.pending: Dict[int, Dict[str, Any]] = {}
        self.pending_files: Dict[int, List[Tuple[str, str, bytes]]] = {}
        self.chat_store = None  # preenchido pelo modo webhook, quando há banco
        self.storage = None  # armazenamento de anexos (webhook)
        self.state = self._load_state()
        self.offset = self.state.get("last_update_id", 0) + 1 or None
        env = dict(os.environ)
        env["SIMNAV_TELEGRAM_BOT_TOKEN"] = token
        env.setdefault(
            "SIMNAV_SUPPORT_DIR", str(ROOT / "recordings" / "support")
        )
        if support_chat_id:
            env["SIMNAV_TELEGRAM_CHAT_ID"] = str(support_chat_id)
        self.support = SupportService(env=env)
        self.notify_retry_at: Dict[str, float] = {}
        self._init_watcher_state()
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(120.0, connect=20.0, read=90.0, write=60.0)
        )

    def _init_watcher_state(self) -> None:
        """Marca os relatos já existentes para não notificar o passado em massa."""
        notified = self.state.setdefault("notified_reports", {})
        if self.state.get("_watcher_initialized"):
            return
        try:
            for folder in self.support.reports_dir.iterdir():
                if folder.is_dir() and (folder / "report.json").is_file():
                    notified[folder.name] = True
        except OSError:
            pass
        self.state["_watcher_initialized"] = True
        self._save_state()

    # ------------------------------------------------------------------ estado
    def _load_state(self) -> Dict[str, Any]:
        try:
            data = json.loads(self.state_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        if not isinstance(data, dict):
            data = {}
        data.setdefault("protocols", {})
        data.setdefault("last_update_id", 0)
        return data

    def _save_state(self) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.state_path.with_suffix(".tmp")
        temp.write_text(
            json.dumps(self.state, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        temp.replace(self.state_path)

    def _is_admin(self, chat_id: int) -> bool:
        return chat_id in self.admin_ids

    def _protocol(self, protocol_id: str) -> Optional[Dict[str, Any]]:
        return self.state.get("protocols", {}).get(protocol_id)

    def _bind_protocol(
        self, protocol_id: str, chat_id: int, user: Dict[str, Any]
    ) -> bool:
        protocols = self.state.setdefault("protocols", {})
        info = protocols.get(protocol_id)
        if info and info.get("chat_id") not in (None, chat_id):
            return False
        report_file = self.support.reports_dir / protocol_id / "report.json"
        if not info and not report_file.is_file():
            return False
        if not info:
            info = {
                "status": "recebido",
                "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                "kind_label": "",
                "message": "",
            }
            try:
                meta = json.loads(report_file.read_text(encoding="utf-8"))
                info["created_at"] = meta.get("created_at") or info["created_at"]
                info["kind_label"] = meta.get("kind_label") or ""
                info["message"] = meta.get("message") or ""
            except (OSError, ValueError):
                pass
        info["chat_id"] = chat_id
        info["username"] = _user_label(user)
        protocols[protocol_id] = info
        self._save_state()
        return True

    # --------------------------------------------------------------- Telegram
    async def api(
        self,
        method: str,
        payload: Optional[Dict[str, Any]] = None,
        files: Optional[Dict[str, Any]] = None,
    ) -> Any:
        url = f"{self.api_base}/bot{self.token}/{method}"
        try:
            if files is not None:
                response = await self.client.post(url, data=payload, files=files)
            else:
                response = await self.client.post(url, json=payload or {})
        except httpx.HTTPError as exc:
            # Nunca propague a URL: ela contém o token do bot.
            raise RuntimeError(
                f"falha de rede ao chamar {method}: {exc.__class__.__name__}"
            ) from None
        if response.status_code >= 400:
            detail = ""
            try:
                detail = (response.json() or {}).get("description") or ""
            except Exception:  # noqa: BLE001
                detail = (response.text or "")[:200]
            raise RuntimeError(
                f"Telegram recusou {method}: HTTP {response.status_code} {detail}".strip()
            )
        data = response.json()
        if not data.get("ok"):
            raise RuntimeError(
                data.get("description") or f"Telegram recusou {method}"
            )
        return data.get("result")

    async def send(self, chat_id: int, text: str) -> None:
        for chunk in _chunks(text):
            await self.api(
                "sendMessage",
                {
                    "chat_id": chat_id,
                    "text": chunk,
                    "disable_web_page_preview": True,
                },
            )

    async def send_document(self, chat_id: int, path: Path, caption: str) -> bool:
        try:
            data = path.read_bytes()
        except OSError:
            return False
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        await self.api(
            "sendDocument",
            {"chat_id": chat_id, "caption": caption[:1000]},
            files={"document": (path.name, data, ctype)},
        )
        return True

    async def download(self, file_id: str, fallback_name: str) -> Tuple[str, str, bytes]:
        info = await self.api("getFile", {"file_id": file_id})
        file_path = (info or {}).get("file_path")
        if not file_path:
            raise RuntimeError("Arquivo indisponível no Telegram")
        url = f"{self.api_base}/file/bot{self.token}/{file_path}"
        response = await self.client.get(url)
        response.raise_for_status()
        name = Path(file_path).name or fallback_name
        ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
        return name, ctype, response.content

    # --------------------------------------------------------------- relatos
    async def watch_reports(self) -> None:
        """Notifica o chat de suporte sobre relatos criados pelo app local.

        O app salva o relato em disco antes de tentar o Telegram. Este vigia
        cobre os casos em que o servidor do app está rodando sem as variáveis
        do Telegram, sem precisar reiniciá-lo.
        """
        while True:
            try:
                await self.notify_new_reports()
            except Exception as exc:  # noqa: BLE001 - vigia não pode morrer
                print(
                    f"[bot] erro ao vigiar relatos: {exc.__class__.__name__}: {exc}",
                    flush=True,
                )
            await asyncio.sleep(5)

    async def notify_new_reports(self) -> None:
        if not self.support_chat_id:
            return
        notified = self.state.setdefault("notified_reports", {})
        bot_reports = self.state.setdefault("bot_reports", {})
        try:
            folders = list(self.support.reports_dir.iterdir())
        except OSError:
            return
        for folder in folders:
            if not folder.is_dir():
                continue
            report_file = folder / "report.json"
            if not report_file.is_file():
                continue
            report_id = folder.name
            if notified.get(report_id):
                continue
            if report_id in bot_reports:
                notified[report_id] = True
                self._save_state()
                continue
            try:
                if time.time() - report_file.stat().st_mtime < 5:
                    continue
            except OSError:
                continue
            if self.notify_retry_at.get(report_id, 0) > time.time():
                continue
            try:
                meta = json.loads(report_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            files: List[Tuple[str, str, bytes]] = []
            for index, item in enumerate(meta.get("files") or [], start=1):
                target = next(folder.glob(f"{index:02d}-*"), None)
                if not target:
                    continue
                try:
                    data = target.read_bytes()
                except OSError:
                    continue
                files.append(
                    (
                        item.get("name") or target.name,
                        item.get("content_type") or "application/octet-stream",
                        data,
                    )
                )
            try:
                sent = await self.support._forward_telegram(meta, files)
            except Exception as exc:  # noqa: BLE001
                sent = False
                print(
                    f"[bot] falha ao notificar relato {report_id}: "
                    f"{exc.__class__.__name__}",
                    flush=True,
                )
            if sent:
                notified[report_id] = True
                self._save_state()
                print(f"[bot] relato {report_id} notificado no suporte", flush=True)
            else:
                self.notify_retry_at[report_id] = time.time() + 60

    # ------------------------------------------------------------------ update
    async def run(self, once: bool = False) -> None:
        me = await self.api("getMe", {})
        username = (me or {}).get("username", "?")
        print(f"[bot] conectado como @{username}", flush=True)
        if self.support_chat_id:
            print(f"[bot] chat de suporte: {self.support_chat_id}", flush=True)
        else:
            print(
                "[bot] chat de suporte não configurado: relatos serão salvos, "
                "mas ninguém será notificado.",
                flush=True,
            )
        watcher: Optional[asyncio.Task] = None
        if not once:
            watcher = asyncio.create_task(self.watch_reports())
        try:
            while True:
                try:
                    updates = await self.api(
                        "getUpdates",
                        {
                            "offset": self.offset,
                            "timeout": self.poll_timeout,
                            "allowed_updates": ["message", "callback_query"],
                        },
                    )
                except Exception as exc:  # noqa: BLE001 - manter o bot vivo
                    print(
                        f"[bot] erro no getUpdates: {exc.__class__.__name__}: {exc}",
                        flush=True,
                    )
                    await asyncio.sleep(3)
                    continue
                for update in updates or []:
                    update_id = update.get("update_id")
                    if update_id is not None:
                        self.offset = int(update_id) + 1
                        self.state["last_update_id"] = int(update_id)
                        self._save_state()
                    try:
                        await self.handle_update(update)
                    except Exception as exc:  # noqa: BLE001 - um erro não derruba o bot
                        print(
                            f"[bot] erro ao tratar update: "
                            f"{exc.__class__.__name__}: {exc}",
                            flush=True,
                        )
                        chat_id = (
                            (update.get("message") or {}).get("chat") or {}
                        ).get("id")
                        if chat_id:
                            try:
                                await self.send(
                                    int(chat_id),
                                    "Não consegui processar essa mensagem. "
                                    "Tente novamente ou use /report.",
                                )
                            except Exception:  # noqa: BLE001
                                pass
                if once:
                    break
        finally:
            if watcher:
                watcher.cancel()
                with suppress(asyncio.CancelledError):
                    await watcher
        await self.client.aclose()

    async def handle_update(self, update: Dict[str, Any]) -> None:
        callback = update.get("callback_query")
        if callback:
            await self.handle_callback(callback)
            return
        message = update.get("message") or {}
        chat = message.get("chat") or {}
        chat_id = chat.get("id")
        if not chat_id:
            return
        chat_id = int(chat_id)
        user = message.get("from") or {}
        text = (message.get("text") or "").strip()
        has_file = any(
            message.get(key) for key in ("photo", "document", "video")
        )
        if not text and not has_file:
            return
        pending = self.pending.get(chat_id) or {}
        if (
            has_file
            and pending.get("action") == "appchat_reply"
            and self._is_admin(chat_id)
        ):
            await self.handle_appchat_file(chat_id, message)
            return
        if text:
            if text.startswith("/"):
                await self.handle_command(chat_id, text, user, chat)
            else:
                await self.handle_text(chat_id, text, user, chat)
        if has_file:
            await self.handle_file(chat_id, message, user)

    async def handle_callback(self, callback: Dict[str, Any]) -> None:
        """Trata o botão "Responder ao usuário" da mensagem de relato.

        O callback carrega protocolo e chat_id, então a resposta funciona mesmo
        se o estado local tiver sido perdido num restart (plano free do Render).
        """
        callback_id = callback.get("id")
        data = (callback.get("data") or "").strip()
        message = callback.get("message") or {}
        chat = message.get("chat") or {}
        chat_id = chat.get("id")
        from_user = callback.get("from") or {}
        user_id = from_user.get("id")

        async def answer(text: str) -> None:
            if callback_id:
                with suppress(Exception):
                    await self.api(
                        "answerCallbackQuery",
                        {"callback_query_id": callback_id, "text": text},
                    )

        if chat_id is None:
            await answer("Ação desconhecida.")
            return
        if not (
            self._is_admin(int(chat_id))
            or (user_id is not None and self._is_admin(int(user_id)))
        ):
            await answer("Somente o suporte pode responder.")
            return

        if data.startswith("appchat:"):
            conversation_id = data.split(":", 1)[1].strip()
            if not conversation_id or not self.chat_store:
                await answer("Chat do app indisponível.")
                return
            conversation = await self.chat_store.get(conversation_id)
            if not conversation:
                await answer("Conversa não encontrada.")
                return
            if conversation.status == "fechado":
                await answer("Conversa encerrada.")
                return
            self.pending[int(chat_id)] = {
                "action": "appchat_reply",
                "conversation_id": conversation.id,
                "protocol": conversation.protocol,
            }
            await answer("Digite a resposta no grupo.")
            await self.send(
                int(chat_id),
                f"✍️ Digite a resposta para a conversa {conversation.protocol}.\n"
                "Ela aparecerá no chat do app. Para cancelar, use /cancelar.",
            )
            return

        if not data.startswith("reply:"):
            await answer("Ação desconhecida.")
            return
        parts = data.split(":")
        if len(parts) != 3 or not parts[1] or not parts[2].lstrip("-").isdigit():
            await answer("Ação inválida.")
            return
        protocol_id = parts[1]
        target_chat = int(parts[2])

        self.pending[int(chat_id)] = {
            "action": "admin_reply",
            "protocol": protocol_id,
            "target": target_chat,
        }
        await answer("Digite a resposta no grupo.")
        await self.send(
            int(chat_id),
            f"✍️ Digite a resposta para o protocolo {protocol_id}.\n"
            "Ela será enviada somente ao usuário. Para cancelar, use /cancelar.",
        )

    async def handle_command(
        self,
        chat_id: int,
        text: str,
        user: Dict[str, Any],
        chat: Dict[str, Any],
    ) -> None:
        head, _, args = text.partition(" ")
        command = head[1:].split("@", 1)[0].strip().lower()
        args = args.strip()
        print(f"[bot] /{command} de chat_id={chat_id}", flush=True)

        if command == "start":
            if _looks_like_protocol(args):
                await self.cmd_bind(chat_id, args, user)
            else:
                # Inclui o deep link do app (t.me/simnav_bot?start=app).
                self.pending.pop(chat_id, None)
                self.pending_files.pop(chat_id, None)
                await self.send(chat_id, WELCOME)
            return
        if command == "ajuda":
            await self.send(chat_id, WELCOME)
            return
        if command in {"report", "relatar", "reportar"}:
            await self.cmd_report(chat_id, args)
            return
        if command == "duvida":
            if args:
                await self.answer_question(chat_id, args)
            else:
                self.pending[chat_id] = {"action": "question"}
                await self.send(
                    chat_id,
                    "Qual é a sua dúvida de uso do SimNav?\n\n"
                    "Exemplo: como importo a base AIRAC?",
                )
            return
        if command == "protocolo":
            if args:
                await self.cmd_protocol(chat_id, args, user)
            else:
                self.pending[chat_id] = {"action": "protocol"}
                await self.send(chat_id, "Qual é o número do protocolo?")
            return
        if command == "contato":
            if not self.support_chat_id:
                await self.send(
                    chat_id,
                    "O atendimento humano ainda não está configurado. "
                    "Use /report para registrar o seu caso.",
                )
                return
            if args:
                await self.request_human(chat_id, args, user)
            else:
                self.pending[chat_id] = {"action": "contact"}
                await self.send(
                    chat_id,
                    "Descreva brevemente o que você precisa. "
                    "Sua mensagem será encaminhada ao suporte humano.",
                )
            return
        if command == "manual":
            sent = await self.send_document(
                chat_id, HELP_DOC, "Guia de uso do SimNav"
            )
            if sent:
                await self.send(
                    chat_id,
                    "📘 Enviei o guia completo em anexo.\n\n"
                    "Para dúvidas rápidas, use /duvida <pergunta>.",
                )
            else:
                await self.send(chat_id, "O guia de uso não está disponível no momento.")
            return
        if command == "privacidade":
            await self.send(chat_id, PRIVACY)
            return
        if command == "concluir":
            await self.finish_report(chat_id, user)
            return
        if command == "cancelar":
            self.pending.pop(chat_id, None)
            self.pending_files.pop(chat_id, None)
            await self.send(chat_id, "Operação cancelada.")
            return
        if command == "id":
            kind = chat.get("type") or "?"
            title = chat.get("title") or chat.get("username") or ""
            await self.send(
                chat_id,
                f"chat_id: {chat_id}\ntipo: {kind}\n{title}".strip(),
            )
            return
        if command == "ping":
            await self.send(chat_id, "pong")
            return
        if command in {"reply", "fechar", "fila"}:
            if not self._is_admin(chat_id):
                await self.send(chat_id, "Comando restrito ao suporte.")
                return
            if command == "reply":
                await self.cmd_reply(chat_id, args)
            elif command == "fechar":
                await self.cmd_close(chat_id, args)
            else:
                await self.cmd_queue(chat_id)
            return
        await self.send(
            chat_id,
            "Comando não reconhecido. Use /report, /duvida ou /ajuda.",
        )

    # --------------------------------------------------------------- comandos
    async def cmd_bind(self, chat_id: int, protocol_id: str, user: Dict[str, Any]) -> None:
        protocol_id = protocol_id.strip()
        if not protocol_id:
            await self.send(chat_id, "Informe o protocolo: /start 20261205-123456-abc123")
            return
        info = self._protocol(protocol_id)
        if info and info.get("chat_id") not in (None, chat_id) and not self._is_admin(chat_id):
            await self.send(chat_id, "Esse protocolo já está vinculado a outro atendimento.")
            return
        if not self._bind_protocol(protocol_id, chat_id, user):
            await self.send(chat_id, "Protocolo não encontrado. Confira o número e tente de novo.")
            return
        await self.send(
            chat_id,
            f"✅ Pronto. O protocolo {protocol_id} agora está vinculado a este chat.\n"
            "Você receberá aqui as respostas do suporte.",
        )

    async def cmd_report(self, chat_id: int, initial_text: str) -> None:
        self.pending[chat_id] = {
            "action": "report_kind",
            "text": initial_text,
        }
        await self.send(
            chat_id,
            "Vamos abrir um relato. Qual é o tipo?\n\n"
            "1 — Problema / bug\n"
            "2 — Sugestão\n"
            "3 — Dúvida de uso\n"
            "4 — Outro\n\n"
            "Responda com o número. Para cancelar, use /cancelar.",
        )

    async def cmd_protocol(
        self, chat_id: int, protocol_id: str, user: Dict[str, Any]
    ) -> None:
        protocol_id = protocol_id.strip()
        info = self._protocol(protocol_id)
        if not info:
            report_file = self.support.reports_dir / protocol_id / "report.json"
            if not report_file.is_file():
                await self.send(chat_id, "Protocolo não encontrado.")
                return
            await self.send(
                chat_id,
                f"O protocolo {protocol_id} existe, mas não está vinculado a este chat.\n"
                f"Envie /start {protocol_id} para vinculá-lo e receber a resposta aqui.",
            )
            return
        if info.get("chat_id") not in (None, chat_id) and not self._is_admin(chat_id):
            await self.send(chat_id, "Esse protocolo pertence a outro atendimento.")
            return
        status = info.get("status") or "recebido"
        label = {
            "recebido": "Recebido pelo suporte",
            "respondido": "Respondido",
            "fechado": "Encerrado",
        }.get(status, status)
        lines = [
            f"📋 Protocolo {protocol_id}",
            f"Status: {label}",
            f"Aberto em: {info.get('created_at') or '—'}",
        ]
        if info.get("kind_label"):
            lines.append(f"Tipo: {info['kind_label']}")
        message = (info.get("message") or "").strip()
        if message:
            excerpt = message if len(message) <= 280 else message[:277] + "..."
            lines += ["", "Relato:", excerpt]
        if info.get("last_reply"):
            lines += ["", "Última resposta:", str(info["last_reply"])[:280]]
        await self.send(chat_id, "\n".join(lines))

    async def answer_question(self, chat_id: int, question: str) -> None:
        if not self.support.allow(f"ask:{chat_id}", 20):
            await self.send(
                chat_id,
                "Você fez muitas perguntas em pouco tempo. "
                "Tente novamente mais tarde ou use /report.",
            )
            return
        await self.send(chat_id, "Consultando a documentação…")
        result = await self.support.ask(question)
        answer = (result or {}).get("answer") or "Não consegui responder agora."
        await self.send(chat_id, answer)
        if not (result or {}).get("available"):
            await self.send(
                chat_id,
                "Se precisar, use /report para falar com uma pessoa do suporte.",
            )

    async def request_human(
        self, chat_id: int, text: str, user: Dict[str, Any]
    ) -> None:
        if not self.support_chat_id:
            await self.send(
                chat_id,
                "O atendimento humano ainda não está configurado. "
                "Use /report para registrar o seu caso.",
            )
            return
        if self.support_chat_id == chat_id:
            await self.send(chat_id, "Você já está no chat de suporte.")
            return
        await self.send(
            self.support_chat_id,
            "🙋 Pedido de atendimento humano\n"
            f"Usuário: {_user_label(user)}\n"
            f"Chat: {chat_id}\n\n"
            f"{text}",
        )
        await self.send(
            chat_id,
            "✅ Pedido encaminhado ao suporte humano. "
            "A resposta chegará por aqui.",
        )

    async def cmd_reply(self, chat_id: int, args: str) -> None:
        protocol_id, _, text = args.partition(" ")
        if not protocol_id or not text.strip():
            await self.send(chat_id, "Uso: /reply <protocolo> <texto>")
            return
        protocol_id = protocol_id.strip()
        info = self._protocol(protocol_id)
        if (not info or not info.get("chat_id")) and self.chat_store:
            conversation = await self.chat_store.get_by_protocol(protocol_id)
            if conversation:
                await self.chat_store.add_message(
                    conversation.id, "admin", text.strip()
                )
                await self.chat_store.set_status(conversation.id, "respondido")
                await self.send(
                    chat_id,
                    f"Resposta enviada para a conversa no app {protocol_id}.",
                )
                return
        if not info or not info.get("chat_id"):
            await self.send(
                chat_id,
                "Protocolo sem usuário vinculado. "
                f"Peça para a pessoa enviar /start {protocol_id} ao bot.",
            )
            return
        target = int(info["chat_id"])
        await self.send(
            target,
            f"🛟 Suporte SimNav — protocolo {protocol_id}\n\n{text.strip()}",
        )
        info["status"] = "respondido"
        info["last_reply"] = text.strip()
        info["replied_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        self._save_state()
        await self.send(chat_id, f"Resposta enviada ao protocolo {protocol_id}.")

    async def cmd_close(self, chat_id: int, args: str) -> None:
        protocol_id = args.strip()
        if not protocol_id:
            await self.send(chat_id, "Uso: /fechar <protocolo>")
            return
        info = self._protocol(protocol_id)
        if not info:
            await self.send(chat_id, "Protocolo não encontrado.")
            return
        info["status"] = "fechado"
        info["closed_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        self._save_state()
        if info.get("chat_id") and int(info["chat_id"]) != chat_id:
            try:
                await self.send(
                    int(info["chat_id"]),
                    f"✅ Protocolo {protocol_id} encerrado. Obrigado pelo contato!",
                )
            except Exception:  # noqa: BLE001
                pass
        await self.send(chat_id, f"Protocolo {protocol_id} encerrado.")

    async def cmd_queue(self, chat_id: int) -> None:
        protocols = self.state.get("protocols", {})
        open_items = [
            (pid, info)
            for pid, info in protocols.items()
            if (info.get("status") or "recebido") != "fechado"
        ]
        open_items.sort(key=lambda item: item[1].get("created_at") or "", reverse=True)
        if not open_items:
            await self.send(chat_id, "Nenhum protocolo aberto.")
            return
        lines = ["📥 Protocolos abertos:"]
        for pid, info in open_items[:20]:
            status = info.get("status") or "recebido"
            lines.append(
                f"• {pid} — {status} — {info.get('kind_label') or '—'} — "
                f"{info.get('created_at') or ''}"
            )
        if len(open_items) > 20:
            lines.append(f"… e mais {len(open_items) - 20}.")
        await self.send(chat_id, "\n".join(lines))

    # ------------------------------------------------------------------ fluxo
    async def handle_text(
        self,
        chat_id: int,
        text: str,
        user: Dict[str, Any],
        chat: Dict[str, Any],
    ) -> None:
        pending = self.pending.get(chat_id)
        if pending and pending.get("action") == "appchat_reply":
            self.pending.pop(chat_id, None)
            conversation_id = pending.get("conversation_id") or ""
            if not self.chat_store:
                await self.send(chat_id, "Chat do app indisponível.")
                return
            conversation = await self.chat_store.get(conversation_id)
            if not conversation:
                await self.send(chat_id, "Conversa não encontrada.")
                return
            await self.chat_store.add_message(
                conversation.id, "admin", text.strip()
            )
            await self.chat_store.set_status(conversation.id, "respondido")
            await self.send(
                chat_id,
                f"Resposta enviada para a conversa {conversation.protocol}.",
            )
            return
        if pending and pending.get("action") == "admin_reply":
            self.pending.pop(chat_id, None)
            protocol_id = pending.get("protocol") or ""
            target = pending.get("target")
            if not target:
                await self.send(chat_id, "Não encontrei o destinatário. Tente pelo botão novamente.")
                return
            try:
                await self.send(
                    int(target),
                    f"🛟 Suporte SimNav — protocolo {protocol_id}\n\n{text.strip()}",
                )
            except Exception as exc:  # noqa: BLE001
                await self.send(
                    chat_id,
                    f"Não consegui enviar a resposta: {exc.__class__.__name__}. "
                    "Tente novamente pelo botão.",
                )
                return
            info = self._protocol(protocol_id)
            if info:
                info["status"] = "respondido"
                info["last_reply"] = text.strip()
                info["replied_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
                self._save_state()
            await self.send(chat_id, f"Resposta enviada ao protocolo {protocol_id}.")
            return
        if (
            text.strip().lower() == "concluir"
            and pending
            and pending.get("action") in {"report_text", "report_files"}
        ):
            await self.finish_report(chat_id, user)
            return
        if pending:
            action = pending.get("action")
            if action == "report_kind":
                kind = _kind_from_choice(text)
                if not kind:
                    await self.send(
                        chat_id,
                        "Escolha uma opção válida: 1 Problema, 2 Sugestão, "
                        "3 Dúvida ou 4 Outro.",
                    )
                    return
                pending["kind"] = kind
                pending["action"] = "report_files" if pending.get("text") else "report_text"
                if pending.get("text"):
                    await self.send(
                        chat_id,
                        f"Tipo: {KIND_LABELS[kind]}.\n\n"
                        "Agora envie prints, vídeos ou arquivos (opcional) "
                        "e depois use /concluir.",
                    )
                else:
                    await self.send(
                        chat_id,
                        f"Tipo: {KIND_LABELS[kind]}.\n\n"
                        "Descreva o problema ou a sugestão. "
                        "Quanto mais detalhe, melhor. Para cancelar, use /cancelar.",
                    )
                return
            if action == "report_text":
                pending["text"] = text.strip()
                pending["action"] = "report_files"
                await self.send(
                    chat_id,
                    "Descrição recebida. Agora envie prints, vídeos ou arquivos "
                    "(opcional) e depois use /concluir.\n\n"
                    "Para enviar sem anexos, use /concluir.",
                )
                return
            if action == "report_files":
                pending["text"] = (pending.get("text") or "") + "\n\n" + text.strip()
                await self.send(
                    chat_id,
                    "Complemento adicionado. Envie mais anexos ou use /concluir.",
                )
                return
            if action == "question":
                self.pending.pop(chat_id, None)
                await self.answer_question(chat_id, text.strip())
                return
            if action == "protocol":
                self.pending.pop(chat_id, None)
                await self.cmd_protocol(chat_id, text.strip(), user)
                return
            if action == "contact":
                self.pending.pop(chat_id, None)
                await self.request_human(chat_id, text.strip(), user)
                return
        # Mensagem solta de quem já tem protocolo: encaminha ao suporte.
        protocols = self.state.get("protocols", {})
        bound = [
            (pid, info)
            for pid, info in protocols.items()
            if info.get("chat_id") == chat_id
            and (info.get("status") or "recebido") != "fechado"
        ]
        if bound and self.support_chat_id and self.support_chat_id != chat_id:
            protocol_id = bound[-1][0]
            await self.send(
                self.support_chat_id,
                f"💬 Mensagem do protocolo {protocol_id}\n"
                f"Usuário: {_user_label(user)}\n\n{text.strip()}",
            )
            await self.send(
                chat_id,
                f"Mensagem encaminhada ao protocolo {protocol_id}.",
            )
            return
        await self.send(
            chat_id,
            "Use /report para abrir um relato, /duvida para perguntar "
            "sobre o uso ou /ajuda para ver os comandos.",
        )

    async def handle_file(
        self, chat_id: int, message: Dict[str, Any], user: Dict[str, Any]
    ) -> None:
        pending = self.pending.get(chat_id) or {}
        if pending.get("action") not in {"report_text", "report_files"}:
            await self.send(
                chat_id,
                "Para enviar um anexo, abra um relato com /report.",
            )
            return
        files = self.pending_files.setdefault(chat_id, [])
        try:
            upload = await self._extract_upload(message)
            if not upload:
                return
            name, ctype, data = upload
            if len(data) > MAX_FILE_BYTES:
                await self.send(
                    chat_id,
                    f"Anexo muito grande. O limite é "
                    f"{MAX_FILE_BYTES // (1024 * 1024)} MB por arquivo.",
                )
                return
            total = sum(len(item[2]) for item in files) + len(data)
            if total > MAX_TOTAL_BYTES:
                await self.send(
                    chat_id,
                    f"Os anexos somam mais de "
                    f"{MAX_TOTAL_BYTES // (1024 * 1024)} MB.",
                )
                return
            files.append((name, ctype, data))
            self.pending[chat_id] = pending
        except Exception as exc:  # noqa: BLE001
            await self.send(
                chat_id,
                f"Não consegui baixar o anexo: {exc.__class__.__name__}. "
                "Tente enviar de novo.",
            )
            return
        if pending.get("action") == "report_text":
            await self.send(
                chat_id,
                f"📎 Anexo recebido ({len(files)}). "
                "Agora descreva o problema ou a sugestão.",
            )
        else:
            await self.send(
                chat_id,
                f"📎 Anexo recebido ({len(files)}). Envie outro ou use /concluir.",
            )

    async def handle_appchat_file(
        self, chat_id: int, message: Dict[str, Any]
    ) -> None:
        """Resposta do atendente com anexo para o chat do app."""
        pending = self.pending.get(chat_id) or {}
        conversation_id = pending.get("conversation_id") or ""
        if not self.chat_store or not conversation_id:
            await self.send(chat_id, "Chat do app indisponível.")
            return
        if not getattr(self, "storage", None):
            await self.send(chat_id, "Armazenamento de anexos não configurado.")
            return
        try:
            upload = await self._extract_upload(message)
        except Exception as exc:  # noqa: BLE001
            await self.send(
                chat_id,
                f"Não consegui baixar o anexo: {exc.__class__.__name__}. "
                "Tente enviar de novo.",
            )
            return
        if not upload:
            await self.send(chat_id, "Anexo não reconhecido.")
            return
        name, ctype, data = upload
        if len(data) > MAX_FILE_BYTES:
            await self.send(
                chat_id,
                f"Anexo muito grande. O limite é "
                f"{MAX_FILE_BYTES // (1024 * 1024)} MB.",
            )
            return
        conversation = await self.chat_store.get(conversation_id)
        if not conversation:
            await self.send(chat_id, "Conversa não encontrada.")
            return
        caption = (message.get("caption") or "").strip()[:1000]
        key = self.storage.build_key(conversation.id, name)
        try:
            await self.storage.put(key, data, ctype)
        except Exception as exc:  # noqa: BLE001
            await self.send(
                chat_id,
                f"Não consegui salvar o anexo: {exc.__class__.__name__}.",
            )
            return
        meta = {
            "attachments": [
                {
                    "key": key,
                    "filename": name,
                    "content_type": ctype,
                    "size": len(data),
                }
            ]
        }
        await self.chat_store.add_message(
            conversation.id, "admin", caption, meta=meta
        )
        await self.chat_store.set_status(conversation.id, "respondido")
        self.pending.pop(chat_id, None)
        await self.send(
            chat_id,
            f"Anexo enviado para a conversa {conversation.protocol}.",
        )

    async def _extract_upload(
        self, message: Dict[str, Any]
    ) -> Optional[Tuple[str, str, bytes]]:
        if message.get("photo"):
            sizes = message["photo"]
            file_id = sizes[-1].get("file_id")
            if not file_id:
                return None
            return await self.download(file_id, "foto.jpg")
        if message.get("video"):
            video = message["video"]
            file_id = video.get("file_id")
            if not file_id:
                return None
            return await self.download(file_id, video.get("file_name") or "video.mp4")
        if message.get("document"):
            document = message["document"]
            file_id = document.get("file_id")
            if not file_id:
                return None
            return await self.download(
                file_id, document.get("file_name") or "documento"
            )
        return None

    async def finish_report(self, chat_id: int, user: Dict[str, Any]) -> None:
        pending = self.pending.get(chat_id)
        if not pending or pending.get("action") not in {"report_text", "report_files"}:
            await self.send(
                chat_id,
                "Não há relato em andamento. Use /report para começar.",
            )
            return
        text = (pending.get("text") or "").strip()
        if not text:
            await self.send(chat_id, "Escreva a descrição do relato antes de concluir.")
            return
        kind = pending.get("kind") or "bug"
        uploads = [
            Upload(name, ctype, data)
            for name, ctype, data in self.pending_files.get(chat_id, [])
        ]
        try:
            result = await self.support.submit_report(
                kind=kind,
                message=text,
                contact=_user_label(user),
                include_diagnostics=False,
                context={"source": "telegram", "chat_id": chat_id},
                files=uploads,
            )
        except SupportError as exc:
            await self.send(chat_id, str(exc))
            return
        protocol_id = result.get("id") or ""
        self.pending.pop(chat_id, None)
        self.pending_files.pop(chat_id, None)
        if result.get("forwarded"):
            # O SupportService já enviou ao suporte; o vigia não deve repetir.
            self.state.setdefault("bot_reports", {})[protocol_id] = True
        info = {
            "chat_id": chat_id,
            "status": "recebido",
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "kind_label": KIND_LABELS.get(kind, kind),
            "message": text,
            "username": _user_label(user),
        }
        self.state.setdefault("protocols", {})[protocol_id] = info
        self._save_state()
        lines = [
            f"✅ Relato registrado. Protocolo: {protocol_id}",
            "",
            "Você receberá a resposta do suporte por aqui.",
        ]
        if result.get("forwarded"):
            lines.append("O atendimento já foi notificado.")
        elif not self.support_chat_id:
            lines.append(
                "O chat de suporte ainda não está configurado; "
                "o relato ficou salvo localmente."
            )
        if uploads:
            lines.append(f"Anexos: {len(uploads)}")
        await self.send(chat_id, "\n".join(lines))


def _parse_ids(value: str) -> List[int]:
    ids: List[int] = []
    for part in (value or "").split(","):
        part = part.strip()
        if not part:
            continue
        try:
            ids.append(int(part))
        except ValueError:
            continue
    return ids


def _read_secret_file(path: Optional[str], label: str) -> str:
    if not path:
        return ""
    file_path = Path(path)
    if not file_path.is_file():
        raise SystemExit(f"Arquivo da chave {label} não encontrado: {file_path}")
    value = file_path.read_text(encoding="utf-8").strip()
    if not value:
        raise SystemExit(f"Arquivo da chave {label} está vazio: {file_path}")
    return value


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


def main() -> int:
    parser = argparse.ArgumentParser(description="Bot de suporte do SimNav no Telegram.")
    parser.add_argument("--token-file", help="Arquivo com o token do bot.")
    parser.add_argument(
        "--gemini-key-file",
        help="Arquivo com a chave do Gemini (ativa o /duvida).",
    )
    parser.add_argument(
        "--groq-key-file",
        help="Arquivo com a chave da Groq (fallback da IA).",
    )
    parser.add_argument(
        "--support-chat-id",
        default=os.environ.get("SIMNAV_SUPPORT_CHAT_ID")
        or os.environ.get("SIMNAV_TELEGRAM_CHAT_ID"),
        help="Chat/grupo que recebe os relatos e pedidos de contato.",
    )
    parser.add_argument(
        "--admin-ids",
        default=os.environ.get("SIMNAV_TELEGRAM_ADMIN_IDS", ""),
        help="IDs de admin separados por vírgula (padrão: o próprio support chat).",
    )
    parser.add_argument(
        "--state-file",
        default=str(DEFAULT_STATE),
        help="Arquivo de estado do bot.",
    )
    parser.add_argument(
        "--api-base",
        default=os.environ.get("SIMNAV_TELEGRAM_API_BASE", "https://api.telegram.org"),
    )
    parser.add_argument("--poll-timeout", type=int, default=30)
    parser.add_argument(
        "--watch-only",
        action="store_true",
        help=(
            "Só vigia relatos locais e os encaminha ao suporte; não usa "
            "getUpdates (compatível com o modo webhook no Render)."
        ),
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Processa os updates pendentes uma vez e sai (para teste).",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Só confere o bot e o webhook, sem iniciar o polling.",
    )
    args = parser.parse_args()

    token = _read_token(args.token_file)
    gemini_key = _read_secret_file(args.gemini_key_file, "Gemini")
    if gemini_key:
        os.environ["SIMNAV_GEMINI_API_KEY"] = gemini_key
    groq_key = _read_secret_file(args.groq_key_file, "Groq")
    if groq_key:
        os.environ["SIMNAV_GROQ_API_KEY"] = groq_key
    support_chat_id = int(args.support_chat_id) if args.support_chat_id else None
    admin_ids = _parse_ids(args.admin_ids)
    if not admin_ids and support_chat_id:
        admin_ids = [support_chat_id]

    bot = TelegramBot(
        token,
        api_base=args.api_base,
        support_chat_id=support_chat_id,
        admin_ids=admin_ids,
        state_path=Path(args.state_file),
        poll_timeout=args.poll_timeout,
    )

    async def _run() -> None:
        if args.check:
            me = await bot.api("getMe", {})
            webhook = await bot.api("getWebhookInfo", {})
            print(
                json.dumps(
                    {
                        "username": (me or {}).get("username"),
                        "name": (me or {}).get("first_name"),
                        "webhook": (webhook or {}).get("url") or "(vazio)",
                        "support_chat_id": support_chat_id,
                        "admin_ids": sorted(admin_ids),
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            await bot.client.aclose()
            return
        if args.watch_only:
            print(
                "[bot] modo vigia local: encaminhando relatos do app "
                "(sem getUpdates)",
                flush=True,
            )
            try:
                await bot.watch_reports()
            finally:
                await bot.client.aclose()
            return
        if (await bot.api("getWebhookInfo", {}) or {}).get("url"):
            print(
                "[bot] Há um webhook configurado. Remova-o antes de usar long polling:\n"
                "      https://api.telegram.org/bot<TOKEN>/deleteWebhook"
            )
            await bot.client.aclose()
            return
        try:
            await bot.run(once=args.once)
        finally:
            await bot.client.aclose()

    try:
        asyncio.run(_run())
    except KeyboardInterrupt:
        print("\n[bot] encerrado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
