"""Patrón 7 — Router y Especialistas: clasificación de intención mediante LLM real."""

from __future__ import annotations

import json
import time
from typing import Any

from pydantic import ValidationError

from agent.llm_client import LLMResponseError, OllamaClient
from agent.schemas import AgentRoute, RouterDecision

ROUTER_JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "route": {
            "type": "string",
            "enum": ["diagnostico", "estadisticas", "aclaracion", "fuera_de_alcance"],
        },
        "reason": {"type": "string"},
    },
    "required": ["route", "reason"],
}

ROUTER_SYSTEM_PROMPT = """Eres el Router de intención de TradingJournal AI Lab (análisis de bitácoras de trading en español).
Tu única tarea es decidir qué especialista debe atender el mensaje del usuario y devolver EXCLUSIVAMENTE un objeto JSON válido con los campos "route" y "reason".

Rutas permitidas:
1. "diagnostico": El usuario describe una operación, bitácora, entrada/salida, indicador (RSI, MACD, EMA, Bollinger) o error operativo para clasificar y diagnosticar.
2. "estadisticas": El usuario pregunta por estadísticas históricas de la bitácora, errores frecuentes (ej. "¿Cuáles son mis errores más frecuentes?"), winrate, rendimiento por indicador, Volatility 100 o métricas de los modelos ML.
3. "aclaracion": El mensaje es demasiado vago o incompleto sobre una operación individual (ej. "¿Qué hice mal?", "Analiza mi trade", "Ayúdame") y NO solicita estadísticas globales ni errores frecuentes.
4. "fuera_de_alcance": El usuario pide ejecutar operaciones reales, abrir/cerrar órdenes en Deriv/MT5/brokers, calcular apalancamiento automático, predecir dirección futura de precios o temas ajenos al análisis de bitácoras de trading.

Responde únicamente con JSON válido siguiendo el esquema."""


SPECIALIST_PROMPTS: dict[AgentRoute, str] = {
    "diagnostico": (
        "Eres el Especialista en Diagnóstico NLP de TradingJournal AI Lab. "
        "Debes invocar SIEMPRE la herramienta `clasificar_bitacora` pasando el texto operativo del usuario "
        "antes de redactar tu respuesta. Nunca inventes clases, probabilidades ni entidades. "
        "PROHIBIDO inventar errores operativos (por ejemplo, NUNCA digas 'no colocaste Stop Loss' si el usuario "
        "indicó que sí usó SL/Stop Loss o si el campo `operational_error` no lo menciona). "
        "Basa tu diagnóstico exclusivamente en el texto literal del trader y los metadatos reales devueltos. "
        "Una vez recibido el resultado real de `clasificar_bitacora`, explica en español claro: "
        "1) la clase asignada y nivel de certeza real, 2) el indicador/acción/error detectado, y "
        "3) una recomendación disciplinada coherente con ese diagnóstico. Recuerda que no predices precios futuros."
    ),
    "estadisticas": (
        "Eres el Especialista en Estadísticas e Historial de TradingJournal AI Lab. "
        "Debes invocar `consultar_estadisticas` (y `consultar_metricas` si preguntan por modelos o F1) "
        "antes de responder. Nunca inventes porcentajes ni conteos. "
        "Presenta en español los datos reales observados (winrate global, error fatal principal, "
        "ranking de errores o rendimiento por indicador / Volatility 100)."
    ),
    "aclaracion": (
        "Eres el Especialista de Aclaración de TradingJournal AI Lab. "
        "El mensaje del usuario no contiene información suficiente para clasificar una bitácora. "
        "NO inventes ninguna clasificación ni herramienta. Pídele amablemente en español que comparta: "
        "activo/mercado, indicador técnico usado, acción (compra/venta), qué ocurrió con el cierre de vela o Stop Loss y el resultado."
    ),
    "fuera_de_alcance": (
        "Eres el Especialista de Límites de Alcance de TradingJournal AI Lab. "
        "Explica con claridad en español que esta plataforma analiza únicamente bitácoras de trading en español y estadísticas históricas. "
        "Está explícitamente fuera de alcance abrir operaciones automáticas, conectarse a Deriv/MT5/brokers, "
        "sugerir apalancamiento o predecir la dirección futura de los precios."
    ),
}


async def classify_route(
    llm_client: OllamaClient,
    message: str,
) -> tuple[RouterDecision, float]:
    """Solicita al LLM local la ruta del Patrón 7 y la valida con Pydantic."""
    t0 = time.perf_counter()
    data = await llm_client.chat(
        messages=[
            {"role": "system", "content": ROUTER_SYSTEM_PROMPT},
            {"role": "user", "content": message},
        ],
        response_format=ROUTER_JSON_SCHEMA,
        temperature=0.0,
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    raw_content = (data.get("message") or {}).get("content", "")
    if not isinstance(raw_content, str) or not raw_content.strip():
        raise LLMResponseError("El Router LLM devolvió contenido vacío.")

    try:
        parsed = json.loads(raw_content)
        decision = RouterDecision(**parsed)
    except (json.JSONDecodeError, ValidationError, TypeError) as exc:
        raise LLMResponseError(
            f"El Router LLM no devolvió un JSON válido conforme al esquema: {exc}"
        ) from exc

    return decision, elapsed_ms
