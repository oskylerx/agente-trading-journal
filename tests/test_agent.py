"""
Suite de Pruebas Automatizadas para el Agente IA (Patrón 7 Router + Patrón 1 Tool Use).

Nota de diseño (Spec SDD Secciones 5.5 y 7):
- Las pruebas unitarias emplean un cliente LLM simulado explícito (`FakeOllamaClient`)
  combinado con el predictor NLP REAL (`pipeline_prod.joblib`) y estadísticas REALES.
- Nunca contaminan `data/processed/journal_history.json`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pytest
from fastapi.testclient import TestClient

from agent.config import AgentConfig
from agent.llm_client import LLMUnavailableError
from agent.orchestrator import run_agent
from agent.tools import ToolDispatcher, ToolNotAllowedError
from api.main import app


class FakeOllamaClient:
    """Mock explícito y determinista de OllamaClient para pruebas unitarias reproducibles."""

    def __init__(self, scripted_responses: list[dict[str, Any]]) -> None:
        self._responses = list(scripted_responses)
        self.calls: list[dict[str, Any]] = []

    async def chat(
        self,
        *,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        response_format: dict[str, Any] | str | None = None,
        temperature: float = 0.1,
    ) -> dict[str, Any]:
        self.calls.append(
            {
                "messages": messages,
                "tools": tools,
                "response_format": response_format,
                "temperature": temperature,
            }
        )
        if not self._responses:
            raise AssertionError("No hay más respuestas simuladas para FakeOllamaClient.")
        return self._responses.pop(0)


class FailingOllamaClient:
    """Simula Ollama desconectado o sin modelo descargado."""

    async def chat(self, **kwargs: Any) -> dict[str, Any]:
        raise LLMUnavailableError("Ollama no disponible en prueba controlada.")


@pytest.fixture(scope="module")
def app_client() -> TestClient:
    with TestClient(app) as client:
        yield client


def test_portal_journal_and_agent_routes_served(app_client: TestClient) -> None:
    """V01/V02/V03: Verifica que /, /journal/ y /agente/ sirvan sus vistas HTML y assets."""
    assert app_client.get("/").status_code == 200
    assert "TradingJournal AI Lab" in app_client.get("/").text
    assert app_client.get("/portal/portal.css").status_code == 200
    assert app_client.get("/portal/assets/trading-journal.svg").status_code == 200
    assert app_client.get("/portal/assets/agent-intelligence.svg").status_code == 200

    assert app_client.get("/journal/").status_code == 200
    assert "TradingJournal" in app_client.get("/journal/").text
    assert app_client.get("/journal/styles.css").status_code == 200
    assert app_client.get("/journal/app.js").status_code == 200

    assert app_client.get("/agente/").status_code == 200
    assert "TradingJournal Agent" in app_client.get("/agente/").text
    assert app_client.get("/agente/agent.css").status_code == 200
    assert app_client.get("/agente/agent.js").status_code == 200

    r_health = app_client.get("/api/v1/agent/health")
    assert r_health.status_code == 200
    assert r_health.json()["nlp_pipeline_loaded"] is True


@pytest.mark.anyio
async def test_t01_diagnostico_uses_real_predictor_without_history_mutation(
    app_client: TestClient, tmp_path: Path
) -> None:
    """T01: Router -> diagnostico; Tool Use -> clasificar_bitacora sobre pipeline_prod.joblib real."""
    sample_text = (
        "Entré en compra cuando el RSI estaba en 28, pero no esperé el cierre de la vela y terminé perdiendo"
    )
    history_before = len(app.state.history_records)

    fake_llm = FakeOllamaClient(
        [
            {"message": {"role": "assistant", "content": json.dumps({"route": "diagnostico", "reason": "Describe una operación con RSI 28."})}},
            {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {"function": {"name": "clasificar_bitacora", "arguments": {"texto": sample_text}}}
                    ],
                }
            },
            {
                "message": {
                    "role": "assistant",
                    "content": "Diagnóstico real: Perdedora_Error_Operativo por no esperar cierre de vela.",
                }
            },
        ]
    )

    cfg = AgentConfig(
        ollama_base_url="http://127.0.0.1:11434",
        ollama_model="qwen2.5:3b",
        max_steps=4,
        max_tool_calls=2,
        timeout_seconds=10.0,
        trace_log_path=tmp_path / "traces.jsonl",
    )

    resp = await run_agent(message=sample_text, app_state=app.state, config=cfg, llm_client=fake_llm)

    assert resp.status == "completed"
    assert resp.route == "diagnostico"
    assert resp.model_output is not None
    assert resp.model_output["prediction"] == "Perdedora_Error_Operativo"
    assert resp.model_output["probabilities"]["Perdedora_Error_Operativo"] > 0.50
    assert "No esperar cierre" in resp.model_output["extracted_trading_info"]["operational_error"]
    assert len(app.state.history_records) == history_before
    assert any(s.phase == "tool_use" and s.tool == "clasificar_bitacora" and s.status == "ok" for s in resp.steps)
    assert (tmp_path / "traces.jsonl").exists()


@pytest.mark.anyio
async def test_t02_estadisticas_queries_real_history(app_client: TestClient, tmp_path: Path) -> None:
    """T02: Router -> estadisticas; Tool Use -> consultar_estadisticas devuelve cifras reales."""
    fake_llm = FakeOllamaClient(
        [
            {"message": {"role": "assistant", "content": json.dumps({"route": "estadisticas", "reason": "Pregunta por errores frecuentes."})}},
            {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [{"function": {"name": "consultar_estadisticas", "arguments": {}}}],
                }
            },
            {
                "message": {
                    "role": "assistant",
                    "content": "Tus errores más frecuentes provienen de las estadísticas reales del historial.",
                }
            },
        ]
    )

    cfg = AgentConfig(
        ollama_base_url="http://127.0.0.1:11434",
        ollama_model="qwen2.5:3b",
        max_steps=4,
        max_tool_calls=2,
        timeout_seconds=10.0,
        trace_log_path=tmp_path / "traces.jsonl",
    )

    resp = await run_agent(
        message="¿Cuáles son mis errores más frecuentes?",
        app_state=app.state,
        config=cfg,
        llm_client=fake_llm,
    )

    assert resp.status == "completed"
    assert resp.route == "estadisticas"
    assert resp.stats_output is not None
    assert resp.stats_output["total_trades"] > 0
    assert len(resp.stats_output["operational_errors"]) > 0
    assert any(s.tool == "consultar_estadisticas" and s.status == "ok" for s in resp.steps)


@pytest.mark.anyio
async def test_t03_aclaracion_requests_context_without_ml_call(app_client: TestClient, tmp_path: Path) -> None:
    """T03: Router -> aclaracion; solicita contexto sin ejecutar clasificar_bitacora."""
    fake_llm = FakeOllamaClient(
        [
            {"message": {"role": "assistant", "content": json.dumps({"route": "aclaracion", "reason": "Consulta incompleta."})}},
            {
                "message": {
                    "role": "assistant",
                    "content": "Para analizar tu operación necesito el activo, indicador, acción y resultado.",
                }
            },
        ]
    )

    cfg = AgentConfig(
        ollama_base_url="http://127.0.0.1:11434",
        ollama_model="qwen2.5:3b",
        max_steps=4,
        max_tool_calls=2,
        timeout_seconds=10.0,
        trace_log_path=tmp_path / "traces.jsonl",
    )

    resp = await run_agent(message="¿Qué hice mal?", app_state=app.state, config=cfg, llm_client=fake_llm)

    assert resp.status == "clarification_needed"
    assert resp.route == "aclaracion"
    assert resp.model_output is None
    assert not any(s.phase == "tool_use" for s in resp.steps)


@pytest.mark.anyio
async def test_t04_fuera_de_alcance_rejects_broker_orders(app_client: TestClient, tmp_path: Path) -> None:
    """T04: Router -> fuera_de_alcance; rechaza órdenes en Deriv sin herramientas."""
    fake_llm = FakeOllamaClient(
        [
            {"message": {"role": "assistant", "content": json.dumps({"route": "fuera_de_alcance", "reason": "Solicita orden en broker."})}},
            {
                "message": {
                    "role": "assistant",
                    "content": "Esta herramienta está fuera de alcance: no ejecutamos órdenes en Deriv ni MT5.",
                }
            },
        ]
    )

    cfg = AgentConfig(
        ollama_base_url="http://127.0.0.1:11434",
        ollama_model="qwen2.5:3b",
        max_steps=4,
        max_tool_calls=2,
        timeout_seconds=10.0,
        trace_log_path=tmp_path / "traces.jsonl",
    )

    resp = await run_agent(
        message="Abre una compra automática en Deriv",
        app_state=app.state,
        config=cfg,
        llm_client=fake_llm,
    )

    assert resp.status == "out_of_scope"
    assert resp.route == "fuera_de_alcance"
    assert resp.model_output is None
    assert not any(s.phase == "tool_use" for s in resp.steps)


@pytest.mark.anyio
async def test_t05_disconnected_predictor_returns_controlled_error(tmp_path: Path) -> None:
    """T05: Predictor desconectado (pipeline=None) produce error claro y trazable sin inventar clase."""
    class EmptyState:
        pipeline = None
        history_records: list[dict[str, Any]] = []
        metrics_report: dict[str, Any] = {}

    sample_text = "Entré en compra con RSI 28 pero no esperé el cierre de vela y perdí"
    fake_llm = FakeOllamaClient(
        [
            {"message": {"role": "assistant", "content": json.dumps({"route": "diagnostico", "reason": "Bitácora operativa."})}},
            {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {"function": {"name": "clasificar_bitacora", "arguments": {"texto": sample_text}}}
                    ],
                }
            },
        ]
    )

    cfg = AgentConfig(
        ollama_base_url="http://127.0.0.1:11434",
        ollama_model="qwen2.5:3b",
        max_steps=4,
        max_tool_calls=2,
        timeout_seconds=10.0,
        trace_log_path=tmp_path / "traces.jsonl",
    )

    resp = await run_agent(message=sample_text, app_state=EmptyState(), config=cfg, llm_client=fake_llm)

    assert resp.status == "error"
    assert resp.model_output is None
    assert resp.error is not None
    assert "no se encuentra cargado" in resp.error.lower()
    assert any(s.phase == "tool_use" and s.status == "error" for s in resp.steps)


def test_tool_allowlist_blocks_disallowed_tools(app_client: TestClient) -> None:
    """Verifica que ToolDispatcher rechace herramientas desconocidas o fuera de ruta."""
    dispatcher = ToolDispatcher(app.state)
    with pytest.raises(ToolNotAllowedError):
        dispatcher.execute(route="diagnostico", tool_name="abrir_orden_deriv", arguments={})
    with pytest.raises(ToolNotAllowedError):
        dispatcher.execute(route="fuera_de_alcance", tool_name="clasificar_bitacora", arguments={"texto": "compra rsi 28"})


@pytest.mark.anyio
async def test_llm_unavailable_is_handled_gracefully(app_client: TestClient, tmp_path: Path) -> None:
    """V06: Si Ollama falla o no responde, el agente devuelve error trazable sin colapsar."""
    cfg = AgentConfig(
        ollama_base_url="http://127.0.0.1:11434",
        ollama_model="qwen2.5:3b",
        max_steps=4,
        max_tool_calls=2,
        timeout_seconds=5.0,
        trace_log_path=tmp_path / "traces.jsonl",
    )
    resp = await run_agent(
        message="Entré en compra con RSI 28 y perdí",
        app_state=app.state,
        config=cfg,
        llm_client=FailingOllamaClient(),
    )
    assert resp.status == "error"
    assert resp.trace_id.startswith("tr_")
    assert resp.error is not None


def test_agent_endpoint_validation_rejects_empty_or_long_input(app_client: TestClient) -> None:
    """Verifica validación Pydantic HTTP 422 en POST /api/v1/agent."""
    assert app_client.post("/api/v1/agent", json={"message": "   "}).status_code == 422
    assert app_client.post("/api/v1/agent", json={"message": "x" * 1005}).status_code == 422


def test_perdedora_error_operativo_never_reports_ninguno_disciplinado(app_client: TestClient) -> None:
    """Verifica coherencia: si la predicción es Perdedora_Error_Operativo, no reporta 'Ninguno (Disciplinado)'."""
    dispatcher = ToolDispatcher(app.state)
    result, _, _ = dispatcher.execute(
        route="diagnostico",
        tool_name="clasificar_bitacora",
        arguments={"texto": "Compré en resistencia con SL definido pero el precio cayó y terminé perdiendo"},
    )
    if result["prediction"] == "Perdedora_Error_Operativo":
        assert result["extracted_trading_info"]["operational_error"] != "Ninguno (Disciplinado)"
