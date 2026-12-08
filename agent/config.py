"""Configuración parametrizable por variables de entorno para el Agente IA."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class AgentConfig:
    ollama_base_url: str
    ollama_model: str
    max_steps: int
    max_tool_calls: int
    timeout_seconds: float
    trace_log_path: Path

    @classmethod
    def from_env(cls) -> "AgentConfig":
        return cls(
            ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/"),
            ollama_model=os.getenv("OLLAMA_MODEL", "qwen2.5:3b"),
            max_steps=max(1, int(os.getenv("AGENT_MAX_STEPS", "4"))),
            max_tool_calls=max(1, int(os.getenv("AGENT_MAX_TOOL_CALLS", "2"))),
            timeout_seconds=max(5.0, float(os.getenv("AGENT_TIMEOUT_SECONDS", "90.0"))),
            trace_log_path=Path(
                os.getenv("AGENT_TRACE_PATH", str(ROOT_DIR / "logs" / "agent_traces.jsonl"))
            ),
        )
