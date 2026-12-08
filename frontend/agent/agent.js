/**
 * Vista Agente IA — TradingJournal AI Lab
 * Conecta con GET /api/v1/agent/health, GET /api/v1/health y POST /api/v1/agent.
 */
(() => {
  let lastSubmittedMessage = "";

  function apiBase() {
    if (window.location.port === "8000" || window.location.port === "") {
      return "/api/v1";
    }
    return "http://localhost:8000/api/v1";
  }

  function escapeHtml(text) {
    if (text === null || text === undefined) return "";
    return String(text)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  async function refreshHealth() {
    const llmDot = document.getElementById("llmStatusDot");
    const llmText = document.getElementById("llmStatusText");
    const nlpDot = document.getElementById("nlpStatusDot");
    const nlpText = document.getElementById("nlpStatusText");

    try {
      const res = await fetch(`${apiBase()}/agent/health`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();

      if (data.ollama_reachable && data.model_available) {
        llmDot.className = "status-dot online";
        llmText.textContent = `LLM activo (${data.configured_model})`;
      } else if (data.ollama_reachable) {
        llmDot.className = "status-dot offline";
        llmText.textContent = `Falta modelo ${data.configured_model}`;
      } else {
        llmDot.className = "status-dot offline";
        llmText.textContent = "Ollama desconectado";
      }

      if (data.nlp_pipeline_loaded) {
        nlpDot.className = "status-dot online";
        nlpText.textContent = "Predictor NLP listo";
      } else {
        nlpDot.className = "status-dot offline";
        nlpText.textContent = "Predictor NLP no cargado";
      }
    } catch (_err) {
      llmDot.className = "status-dot offline";
      llmText.textContent = "Backend sin conexión";
      nlpDot.className = "status-dot offline";
      nlpText.textContent = "Predictor sin conexión";
    }
  }

  function showError(message) {
    const box = document.getElementById("agentErrorBox");
    const text = document.getElementById("agentErrorText");
    text.textContent = message;
    box.classList.remove("hidden");
  }

  function hideError() {
    document.getElementById("agentErrorBox").classList.add("hidden");
  }

  function appendUserMessage(message) {
    const feed = document.getElementById("messagesFeed");
    const card = document.createElement("article");
    card.className = "msg-card msg-user";
    card.innerHTML = `
      <div class="msg-meta">
        <span class="msg-role">Trader</span>
        <span class="msg-note">Consulta enviada</span>
      </div>
      <p class="msg-text">${escapeHtml(message)}</p>
    `;
    feed.appendChild(card);
    feed.scrollTop = feed.scrollHeight;
  }

  function buildModelOutputHtml(modelOut) {
    if (!modelOut) return "";
    const pred = modelOut.prediction || "N/D";
    let cls = "neutral";
    let iconLabel = "⚖️ Riesgo Neutral";
    if (pred === "Ganadora_Disciplinada") {
      cls = "win";
      iconLabel = "✅ Ganadora Disciplinada";
    } else if (pred === "Perdedora_Error_Operativo") {
      cls = "loss";
      iconLabel = "❌ Perdedora por Error Operativo";
    }

    const confPct = Math.round((modelOut.confidence || 0) * 100);
    const probs = modelOut.probabilities || {};
    const ent = modelOut.extracted_trading_info || {};

    const probRows = Object.entries(probs)
      .map(([name, val]) => {
        const pct = Math.round(Number(val) * 100);
        return `
          <div class="prob-row">
            <span>${escapeHtml(name)}</span>
            <div class="prob-track"><div class="prob-fill" style="width:${pct}%"></div></div>
            <strong>${pct}%</strong>
          </div>
        `;
      })
      .join("");

    return `
      <div class="tool-result-box">
        <div class="tool-result-head">
          <span class="diag-label ${cls}">${iconLabel}</span>
          <span class="msg-note">Certeza real: <strong>${confPct}%</strong></span>
        </div>
        <div class="prob-list">${probRows}</div>
        <div class="entities-grid">
          <div class="entity-kv"><span>Indicador</span><strong>${escapeHtml(ent.indicator || "--")}</strong></div>
          <div class="entity-kv"><span>Acción</span><strong>${escapeHtml(ent.action || "--")}</strong></div>
          <div class="entity-kv"><span>Mercado</span><strong>${escapeHtml(ent.market || "--")}</strong></div>
          <div class="entity-kv"><span>Error operativo</span><strong>${escapeHtml(ent.operational_error || "Ninguno")}</strong></div>
        </div>
      </div>
    `;
  }

  function buildStatsOutputHtml(statsOut) {
    if (!statsOut) return "";
    const v100 = statsOut.volatility_100_summary || {};
    const topErrs = (statsOut.operational_errors || [])
      .slice(0, 3)
      .map((e) => `${escapeHtml(e.error)} (${e.count} • ${e.percentage}%)`)
      .join(" | ");

    return `
      <div class="tool-result-box">
        <div class="tool-result-head">
          <span class="diag-label neutral">📊 Estadísticas Reales de Bitácora</span>
          <span class="msg-note">Total trades: <strong>${statsOut.total_trades || 0}</strong></span>
        </div>
        <div class="entities-grid">
          <div class="entity-kv"><span>Winrate Global</span><strong>${statsOut.global_winrate || 0}%</strong></div>
          <div class="entity-kv"><span>Error Fatal #1</span><strong>${escapeHtml(statsOut.top_fatal_error || "--")}</strong></div>
          <div class="entity-kv"><span>Winrate V100</span><strong>${v100.winrate || 0}% (${v100.total_trades || 0} trades)</strong></div>
          <div class="entity-kv"><span>Top errores</span><strong>${topErrs || "Sin datos"}</strong></div>
        </div>
      </div>
    `;
  }

  function appendAgentMessage(data) {
    const feed = document.getElementById("messagesFeed");
    const card = document.createElement("article");
    card.className = "msg-card msg-agent";
    const statusLabel = {
      completed: "Completado",
      clarification_needed: "Aclaración solicitada",
      out_of_scope: "Fuera de alcance",
      error: "Error controlado",
    }[data.status] || data.status;

    card.innerHTML = `
      <div class="msg-meta">
        <span class="msg-role">Agente IA (${escapeHtml(data.route)})</span>
        <span class="msg-note">${escapeHtml(statusLabel)} • ${escapeHtml(data.trace_id)}</span>
      </div>
      <p class="msg-text">${escapeHtml(data.answer)}</p>
      ${buildModelOutputHtml(data.model_output)}
      ${buildStatsOutputHtml(data.stats_output)}
    `;
    feed.appendChild(card);
    feed.scrollTop = feed.scrollHeight;
  }

  function renderTrace(data) {
    document.getElementById("traceIdVal").textContent = data.trace_id || "—";
    const statusEl = document.getElementById("traceStatusVal");
    statusEl.textContent = data.status || "—";
    statusEl.className = `stat-badge ${data.status || ""}`;

    document.getElementById("traceRouteVal").textContent = data.route || "—";
    document.getElementById("traceDurationVal").textContent = `${data.total_duration_ms ?? 0} ms`;
    document.getElementById("traceReasonVal").textContent = data.route_reason || "Sin justificación adicional.";

    const list = document.getElementById("traceStepsList");
    list.innerHTML = "";
    const steps = data.steps || [];
    if (steps.length === 0) {
      list.innerHTML = `<li class="steps-empty">No se registraron pasos en esta ejecución.</li>`;
      return;
    }

    steps.forEach((step) => {
      const li = document.createElement("li");
      li.className = `step-item ${step.status || "ok"}`;
      const title = step.tool ? `${step.phase}: ${step.tool}` : step.phase;
      const detail = step.error || step.output_summary || step.input_summary || "";
      li.innerHTML = `
        <div class="step-top">
          <span class="step-phase">#${step.step_index} ${escapeHtml(title)} [${escapeHtml(step.status)}]</span>
          <span class="step-dur">${step.duration_ms} ms</span>
        </div>
        <div class="step-detail">${escapeHtml(detail)}</div>
      `;
      list.appendChild(li);
    });
  }

  async function submitToAgent(message) {
    const trimmed = (message || "").trim();
    if (!trimmed) {
      showError("Escribe una bitácora o consulta antes de enviar.");
      return;
    }
    if (trimmed.length > 1000) {
      showError("El mensaje supera el máximo permitido de 1,000 caracteres.");
      return;
    }

    hideError();
    lastSubmittedMessage = trimmed;
    appendUserMessage(trimmed);

    const btn = document.getElementById("btnSendAgent");
    const loading = document.getElementById("agentLoadingBadge");
    btn.disabled = true;
    loading.classList.remove("hidden");

    try {
      const res = await fetch(`${apiBase()}/agent`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: trimmed }),
      });

      const data = await res.json();
      if (!res.ok) {
        const msg = Array.isArray(data.detail) ? data.detail[0].msg : (data.detail || `HTTP ${res.status}`);
        throw new Error(msg);
      }

      renderTrace(data);
      appendAgentMessage(data);

      if (data.status === "error" && data.error) {
        showError(data.error);
      }
    } catch (err) {
      showError(`No se pudo contactar al backend del agente: ${err.message}`);
    } finally {
      btn.disabled = false;
      loading.classList.add("hidden");
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    refreshHealth();

    const input = document.getElementById("agentInput");
    const charCount = document.getElementById("agentCharCount");
    const form = document.getElementById("agentForm");
    const btnClear = document.getElementById("btnClearChat");
    const btnRetry = document.getElementById("btnRetryLast");
    const btnToggle = document.getElementById("btnToggleTrace");
    const traceContent = document.getElementById("traceContent");

    input.addEventListener("input", () => {
      charCount.textContent = `${input.value.length} / 1000 caracteres`;
    });

    document.querySelectorAll(".example-chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        const ex = chip.getAttribute("data-example") || "";
        input.value = ex;
        charCount.textContent = `${input.value.length} / 1000 caracteres`;
        input.focus();
      });
    });

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const text = input.value;
      if (text.trim()) {
        input.value = "";
        charCount.textContent = "0 / 1000 caracteres";
      }
      await submitToAgent(text);
    });

    btnRetry.addEventListener("click", async () => {
      if (lastSubmittedMessage) {
        await submitToAgent(lastSubmittedMessage);
      }
    });

    btnClear.addEventListener("click", () => {
      const feed = document.getElementById("messagesFeed");
      feed.innerHTML = `
        <article class="msg-card msg-system">
          <div class="msg-meta">
            <span class="msg-role">Sistema</span>
            <span class="msg-note">Historial limpiado</span>
          </div>
          <p class="msg-text">Listo para una nueva consulta.</p>
        </article>
      `;
      hideError();
    });

    btnToggle.addEventListener("click", () => {
      const expanded = btnToggle.getAttribute("aria-expanded") === "true";
      btnToggle.setAttribute("aria-expanded", String(!expanded));
      btnToggle.textContent = expanded ? "Mostrar" : "Ocultar";
      traceContent.classList.toggle("hidden", expanded);
    });
  });
})();
