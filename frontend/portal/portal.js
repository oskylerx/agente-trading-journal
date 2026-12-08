/**
 * Portal Principal — TradingJournal AI Lab
 * Tilt 2.5D progresivo (solo puntero fino + sin reduced-motion) y chequeo real de /api/v1/health.
 */
(() => {
  const MAX_TILT_DEG = 5;

  function resolveApiBase() {
    if (window.location.port === "8000" || window.location.port === "") {
      return "/api/v1";
    }
    return "http://localhost:8000/api/v1";
  }

  async function checkBackendHealth() {
    const dot = document.getElementById("portalApiDot");
    const text = document.getElementById("portalApiText");
    if (!dot || !text) return;

    try {
      const response = await fetch(`${resolveApiBase()}/health`, {
        method: "GET",
        headers: { Accept: "application/json" },
      });
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      const data = await response.json();
      dot.className = "status-dot online";
      text.textContent = `Servicio activo (${data.production_model || "NLP"})`;
    } catch (_err) {
      dot.className = "status-dot offline";
      text.textContent = "API sin conexión (puerto 8000)";
    }
  }

  function initProgressiveTilt() {
    const finePointer = window.matchMedia("(pointer: fine)").matches;
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!finePointer || reducedMotion) return;

    const cards = document.querySelectorAll("[data-tilt]");
    cards.forEach((card) => {
      let frameId = null;

      const resetTilt = () => {
        if (frameId !== null) {
          cancelAnimationFrame(frameId);
          frameId = null;
        }
        card.style.setProperty("--rx", "0deg");
        card.style.setProperty("--ry", "0deg");
        card.style.setProperty("--glow-x", "50%");
        card.style.setProperty("--glow-y", "35%");
      };

      card.addEventListener("pointermove", (event) => {
        if (event.pointerType !== "mouse") return;
        const rect = card.getBoundingClientRect();
        if (!rect.width || !rect.height) return;

        const normX = (event.clientX - rect.left) / rect.width;
        const normY = (event.clientY - rect.top) / rect.height;

        const rotateY = ((normX - 0.5) * 2 * MAX_TILT_DEG).toFixed(2);
        const rotateX = ((0.5 - normY) * 2 * MAX_TILT_DEG).toFixed(2);
        const glowX = `${Math.round(normX * 100)}%`;
        const glowY = `${Math.round(normY * 100)}%`;

        if (frameId !== null) cancelAnimationFrame(frameId);
        frameId = requestAnimationFrame(() => {
          card.style.setProperty("--rx", `${rotateX}deg`);
          card.style.setProperty("--ry", `${rotateY}deg`);
          card.style.setProperty("--glow-x", glowX);
          card.style.setProperty("--glow-y", glowY);
          frameId = null;
        });
      });

      card.addEventListener("pointerleave", resetTilt);
      card.addEventListener("pointercancel", resetTilt);
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    checkBackendHealth();
    initProgressiveTilt();
  });
})();
