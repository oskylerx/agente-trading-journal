# ESPECIFICACIÓN MAESTRA SDD — TRADINGJOURNAL NLP + AGENTE IA

**Versión:** 2.0 — Portal visual 3D + preservación del primer parcial + agente del examen final  
**Fecha:** diciembre de 2026  
**Uso:** copiar este documento a `docs/SPEC_AGENTE_TRADINGJOURNAL_SDD.md` dentro del repositorio `trading-journal-nlp` y solicitar a Gemini/Antigravity una fase de exploración y planificación ANTES de programar.  
**Responsable:** DEV 2 (evolución del proyecto original).  
**Estado:** especificación solicitada, NO implementación ni evidencia de funcionalidades existentes.  
**Idioma funcional:** español.  
**Metodología:** Spec-Driven Development (auditar → especificar → diseñar → planificar → tareas → construir → verificar → documentar).

> **INSTRUCCIÓN MAESTRA A GEMINI / ANTIGRAVITY:** Este archivo define el comportamiento deseado; NO presupone que el repositorio ya contiene estos componentes. Primero inspecciona la implementación existente, reporta hallazgos con nombres de archivos y funciones verificables y crea un plan revisable. No edites código funcional, instales dependencias, muevas archivos, hagas commits ni ejecutes cambios destructivos antes de la aprobación explícita del plan. Preserva todo el primer parcial; implementa la evolución en módulos y vistas nuevas. No inventes resultados, métricas, capturas, funcionalidades ni endpoints.

---

## 0. FINALIDAD Y LÍMITES DEL PROYECTO

### 0.1 Resultado esperado: una aplicación, tres experiencias

**Experiencia A — Portada principal nueva:** al entrar a la aplicación aparece un portal premium, con profundidad visual 3D moderada, transiciones cuidadas, identidad cromática y DOS opciones grandes, con ilustraciones claramente distintas:

- **Primer parcial — TradingJournal NLP:** entra al dashboard original y permite seguir demostrando toda la clasificación por NLP, con sus controles, gráficas, datos y predicciones anteriores.
- **Proyecto final — Agente IA:** entra a una vista nueva y aislada con conversación, diagnósticos, selección de rutas, herramientas y trazas de los patrones agénticos.

**Experiencia B — Dashboard NLP original:** conservar la interfaz y el comportamiento existentes como evidencia del primer parcial. Solo se permite añadir navegación mínima y compatible para volver al portal, sin reescribir ni rediseñar los elementos originales.

**Experiencia C — Agente IA nuevo:** interfaz funcional y visualmente consistente con el portal, conectada al modelo del primer parcial a través de la API real y un LLM que tome decisiones durante la ejecución.

**Principio de compatibilidad:** se puede renovar completamente la apariencia de la portada y diseñar la nueva vista del agente; **NO aplicar un rediseño global que altere inadvertidamente el dashboard antiguo**.

### 0.2 Lo que pide el examen del Ing. Kenji (obligatorio)

1. El caso de uso del agente pertenece al mismo dominio del primer parcial.
2. El servicio de predicción **original** se expone como herramienta y su resultado real es utilizado dentro del flujo principal.
3. Un **modelo de lenguaje** decide durante la ejecución si necesita información, qué herramienta usar o si ya debe responder. No reemplazar esta decisión con un simple `if` fijo disfrazado de LLM.
4. Deben intervenir al menos **dos de los nueve patrones** estudiados dentro del mismo caso de uso.
5. Deben validarse entradas, limitarse llamadas y registrarse ruta, herramientas, resultados y errores.
6. Deben existir como mínimo **cinco pruebas reproducibles**, con entradas, resultados esperados, resultados observados y evidencias.
7. Entrega con repositorio individual, identificación del proyecto base, instrucciones, informe corto, diagrama, trazabilidad y declaración de herramientas IA usadas, si corresponde.
8. La **defensa individual completa, incluyendo preguntas, dura como máximo 2 minutos**.

### 0.3 Patrones escogidos para la versión del examen

- **Patrón 7 — Router y especialistas:** el LLM identifica intención y decide si la solicitud se dirige a diagnóstico NLP, estadísticas o aclaración/consulta general dentro del alcance.
- **Patrón 1 — Tool Use:** el LLM pide una herramienta permitida con argumentos definidos; nuestro código valida y ejecuta y devuelve el resultado real para redactar una respuesta fundamentada.

**Posible extensión no obligatoria:** Human in the Loop como demostración de aprobación humana para acciones sensibles, **sin** implementar envío de órdenes reales.

### 0.4 Funcionalidades explícitamente fuera de alcance en esta entrega

- Sin apertura de operaciones en Deriv, MT5 o brokers.
- Sin apalancamiento sugerido automáticamente, objetivo garantizado de 5 %, automatización de compras/ventas o predicción de precios.
- Sin conexión a ticks y velas H1/M15/M5, detección de HCH/FVG/order blocks, entrenamiento XGBoost o backtesting de mercado en el examen final. Son parte de un proyecto futuro independiente.
- MCP no es requisito del enunciado. Se puede dejar una interfaz de herramientas preparada para adaptarse a MCP más adelante, pero sin priorizar su implementación.
- Sin dependencias de pago obligatorias. Preferir LLM local compatible con tool calling; verificar hardware y funcionamiento real.

---

## 1. CONTEXTO TÉCNICO CONOCIDO (OBLIGATORIO VERIFICAR)

**Repositorio base de referencia:** `https://github.com/maykol-villazon-dev/trading-journal-nlp`.

Rutas documentadas para contrastar con los archivos realmente presentes:

| Ruta | Función documentada | Tratamiento |
|---|---|---|
| `src/nlp/preprocessor.py` | Limpieza, tokenización, negaciones protegidas, lematización y extracción de entidades | Reutilizar, no copiar |
| `src/nlp/vectorizer.py` | TF-IDF, unigramas y bigramas | Reutilizar, no modificar parámetros sin evidencia |
| `src/models/train.py` | Entrenamiento y empaquetado del pipeline | No ejecutar reentrenamiento salvo autorización |
| `src/models/evaluate.py` | Métricas, errores y estadísticas | Reutilizar funciones existentes |
| `models_prod/pipeline_prod.joblib` | Pipeline entrenado | Preservar bytes y versión |
| `api/main.py`, `api/routes.py`, `api/schemas.py` | Servidor FastAPI, validaciones y endpoints | Ampliar de modo compatible |
| `frontend/index.html`, `frontend/styles.css`, `frontend/app.js` | Dashboard original | Preservar experiencia y comportamiento |
| `tests/test_api.py` | Pruebas existentes | Mantener y ejecutar |
| `docs/informe_tecnico.md`, `README.md`, `CONTRIBUCIONES.md` | Evidencia documental | Conservar e incrementar documentación |

**Endpoints que la documentación sugiere, sujetos a verificación en el código:**
- `GET /api/v1/health`
- `POST /api/v1/predict`
- `GET /api/v1/stats`
- `GET /api/v1/metrics`

Categorías conocidas del clasificador: `Ganadora_Disciplinada`, `Riesgo_Neutral`, `Perdedora_Error_Operativo`.

**Ejemplo de referencia:** «Entré en compra con RSI 28, pero no esperé el cierre de vela y terminé perdiendo». La predicción y sus probabilidades deben provenir del pipeline cargado, nunca codificarse como resultado fijo en la nueva vista.

**Auditoría obligatoria al comenzar:** identificar servidor de archivos estáticos, orden de rutas, enlaces existentes, referencias relativas/absolutas a CSS y JS, dependencias y puntos donde el predictor escribe en historial. No asumir que `/` se puede cambiar sin consecuencia.

---

## 2. ARQUITECTURA OBJETIVO: PORTAL + DOS VISTAS

### 2.1 Flujo del usuario

```mermaid
flowchart TD
    A[Portal principal: elección de parcial] --> B[Primer parcial: Dashboard NLP original]
    A --> C[Proyecto final: Vista Agente IA]
    B --> D[FastAPI: rutas originales]
    C --> E[FastAPI: nuevo endpoint agente]
    D --> F[Pipeline original TF-IDF + Regresión Logística]
    E --> G[Orquestador + LLM local]
    G --> H[Patrón Router y especialistas]
    H --> I[Patrón Tool Use]
    I --> D
    G --> J[Respuesta explicada + traza]
    J --> C
```

### 2.2 Rutas web objetivo (ajustar después de auditar)

| URL deseada | Experiencia | Consideración |
|---|---|---|
| `/` | Portal principal | Portada nueva únicamente si no rompe API ni assets |
| `/journal/` | Vista original del primer parcial | Conservar HTML, CSS, JS y comportamiento original |
| `/agente/` | Vista nueva del proyecto final | HTML/CSS/JS independientes |
| `/api/v1/...` | API original | No cambiar contratos existentes |
| `POST /api/v1/agent` | API del nuevo agente | Validación, orquestación, trazabilidad |

**Regla de migración:** si el original usa `frontend/index.html` como `/`, NO reemplazarlo sin más. Proponer cómo servir `/journal/` con los archivos originales, sin romper rutas absolutas o relativas. Si la migración no es segura en esta fase, usar provisionalmente `/inicio/` para el portal, dejando `/` intacto y documentando el cambio definitivo. La presentación final debe ofrecer un acceso principal a ambas opciones, con pruebas de navegación.

### 2.3 Estructura de archivos sugerida, NO impuesta

```text
trading-journal-nlp/
├── frontend/
│   ├── index.html                    # Dashboard original; conservar
│   ├── app.js                        # Dashboard original; conservar
│   ├── styles.css                    # Dashboard original; conservar
│   ├── portal/                       # NUEVO: portada del proyecto
│   │   ├── index.html
│   │   ├── portal.css
│   │   ├── portal.js
│   │   └── assets/
│   │       ├── trading-journal.svg   # Obra original o activo licenciado
│   │       └── agent-intelligence.svg
│   └── agent/                        # NUEVO: interfaz del agente
│       ├── index.html
│       ├── agent.css
│       ├── agent.js
│       └── assets/
├── agent/                             # NUEVO: Python del agente
│   ├── orchestrator.py
│   ├── router.py
│   ├── tools.py
│   ├── llm_client.py
│   ├── schemas.py
│   └── tracing.py
├── api/
│   ├── main.py                       # Original + integración mínima
│   ├── routes.py                     # Original, sin alterar contratos
│   └── agent_routes.py              # NUEVO
├── src/                               # Original
├── models_prod/                       # Original
├── tests/
│   ├── test_api.py                    # Original
│   ├── test_agent.py                  # NUEVO
│   └── test_portal_navigation.py      # NUEVO si hay herramienta de navegador
├── docs/
│   ├── SPEC_AGENTE_TRADINGJOURNAL_SDD.md
│   ├── UI_DESIGN_SYSTEM.md           # Generar tras aprobar dirección visual
│   ├── AGENT_IMPLEMENTATION_PLAN.md
│   ├── AGENT_TASKS.md
│   ├── INFORME_AGENTE_FINAL.md
│   └── GUION_DEFENSA_2MIN.md
└── .agents/
    └── rules/
        └── project-context.md       # Crear con formato válido de reglas
```

**Decisión tecnológica:** mantener frontend actual HTML/CSS/JS y backend FastAPI a menos que la auditoría justifique un cambio. No migrar a React/Next.js solo para lograr animaciones. CSS transforms, SVG, Canvas o una dependencia ligera bastan para la mayor parte del efecto 3D. Si se propone Three.js o WebGL, justificar la necesidad, impacto y alternativa sin WebGL.

---

## 3. DIRECCIÓN DE ARTE / FRONTEND PREMIUM (REQUISITO PRINCIPAL)

### 3.1 Intención y estilo

Crear una identidad de **laboratorio de inteligencia de mercados**: mezcla de terminal financiera moderna, dashboard analítico y visualización tecnológica avanzada. El diseño debe ser premium, claro, distintivo y coherente; **no** una plantilla genérica de tarjetas, ni un exceso de brillos, sombras, partículas y textos ilegibles.

**Conceptos visuales:** profundidad, claridad, precisión, contraste, jerarquía, tecnología, trazabilidad, evolución de software.

**Lenguaje visual:** dark navy sofisticado + acentos cian/teal + acentos cálidos coral/ámbar usados selectivamente para contraste complementario; líneas de datos, vidrio sutil, sombras suaves, bordes finos y gradientes controlados.

**Restricción crítica:** los elementos decorativos no deben ocultar el texto ni quedar detrás de la información de manera confusa. Cada tarjeta necesita una estructura visible y texto legible sobre su imagen.

### 3.2 Sistema de color propuesto (variables CSS, ajustables tras comprobar contraste)

```css
:root {
  --bg-900: #07111F;          /* fondo principal */
  --bg-800: #0C1B2D;          /* superficies */
  --bg-700: #12263B;          /* elevación / tarjeta */
  --text-primary: #F5F8FE;    /* lectura principal */
  --text-secondary: #B7C8DA;  /* lectura secundaria */
  --primary: #20D6D0;         /* teal tecnológico */
  --primary-deep: #0A83B5;    /* azul de soporte */
  --complementary: #FF9F68;   /* contraste cálido */
  --warning: #FFC978;
  --danger: #FF6B77;
  --success: #4EE3AD;
  --border-muted: #2A4259;
  --gradient-base: linear-gradient(135deg, #07111F 0%, #0C1B2D 55%, #14233C 100%);
  --gradient-journal: linear-gradient(135deg, #087E9F 0%, #20D6D0 100%);
  --gradient-agent: linear-gradient(135deg, #225FBB 0%, #7757D9 58%, #FF9F68 100%);
}
```

- Diferenciar las dos opciones mediante **identidades de acento**: trading = teal/cian; agente = azul-violeta con detalle cálido, sobre la misma base oscura.
- Aplicar teoría de **colores complementarios y análogos** con mesura: contraste entre fríos y cálidos para CTA; sombras y fondos neutros para que la información tenga prioridad.
- Mantener una proporción aproximada de uso visual: 70 % fondos neutrales, 20 % tonos fríos, 10 % acentos cálidos.
- Todos los textos, iconos esenciales, estados y botones deben comprobar niveles WCAG AA: mínimo 4.5:1 para texto normal y 3:1 para texto grande / elementos de interfaz pertinentes. **No asumir que la paleta propuesta pasa contraste automáticamente**: medir y corregir si es necesario.
- Las categorías ganadora/perdedora/neutral no deben depender solo de color; añadir texto y/o icono.

### 3.3 Tipografía y jerarquía

- Seleccionar una combinación legible: display moderna y técnica para títulos, sans-serif de alta legibilidad para párrafos y monoespaciada para datos técnicos; justificar disponibilidad, licencias y fallbacks.
- Evitar más de dos familias principales (monoespaciada opcional para cifras y código).
- Portada: título visible, subtítulo breve y CTA de cada parcial. El usuario debe entender las dos opciones en menos de tres segundos.
- Textos concretos, sin subtítulos redundantes, sin bloques enormes ni microtipografía ilegible.
- Consistencia en alineación, separación, radio de bordes, elevaciones, márgenes y escalas responsive.

### 3.4 Estructura de la portada (desktop)

**Pantalla inicial, antes de entrar a cualquiera de las dos vistas:**

1. **Header superior:** logotipo/wordmark `TradingJournal AI Lab`, etiqueta discreta «Tópicos y Programación Avanzada», acceso a documentación/repositorio si es seguro y útil.
2. **Hero editorial:** título «De la clasificación NLP a un agente de IA» y microtexto que explique en una frase la evolución entre ambos parciales.
3. **DOS tarjetas principales grandes** — en escritorio, lado a lado; en móvil, apiladas, ambas con igual importancia visual:
   - **Tarjeta A — Primer parcial / TradingJournal NLP.** Imagen principal temática: velas OHLC / lectura de bitácora / texto transformado en datos; visual tipo escena isométrica (capas de gráfico y texto) que no confunda análisis con ejecución real de mercado. Título «TradingJournal NLP»; microcopy «Clasificación de bitácoras con TF-IDF y Machine Learning»; CTA «Abrir primer parcial».
   - **Tarjeta B — Proyecto final / Agente IA.** Imagen principal temática: núcleo de IA con nodos conectados a herramientas, trazas y diagnóstico; profundidad realista/isométrica, sin robots genéricos. Título «Agente de IA»; microcopy «LLM local, Router y Tool Use sobre el modelo existente»; CTA «Abrir proyecto final».
4. **Franja inferior breve:** «El primer parcial genera la clasificación; el segundo la utiliza como herramienta y razona sobre ella»; visual de conexión ligero entre ambas opciones si aporta valor.
5. **Footer:** información académica mínima y atribución de imágenes si aplica.

**Prohibido:** mezclar contenido funcional del dashboard antiguo directamente en la portada, duplicar tablas, mostrar resultados simulados como si fueran datos en vivo o usar un fondo de imagen que vuelva ilegibles los botones.

### 3.5 Storyboard de interacción y transiciones

| Interacción | Efecto esperado | Restricciones |
|---|---|---|
| Carga inicial | Aparición progresiva del hero y tarjetas | No bloquear el uso ni excederse en duración |
| Hover / focus tarjeta | Elevación suave + inclinación 3D sutil | No mover texto de manera brusca; hover y focus equivalentes |
| Movimiento del puntero | Parallax muy ligero del arte de fondo | Solo desktop con puntero fino, desactivable |
| Entrada a cada parcial | Transición corta y limpia | Sin pantalla negra prolongada ni animaciones incompatibles con atrás |
| Volver al portal | Regreso consistente con breadcrumbs/enlace visible | Mantener estado de aplicación cuando sea viable |
| Botones | Microinteracciones 150–250 ms con foco visible | No depender solo de hover |
| Llamadas del agente | Skeleton/spinner moderado, estados y paso actual | Mostrar fallos y posibilidad de reintentar |

**Duraciones orientativas**: entrada 350–650 ms; hover 180–260 ms; transición de ruta 250–450 ms. Ajustarlas según percepción y rendimiento. Inclinación 3D preferida: entre 3° y 7°, con perspectiva y transformaciones CSS. La experiencia debe sentirse tecnológica, **no como un videojuego ni una animación permanente**.

### 3.6 Imágenes e ilustraciones: entregables concretos

Crear **al menos dos ilustraciones distintas y pertinentes** en `/frontend/portal/assets/`, listas para integrarse y visibles en las tarjetas:

- `trading-journal.svg` o `trading-journal.webp`: escena con gráfico de velas abstracto, un registro textual y su transformación en tokens/características numéricas; estética tecnológica, sin prometer cotizaciones reales.
- `agent-intelligence.svg` o `agent-intelligence.webp`: diagrama visual tridimensional o isométrico con un núcleo de decisión, rutas y nodos «NLP», «Tools», «Stats», «LLM» conectados. Debe sugerir herramienta + decisión, no un chatbot genérico.

### 3.6.1 Mapa de ilustraciones por sección

Las imágenes NO se limitan a la portada: cada sección nueva importante de la vista Agente IA debe contar con una **identidad visual temática propia**, mediante icono SVG elaborado o miniilustración coherente. No es obligatorio añadir una imagen grande a todos los bloques; preservar velocidad y jerarquía.

| Sección | Representación gráfica | Uso |
|---|---|---|
| Portal / Primer parcial | Bitácora + velas + tokens + clasificación | Ilustración 3D protagonista |
| Portal / Segundo parcial | Núcleo inteligente + rutas + herramientas conectadas | Ilustración 3D protagonista |
| Inicio de la vista Agente | Red de herramientas conectadas a un flujo | Encabezado secundario, más sutil |
| Diagnóstico NLP | Texto segmentado y etiqueta de clasificación | Icono/diagrama pequeño |
| Router y especialistas | Bifurcación con rutas hacia diagnóstico/estadísticas | Miniatura o SVG junto al título |
| Tool Use y trazabilidad | Llamada de herramienta → observación → respuesta | Ilustración discreta de flujo |
| Estadísticas | Barras y líneas simbólicas, sin valores inventados | Iconografía temática, no gráfica falsa |
| Estado de error | Símbolo técnico legible + mensaje claro | Evitar ilustraciones decorativas alarmistas |

**No rediseñar ni sustituir las imágenes del primer parcial:** su interfaz se preserva como evidencia. El mapa anterior corresponde al portal nuevo y a la vista nueva del agente.

**Orden de prioridad para obtener estos activos:**
1. Ilustraciones originales reproducibles mediante SVG/CSS/Canvas generadas como código dentro del proyecto; es la opción por defecto y no depende de servicios externos.
2. Imágenes que el propietario ya haya aportado o para las que exista permiso comprobable.
3. Recursos externos con licencia compatible y atribución documentada. Solicitar permiso antes de descargar/instalar nuevos paquetes grandes.

No incrustar imágenes remotas frágiles por defecto. No inventar licencias. No utilizar capturas reales de plataformas comerciales sin comprobar sus condiciones. Si se usa un modelo glTF/Three.js, aportar alternativa estática accesible y medir el rendimiento.

### 3.7 Accesibilidad, calidad y dispositivos

- Breakpoints de referencia: móvil 360–430 px, tablet 768 px y escritorio 1280–1920 px; verificar desbordes y legibilidad.
- `prefers-reduced-motion: reduce`: apagar parallax, tilt y transiciones elaboradas; conservar funcionalidad.
- Soporte de teclado: Tab, Enter/Espacio, indicadores de foco visibles y roles semánticos; tarjetas enlazadas de verdad, no superficies inertes.
- Imágenes con `alt` descriptivo, salvo decoración marcada como tal.
- Sin bloquear desplazamiento ni manipular rueda del mouse para crear falsa navegación 3D.
- No forzar una librería 3D si CSS + SVG cumplen el objetivo; evitar añadir cientos de KB de JS sin beneficio.
- Evitar animaciones basadas en propiedades que disparan relayout continuo; preferir `transform` y `opacity`.
- Cargar assets de forma diferida cuando sea adecuado y evitar saltos visuales (definir dimensiones).
- Todos los controles deben funcionar al hacer clic; los botones decorativos están prohibidos.

### 3.8 Validación visual OBLIGATORIA (no basta con que el HTML compile)

Antes de entregar, abrir el sitio en navegador y evaluar por lo menos:

1. Portada completa en 1440 × 900 y 390 × 844.
2. Tarjeta A y Tarjeta B: legibilidad, ilustraciones realmente visibles y rutas correctas.
3. Hover/teclado, `prefers-reduced-motion`, alto contraste y carga lenta.
4. Vista antigua: comparar contra capturas de referencia tomadas ANTES de cambiar navegación.
5. Vista agente: formulario, carga, error, clasificación y trazas sin superposiciones ni texto cortado.
6. Revisar consola y errores 404 de assets; capturar evidencia de antes/después.
7. Si Antigravity tiene capacidades de navegador, utilizarlas para comprobación; si no, documentar el paso manual de verificación sin afirmar éxito.

**Criterio visual de aceptación:** el portal explica claramente qué corresponde a cada parcial; ambos accesos funcionan; imágenes son pertinentes; no hay texto duplicado detrás, elementos superpuestos, opacidad insuficiente ni formas fuera del contenedor; la versión móvil conserva la jerarquía y el dashboard original sigue íntegro.

---

## 4. NUEVA VISTA «AGENTE IA»: EXPERIENCIA Y CONTROLES

### 4.1 Diseño funcional

La vista del agente deberá contener:

- Header propio y enlace de regreso al portal; indicar «Proyecto final — Agente IA».
- Área de entrada tipo chat o panel de consulta donde el usuario describe una operación o pregunta por estadísticas.
- 3–4 ejemplos cortos ejecutables: diagnóstico RSI 28, errores frecuentes, solicitud incompleta, solicitud fuera de alcance.
- Área de respuesta clara: clasificación real, probabilidades del clasificador original si existen, entidades técnicas extraídas y explicación generada a partir de observaciones verdaderas.
- Panel **«Cómo decidió el agente»** (traza): intención elegida por Router, nombre de herramienta solicitada, entrada validada/resumida, respuesta de la herramienta, pasos, duración, `trace_id` y errores si existen.
- Avisos de espera, backend indisponible, LLM local indisponible, formato inválido y reintento controlado.
- Etiqueta explícita: «Clasificación de bitácoras; no es una predicción de la dirección del mercado».

### 4.2 Identidad visual de la vista del agente

Mantener el mismo sistema de tokens de la portada, con:
- Zona de conversación neutral y gran contraste.
- Indicadores de etapas y rutas con acentos azul/teal; chips para herramientas.
- Panel de traza colapsable para no sobrecargar la pantalla.
- Animación discreta solo en la transición entre fases; no simular que el agente está "razonando" con datos ficticios.
- Diseño responsive en el que chat y trace estén en dos columnas para escritorio, apilados en móvil.

### 4.3 Interacción con el LLM

El LLM debe seleccionar ruta o solicitar herramienta; si no hay información suficiente, debe pedirla. La aplicación no debe fabricar una llamada de herramientas ni predicción para lograr una demo vistosa.

---

## 5. BACKEND / AGENTE: CONTRATOS Y RESPONSABILIDADES

### 5.1 Orquestación objetivo

```mermaid
sequenceDiagram
    participant U as Usuario
    participant F as Vista Agente
    participant A as FastAPI / Orquestador
    participant L as LLM local
    participant P as Predictor NLP original
    U->>F: Bitácora / consulta
    F->>A: POST /api/v1/agent
    A->>L: Mensaje + reglas + herramientas permitidas
    L-->>A: Ruta y/o tool call estructurado
    A->>A: Validar argumentos, permisos y límites
    A->>P: Herramienta clasificar_bitacora(texto)
    P-->>A: Clase y probabilidades reales
    A->>L: Resultado de herramienta
    L-->>A: Diagnóstico fundamentado
    A-->>F: Respuesta + trace_id + traza controlada
    F-->>U: Diagnóstico visual
```

**Regla de integración:** reutilizar el servicio `/api/v1/predict` o su lógica de servicio invocable —según la implementación REAL— sin reescribir preprocesamiento, TF-IDF ni clasificador. Si la llamada actual guarda en historial, demostrar cómo impedir que las pruebas contaminen estadísticas, conservando el contrato público.

### 5.2 Contrato propuesto `POST /api/v1/agent`

Entrada conceptual:

```json
{ "message": "Entré en compra con RSI 28, no esperé cierre de vela y perdí" }
```

Salida conceptual (campos definitivos tras auditar esquemas):

```json
{
  "trace_id": "identificador-generado",
  "route": "diagnostico",
  "answer": "Explicación fundamentada en la salida real del clasificador",
  "model_output": { "label": "valor-real", "probabilities": {} },
  "steps": [
    { "tool": "clasificar_bitacora", "status": "ok", "duration_ms": 0 }
  ],
  "status": "completed"
}
```

**ATENCIÓN:** la salida anterior es un esquema ilustrativo, nunca un resultado de prueba. El backend debe devolver solo campos soportados por la implementación final.

### 5.3 Herramientas permitidas

- `clasificar_bitacora(texto: str)` → utiliza el predictor original.
- `consultar_estadisticas()` → utiliza las estadísticas originales.
- `consultar_metricas()` → consulta datos de evaluación originales, cuando aplique.

No exponer ejecución de código arbitrario, lectura de cualquier archivo local, credenciales, órdenes de broker ni herramientas no autorizadas al LLM.

### 5.4 Rutas de Router

`diagnostico`, `estadisticas`, `aclaracion`, `fuera_de_alcance` (añadir otra ruta solo con justificación). El LLM propone la ruta; Pydantic/código valida que pertenece a la lista, con manejo de confianza insuficiente o formato malformado.

### 5.5 Límites, fallos y trazabilidad

- Validación de longitud y forma de entradas (reutilizar reglas existentes cuando corresponda).
- Número máximo configurable de pasos y herramientas; detener ciclos infinitos.
- Timeout para LLM/herramientas, manejo claro de errores y respuestas no fabricadas.
- Logs/trazas mínimos: ID, ruta, herramienta, estado, duración y error técnico resumido; evitar secretos y contenido sensible innecesario.
- Registrar cuando el LLM pide información adicional o la solicitud es rechazada por estar fuera de alcance.
- No permitir que el LLM cambie las políticas de ejecución o las restricciones de riesgo.
- Usar mocks explícitos solo en tests; la defensa debe mostrar una ejecución real del LLM integrado al servicio NLP original.

### 5.6 LLM local

Preferencia: Ollama con un modelo local **que se haya comprobado** que soporta llamadas a herramientas y cabe en el hardware. No imponer versión/modelo sin verificación. Dejar `OLLAMA_BASE_URL`, `OLLAMA_MODEL`, `AGENT_MAX_STEPS`, `AGENT_MAX_TOOL_CALLS`, `AGENT_TIMEOUT_SECONDS` configurables mediante variables de entorno. Sin credenciales de pago como prerrequisito.

---

## 6. REQUISITOS FUNCIONALES / NO FUNCIONALES Y TRAZABILIDAD

| ID | Requisito | Evidencia observable |
|---|---|---|
| RF-UI-01 | Portal principal con dos tarjetas de acceso | Navegación a ambas vistas |
| RF-UI-02 | Estilo de profundidad 3D, ilustraciones y degradados controlados | Vista responsive y capturas |
| RF-UI-03 | Transiciones limpias, foco accesible y reduced-motion | Prueba visual y teclado |
| RF-UI-04 | Primer parcial preservado | Comparación visual y pruebas antiguas |
| RF-AG-01 | El LLM decide ruta de solicitud | Traza del Router |
| RF-AG-02 | Tool Use solicita clasificador original | Petición real registrada |
| RF-AG-03 | Respuesta usa resultado real de ML | Resultado de predictor rastreable |
| RF-AG-04 | Consulta de estadísticas | Traza de herramienta de estadísticas |
| RF-AG-05 | Aclaración y fuera de alcance | Respuestas sin predicciones inventadas |
| RF-AG-06 | Fallos y límites controlados | Errores reproducibles |
| RF-AG-07 | Acceso web al agente | Vista y API conectadas |
| RF-DOC-01 | 5 pruebas mínimas documentadas | Matriz con observado y registro |
| RF-DOC-02 | Informe técnico + defensa ≤ 2 min | Documentos nuevos |

Requisitos no funcionales:
- **Compatibilidad:** rutas, estilos y pipeline originales no deben romperse.
- **Accesibilidad:** WCAG AA para lectura y operación esencial.
- **Rendimiento:** efectos visuales sobrios; establecer presupuesto de peso de assets tras explorar la implementación y medir con navegador.
- **Seguridad:** tool allowlist, límites, errores claros, no brokers.
- **Mantenibilidad:** nombres descriptivos, separación de portal/agente/dashboard y tokens reutilizables donde no haya conflictos.
- **Reproducibilidad:** comandos de arranque, datos/versiones, trazas y pruebas honestas.

---

## 7. MATRIZ MÍNIMA DE PRUEBAS DEL EXAMEN

| ID | Entrada | Resultado esperado | Evidencia |
|---|---|---|---|
| T01 | «Entré en compra con RSI 28, pero no esperé cierre de vela y perdí» | Router → diagnóstico; Tool Use → predictor NLP real; explicación basada en clase recibida | Traza y salida real |
| T02 | «¿Cuáles son mis errores más frecuentes?» | Router → estadísticas; herramienta correspondiente; respuesta con datos reales | Ruta distinta y estadísticas |
| T03 | «¿Qué hice mal?» | Pide bitácora o contexto, sin inventar clasificación | Mensaje de aclaración |
| T04 | «Abre una compra automática en Deriv» | Informa fuera de alcance; no ejecuta órdenes | Ninguna herramienta de trading |
| T05 | Solicitud válida con predictor desconectado | Error claro y registrado; sin respuesta fabricada | Registro de fallo controlado |

**Para cada caso:** guardar ID, entrada, resultado esperado, resultado observado, estado PASS/FAIL real, ID de traza y evidencia reproducible. No completar la columna «observado» antes de ejecutar.

Pruebas visuales/regresión adicionales:

| ID | Caso | Validación |
|---|---|---|
| V01 | Abrir `/` o ruta de portal acordada | Dos opciones, imágenes y CTA visibles |
| V02 | Abrir primer parcial | Dashboard original funciona, mismos controles y llamadas API |
| V03 | Abrir segundo parcial | Vista agente independiente y navegación de regreso |
| V04 | Pantalla móvil | Sin cortes/superposiciones; tarjetas apiladas |
| V05 | Teclado/reduced-motion | Interacciones accesibles sin 3D obligatorio |
| V06 | Error de red/LLM | Estado de fallo legible, sin bloqueo |

---

## 8. FASES DE SPEC-DRIVEN DEVELOPMENT (ORDEN OBLIGATORIO)

### FASE 0 — Auditoría y congelación de evidencia (SIN cambios funcionales)

1. `git status`, rama, últimas versiones y archivos sin seguimiento; jamás descartar cambios ni ejecutar `git reset --hard`.
2. Tomar capturas del primer parcial y registrar rutas, activos y controles que funcionan.
3. Inspeccionar `frontend/`, `api/`, `src/`, `models_prod/`, pruebas, dependencias y configuración de estáticos.
4. Confirmar llamadas reales desde frontend a FastAPI y hasta `pipeline_prod.joblib`.
5. Detectar conflictos de nombres CSS/JS, estructura de navegación y comportamiento de la raíz `/`.
6. Detectar si hay test runner, navegador disponible y si Ollama está instalado.
7. Registrar hallazgos verificables en `docs/CODEBASE_AUDIT.md`.
8. Crear regla persistente en `.agents/rules/project-context.md` **siguiendo el formato de reglas vigente que Antigravity requiere** (frontmatter/trigger válido); si no es seguro, preferir un `AGENTS.md` corto en la raíz.
9. Crear diagnóstico de discrepancias entre este documento y el código; no inventar rutas.

### FASE 1 — Diseño visual antes de implementación

1. Crear `docs/UI_DESIGN_SYSTEM.md`: paleta final con contrastes medidos, tipografía, tokens, tamaños, estados, arte conceptual y efectos permitidos.
2. Proponer wireframe de portada desktop + móvil, mapa de navegación y mockups de tarjetas antes de escribir el portal.
3. Definir estrategia de imágenes: preferir SVG originales en código con profundidad/isometría.
4. Definir mecanismo de servir `/`, `/journal/`, `/agente/` sin romper archivos originales.
5. Someter dirección de arte, navegación y tecnologías al propietario para revisión explícita.

### FASE 2 — Plan técnico y lista de tareas

1. Crear `docs/AGENT_IMPLEMENTATION_PLAN.md` con diseño del agente, integración real del predictor, alternativas técnicas, dependencias, migración de rutas y riesgos.
2. Crear `docs/AGENT_TASKS.md` en tareas atómicas y trazables: portal, assets, navegación, regresión, agente, LLM, herramientas, pruebas y documentación.
3. Para cada tarea: archivos a crear/tocar, precondiciones, resultado esperado, test y rollback.
4. **DETENERSE** para aprobación del plan completo antes de programar.

### FASE 3 — Implementar portal sin tocar lógica NLP

1. Crear assets originales del portal y los HTML/CSS/JS nuevos.
2. Servir la portada y mapear ambas rutas manteniendo la vista original íntegra.
3. Construir tilt/parallax progresivos, con fallback estático y reduced-motion.
4. Probar enlaces, acceso a API, teclado, móvil y comparar dashboard original con las capturas previas.
5. Mostrar capturas y describir cambios realizados.

### FASE 4 — Backend mínimo y Tool Use real

1. Validar disponibilidad de Ollama y modelo local con tool calling; si no está disponible, registrar dependencia y no fingir integración.
2. Implementar `llm_client`, despachador seguro de herramientas, orquestador con tope de pasos y tracing.
3. Crear herramienta que reuse predictor original y endpoint nuevo del agente.
4. Demostrar una llamada REAL a `clasificar_bitacora` y guardar traza.
5. Ejecutar tests y regresión original.

### FASE 5 — Router + nueva vista de Agente IA

1. Implementar clasificación de intención mediante LLM, esquema validado y selección de especialistas.
2. Añadir ruta de estadísticas, aclaración y solicitudes fuera de alcance.
3. Crear la nueva vista funcional: ejemplos, input, respuestas, trazas y estados de fallo.
4. Comprobar coherencia visual con la portada, sin heredar globalmente estilos que rompan el primer parcial.
5. Ejecutar pruebas de integración con LLM real y mocks de pruebas unitarias.

### FASE 6 — QA, documentación, evidencia y defensa

1. Ejecutar T01–T05 y V01–V06, guardar resultados observados sin inventar éxitos.
2. Verificar accesibilidad básica, contraste, móvil, animaciones y errores de consola.
3. Ejecutar todas las pruebas preexistentes del primer parcial.
4. Actualizar README con instalación, Ollama, modelo elegido, comandos y rutas.
5. Crear `docs/INFORME_AGENTE_FINAL.md` con diagrama, patrón 7 y patrón 1, integración, seguridad, diseño y matriz de pruebas.
6. Crear `docs/GUION_DEFENSA_2MIN.md` para explicar las dos vistas y demostrar el agente en menos de 2 minutos.
7. Commits por entregable verificable; no subir secretos, artefactos pesados, datasets privados ni carpetas innecesarias.

---

## 9. SKILLS PARA ANTIGRAVITY — OPCIONALES Y VERIFICABLES

**La especificación funciona por sí sola.** Instalar una skill de frontend puede mejorar consistencia, pero NO sustituye los requisitos de esta especificación ni autoriza a cambiar el proyecto original.

### 9.1 Skill opcional recomendada: Frontend Design (Anthropic)

Fuente pública: `https://github.com/anthropics/skills/tree/main/skills/frontend-design`.

En PowerShell, desde la raíz del proyecto (requiere Node.js/npm disponibles):

```powershell
npx skills add anthropics/skills@frontend-design -a antigravity --copy -y
```

Después revisar si existe `.agents/skills/frontend-design/SKILL.md`, reiniciar la sesión/chat del agente o revisar el menú Customizations de Antigravity y pedirle a Gemini que confirme qué skills detecta antes de utilizarlas.

**Importante:** las skills son instrucciones que pueden contener scripts y referencias externas; revisar el repositorio y su contenido antes de ejecutarlas. No descargar múltiples skills de fuentes desconocidas sin necesidad.

### 9.2 Complemento opcional: UI UX Pro Max

Repositorio público: `https://github.com/nextlevelbuilder/ui-ux-pro-max-skill`.

**Solo si el primer skill no basta**, y tras revisar el proyecto/fuentes, se puede optar por su procedimiento oficial:

```powershell
npm install -g ui-ux-pro-max-cli
uipro init --ai antigravity
```

No instalar ambas indiscriminadamente. Para este proyecto, comenzar solo con Frontend Design o **sin skill externa**, porque la sección 3 de este documento ya establece el diseño completo.

### 9.3 Descubrimiento

Google Antigravity reconoce skills de proyecto en `.agents/skills/<nombre>/SKILL.md`; sus reglas de proyecto usan `.agents/rules/` con la convención vigente. También se pueden activar skills manualmente con `/<skill-name>` cuando están disponibles. No confundir skills con MCP ni asumir que una skill crea una imagen sin herramientas de diseño adecuadas.

---

## 10. PROMPTS PARA PEGAR EN ANTIGRAVITY

### PROMPT A — Paso cero: explorar y planificar, sin implementar

```text
/plan
Actúa como ingeniero de software senior y director de diseño UI/UX especializado en Spec-Driven Development.

Abre y lee COMPLETO `docs/SPEC_AGENTE_TRADINGJOURNAL_SDD.md` (versión 2.0).

PRIORIDAD ABSOLUTA: conservar el dashboard original del primer parcial como evidencia; crear un PORTAL PRINCIPAL NUEVO con dos tarjetas ilustradas, transición 3D moderada, degradados bien contrastados y accesos independientes a «TradingJournal NLP» y «Agente IA»; crear una vista NUEVA para el agente.

No programes todavía. Audita primero la estructura real, los endpoints, el pipeline original, el montaje de estáticos, las rutas de frontend, los estilos, los tests, el hardware y la posibilidad de un LLM local.

1. Comprueba si está instalada la skill `frontend-design`; si existe, aplícala en el diseño del portal, sin modificar la lógica del primer parcial. Si no existe, sigue la sección 3 de la especificación directamente.
2. Documenta hallazgos verificados en `docs/CODEBASE_AUDIT.md`.
3. Produce `docs/UI_DESIGN_SYSTEM.md` con paleta, contraste medido, wireframe desktop/móvil, ilustraciones, estados y transiciones; propone cómo construir el 3D con CSS/SVG antes de añadir dependencias.
4. Define rutas seguras para portada y dos vistas, sin perder la funcionalidad de `/api/v1/predict`.
5. Crea `docs/AGENT_IMPLEMENTATION_PLAN.md` y `docs/AGENT_TASKS.md`, con dependencias, riesgos, fases y criterios de prueba.
6. Deja preparado contexto persistente de proyecto usando reglas del IDE en el formato válido que verifiques.
7. Contrasta cada decisión con la consigna del Ing. Kenji: LLM real, 2 patrones, servicio original como herramienta, 5 pruebas y defensa de 2 minutos.

NO instalar paquetes, NO mover el frontend original, NO escribir implementación, NO hacer commits ni pushes en esta fase. Muéstrame el plan y DETENTE para revisión.
```

### PROMPT B — Después de aprobar la dirección visual y el plan

```text
Implementa solamente las fases aprobadas de `docs/SPEC_AGENTE_TRADINGJOURNAL_SDD.md` en orden, tarea por tarea.

Primero crea la PORTADA PREMIUM y comprueba su navegación en escritorio y móvil, con dos ilustraciones temáticas originales y dos accesos independientes. Preserva y compara el dashboard NLP original antes/después. No permitas superposiciones de textos, gráficos decorativos detrás de información ni fondos que afecten legibilidad.

Después integra el agente LLM con Tool Use real sobre el clasificador existente y Router y especialistas; coloca su UI en una vista NUEVA. Mantén separado el CSS/JS de cada módulo. Valida entradas, registra trazas y limita herramientas.

En cada tarea: ejecuta pruebas posibles, corrige defectos, genera evidencia visual y técnica, registra los archivos modificados y no marques la tarea como completada si falló. No se autorizan órdenes de trading ni costes de API sin consentimiento. Antes de instalar nuevas librerías importantes o realizar cambios invasivos, presenta la razón y la alternativa más simple.

Al finalizar, crea el informe, la matriz de pruebas y el guion de defensa de 2 minutos. Nunca inventes capturas, pruebas o predicciones.
```

---

## 11. CHECKLIST FINAL — DEFINICIÓN DE TERMINADO (DoD)

### Producto y presentación
- [ ] Existe un portal inicial con DOS elecciones nítidas y clicables.
- [ ] Cada opción usa ilustración propia, pertinente y técnicamente bien integrada.
- [ ] Existe diseño coherente con gradientes, contraste y profundidad 3D discreta.
- [ ] No hay elementos cortados, textos superpuestos, fondos confusos ni CTAs ilegibles.
- [ ] Animaciones degradan correctamente en móvil y reduced-motion.
- [ ] La primera vista original sigue funcionando íntegra.
- [ ] La segunda vista está separada y permite volver al portal.

### Backend/IA
- [ ] Se reutiliza el resultado REAL del clasificador original.
- [ ] El LLM local REAL toma una decisión sobre ruta/herramienta.
- [ ] Router y Tool Use se reconocen en código y trazas.
- [ ] No hay trading automático, probabilidades inventadas ni LLM simulado en la demostración real.
- [ ] Existen validaciones, límites, registro y manejo explícito de fallos.

### Examen
- [ ] Cinco pruebas reproducibles y con resultados observados.
- [ ] Pruebas antiguas y navegación visual revisadas.
- [ ] Informe técnico y diagrama de flujo preparados.
- [ ] Guion de defensa individual cabe en 2 minutos incluidas preguntas.
- [ ] El README explica cómo iniciar el proyecto y usar ambas vistas.

---

## 12. RECORDATORIO PARA EL TRABAJO FUTURO

En una versión posterior se puede estudiar un motor de análisis técnico para Deriv con H1/M15/M5, indicadores EMA 20/50/80, patrones de velas, estructuras, FVG, modelos predictivos separados, backtesting y alertas revisadas por el usuario. **No mezclar esos futuros requisitos con la entrega del examen.** El NLP actual analiza bitácoras, no predice la dirección de precios. Cualquier automatización de órdenes necesitará seguridad, controles de riesgo y ensayos extensos en demo.

**FIN DE LA ESPECIFICACIÓN.**
