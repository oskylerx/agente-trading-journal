"""Esquemas Pydantic v2 para peticiones, rutas, herramientas y trazabilidad del Agente IA."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field, field_validator

from api.schemas import MAX_CHARS, MIN_WORDS

AgentRoute = Literal["diagnostico", "estadisticas", "aclaracion", "fuera_de_alcance"]
AgentStatus = Literal["completed", "clarification_needed", "out_of_scope", "error"]
StepPhase = Literal["router", "tool_use", "specialist", "synthesis", "error"]
StepStatus = Literal["ok", "error", "skipped"]


class AgentRequest(BaseModel):
    """Solicitud enviada desde la vista web del Agente IA o API."""

    message: str = Field(
        ...,
        description="Bitácora de trading o consulta estadística en español.",
        examples=[
            "Entré en compra con RSI 28, pero no esperé el cierre de vela y perdí"
        ],
    )

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        if not isinstance(value, str):
            raise ValueError("El mensaje debe ser una cadena de texto.")
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("El mensaje no puede estar vacío.")
        if len(cleaned) > MAX_CHARS:
            raise ValueError(
                f"El mensaje no debe exceder los {MAX_CHARS} caracteres (actual: {len(cleaned)})."
            )
        return cleaned


class ClassifyJournalArgs(BaseModel):
    """Argumentos validados para la herramienta clasificar_bitacora."""

    texto: str = Field(..., description="Texto de bitácora de trading en español.")

    @field_validator("texto")
    @classmethod
    def validate_texto(cls, value: str) -> str:
        cleaned = value.strip() if isinstance(value, str) else ""
        if not cleaned:
            raise ValueError("La bitácora no puede estar vacía.")
        if len(cleaned) > MAX_CHARS:
            raise ValueError(f"La bitácora excede {MAX_CHARS} caracteres.")
        words = cleaned.split()
        if len(words) < MIN_WORDS:
            raise ValueError(
                f"La bitácora debe tener al menos {MIN_WORDS} palabras para clasificarla (recibidas: {len(words)})."
            )
        return cleaned


class RouterDecision(BaseModel):
    """Decisión estructurada producida por el LLM en el Patrón 7 (Router)."""

    route: AgentRoute
    reason: str = Field(default="", max_length=300)


class AgentStepTrace(BaseModel):
    """Paso individual registrado en la traza «Cómo decidió el agente»."""

    step_index: int
    phase: StepPhase
    tool: str | None = None
    input_summary: str | None = None
    output_summary: str | None = None
    status: StepStatus
    duration_ms: float
    error: str | None = None


class AgentResponse(BaseModel):
    """Respuesta completa del endpoint POST /api/v1/agent."""

    trace_id: str
    status: AgentStatus
    route: AgentRoute
    route_reason: str = ""
    answer: str
    model_output: dict[str, Any] | None = None
    stats_output: dict[str, Any] | None = None
    metrics_output: dict[str, Any] | None = None
    steps: list[AgentStepTrace] = Field(default_factory=list)
    total_duration_ms: float = 0.0
    llm_model: str = ""
    error: str | None = None


class AgentHealthResponse(BaseModel):
    """Estado de disponibilidad del Agente IA, Ollama y predictor NLP."""

    status: Literal["ok", "degraded"]
    ollama_reachable: bool
    ollama_url: str
    configured_model: str
    model_available: bool
    available_models: list[str] = Field(default_factory=list)
    nlp_pipeline_loaded: bool
    error: str | None = None
