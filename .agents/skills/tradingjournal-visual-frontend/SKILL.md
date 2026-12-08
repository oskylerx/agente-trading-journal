---
name: tradingjournal-visual-frontend
description: >-
  Diseña, implementa y verifica el nuevo portal premium 3D de TradingJournal NLP y la vista separada del Agente IA, siguiendo el sistema visual y los criterios de aceptación de docs/SPEC_AGENTE_TRADINGJOURNAL_SDD.md. Usar en tareas de UI/UX, CSS, transiciones, SVG, imágenes, navegación, accesibilidad y QA visual. No utilizar para entrenamiento de ML, cambios de API o decisiones sobre operaciones bursátiles.
---

# Skill específica: TradingJournal Visual Frontend

## Punto de partida obligatorio

1. Leer `docs/SPEC_AGENTE_TRADINGJOURNAL_SDD.md`, especialmente las secciones 2, 3, 4, 7 y 8.
2. Auditar los archivos existentes de `frontend/` y las rutas estáticas de FastAPI; no asumir estructura ni dependencias.
3. Capturar el estado **antes** de modificar nada. El dashboard original es evidencia académica y su comportamiento se debe preservar.
4. Durante la primera fase, proponer dirección visual, wireframes, arte e implementación sin escribir código hasta aprobación.

## Dirección visual

- Identidad: laboratorio de inteligencia de mercados, editorial premium, dark navy, teal/cian, azul y coral complementario.
- Portada con dos destinos de igual jerarquía: «TradingJournal NLP» y «Agente IA».
- Dos ilustraciones originales y distintas: composición isométrica de velas + NLP, y sistema de nodos LLM + Router + Tools.
- Usar capas SVG y transformaciones CSS para profundidad 2.5D antes de proponer librerías 3D.
- Gradientes medidos y sutiles, tipografías legibles, microinteracciones sobrias y navegación funcional.
- Evitar diseños genéricos (tres tarjetas con emojis), partículas excesivas, neón indiscriminado y efectos que dificulten la lectura.

## Restricciones de ingeniería

- La vista original no se reemplaza ni se vuelve a diseñar; crear portal y vista agente aislados.
- No romper rutas `/api/v1/` ni introducir CSS global que afecte al primer parcial.
- Renderizar ilustraciones como SVG original, Canvas o recursos locales con licencia verificable; no depender de URLs frágiles.
- Respetar WCAG AA, foco visible, teclado, `prefers-reduced-motion`, móvil, y errores de cargas.
- No introducir Three.js/React solo por estética sin justificar peso, integración y fallback.
- Animaciones de entrada, hover y ruta deben ser cortas y usar preferentemente transform/opacity.

## Entregables y QA

1. `docs/UI_DESIGN_SYSTEM.md` con paleta, tipografía, tokens, contraste y wireframes revisables.
2. Portal real con dos enlaces y dos ilustraciones temáticas sin datos ficticios que aparenten resultados de IA.
3. Vista nueva del agente con entrada, respuesta, trazas, estados y regreso al portal.
4. Capturas desktop y móvil; pruebas de enlaces, teclado, reduced-motion y superposición.
5. Comparación antes/después: primer parcial operativo y visualmente intacto.

## Regla de aprobación

**Si el usuario solo pidió planificar:** detenerse después de auditoría, wireframes y plan; no modificar código funcional. Si el usuario aprobó el plan e inició implementación, trabajar por fases, probar y documentar observaciones reales.
