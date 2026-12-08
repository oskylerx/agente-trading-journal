# Guion de Defensa Individual (≤ 2 Minutos) — TradingJournal NLP + Agente IA

**Objetivo:** Demostrar en máximo **2 minutos** la preservación del primer parcial, el portal unificado, los 2 patrones agénticos (**Patrón 7: Router** y **Patrón 1: Tool Use**) y el uso real del predictor NLP original.

---

## Preparación previa (antes del cronómetro)
1. Confirmar que Ollama tiene descargado el modelo (`ollama list` → `qwen2.5:3b`).
2. Levantar la aplicación unificada:
   ```powershell
   python -m uvicorn api.main:app --port 8000
   ```
3. Abrir `http://localhost:8000/` en el navegador.

---

## Cronograma Minuto a Minuto

### 0:00 – 0:25 | Portada y Preservación del Primer Parcial
- **En pantalla:** Portal principal `http://localhost:8000/`.
- **Qué decir:**
  > «Evolucioné TradingJournal NLP hacia una arquitectura con tres experiencias aisladas servidas desde FastAPI. A la izquierda conservo íntegro el dashboard del Primer Parcial (`/journal/`) con el mismo pipeline serializado `LogisticRegression + TF-IDF` sin modificarlo. A la derecha está la vista del Proyecto Final (`/agente/`), donde un LLM local usa ese clasificador como herramienta.»
- *(Clic rápido en **Abrir primer parcial** o mostrar `/journal/` brevemente y volver con **← Portal**).*

### 0:25 – 1:10 | Demostración Agéntica en Vivo (T01 y T02)
- **En pantalla:** Vista `http://localhost:8000/agente/`.
- **Acción 1 (T01):** Clic en el chip **`T01 Diagnóstico RSI 28`** y enviar.
  > «Aquí opera el **Patrón 7 (Router)**: el LLM local clasifica la intención como `diagnostico`. Luego aplica el **Patrón 1 (Tool Use)**: invoca la herramienta permitida `clasificar_bitacora`, que llama al predictor real `pipeline_prod.joblib` sin contaminar `journal_history.json`, y redacta la explicación basada en la salida real (`Perdedora_Error_Operativo` y error `No esperar cierre de vela`).»
  - Señalar en el panel derecho **«Cómo decidió el agente»** el `trace_id`, ruta y paso `tool_use: clasificar_bitacora`.
- **Acción 2 (T02):** Clic en **`T02 Errores frecuentes`** y enviar.
  > «En esta segunda consulta el Router cambia de especialista a `estadisticas` y llama a `consultar_estadisticas` para responder con el winrate y los errores reales del historial.»

### 1:10 – 1:35 | Límites, Seguridad y Alcance (T03 / T04)
- **Acción 3 (T04):** Clic en **`T04 Fuera de alcance`** («Abre una compra automática en Deriv») y enviar.
  > «Si se pide ejecutar órdenes en Deriv o predecir precios, el Router enruta a `fuera_de_alcance`, no habilita herramientas y rechaza la solicitud. También validamos entradas con Pydantic, limitamos pasos (`AGENT_MAX_STEPS=4`, `AGENT_MAX_TOOL_CALLS=2`) y guardamos trazas en `logs/agent_traces.jsonl`.»

### 1:35 – 2:00 | Preguntas Rápidas del Docente (Respuestas Clave)
- **¿Dónde decide el LLM y no un `if` fijo?** En `agent/router.py` (`classify_route` con esquema JSON) y en `agent/orchestrator.py` (el LLM pide `tool_calls`).
- **¿Cómo garantizan no contaminar estadísticas?** `api/services.py` (`run_nlp_prediction`) separa la inferencia pura del guardado en disco de `POST /api/v1/predict`.
- **¿Qué pasa si falla el modelo o Ollama?** Devuelve `status="error"` trazable sin inventar probabilidades (`T05` y `V06`).
