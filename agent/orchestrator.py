"""Orquestador principal del Agente IA (Patrón 7 Router + Patrón 1 Tool Use)."""

from __future__ import annotations

import json
import time
from typing import Any

from agent.config import AgentConfig
from agent.llm_client import LLMError, OllamaClient
from agent.router import SPECIALIST_PROMPTS, classify_route
from agent.schemas import AgentResponse
from agent.tools import ToolDispatcher, ToolExecutionError, get_tools_for_route
from agent.tracing import TraceRecorder


async def run_agent(
    *,
    message: str,
    app_state: Any,
    config: AgentConfig | None = None,
    llm_client: OllamaClient | None = None,
) -> AgentResponse:
    """
    Ejecuta el flujo agéntico completo:
    1. Patrón 7 (Router): LLM decide ruta entre diagnostico, estadisticas, aclaracion, fuera_de_alcance.
    2. Especialista correspondiente con allowlist estricta de herramientas (Patrón 1: Tool Use).
    3. Validación, límites de pasos/herramientas, trazabilidad y manejo honesto de errores.
    """
    cfg = config or AgentConfig.from_env()
    client = llm_client or OllamaClient(
        base_url=cfg.ollama_base_url,
        model=cfg.ollama_model,
        timeout_seconds=cfg.timeout_seconds,
    )
    recorder = TraceRecorder(log_path=cfg.trace_log_path)

    # ------------------------------------------------------------------
    # FASE 1: Patrón 7 — Router LLM
    # ------------------------------------------------------------------
    try:
        decision, router_ms = await classify_route(client, message)
        recorder.add_step(
            phase="router",
            status="ok",
            duration_ms=router_ms,
            input_summary=message,
            output_summary=f"route={decision.route} | {decision.reason}",
        )
    except LLMError as exc:
        recorder.add_step(
            phase="error",
            status="error",
            duration_ms=recorder.elapsed_ms(),
            input_summary=message,
            error=str(exc),
        )
        recorder.persist(route="aclaracion", status="error", llm_model=cfg.ollama_model, error=str(exc))
        return AgentResponse(
            trace_id=recorder.trace_id,
            status="error",
            route="aclaracion",
            route_reason="No fue posible consultar el Router LLM.",
            answer=(
                "No se pudo procesar la consulta porque el modelo de lenguaje local no respondió "
                f"correctamente: {exc}"
            ),
            steps=recorder.steps,
            total_duration_ms=recorder.elapsed_ms(),
            llm_model=cfg.ollama_model,
            error=str(exc),
        )

    route = decision.route
    specialist_prompt = SPECIALIST_PROMPTS[route]

    # ------------------------------------------------------------------
    # FASE 2A: Rutas sin herramientas (aclaracion / fuera_de_alcance)
    # ------------------------------------------------------------------
    if route in ("aclaracion", "fuera_de_alcance"):
        t0 = time.perf_counter()
        try:
            resp = await client.chat(
                messages=[
                    {"role": "system", "content": specialist_prompt},
                    {"role": "user", "content": message},
                ],
                temperature=0.1,
            )
            answer = ((resp.get("message") or {}).get("content") or "").strip()
            if not answer:
                raise LLMError("El especialista LLM devolvió una respuesta vacía.")
            dur_ms = (time.perf_counter() - t0) * 1000.0
            recorder.add_step(
                phase="specialist",
                status="ok",
                duration_ms=dur_ms,
                input_summary=f"especialista={route}",
                output_summary=answer,
            )
        except LLMError as exc:
            dur_ms = (time.perf_counter() - t0) * 1000.0
            recorder.add_step(
                phase="error",
                status="error",
                duration_ms=dur_ms,
                error=str(exc),
            )
            recorder.persist(route=route, status="error", llm_model=cfg.ollama_model, error=str(exc))
            return AgentResponse(
                trace_id=recorder.trace_id,
                status="error",
                route=route,
                route_reason=decision.reason,
                answer=f"Error al generar la respuesta del especialista '{route}': {exc}",
                steps=recorder.steps,
                total_duration_ms=recorder.elapsed_ms(),
                llm_model=cfg.ollama_model,
                error=str(exc),
            )

        final_status = "clarification_needed" if route == "aclaracion" else "out_of_scope"
        recorder.persist(route=route, status=final_status, llm_model=cfg.ollama_model)
        return AgentResponse(
            trace_id=recorder.trace_id,
            status=final_status,
            route=route,
            route_reason=decision.reason,
            answer=answer,
            steps=recorder.steps,
            total_duration_ms=recorder.elapsed_ms(),
            llm_model=cfg.ollama_model,
        )

    # ------------------------------------------------------------------
    # FASE 2B: Rutas con Patrón 1 (Tool Use real acotado)
    # ------------------------------------------------------------------
    dispatcher = ToolDispatcher(app_state)
    tools = get_tools_for_route(route)
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": specialist_prompt},
        {"role": "user", "content": message},
    ]

    model_output: dict[str, Any] | None = None
    stats_output: dict[str, Any] | None = None
    metrics_output: dict[str, Any] | None = None
    tool_calls_count = 0

    for _ in range(cfg.max_steps):
        t_llm = time.perf_counter()
        try:
            llm_data = await client.chat(
                messages=messages,
                tools=tools,
                temperature=0.1,
            )
        except LLMError as exc:
            recorder.add_step(
                phase="error",
                status="error",
                duration_ms=(time.perf_counter() - t_llm) * 1000.0,
                error=str(exc),
            )
            recorder.persist(route=route, status="error", llm_model=cfg.ollama_model, error=str(exc))
            return AgentResponse(
                trace_id=recorder.trace_id,
                status="error",
                route=route,
                route_reason=decision.reason,
                answer=f"Error al consultar el modelo de lenguaje local: {exc}",
                model_output=model_output,
                stats_output=stats_output,
                metrics_output=metrics_output,
                steps=recorder.steps,
                total_duration_ms=recorder.elapsed_ms(),
                llm_model=cfg.ollama_model,
                error=str(exc),
            )

        assistant_msg = llm_data.get("message") or {}
        tool_calls = assistant_msg.get("tool_calls") or []
        messages.append(assistant_msg)

        if tool_calls:
            for tc in tool_calls:
                if tool_calls_count >= cfg.max_tool_calls:
                    recorder.add_step(
                        phase="tool_use",
                        status="skipped",
                        duration_ms=0.0,
                        tool=str((tc.get("function") or {}).get("name", "unknown")),
                        error=f"Límite AGENT_MAX_TOOL_CALLS ({cfg.max_tool_calls}) alcanzado.",
                    )
                    break

                fn = tc.get("function") or {}
                tool_name = str(fn.get("name") or "")
                raw_args = fn.get("arguments")
                tool_calls_count += 1

                try:
                    tool_result, tool_ms, summary = dispatcher.execute(
                        route=route,
                        tool_name=tool_name,
                        arguments=raw_args,
                    )
                except ToolExecutionError as exc:
                    recorder.add_step(
                        phase="tool_use",
                        status="error",
                        duration_ms=0.0,
                        tool=tool_name or None,
                        input_summary=str(raw_args),
                        error=str(exc),
                    )
                    recorder.persist(route=route, status="error", llm_model=cfg.ollama_model, error=str(exc))
                    return AgentResponse(
                        trace_id=recorder.trace_id,
                        status="error",
                        route=route,
                        route_reason=decision.reason,
                        answer=(
                            f"No se pudo completar la operación solicitada porque falló la herramienta "
                            f"'{tool_name}': {exc}"
                        ),
                        model_output=model_output,
                        stats_output=stats_output,
                        metrics_output=metrics_output,
                        steps=recorder.steps,
                        total_duration_ms=recorder.elapsed_ms(),
                        llm_model=cfg.ollama_model,
                        error=str(exc),
                    )

                if tool_name == "clasificar_bitacora":
                    model_output = tool_result
                elif tool_name == "consultar_estadisticas":
                    stats_output = tool_result
                elif tool_name == "consultar_metricas":
                    metrics_output = tool_result

                recorder.add_step(
                    phase="tool_use",
                    status="ok",
                    duration_ms=tool_ms,
                    tool=tool_name,
                    input_summary=json.dumps(raw_args, ensure_ascii=False) if isinstance(raw_args, dict) else str(raw_args),
                    output_summary=summary,
                )
                messages.append(
                    {
                        "role": "tool",
                        "content": json.dumps(tool_result, ensure_ascii=False),
                    }
                )
            continue

        # Sin más tool_calls: respuesta final generada por el LLM
        answer = (assistant_msg.get("content") or "").strip()
        llm_ms = (time.perf_counter() - t_llm) * 1000.0

        # Regla anti-fabricación: en diagnostico/estadisticas exigimos evidencia real si se respondió sin tool
        if tool_calls_count == 0:
            recorder.add_step(
                phase="specialist",
                status="skipped",
                duration_ms=llm_ms,
                output_summary="El LLM no solicitó herramienta; se requiere aclaración.",
            )
            recorder.persist(route=route, status="clarification_needed", llm_model=cfg.ollama_model)
            return AgentResponse(
                trace_id=recorder.trace_id,
                status="clarification_needed",
                route=route,
                route_reason=decision.reason,
                answer=answer
                or "Necesito que proporciones una bitácora de trading concreta (mínimo 3 palabras) para ejecutar el clasificador NLP.",
                steps=recorder.steps,
                total_duration_ms=recorder.elapsed_ms(),
                llm_model=cfg.ollama_model,
            )

        recorder.add_step(
            phase="synthesis",
            status="ok",
            duration_ms=llm_ms,
            output_summary=answer,
        )
        recorder.persist(route=route, status="completed", llm_model=cfg.ollama_model)
        return AgentResponse(
            trace_id=recorder.trace_id,
            status="completed",
            route=route,
            route_reason=decision.reason,
            answer=answer,
            model_output=model_output,
            stats_output=stats_output,
            metrics_output=metrics_output,
            steps=recorder.steps,
            total_duration_ms=recorder.elapsed_ms(),
            llm_model=cfg.ollama_model,
        )

    # Límite máximo de pasos alcanzado
    limit_err = f"Se alcanzó el límite máximo de {cfg.max_steps} pasos de ejecución del agente."
    recorder.add_step(
        phase="error",
        status="error",
        duration_ms=0.0,
        error=limit_err,
    )
    recorder.persist(route=route, status="error", llm_model=cfg.ollama_model, error=limit_err)
    return AgentResponse(
        trace_id=recorder.trace_id,
        status="error",
        route=route,
        route_reason=decision.reason,
        answer="La ejecución se detuvo por alcanzar el límite máximo de pasos configurado.",
        model_output=model_output,
        stats_output=stats_output,
        metrics_output=metrics_output,
        steps=recorder.steps,
        total_duration_ms=recorder.elapsed_ms(),
        llm_model=cfg.ollama_model,
        error=limit_err,
    )
