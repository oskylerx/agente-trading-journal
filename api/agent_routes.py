"""Rutas FastAPI dedicadas al Agente IA (/api/v1/agent y /api/v1/agent/health)."""

from __future__ import annotations

from fastapi import APIRouter, Request

from agent.config import AgentConfig
from agent.llm_client import OllamaClient
from agent.orchestrator import run_agent
from agent.schemas import AgentHealthResponse, AgentRequest, AgentResponse

agent_router = APIRouter()


@agent_router.get("/agent/health", response_model=AgentHealthResponse, tags=["Agente IA"])
async def get_agent_health(request: Request) -> AgentHealthResponse:
    """Verifica la disponibilidad de Ollama, el modelo configurado y el pipeline NLP original."""
    cfg = AgentConfig.from_env()
    client = OllamaClient(
        base_url=cfg.ollama_base_url,
        model=cfg.ollama_model,
        timeout_seconds=cfg.timeout_seconds,
    )
    ollama_status = await client.check_health()
    pipeline_loaded = getattr(request.app.state, "pipeline", None) is not None
    overall_ok = bool(ollama_status["reachable"] and ollama_status["model_available"] and pipeline_loaded)

    error_msg = ollama_status.get("error")
    if not pipeline_loaded and not error_msg:
        error_msg = "El pipeline NLP original no está cargado en memoria."

    return AgentHealthResponse(
        status="ok" if overall_ok else "degraded",
        ollama_reachable=bool(ollama_status["reachable"]),
        ollama_url=cfg.ollama_base_url,
        configured_model=cfg.ollama_model,
        model_available=bool(ollama_status["model_available"]),
        available_models=list(ollama_status["models"]),
        nlp_pipeline_loaded=pipeline_loaded,
        error=error_msg,
    )


@agent_router.post("/agent", response_model=AgentResponse, tags=["Agente IA"])
async def invoke_trading_agent(request: Request, payload: AgentRequest) -> AgentResponse:
    """Ejecuta el Agente IA (Patrón 7 Router + Patrón 1 Tool Use) sobre TradingJournal NLP."""
    cfg = AgentConfig.from_env()
    return await run_agent(
        message=payload.message,
        app_state=request.app.state,
        config=cfg,
    )
