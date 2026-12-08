"""Utilidades de trazabilidad estructurada para el Agente IA."""

from __future__ import annotations

import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agent.schemas import AgentStepTrace, StepPhase, StepStatus


def summarize_text(text: str | None, limit: int = 160) -> str | None:
    if text is None:
        return None
    compact = " ".join(str(text).split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 3] + "..."


class TraceRecorder:
    """Registra pasos cronometrados y persiste trazas seguras en JSONL."""

    def __init__(self, log_path: Path | None = None) -> None:
        self.trace_id: str = f"tr_{uuid.uuid4().hex[:10]}"
        self._started_at: float = time.perf_counter()
        self._log_path: Path | None = log_path
        self.steps: list[AgentStepTrace] = []

    def add_step(
        self,
        *,
        phase: StepPhase,
        status: StepStatus,
        duration_ms: float,
        tool: str | None = None,
        input_summary: str | None = None,
        output_summary: str | None = None,
        error: str | None = None,
    ) -> AgentStepTrace:
        step = AgentStepTrace(
            step_index=len(self.steps) + 1,
            phase=phase,
            tool=tool,
            input_summary=summarize_text(input_summary),
            output_summary=summarize_text(output_summary),
            status=status,
            duration_ms=round(duration_ms, 2),
            error=summarize_text(error, 220),
        )
        self.steps.append(step)
        return step

    def elapsed_ms(self) -> float:
        return round((time.perf_counter() - self._started_at) * 1000.0, 2)

    def persist(self, *, route: str, status: str, llm_model: str, error: str | None = None) -> None:
        if self._log_path is None:
            return
        record: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "trace_id": self.trace_id,
            "route": route,
            "status": status,
            "llm_model": llm_model,
            "total_duration_ms": self.elapsed_ms(),
            "steps": [s.model_dump() for s in self.steps],
            "error": summarize_text(error, 220),
        }
        try:
            self._log_path.parent.mkdir(parents=True, exist_ok=True)
            with self._log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        except Exception:
            # La escritura de logs nunca debe tumbar la respuesta al usuario
            pass
