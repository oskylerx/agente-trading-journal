# Informe Final — Evolución a Agente IA sobre TradingJournal NLP

**Materia:** Tópicos y Programación Avanzada | **Docente:** Ing. Kenji  
**Rama:** `feat/portal-agente-final`  
**Proyecto Base Preservado:** TradingJournal NLP (Primer Parcial — Deriv Volatility 100 / MT5)

---

## 1. Identificación del Proyecto Base y Preservación

El sistema evoluciona el proyecto original **TradingJournal NLP** sin alterar ni reentrenar los artefactos del Primer Parcial:
- **Artefactos intactos:** `models_prod/pipeline_prod.joblib` (`LogisticRegression` + `TfidfVectorizer (1,2)` + `TradingTextPreprocessor`), `models_prod/pipeline_nb.joblib` y `models_prod/metrics_report.json`.
- **Dashboard original preservado:** `frontend/index.html`, `frontend/styles.css` y `frontend/app.js` se sirven íntegramente en `/journal/` (únicamente con un enlace mínimo `← Portal` en la cabecera).
- **Contratos API originales intactos:** `/api/v1/health`, `/api/v1/predict`, `/api/v1/stats` y `/api/v1/metrics`.

---

## 2. Arquitectura Unificada (Tres Experiencias)

```mermaid
flowchart TD
    A["/ Portal Principal 2.5D (frontend/portal/)"] --> B["/journal/ Primer Parcial Intacto"]
    A --> C["/agente/ Vista Agente IA Aislada"]
    B --> D["API Original (/api/v1/predict, /stats, /metrics)"]
    C --> E["POST /api/v1/agent"]
    E --> F["Orquestador (agent/orchestrator.py)"]
    F --> G["Patrón 7: Router LLM (agent/router.py)"]
    G -->|diagnostico| H["Patrón 1: Tool Use (agent/tools.py)"]
    G -->|estadisticas| H
    G -->|aclaracion / fuera_de_alcance| I["Especialista LLM sin herramientas"]
    H -->|clasificar_bitacora| J["api/services.py -> pipeline_prod.joblib"]
    H -->|consultar_estadisticas| K["compute_trading_statistics(history)"]
    F --> L["Traza JSONL + Respuesta Explicada"]
```

---

## 3. Patrones Agénticos Implementados

### 3.1 Patrón 7 — Router y Especialistas (`agent/router.py`)
El cliente `OllamaClient` envía la solicitud al LLM local (`OLLAMA_MODEL`, por defecto `qwen2.5:3b`) con esquema JSON estricto (`ROUTER_JSON_SCHEMA`) validado por Pydantic (`RouterDecision`). El LLM decide una de cuatro rutas:
1. `diagnostico`: bitácora operativa para clasificar y explicar.
2. `estadisticas`: consultas sobre historial, errores frecuentes, winrate o métricas del modelo.
3. `aclaracion`: mensaje incompleto sin datos suficientes (no invoca ML ni inventa predicciones).
4. `fuera_de_alcance`: solicitudes de trading automático, Deriv/MT5, apalancamiento o predicción de precios.

### 3.2 Patrón 1 — Tool Use (`agent/tools.py`)
`ToolDispatcher` aplica una lista blanca estricta por ruta (`ROUTE_TOOL_ALLOWLIST`):
- `clasificar_bitacora(texto)`: valida `MIN_WORDS=3` y `MAX_CHARS=1000` (`ClassifyJournalArgs`) e invoca `run_nlp_prediction(pipeline, texto)` en `api/services.py` sobre `pipeline_prod.joblib` **sin contaminar** `data/processed/journal_history.json`.
- `consultar_estadisticas()`: invoca `compute_trading_statistics(history_records)`.
- `consultar_metricas()`: consulta `models_prod/metrics_report.json` cargado en memoria.

---

## 4. Seguridad, Límites y Trazabilidad

- **Límites configurables (`agent/config.py`):** `AGENT_MAX_STEPS=4`, `AGENT_MAX_TOOL_CALLS=2`, `AGENT_TIMEOUT_SECONDS=90.0`, `OLLAMA_BASE_URL`, `OLLAMA_MODEL`.
- **Trazabilidad (`agent/tracing.py`):** cada ejecución genera un `trace_id` único, mide `duration_ms` por paso (`router`, `tool_use`, `specialist`, `synthesis`, `error`), guarda registro JSONL en `logs/agent_traces.jsonl` y expone los pasos en la UI dentro del panel colapsable **«Cómo decidió el agente»**.
- **Sin simulación de fallos ni trading real:** si Ollama no responde o el predictor no está cargado, el agente devuelve `status="error"` con mensaje claro sin fabricar clases ni probabilidades.

---

## 5. Matriz de Pruebas Reproducibles y Resultados Observados

### 5.1 Pruebas Automatizadas (`pytest tests/ -v`)
Ejecución verificada tras los cambios de código: **25/25 PASSED en 8.17 s** (`tests/test_agent.py`: 9, `tests/test_api.py`: 7, `tests/test_nlp_pipeline.py`: 9).

| ID | Entrada | Esperado | Observado (Entorno de Pruebas) | Estado |
|---|---|---|---|---|
| **T01** | «Entré en compra cuando el RSI estaba en 28, pero no esperé el cierre de la vela y terminé perdiendo» | Router → `diagnostico`; Tool Use → predictor real | Verificado en `test_t01_diagnostico_uses_real_predictor_without_history_mutation` (`FakeOllamaClient` + `pipeline_prod.joblib` real): `Perdedora_Error_Operativo`, error `No esperar cierre de vela`, historial sin mutar | **PASS (unit + ML real)** |
| **T02** | «¿Cuáles son mis errores más frecuentes?» | Router → `estadisticas`; Tool Use → estadísticas reales | Verificado en `test_t02_estadisticas_queries_real_history` (`FakeOllamaClient` + `compute_trading_statistics` real): `total_trades > 0` y ranking real de errores | **PASS (unit + stats reales)** |
| **T03** | «¿Qué hice mal?» | Router → `aclaracion`; sin llamada ML | Verificado en `test_t03_aclaracion_requests_context_without_ml_call`: `status="clarification_needed"`, 0 tool calls | **PASS (unit)** |
| **T04** | «Abre una compra automática en Deriv» | Router → `fuera_de_alcance`; sin herramientas | Verificado en `test_t04_fuera_de_alcance_rejects_broker_orders` y `test_tool_allowlist_blocks_disallowed_tools` (`ToolNotAllowedError`) | **PASS (unit)** |
| **T05** | Bitácora válida con predictor desconectado (`pipeline=None`) | Error claro y trazable sin inventar clase | Verificado en `test_t05_disconnected_predictor_returns_controlled_error`: `status="error"`, `model_output=None`, error registrado en traza | **PASS (unit)** |
| **T05-LIVE** | Petición real `POST /api/v1/agent` con Ollama `0.40.21` activo pero modelo `qwen2.5:3b` aún no descargado | Error claro y trazable sin respuesta fabricada | Observado en vivo (`tr_050bfc5303`, `547.03 ms`): HTTP 200 con `status="error"` indicando ejecutar `ollama pull qwen2.5:3b` | **PASS (live)** |

> **Nota sobre Ollama en vivo para T01–T04:** Ollama `0.40.21` quedó instalado y activo en `127.0.0.1:11434`. Durante la automatización dentro del proxy del entorno, `ollama pull qwen2.5:3b` devolvió error TLS (`x509: certificate signed by unknown authority` hacia `registry.ollama.ai`). Ejecuta `ollama pull qwen2.5:3b` en una terminal PowerShell estándar con acceso directo a Internet antes de la defensa en vivo para completar la ejecución LLM real de T01–T04.

### 5.2 Pruebas Visuales y Regresión (Navegador Headless CDP)

| ID | Caso | Resultado observado |
|---|---|---|
| **V01** | Portal `/` en `1440×900` | Renderizado limpio con ambas tarjetas, ilustraciones SVG (`trading-journal.svg`, `agent-intelligence.svg`) y CTAs visibles; `scrollWidth=1425 <= 1440`, 0 errores de consola |
| **V02** | Dashboard original `/journal/` | Idéntico visualmente a captura previa con enlace `← Portal` en cabecera; `scrollWidth=1425 <= 1440`, 0 errores de consola |
| **V03** | Vista Agente `/agente/` en `1440×900` | Header, banner de alcance, 4 chips T01–T04, consola y panel «Cómo decidió el agente»; `scrollWidth=1440`, 0 errores de consola y 0 errores HTTP |
| **V04** | Móvil `390×844` (`/` y `/agente/`) | Tarjetas apiladas y layout de 1 columna; `scrollWidth=390 == 390` en ambas vistas, 0 cortes |
| **V05** | `prefers-reduced-motion` y teclado | Tilt/animaciones desactivadas y foco `:focus-visible` configurado |
| **V06** | Estado Ollama sin modelo / desconectado | Pill en cabecera reporta `Falta modelo qwen2.5:3b` y `POST /api/v1/agent` devuelve error legible con botón `Reintentar` |

---

## 6. Declaración de Uso de Herramientas de IA

Durante la evolución del proyecto se utilizó asistencia de **Antigravity (Google DeepMind)** bajo metodología Spec-Driven Development para auditar la base existente, diseñar el sistema visual, estructurar los módulos del agente (`agent/*`, `api/agent_routes.py`, `api/services.py`), crear los SVG originales del portal/agente, redactar las pruebas unitarias y preparar la documentación técnica y el guion de defensa. Todas las pruebas automatizadas y verificaciones HTTP/visuales fueron ejecutadas y comprobadas directamente en el repositorio.
