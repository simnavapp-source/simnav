import asyncio
import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from simnav.api.support_routes import build_support_router
from simnav.support import SupportError, SupportService


class Upload:
    def __init__(self, name, data, content_type="image/png"):
        self.filename = name
        self.content_type = content_type
        self._data = data

    async def read(self):
        return self._data


def run(coro):
    return asyncio.run(coro)


def test_status_reports_unconfigured(tmp_path):
    service = SupportService(env={"SIMNAV_SUPPORT_DIR": str(tmp_path)})
    status = service.status()
    assert status["telegram_configured"] is False
    assert status["relay_configured"] is False
    assert status["ai_configured"] is False
    assert status["help_doc"] is True


def test_retrieve_finds_relevant_section(tmp_path):
    service = SupportService(env={"SIMNAV_SUPPORT_DIR": str(tmp_path)})
    titles = [item["title"] for item in service.retrieve("como importo o OFP do SimBrief")]
    assert "Importar o OFP do SimBrief" in titles


def test_submit_report_saves_metadata_and_files(tmp_path):
    service = SupportService(env={"SIMNAV_SUPPORT_DIR": str(tmp_path)})
    result = run(
        service.submit_report(
            kind="bug",
            message="A aeronave não aparece no mapa.",
            contact="@piloto",
            include_diagnostics=True,
            context={"version": "teste"},
            files=[Upload("print.png", b"abc")],
        )
    )
    assert result["saved"] is True
    assert result["forwarded"] is False
    folder = service.reports_dir / result["id"]
    meta = json.loads((folder / "report.json").read_text(encoding="utf-8"))
    assert meta["message"].startswith("A aeronave")
    assert meta["kind"] == "bug"
    assert meta["contact"] == "@piloto"
    assert meta["files"][0]["name"] == "print.png"
    assert (folder / "01-print.png").read_bytes() == b"abc"


def test_submit_report_rejects_empty_message(tmp_path):
    service = SupportService(env={"SIMNAV_SUPPORT_DIR": str(tmp_path)})
    try:
        run(service.submit_report(kind="bug", message="   "))
    except SupportError as exc:
        assert "Descreva" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("deveria recusar mensagem vazia")


def test_ask_without_key_uses_doc_fallback(tmp_path):
    service = SupportService(env={"SIMNAV_SUPPORT_DIR": str(tmp_path)})
    result = run(service.ask("como importo o OFP do SimBrief?"))
    assert result["available"] is True
    assert result["provider"] == "doc"
    assert result["fallback"] is True
    assert "Pilot ID" in result["answer"]
    assert "**" not in result["answer"]


def test_ask_falls_back_to_doc_when_provider_fails(tmp_path):
    service = SupportService(
        env={
            "SIMNAV_SUPPORT_DIR": str(tmp_path),
            "SIMNAV_GEMINI_API_KEY": "chave-de-teste",
        }
    )

    async def fail(prompt):
        raise RuntimeError("provedor fora do ar")

    service._ask_gemini = fail
    result = run(service.ask("como conecto o simulador?"))
    assert result["available"] is True
    assert result["provider"] == "doc"
    assert result["fallback"] is True
    assert "Automática" in result["answer"]
    assert result["errors"] == ["gemini:RuntimeError"]


def test_guardrail_refuses_code_and_allows_usage(tmp_path):
    service = SupportService(
        env={
            "SIMNAV_SUPPORT_DIR": str(tmp_path),
            "SIMNAV_GEMINI_API_KEY": "chave-de-teste",
        }
    )

    async def fake(prompt):
        return "resposta de teste"

    service._ask_gemini = fake

    refused = run(service.ask("como o código-fonte foi implementado?"))
    assert refused["provider"] == "guardrail"
    assert "código" in refused["answer"]

    usage = run(service.ask("qual a função do botão FDR?"))
    assert usage["provider"] == "gemini"
    assert usage["answer"] == "resposta de teste"


def test_ask_sends_full_help_doc_when_retrieval_misses(tmp_path):
    service = SupportService(
        env={
            "SIMNAV_SUPPORT_DIR": str(tmp_path),
            "SIMNAV_GEMINI_API_KEY": "chave-de-teste",
        }
    )
    captured = {}

    async def fake(prompt):
        captured["prompt"] = prompt
        return "resposta de teste"

    service._ask_gemini = fake
    result = run(service.ask("zzzz pergunta sem palavra conhecida"))
    assert result["provider"] == "gemini"
    # Mesmo sem casamento lexical, o modelo recebe a documentação inteira.
    assert "Como a assistente Marina encontra as respostas" in captured["prompt"]
    assert "Flight Data Recorder (FDR)" in captured["prompt"]


def test_api_report_and_ask(tmp_path, monkeypatch):
    monkeypatch.setenv("SIMNAV_SUPPORT_DIR", str(tmp_path))
    app = FastAPI()
    app.include_router(build_support_router({}))
    client = TestClient(app)

    status = client.get("/api/support/status")
    assert status.status_code == 200
    assert status.json()["ai_configured"] is False

    report = client.post(
        "/api/support/report",
        data={"kind": "sugestao", "message": "Melhorar o mapa", "context": "{}"},
        files=[("files", ("nota.txt", b"oi", "text/plain"))],
    )
    assert report.status_code == 200
    body = report.json()
    assert body["saved"] is True
    assert (Path(tmp_path) / "reports" / body["id"] / "report.json").is_file()

    empty = client.post("/api/support/report", data={"kind": "bug", "message": ""})
    assert empty.status_code == 400

    ask = client.post(
        "/api/support/ask",
        json={
            "question": "como abro o FDR?",
            "context": {"screen": "Painel de Voo", "route": "#/painel-voo"},
        },
    )
    assert ask.status_code == 200
    ask_body = ask.json()
    assert ask_body["available"] is True
    assert ask_body["provider"] == "doc"
    assert "Flight Data Recorder" in ask_body["answer"] or "FDR" in ask_body["answer"]


def test_ask_uses_screen_context(tmp_path):
    service = SupportService(
        env={
            "SIMNAV_SUPPORT_DIR": str(tmp_path),
            "SIMNAV_GEMINI_API_KEY": "chave-de-teste",
        }
    )
    captured = {}

    async def fake(prompt):
        captured["prompt"] = prompt
        return "resposta de teste"

    service._ask_gemini = fake

    result = run(
        service.ask(
            "não aparece nada",
            context={"screen": "Mapa", "route": "#/mapa"},
        )
    )
    assert result["provider"] == "gemini"
    assert "TELA ATUAL: Mapa" in captured["prompt"]
    assert "#/mapa" in captured["prompt"]
    titles = [source["title"] for source in result["sources"]]
    assert "Mapa" in titles
