"""Armazenamento do chat de suporte dentro do SimNav.

Funciona com SQLite (desenvolvimento/teste) e Postgres (produção no Render +
Neon). O token da conversa fica no dispositivo do usuário; o banco guarda apenas
o hash do token.
"""

from __future__ import annotations

import hashlib
import os
import secrets
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, JSON, String, Text, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Conversation(Base):
    __tablename__ = "chat_conversations"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    protocol: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(16), default="aberto")
    label: Mapped[str] = mapped_column(String(160), default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    meta: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    conversation_id: Mapped[str] = mapped_column(
        ForeignKey("chat_conversations.id", ondelete="CASCADE"), index=True
    )
    direction: Mapped[str] = mapped_column(String(8))  # user | admin | system
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    telegram_message_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    meta: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: Optional[datetime]) -> str:
    if value is None:
        return ""
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat()


def _normalize_url(url: Optional[str]) -> str:
    if not url:
        path = Path("recordings/support/chat.db").resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        return "sqlite+aiosqlite:///" + path.as_posix()
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://") :]
    elif url.startswith("postgresql+asyncpg://"):
        url = "postgresql+psycopg://" + url[len("postgresql+asyncpg://") :]
    return url


class ChatStore:
    def __init__(self, database_url: Optional[str] = None, *, echo: bool = False):
        self.database_url = _normalize_url(database_url or os.environ.get("DATABASE_URL"))
        self.engine: AsyncEngine = create_async_engine(
            self.database_url,
            echo=echo,
            pool_pre_ping=True,
        )
        self.session_factory = async_sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )

    async def init(self) -> None:
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def close(self) -> None:
        await self.engine.dispose()

    async def create_conversation(
        self,
        *,
        label: str = "",
        meta: Optional[Dict[str, Any]] = None,
    ) -> Tuple[Conversation, str]:
        conversation_id = secrets.token_urlsafe(12)
        token = secrets.token_urlsafe(32)
        protocol = time.strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(3)
        now = _utcnow()
        conversation = Conversation(
            id=conversation_id,
            token_hash=self._hash_token(token),
            protocol=protocol,
            status="aberto",
            label=(label or "")[:160],
            created_at=now,
            updated_at=now,
            meta=meta or {},
        )
        async with self.session_factory() as session:
            session.add(conversation)
            await session.commit()
        return conversation, token

    @staticmethod
    def _hash_token(token: str) -> str:
        return hashlib.sha256((token or "").encode("utf-8")).hexdigest()

    async def get(self, conversation_id: str) -> Optional[Conversation]:
        async with self.session_factory() as session:
            return await session.get(Conversation, conversation_id)

    async def get_by_protocol(self, protocol: str) -> Optional[Conversation]:
        async with self.session_factory() as session:
            result = await session.execute(
                select(Conversation).where(Conversation.protocol == protocol)
            )
            return result.scalar_one_or_none()

    async def authenticate(
        self, conversation_id: str, token: str
    ) -> Optional[Conversation]:
        conversation = await self.get(conversation_id)
        if not conversation:
            return None
        if not secrets.compare_digest(conversation.token_hash, self._hash_token(token)):
            return None
        return conversation

    async def add_message(
        self,
        conversation_id: str,
        direction: str,
        body: str,
        *,
        meta: Optional[Dict[str, Any]] = None,
    ) -> ChatMessage:
        now = _utcnow()
        message = ChatMessage(
            conversation_id=conversation_id,
            direction=direction,
            body=(body or "").strip(),
            created_at=now,
            meta=meta or {},
        )
        async with self.session_factory() as session:
            session.add(message)
            conversation = await session.get(Conversation, conversation_id)
            if conversation:
                conversation.updated_at = now
            await session.commit()
            await session.refresh(message)
        return message

    async def set_telegram_message_id(
        self, message_id: int, telegram_message_id: int
    ) -> None:
        async with self.session_factory() as session:
            message = await session.get(ChatMessage, message_id)
            if message:
                message.telegram_message_id = int(telegram_message_id)
                await session.commit()

    async def list_messages(
        self,
        conversation_id: str,
        *,
        after_id: int = 0,
        limit: int = 200,
    ) -> List[ChatMessage]:
        limit = max(1, min(int(limit), 500))
        async with self.session_factory() as session:
            result = await session.execute(
                select(ChatMessage)
                .where(
                    ChatMessage.conversation_id == conversation_id,
                    ChatMessage.id > int(after_id),
                )
                .order_by(ChatMessage.id.asc())
                .limit(limit)
            )
            return list(result.scalars().all())

    async def list_open(self, limit: int = 50) -> List[Conversation]:
        limit = max(1, min(int(limit), 200))
        async with self.session_factory() as session:
            result = await session.execute(
                select(Conversation)
                .where(Conversation.status != "fechado")
                .order_by(Conversation.updated_at.desc())
                .limit(limit)
            )
            return list(result.scalars().all())

    async def set_status(self, conversation_id: str, status: str) -> bool:
        async with self.session_factory() as session:
            conversation = await session.get(Conversation, conversation_id)
            if not conversation:
                return False
            conversation.status = (status or "aberto")[:16]
            conversation.updated_at = _utcnow()
            await session.commit()
            return True

    async def close_conversation(self, conversation_id: str) -> bool:
        async with self.session_factory() as session:
            conversation = await session.get(Conversation, conversation_id)
            if not conversation:
                return False
            conversation.status = "fechado"
            conversation.updated_at = _utcnow()
            await session.commit()
            return True


def serialize_conversation(conversation: Conversation) -> Dict[str, Any]:
    return {
        "id": conversation.id,
        "protocol": conversation.protocol,
        "status": conversation.status,
        "label": conversation.label,
        "created_at": _iso(conversation.created_at),
        "updated_at": _iso(conversation.updated_at),
    }


def serialize_message(message: ChatMessage) -> Dict[str, Any]:
    meta = message.meta or {}
    return {
        "id": message.id,
        "direction": message.direction,
        "body": message.body,
        "created_at": _iso(message.created_at),
        "attachments": meta.get("attachments") or [],
    }
