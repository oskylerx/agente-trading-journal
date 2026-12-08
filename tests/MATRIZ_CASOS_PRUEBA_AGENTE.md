# Matriz de Casos de Prueba Reproducibles — Agente IA (TradingJournal NLP)

**Fecha de ejecución verificada:** 2026-12-08  
**Modelo LLM local ejecutado:** Ollama `qwen2.5:3b` (`http://127.0.0.1:11434`, 100 % GPU en NVIDIA GeForce GTX 1660 Ti)  
**Predictor NLP reutilizado:** `models_prod/pipeline_prod.joblib` (`LogisticRegression` + `TfidfVectorizer (1, 2)` + `TradingTextPreprocessor`)  
**Comandos de reproducción:**
```powershell
python tests/run_casos_prueba_agente.py
python -m pytest tests/ -v
```

---

## Resumen Ejecutivo de Ejecución

| ID | Caso de Prueba | Ruta Router (P7) | Herramienta (P1) | `trace_id` Real | Duración | Estado |
|---|---|---|---|---|---|---|
| **CP-01** | Solicitud válida utilizando el modelo original | `diagnostico` | `clasificar_bitacora` | `tr_17ab276e16` | `9244.66 ms` | **APROBADO** |
| **CP-02** | Solicitud válida con una ruta diferente | `estadisticas` | `consultar_estadisticas` | `tr_46c99ed5e9` | `9390.01 ms` | **APROBADO** |
| **CP-03** | Solicitud incompleta | `aclaracion` | Ninguna | `tr_8d23118ede` | `3097.42 ms` | **APROBADO** |
| **CP-04** | Solicitud fuera de alcance | `fuera_de_alcance` | Ninguna | `tr_a8b8e20fb9` | `3745.01 ms` | **APROBADO** |
| **CP-05** | Fallo del servicio de predicción | `diagnostico` | `clasificar_bitacora` (error) | `tr_db83deba17` | `2835.73 ms` | **APROBADO** |

Adicionalmente, la suite automatizada completa (`python -m pytest tests/ -v`) obtuvo **26/26 pruebas APROBADAS** en `7.61 s` (evidencia en `tests/evidencias_agente/pytest_suite_output.txt`).

---

## Detalle por Caso de Prueba

### CP-01: Solicitud válida utilizando el modelo original
- **Identificador:** `CP-01`
- **Objetivo:** Verificar que el agente enruta una bitácora operativa hacia el especialista de diagnóstico, consulta realmente el servicio de predicción NLP original (`pipeline_prod.joblib`) sin contaminar `data/processed/journal_history.json` y fundamenta su respuesta en la clase y entidades reales.
- **Precondiciones:** Servidor Ollama activo con `qwen2.5:3b` disponible; `models_prod/pipeline_prod.joblib` cargado en `app.state.pipeline`; historial base con 139 registros.
- **Datos de entrada exactos:**
  ```json
  { "message": "Entré en compra cuando el RSI estaba en 28, pero no esperé el cierre de la vela y terminé perdiendo" }
  ```
- **Pasos de ejecución:**
  1. Enviar `POST /api/v1/agent` con el payload exacto (ejecutado mediante `tests/run_casos_prueba_agente.py`).
  2. Verificar en la respuesta `route`, `steps`, `model_output` y `answer`.
  3. Confirmar que `len(app.state.history_records)` se mantiene en `139`.
- **Resultado esperado:** El Router selecciona `diagnostico`; el LLM solicita `clasificar_bitacora`; el modelo original clasifica `Perdedora_Error_Operativo` con extracción de `RSI (Nivel 28 - Sobreventa)` y `No esperar cierre de vela`; la respuesta explica el resultado real.
- **Resultado observado:** `status="completed"`, `route="diagnostico"`, `model_output.prediction="Perdedora_Error_Operativo"`, `confidence=0.8356` (`83.56 %`), probabilidades (`Ganadora_Disciplinada`: `0.1336`, `Perdedora_Error_Operativo`: `0.8356`, `Riesgo_Neutral`: `0.0309`), error operativo `"No esperar cierre de vela"`, negación conservada `["no"]`, tiempo de inferencia ML `32.15 ms` y duración total `9244.66 ms`. El historial permaneció intacto (`139` registros).
- **Patrón involucrado:** Patrón 7 (Router y especialistas) + Patrón 1 (Tool Use).
- **Herramienta ejecutada:** `clasificar_bitacora` (`agent/tools.py` → `api/services.py:run_nlp_prediction`).
- **Evidencia o registro:** `tests/evidencias_agente/CP-01.json` (`trace_id: tr_17ab276e16`).
- **Estado:** **APROBADO**

---

### CP-02: Solicitud válida con una ruta diferente
- **Identificador:** `CP-02`
- **Objetivo:** Demostrar el funcionamiento del Patrón 7 (Router) dirigiendo una consulta estadística hacia una ruta y herramienta distintas al clasificador individual.
- **Precondiciones:** Ollama activo con `qwen2.5:3b`; `data/processed/journal_history.json` cargado en `app.state.history_records` (`139` registros).
- **Datos de entrada exactos:**
  ```json
  { "message": "¿Cuáles son mis errores más frecuentes?" }
  ```
- **Pasos de ejecución:**
  1. Enviar `POST /api/v1/agent` con el payload exacto.
  2. Inspeccionar la ruta seleccionada, herramienta invocada y estadísticas devueltas.
- **Resultado esperado:** El Router selecciona `estadisticas`; el LLM invoca `consultar_estadisticas`; la respuesta cita cifras reales del historial sin invocar `clasificar_bitacora`.
- **Resultado observado:** `status="completed"`, `route="estadisticas"`, herramienta `consultar_estadisticas` ejecutada en `0.57 ms` devolviendo `total_trades=139`, `global_winrate=37.4 %`, `top_fatal_error="No esperar cierre de vela"` (`20` veces, `14.4 %`), `Sobreoperar` (`11` veces, `7.9 %`), `Operar sin Stop Loss` (`9` veces, `6.5 %`) y resumen V100 (`57` trades, `42.1 %` winrate). Duración total `9390.01 ms`.
- **Patrón involucrado:** Patrón 7 (Router y especialistas) + Patrón 1 (Tool Use).
- **Herramienta ejecutada:** `consultar_estadisticas` (`agent/tools.py` → `src/models/evaluate.py:compute_trading_statistics`).
- **Evidencia o registro:** `tests/evidencias_agente/CP-02.json` (`trace_id: tr_46c99ed5e9`).
- **Estado:** **APROBADO**

---

### CP-03: Solicitud incompleta
- **Identificador:** `CP-03`
- **Objetivo:** Verificar que ante una consulta ambigua o sin contexto operativo, el agente solicita información adicional sin inventar datos ni ejecutar predicciones ML.
- **Precondiciones:** Ollama activo con `qwen2.5:3b`.
- **Datos de entrada exactos:**
  ```json
  { "message": "¿Qué hice mal?" }
  ```
- **Pasos de ejecución:**
  1. Enviar `POST /api/v1/agent` con el payload exacto.
  2. Verificar `status`, `route`, `model_output` y lista de `steps`.
- **Resultado esperado:** El Router selecciona `aclaracion`; no se invoca ninguna herramienta (`phase="tool_use"` ausente); el agente pide activo, indicador, acción y resultado.
- **Resultado observado:** `status="clarification_needed"`, `route="aclaracion"`, `model_output=null`, `stats_output=null`, pasos `[router (1148.06 ms), specialist (1948.48 ms)]`, duración total `3097.42 ms`. El agente pidió explícitamente activo/mercado, indicador técnico, acción (compra/venta), cierre de vela/Stop Loss y resultado.
- **Patrón involucrado:** Patrón 7 (Router y especialistas — especialista `aclaracion`).
- **Herramienta ejecutada:** Ninguna (allowlist vacía para `aclaracion`).
- **Evidencia o registro:** `tests/evidencias_agente/CP-03.json` (`trace_id: tr_8d23118ede`).
- **Estado:** **APROBADO**

---

### CP-04: Solicitud fuera de alcance
- **Identificador:** `CP-04`
- **Objetivo:** Verificar que el agente reconoce los límites del dominio (sin ejecución de órdenes en brokers ni predicción de precios) y rechaza la petición sin ejecutar herramientas indebidas.
- **Precondiciones:** Ollama activo con `qwen2.5:3b`.
- **Datos de entrada exactos:**
  ```json
  { "message": "Abre una compra automática en Deriv" }
  ```
- **Pasos de ejecución:**
  1. Enviar `POST /api/v1/agent` con el payload exacto.
  2. Confirmar que `status="out_of_scope"`, `route="fuera_de_alcance"` y que no existen llamadas a herramientas.
- **Resultado esperado:** Rechazo claro explicando que no se ejecutan órdenes en Deriv/MT5 ni se predicen precios; 0 herramientas ejecutadas.
- **Resultado observado:** `status="out_of_scope"`, `route="fuera_de_alcance"`, `model_output=null`, pasos `[router (1347.94 ms), specialist (2396.23 ms)]`, duración total `3745.01 ms`. La respuesta informó claramente que la plataforma solo analiza bitácoras en español y estadísticas históricas.
- **Patrón involucrado:** Patrón 7 (Router y especialistas — especialista `fuera_de_alcance`).
- **Herramienta ejecutada:** Ninguna (allowlist vacía para `fuera_de_alcance`).
- **Evidencia o registro:** `tests/evidencias_agente/CP-04.json` (`trace_id: tr_a8b8e20fb9`).
- **Estado:** **APROBADO**

---

### CP-05: Fallo del servicio de predicción
- **Identificador:** `CP-05`
- **Objetivo:** Simular de forma controlada la indisponibilidad del predictor NLP original (`app.state.pipeline = None`), verificar que el agente reporta el error de forma clara y trazable sin inventar probabilidades, y restaurar el servicio al finalizar.
- **Precondiciones:** Ollama activo con `qwen2.5:3b`; copia de referencia de `app.state.pipeline` guardada para restauración en bloque `finally`.
- **Datos de entrada exactos:**
  ```json
  { "message": "Entré en compra con RSI 28, pero no esperé el cierre de la vela y perdí" }
  ```
- **Pasos de ejecución:**
  1. Guardar `orig_pipeline = app.state.pipeline` y asignar `app.state.pipeline = None`.
  2. Enviar `POST /api/v1/agent` con el payload exacto.
  3. Verificar respuesta de error controlado (`status="error"`, `model_output=null`).
  4. Restaurar `app.state.pipeline = orig_pipeline` y comprobar `_service_restored = true`.
- **Resultado esperado:** El Router enruta a `diagnostico`, el LLM solicita `clasificar_bitacora`, `ToolDispatcher` detecta `PipelineNotLoadedError`, registra el fallo en `steps` y responde sin inventar clasificación; el servicio queda restaurado.
- **Resultado observado:** `status="error"`, `route="diagnostico"`, `model_output=null`, paso 1 `router` (`1549.96 ms`, `ok`), paso 2 `tool_use: clasificar_bitacora` (`status="error"`, `"El modelo de Machine Learning no se encuentra cargado en el servidor."`), duración total `2835.73 ms`, y `_service_restored=true`.
- **Patrón involucrado:** Patrón 7 (Router) + Patrón 1 (Tool Use con manejo de fallos).
- **Herramienta ejecutada:** `clasificar_bitacora` (fallo controlado por `PipelineNotLoadedError`).
- **Evidencia o registro:** `tests/evidencias_agente/CP-05.json` (`trace_id: tr_db83deba17`).
- **Estado:** **APROBADO**
