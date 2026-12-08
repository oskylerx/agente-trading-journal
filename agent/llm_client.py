"""Cliente HTTP asíncrono para comunicarse con Ollama (/api/chat y /api/tags)."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

import httpx


class LLMError(RuntimeError):
    """Error base al comunicarse con el LLM local."""


class LLMUnavailableError(LLMError):
    """Ollama o el modelo configurado no está disponible."""


class LLMTimeoutError(LLMError):
    """Se agotó el tiempo de espera configurado para el LLM."""


class LLMResponseError(LLMError):
    """El servidor Ollama devolvió una respuesta inválida o malformada."""


def _is_localhost(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return host in ("127.0.0.1", "localhost", "::1")


class OllamaClient:
    """Cliente minimalista y verificable sobre la API REST local de Ollama."""

    def __init__(self, base_url: str, model: str, timeout_seconds: float = 90.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds
        self._trust_env = not _is_localhost(self.base_url)

    async def chat(
        self,
        *,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        response_format: dict[str, Any] | str | None = None,
        temperature: float = 0.1,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature},
        }
        if tools:
            payload["tools"] = tools
        if response_format is not None:
            payload["format"] = response_format

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout_seconds,
                trust_env=self._trust_env,
            ) as client:
                resp = await client.post(f"{self.base_url}/api/chat", json=payload)
        except httpx.TimeoutException as exc:
            raise LLMTimeoutError(
                f"El LLM local ({self.model}) superó el límite de {self.timeout_seconds}s."
            ) from exc
        except httpx.ConnectError as exc:
            raise LLMUnavailableError(
                f"No se pudo conectar con Ollama en {self.base_url}. Verifica que el servicio esté activo."
            ) from exc
        except httpx.HTTPError as exc:
            raise LLMUnavailableError(f"Error de red al contactar Ollama: {exc}") from exc

        if resp.status_code == 404:
            raise LLMUnavailableError(
                f"El modelo '{self.model}' no está descargado en Ollama (HTTP 404). Ejecuta: ollama pull {self.model}"
            )
        if resp.status_code >= 400:
            raise LLMResponseError(
                f"Ollama respondió HTTP {resp.status_code}: {resp.text[:240]}"
            )

        try:
            data = resp.json()
        except ValueError as exc:
            raise LLMResponseError("Respuesta no JSON recibida desde Ollama.") from exc

        if not isinstance(data, dict) or "message" not in data:
            raise LLMResponseError("La respuesta de Ollama no contiene el campo 'message'.")

        return data

    async def check_health(self) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(
                timeout=5.0,
                trust_env=self._trust_env,
            ) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
            if resp.status_code >= 400:
                return {
                    "reachable": False,
                    "models": [],
                    "model_available": False,
                    "error": f"HTTP {resp.status_code}",
                }
            data = resp.json()
            models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
            model_available = any(
                m == self.model or m.split(":")[0] == self.model.split(":")[0] and self.model in m
                for m in models
            ) or (self.model in models)
            return {
                "reachable": True,
                "models": models,
                "model_available": model_available,
                "error": None if model_available else f"Modelo '{self.model}' no encontrado en Ollama.",
            }
        except Exception as exc:
            return {
                "reachable": False,
                "models": [],
                "model_available": False,
                "error": str(exc),
            }
