"""Registro y despachador seguro (allowlist) de herramientas para Patrón 1 (Tool Use)."""

from __future__ import annotations

import json
import time
from typing import Any

from pydantic import ValidationError

from agent.schemas import AgentRoute, ClassifyJournalArgs
from api.services import PipelineNotLoadedError, run_nlp_prediction
from src.models.evaluate import compute_trading_statistics


class ToolExecutionError(RuntimeError):
    """Error controlado durante validación o ejecución de una herramienta."""


class ToolNotAllowedError(ToolExecutionError):
    """La herramienta solicitada no está permitida para la ruta o lista blanca."""


TOOL_DEFINITIONS: dict[str, dict[str, Any]] = {
    "clasificar_bitacora": {
        "type": "function",
        "function": {
            "name": "clasificar_bitacora",
            "description": (
                "Clasifica una bitácora de trading en español usando el modelo NLP y ML original "
                "(LogisticRegression + TF-IDF) sin modificar el historial. Devuelve clase asignada, "
                "probabilidades por clase, entidades técnicas (indicador, acción, mercado, error operativo) "
                "y términos TF-IDF más relevantes."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "texto": {
                        "type": "string",
                        "description": "Texto completo en español de la bitácora de trading a analizar (mínimo 3 palabras).",
                    }
                },
                "required": ["texto"],
            },
        },
    },
    "consultar_estadisticas": {
        "type": "function",
        "function": {
            "name": "consultar_estadisticas",
            "description": (
                "Consulta las estadísticas históricas reales acumuladas en la bitácora: total de operaciones, "
                "winrate global, error fatal principal, ranking de errores operativos frecuentes, rendimiento por "
                "indicador (RSI, MACD, EMA, etc.) y resumen de Deriv Volatility 100."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    "consultar_metricas": {
        "type": "function",
        "function": {
            "name": "consultar_metricas",
            "description": (
                "Consulta las métricas de evaluación oficiales del modelo NLP original (LogisticRegression vs "
                "MultinomialNB, ablación de lematización/bigramas y casos de error documentados)."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
}

ROUTE_TOOL_ALLOWLIST: dict[AgentRoute, tuple[str, ...]] = {
    "diagnostico": ("clasificar_bitacora",),
    "estadisticas": ("consultar_estadisticas", "consultar_metricas"),
    "aclaracion": (),
    "fuera_de_alcance": (),
}


def get_tools_for_route(route: AgentRoute) -> list[dict[str, Any]]:
    names = ROUTE_TOOL_ALLOWLIST.get(route, ())
    return [TOOL_DEFINITIONS[name] for name in names]


class ToolDispatcher:
    """Valida y ejecuta únicamente herramientas permitidas sobre el estado real de la app."""

    def __init__(self, app_state: Any) -> None:
        self._app_state = app_state

    def execute(
        self,
        *,
        route: AgentRoute,
        tool_name: str,
        arguments: dict[str, Any] | str | None,
    ) -> tuple[dict[str, Any], float, str]:
        """
        Ejecuta la herramienta solicitada y retorna:
        (resultado_dict, duracion_ms, resumen_legible).
        """
        allowed = ROUTE_TOOL_ALLOWLIST.get(route, ())
        if tool_name not in TOOL_DEFINITIONS:
            raise ToolNotAllowedError(f"Herramienta desconocida o no autorizada: '{tool_name}'.")
        if tool_name not in allowed:
            raise ToolNotAllowedError(
                f"La herramienta '{tool_name}' no está permitida en la ruta '{route}'."
            )

        parsed_args: dict[str, Any]
        if isinstance(arguments, str):
            try:
                parsed_args = json.loads(arguments) if arguments.strip() else {}
            except json.JSONDecodeError as exc:
                raise ToolExecutionError(f"Argumentos JSON inválidos para '{tool_name}': {exc}") from exc
        elif isinstance(arguments, dict):
            parsed_args = arguments
        elif arguments is None:
            parsed_args = {}
        else:
            raise ToolExecutionError(f"Tipo de argumentos inválido para '{tool_name}'.")

        t0 = time.perf_counter()

        if tool_name == "clasificar_bitacora":
            try:
                validated = ClassifyJournalArgs(**parsed_args)
            except ValidationError as exc:
                raise ToolExecutionError(
                    f"Validación fallida en 'clasificar_bitacora': {exc.errors()[0]['msg']}"
                ) from exc

            pipeline = getattr(self._app_state, "pipeline", None)
            try:
                raw = run_nlp_prediction(pipeline, validated.texto)
            except PipelineNotLoadedError as exc:
                raise ToolExecutionError(str(exc)) from exc

            extracted_info = raw["extracted_trading_info"].model_dump()
            if raw["prediction"] == "Perdedora_Error_Operativo" and extracted_info.get("operational_error") in (
                "Ninguno (Disciplinado)",
                "Ninguno",
                "",
                None,
            ):
                lower_txt = validated.texto.lower()
                if (
                    ("no poner" in lower_txt or "no puse" in lower_txt or "no coloque" in lower_txt or "sin " in lower_txt)
                    and ("sl" in lower_txt.split() or "stop loss" in lower_txt or "stop" in lower_txt.split())
                ):
                    extracted_info["operational_error"] = "Operar sin Stop Loss"
                elif ("compra" in lower_txt or "compre" in lower_txt) and "resistencia" in lower_txt:
                    extracted_info["operational_error"] = "Compra en zona de resistencia"
                elif ("venta" in lower_txt or "vendi" in lower_txt) and "soporte" in lower_txt:
                    extracted_info["operational_error"] = "Venta en zona de soporte"
                elif "contra" in lower_txt and ("tendencia" in lower_txt or "ema" in lower_txt):
                    extracted_info["operational_error"] = "Operar contra tendencia"
                else:
                    extracted_info["operational_error"] = "Error operativo no especificado (detectado por modelo NLP)"

            result = {
                "text": raw["text"],
                "prediction": raw["prediction"],
                "confidence": raw["confidence"],
                "probabilities": raw["probabilities"],
                "extracted_trading_info": extracted_info,
                "top_tfidf_features": [f.model_dump() for f in raw["pipeline_steps"].top_tfidf_features],
                "kept_negations": raw["pipeline_steps"].kept_negations,
                "inference_time_ms": raw["inference_time_ms"],
            }
            dur = (time.perf_counter() - t0) * 1000.0
            summary = (
                f"Clase={result['prediction']} ({round(result['confidence'] * 100, 1)}%), "
                f"Error={result['extracted_trading_info']['operational_error']}"
            )
            return result, dur, summary

        if tool_name == "consultar_estadisticas":
            history = getattr(self._app_state, "history_records", [])
            stats = compute_trading_statistics(history)
            dur = (time.perf_counter() - t0) * 1000.0
            summary = (
                f"Trades={stats.get('total_trades', 0)}, "
                f"Winrate={stats.get('global_winrate', 0)}%, "
                f"TopError={stats.get('top_fatal_error', 'Ninguno')}"
            )
            return stats, dur, summary

        if tool_name == "consultar_metricas":
            metrics = getattr(self._app_state, "metrics_report", None) or {}
            if not metrics:
                raise ToolExecutionError("El reporte de métricas del modelo no está disponible en el servidor.")
            models = metrics.get("models", {})
            compact_models = {}
            for name, m in models.items():
                compact_models[name] = {
                    "role": m.get("role"),
                    "accuracy": m.get("accuracy"),
                    "f1_macro": m.get("f1_macro"),
                    "precision_macro": m.get("precision_macro"),
                    "recall_macro": m.get("recall_macro"),
                    "cv_f1_macro": m.get("cv_f1_macro"),
                }
            result = {
                "production_model": metrics.get("production_model"),
                "baseline_model": metrics.get("baseline_model"),
                "nlp_config": metrics.get("nlp_config", {}),
                "models": compact_models,
                "ablation_experiments": metrics.get("ablation_experiments", {}),
            }
            dur = (time.perf_counter() - t0) * 1000.0
            prod_f1 = compact_models.get("LogisticRegression", {}).get("f1_macro", "N/A")
            summary = f"Prod={result.get('production_model')}, F1_macro={prod_f1}"
            return result, dur, summary

        raise ToolNotAllowedError(f"Herramienta no soportada: {tool_name}")
