#!/usr/bin/env python3
"""Bot de suporte do SimNav via webhook (Render.com).

O Render executa este processo como um Web Service. O Telegram entrega cada
atualização por HTTPS em ``/telegram`` e o bot responde pela Bot API. Diferente
do long polling, este modo funciona bem em serviços que hibernam quando ficam
ociosos, porque a própria mensagem do Telegram "acorda" o serviço.

Variáveis principais no Render:
    SIMNAV_TELEGRAM_BOT_TOKEN   token do BotFather (obrigatório)
    SIMNAV_SUPPORT_CHAT_ID      grupo/DM que recebe os relatos
    SIMNAV_TELEGRAM_ADMIN_IDS   IDs de admin separados por vírgula
    SIMNAV_GEMINI_API_KEY       chave do Gemini para /duvida
    SIMNAV_WEBHOOK_SECRET       segredo do webhook (o render.yaml gera um)
    SIMNAV_SUPPORT_DIR          pasta de relatos (opcional)
    DATABASE_URL                Postgres do chat (Neon) ou SQLite local


O URL público é lido de ``SIMNAV_WEBHOOK_URL`` ou de ``RENDER_EXTERNAL_URL``
(fornecido automaticamente pelo Render). O bot registra o webhook sozinho ao
iniciar.

Uso local para testar sem registrar o webhook:
    python scripts/run_telegram_webhook.py --no-set-webhook
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import os
import re
import secrets
import sys
import time
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from typing import Any, Dict, Optional

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
SCRIPTS = Path(__file__).resolve().parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from run_telegram_bot import (  # noqa: E402
    DEFAULT_STATE,
    TelegramBot,
    _parse_ids,
    _read_secret_file,
    _read_token,
)
from simnav.chat_store import (  # noqa: E402
    ChatStore,
    serialize_conversation,
    serialize_message,
)


_SECRET_RE = re.compile(r"^[A-Za-z0-9_-]{16,256}$")


def _telegram_secret(raw: str) -> str:
    """Garante o formato aceito pelo Telegram (A-Z a-z 0-9 _ -).

    O ``generateValue`` do Render gera base64, que pode conter ``+``, ``/`` e
    ``=``. O Telegram recusa esses caracteres com HTTP 400, então derivamos um
    segredo URL-safe determinístico a partir do valor configurado.
    """
    raw = (raw or "").strip()
    if raw and _SECRET_RE.match(raw):
        return raw
    material = raw or secrets.token_urlsafe(32)
    digest = hashlib.sha256(material.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")


def _build_bot(args: argparse.Namespace) -> TelegramBot:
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

    state_file = (
        args.state_file
        or os.environ.get("SIMNAV_BOT_STATE_FILE")
        or str(DEFAULT_STATE)
    )
    return TelegramBot(
        token,
        api_base=args.api_base,
        support_chat_id=support_chat_id,
        admin_ids=admin_ids,
        state_path=Path(state_file),
    )


def create_app(
    bot: TelegramBot,
    *,
    webhook_secret: Optional[str] = None,
    webhook_url: Optional[str] = None,
    set_webhook: bool = True,
    chat_store: Optional[ChatStore] = None,
) -> FastAPI:
    # O chat do app é opcional: se o banco estiver indisponível (por exemplo, o
    # Aiven free desligado por inatividade), o bot do Telegram continua no ar.
    chat_ready = {"ok": False}

    async def process_update(update: Dict[str, Any]) -> None:
        try:
            await bot.handle_update(update)
        except Exception as exc:  # noqa: BLE001 - um update não derruba o serviço
            print(
                f"[bot] erro ao tratar update: {exc.__class__.__name__}: {exc}",
                flush=True,
            )
            chat_id = ((update.get("message") or {}).get("chat") or {}).get("id")
            if chat_id:
                try:
                    await bot.send(
                        int(chat_id),
                        "Não consegui processar essa mensagem. "
                        "Tente novamente ou use /report.",
                    )
                except Exception:  # noqa: BLE001
                    pass

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        me = await bot.api("getMe", {})
        username = (me or {}).get("username", "?")
        print(f"[bot] conectado como @{username}", flush=True)
        if bot.support_chat_id:
            print(f"[bot] chat de suporte: {bot.support_chat_id}", flush=True)
        else:
            print(
                "[bot] chat de suporte não configurado: relatos serão salvos, "
                "mas ninguém será notificado.",
                flush=True,
            )

        if chat_store:
            try:
                await chat_store.init()
                bot.chat_store = chat_store
                chat_ready["ok"] = True
                print("[bot] banco do chat inicializado", flush=True)
            except Exception as exc:  # noqa: BLE001 - chat não derruba o bot
                chat_ready["ok"] = False
                bot.chat_store = None
                print(
                    "[chat] banco indisponível no start: "
                    f"{exc.__class__.__name__}: {exc}",
                    flush=True,
                )

        watcher = asyncio.create_task(bot.watch_reports())

        if set_webhook:
            base_url = (
                webhook_url
                or os.environ.get("SIMNAV_WEBHOOK_URL")
                or os.environ.get("RENDER_EXTERNAL_URL")
                or ""
            ).rstrip("/")
            if not base_url:
                raise RuntimeError(
                    "URL do webhook ausente. Defina SIMNAV_WEBHOOK_URL ou use "
                    "o Render (RENDER_EXTERNAL_URL)."
                )
            payload: Dict[str, Any] = {
                "url": f"{base_url}/telegram",
                "allowed_updates": ["message", "callback_query"],
                "drop_pending_updates": False,
            }
            if webhook_secret:
                payload["secret_token"] = webhook_secret
            await bot.api("setWebhook", payload)
            print(f"[bot] webhook registrado em {base_url}/telegram", flush=True)

        try:
            yield
        finally:
            watcher.cancel()
            with suppress(asyncio.CancelledError):
                await watcher
            await bot.client.aclose()
            if chat_store:
                with suppress(Exception):
                    await chat_store.close()

    app = FastAPI(title="SimNav Telegram Bot", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    _chat_events: Dict[str, list] = {}

    def _chat_allow(key: str, limit: int, window_s: float) -> bool:
        now = time.time()
        bucket = _chat_events.setdefault(key, [])
        bucket[:] = [stamp for stamp in bucket if now - stamp < window_s]
        if len(bucket) >= limit:
            return False
        bucket.append(now)
        return True

    def _client_ip(request: Request) -> str:
        forwarded = (request.headers.get("x-forwarded-for") or "").split(",")[0].strip()
        if forwarded:
            return forwarded
        return request.client.host if request.client else "?"

    def _bearer(request: Request) -> str:
        value = (request.headers.get("authorization") or "").strip()
        if value.lower().startswith("bearer "):
            return value[7:].strip()
        return ""

    async def _chat_auth(conversation_id: str, request: Request):
        if not chat_store or not chat_ready["ok"]:
            raise HTTPException(status_code=503, detail="chat indisponível")
        conversation = await chat_store.authenticate(conversation_id, _bearer(request))
        if not conversation:
            raise HTTPException(status_code=401, detail="conversa inválida")
        return conversation

    async def _notify_chat(conversation, message) -> bool:
        if not bot.support_chat_id:
            return False
        body = (message.body or "").strip()
        text = (
            "🛟 Suporte SimNav — conversa no app\n"
            f"Protocolo: {conversation.protocol}\n"
            f"Usuário: {conversation.label or 'app'}\n\n"
            f"{body[:3300]}"
        )
        payload: Dict[str, Any] = {
            "chat_id": bot.support_chat_id,
            "text": text[:3900],
            "reply_markup": {
                "inline_keyboard": [
                    [
                        {
                            "text": "Responder no app",
                            "callback_data": f"appchat:{conversation.id}",
                        }
                    ]
                ]
            },
        }
        try:
            result = await bot.api("sendMessage", payload)
        except Exception as exc:  # noqa: BLE001
            print(
                f"[chat] falha ao notificar Telegram: "
                f"{exc.__class__.__name__}: {exc}",
                flush=True,
            )
            return False
        if result and result.get("message_id"):
            try:
                await chat_store.set_telegram_message_id(
                    message.id, int(result["message_id"])
                )
            except Exception:  # noqa: BLE001
                pass
        return True

    @app.get("/", response_class=PlainTextResponse)
    async def root() -> str:
        return "SimNav bot OK"

    @app.get("/health")
    async def health() -> JSONResponse:
        return JSONResponse(
            {
                "ok": True,
                "service": "simnav-bot",
                "chat": chat_ready["ok"],
            }
        )

    @app.post("/api/chat/conversations")
    async def chat_create(request: Request) -> JSONResponse:
        if not chat_store or not chat_ready["ok"]:
            raise HTTPException(status_code=503, detail="chat indisponível")
        if not _chat_allow("chat-create:" + _client_ip(request), 20, 3600):
            raise HTTPException(status_code=429, detail="muitas conversas; tente mais tarde")
        try:
            payload = await request.json()
        except Exception:  # noqa: BLE001
            payload = {}
        if not isinstance(payload, dict):
            payload = {}
        label = str(payload.get("label") or "")[:160]
        meta = payload.get("meta")
        if not isinstance(meta, dict):
            meta = {}
        conversation, token = await chat_store.create_conversation(
            label=label, meta=meta
        )
        data = serialize_conversation(conversation)
        data["token"] = token
        return JSONResponse(data)

    @app.post("/api/chat/conversations/{conversation_id}/messages")
    async def chat_send(conversation_id: str, request: Request) -> JSONResponse:
        conversation = await _chat_auth(conversation_id, request)
        if conversation.status == "fechado":
            raise HTTPException(status_code=409, detail="conversa encerrada")
        if not _chat_allow("chat-send:" + conversation_id, 60, 60):
            raise HTTPException(status_code=429, detail="muitas mensagens; aguarde")
        try:
            payload = await request.json()
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail="JSON inválido") from exc
        text = str((payload or {}).get("text") or "").strip()
        if not text:
            raise HTTPException(status_code=400, detail="mensagem vazia")
        text = text[:4000]
        message = await chat_store.add_message(conversation.id, "user", text)
        notified = await _notify_chat(conversation, message)
        return JSONResponse(
            {
                "message": serialize_message(message),
                "notified": notified,
            }
        )

    @app.get("/api/chat/conversations/{conversation_id}/messages")
    async def chat_messages(conversation_id: str, request: Request) -> JSONResponse:
        conversation = await _chat_auth(conversation_id, request)
        try:
            after = int(request.query_params.get("after") or 0)
        except ValueError:
            after = 0
        messages = await chat_store.list_messages(
            conversation.id, after_id=after, limit=200
        )
        return JSONResponse(
            {
                "conversation": serialize_conversation(conversation),
                "messages": [serialize_message(item) for item in messages],
            }
        )

    @app.get("/api/chat/conversations/{conversation_id}")
    async def chat_conversation(conversation_id: str, request: Request) -> JSONResponse:
        conversation = await _chat_auth(conversation_id, request)
        return JSONResponse(serialize_conversation(conversation))

    @app.post("/telegram")
    async def telegram(request: Request) -> JSONResponse:
        if webhook_secret:
            received = request.headers.get("x-telegram-bot-api-secret-token")
            if received != webhook_secret:
                raise HTTPException(status_code=403, detail="segredo inválido")
        try:
            update = await request.json()
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=400, detail="JSON inválido") from exc
        if not isinstance(update, dict):
            raise HTTPException(status_code=400, detail="update inválido")

        update_id = update.get("update_id")
        if update_id is not None:
            last = int(bot.state.get("last_update_id") or 0)
            if int(update_id) <= last:
                return JSONResponse({"ok": True, "duplicate": True})
            bot.state["last_update_id"] = int(update_id)
            bot._save_state()

        # Responde rápido ao Telegram e processa em segundo plano. O Render
        # mantém o serviço acordado por alguns minutos depois da requisição.
        asyncio.create_task(process_update(update))
        return JSONResponse({"ok": True})

    return app


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Bot de suporte do SimNav no Telegram via webhook (Render)."
    )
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
        default=os.environ.get("SIMNAV_BOT_STATE_FILE"),
        help="Arquivo de estado do bot (padrão: recordings/support/bot_state.json).",
    )
    parser.add_argument(
        "--database-url",
        default=os.environ.get("DATABASE_URL"),
        help=(
            "URL do banco do chat (Postgres). Sem ela, usa SQLite em "
            "recordings/support/chat.db."
        ),
    )
    parser.add_argument(
        "--api-base",
        default=os.environ.get("SIMNAV_TELEGRAM_API_BASE", "https://api.telegram.org"),
    )
    parser.add_argument(
        "--webhook-url",
        default=os.environ.get("SIMNAV_WEBHOOK_URL"),
        help="URL pública do serviço (padrão: RENDER_EXTERNAL_URL).",
    )
    parser.add_argument(
        "--webhook-secret",
        default=os.environ.get("SIMNAV_WEBHOOK_SECRET"),
        help="Segredo enviado pelo Telegram no cabeçalho do webhook.",
    )
    parser.add_argument(
        "--no-set-webhook",
        action="store_true",
        help="Não registra o webhook no Telegram (para teste local).",
    )
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    args = parser.parse_args()

    secret = _telegram_secret(args.webhook_secret or secrets.token_urlsafe(32))
    bot = _build_bot(args)
    chat_store = ChatStore(args.database_url)
    print(f"[chat] banco: {chat_store.database_url.split('@')[-1]}", flush=True)
    app = create_app(
        bot,
        webhook_secret=secret,
        webhook_url=args.webhook_url,
        set_webhook=not args.no_set_webhook,
        chat_store=chat_store,
    )
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
