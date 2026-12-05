"""Endpoints do suporte: relatos, anexos e IA de dúvidas de uso."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel, Field

from ..support import SupportError, SupportService


class AskRequest(BaseModel):
    question: str = Field(default="", max_length=4000)
    history: List[Dict[str, str]] = Field(default_factory=list)
    context: Dict[str, Any] = Field(default_factory=dict)


def build_support_router(state: Dict[str, Any]):
    router = APIRouter()
    service = SupportService(state)

    def _client_key(request: Request) -> str:
        host = request.client.host if request.client else "local"
        return f"support:{host}"

    @router.get("/api/support/status")
    def support_status():
        return service.status()

    @router.post("/api/support/report")
    async def support_report(
        request: Request,
        kind: str = Form("bug"),
        message: str = Form(""),
        contact: str = Form(""),
        include_diagnostics: bool = Form(False),
        context: str = Form("{}"),
        files: List[UploadFile] = File(default=[]),
    ):
        if not service.allow(_client_key(request), limit=10):
            raise HTTPException(status_code=429, detail="Muitos relatos em pouco tempo. Tente mais tarde.")
        try:
            ctx = json.loads(context) if context else {}
        except (TypeError, ValueError):
            ctx = {}
        if not isinstance(ctx, dict):
            ctx = {}
        try:
            return await service.submit_report(
                kind=kind,
                message=message,
                contact=contact,
                include_diagnostics=include_diagnostics,
                context=ctx,
                files=files,
            )
        except SupportError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    @router.post("/api/support/ask")
    async def support_ask(body: AskRequest, request: Request):
        if not service.allow(_client_key(request), limit=30):
            raise HTTPException(status_code=429, detail="Muitas perguntas em pouco tempo. Tente mais tarde.")
        history = body.history[-6:] if body.history else []
        try:
            return await service.ask(body.question, history=history, context=body.context)
        except SupportError as exc:
            raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    return router
