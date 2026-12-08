---
trigger: always_on
description: Reglas permanentes de arquitectura, preservación del primer parcial y alcance del examen para TradingJournal NLP + Agente IA.
---

# Contexto del Proyecto — TradingJournal NLP + Agente IA

1. **Preservación estricta del Primer Parcial:**
   - NO reescribir, reemplazar ni rediseñar `frontend/index.html`, `frontend/styles.css` ni `frontend/app.js` (solo se permite un enlace mínimo de regreso al portal en la cabecera).
   - NO modificar ni reentrenar `models_prod/pipeline_prod.joblib`, `models_prod/pipeline_nb.joblib` ni `models_prod/metrics_report.json`.
   - NO alterar los contratos ni rutas existentes en `api/routes.py` (`/api/v1/health`, `/api/v1/predict`, `/api/v1/stats`, `/api/v1/metrics`).

2. **Separación de las Tres Experiencias:**
   - `/` (`frontend/portal/`): Portada principal 2.5D/3D con dos accesos de igual jerarquía.
   - `/journal/` (`frontend/index.html`): Vista original intacta del primer parcial.
   - `/agente/` (`frontend/agent/`): Vista aislada del proyecto final con CSS/JS independientes.

3. **Integridad del Agente IA (Examen Ing. Kenji):**
   - El LLM local (Ollama con tool calling) debe decidir realmente la ruta (Patrón 7: Router y especialistas) y solicitar herramientas permitidas (Patrón 1: Tool Use). Prohibido simular decisiones del LLM con `if` fijos o inventar resultados de clasificación.
   - La herramienta `clasificar_bitacora(texto)` debe invocar la lógica real del pipeline `pipeline_prod.joblib` sin contaminar `data/processed/journal_history.json` durante consultas de diagnóstico del agente o pruebas automatizadas.
   - Validar entradas, limitar pasos y llamadas a herramientas (`AGENT_MAX_STEPS`, `AGENT_MAX_TOOL_CALLS`, `AGENT_TIMEOUT_SECONDS`), y registrar trazas (`trace_id`, ruta, herramientas, estado, duración, errores).

4. **Límites de Alcance:**
   - Prohibido implementar trading automático, conexión a Deriv/MT5/brokers, cálculo de apalancamiento o predicción de dirección de precios. El dominio es exclusivamente diagnóstico y estadísticas sobre bitácoras de trading en español.
