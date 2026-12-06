## 🤖 Análisis de calidad con IA (claude-sonnet-4-6)

# Auditoría de Calidad — Proyecto **Azmuth**
*ISO/IEC 25010 · ISO/IEC 25023 — Generado: 2026-12-06*

---

## Dictamen general

El proyecto **Azmuth** alcanza una calificación de **79 / 100**, apoyada en una cobertura de pruebas del 89,28 %, cero defectos abiertos, análisis estático sin hallazgos (`ruff` sin errores) y una complejidad ciclomática predominantemente en rango A-B (94,36 %). Sin embargo, el DRE del 59,26 % —muy por debajo del umbral recomendado del 95 %— y un MTTD de casi 17 días revelan que el proceso de detección temprana de defectos necesita madurar antes de una liberación a producción amplia. **Se recomienda liberación condicionada**: el producto puede desplegarse en un entorno de acceso controlado (beta cerrada) mientras se implementan las mejoras de fiabilidad y DRE descritas en este informe.

---

## Idoneidad funcional

| Sub-característica | Métrica clave | Valor | Interpretación |
|---|---|---|---|
| **Completitud funcional** | Pruebas aprobadas / total | 711 / 720 (98,75 %) | Cobertura funcional muy alta; los 9 `xfail` son defectos conocidos y controlados |
| **Corrección funcional** | Defectos abiertos | 0 | Todos los defectos reportados han sido reparados |
| **Densidad de defectos** | Defectos / KLOC | 5,38 / KLOC | Aceptable para un proyecto de esta complejidad de integración |
| **Pertinencia funcional** | Cobertura de código | 89,28 % | Alta; sin embargo, `app_desktop.py` (49,44 %), `skills/_compat.py` (53,85 %) y `deepseek_ia.py` (62,92 %) tienen zonas funcionales poco validadas |

**Observaciones:**

- La distribución de defectos por archivo señala concentración en `main.py` (4), `servidor.py` (3) y `estado.py` (3), módulos de alto impacto en la operación del asistente.
- La fase de producción acumuló el mismo número de defectos que las pruebas (10 cada una), lo que indica que el filtro de QA prerelease no capturó la mitad de los problemas reales.
- Los módulos con cobertura por debajo del 75 % (`app_desktop.py`, `skills/_compat.py`, `deepseek_ia.py`, `voice.py` 72,88 %, `skills/web.py` 75 %) representan riesgo funcional latente.

---

## Fiabilidad

| Sub-característica | Métrica | Valor | Referencia / Interpretación |
|---|---|---|---|
| **Madurez** | Defectos abiertos | 0 | Producto estabilizado en defectos conocidos |
| **Madurez** | Defectos en producción | 10 / 27 (37 %) | Proporción alta; indica que la suite de pruebas no es suficientemente representativa del entorno real |
| **Disponibilidad** | MTTD | 399,88 h (≈ 16,7 días) | Muy elevado; los defectos tardan más de dos semanas en detectarse |
| **Tolerancia a fallos** | MTTR | 4,26 h (255 min) | Excelente; la corrección es ágil una vez detectado el fallo |
| **Recuperabilidad** | DRE (Defect Removal Efficiency) | **59,26 %** | ⚠️ Crítico — la industria recomienda ≥ 95 % antes de liberación |
| **Eficacia de pruebas** | Detectados en pruebas vs. producción | 50 / 50 | El filtro de pruebas y producción captura partes iguales del universo |
| **Cobertura de defectos graves** | Graves en pruebas / graves totales | 3 / 8 (37,5 %) | Solo se detectó antes de producción 1 de cada 3 defectos graves |

**Interpretación conjunta:** El MTTR de 4,26 h refleja un equipo reactivo y ágil. No obstante, el MTTD de 16,7 días y un DRE del 59,26 % —con solo el 37,5 % de defectos graves detectados en pruebas— constituyen el principal riesgo de fiabilidad del proyecto. El fallo en la detección temprana, especialmente de defectos graves, es la brecha más crítica a cerrar.

---

## Mantenibilidad

**Índice de mantenibilidad promedio:** 66,35 / 100 *(umbral recomendado: ≥ 65; Azmuth lo supera por escaso margen)*

### Distribución de complejidad ciclomática

| Rango | Funciones | % | Interpretación |
|---|---|---|---|
| **A** (1–5) | 313 | 80,26 % | Bajo riesgo, fáciles de mantener |
| **B** (6–10) | 55 | 14,10 % | Riesgo moderado, aceptable |
| **C** (11–15) | 22 | 5,64 % | Alto riesgo, candidatas a refactorización |
| **D** (16–20) | 0 | 0 % | — |
| **E / F** | 0 | 0 % | — |

> El 94,36 % de las funciones se encuentra en rangos A o B, lo cual es un resultado **muy positivo** para un proyecto de esta envergadura.

### Funciones prioritarias a refactorizar (Rango C)

| Prioridad | Archivo | Función | Línea | CC | Acción sugerida |
|---|---|---|---|---|---|
| 🔴 1 | `gemini.py` | `completar_stream` | 142 | 16 | Extraer manejo de errores y lógica de streaming a funciones auxiliares |
| 🔴 2 | `tematicas.py` | `_sintetizar` | 393 | 16 | Separar síntesis por tipo de respuesta en métodos específicos |
| 🔴 3 | `skills/tiempo.py` | `_pronostico` | 100 | 16 | Descomponer ramas de condición meteorológica en estrategias |
| 🟠 4 | `skills/apps_instaladas.py` | `intentar` | 210 | 15 | Dividir lógica de intento/reintento y de resolución de ruta |
| 🟠 5 | `cerebro.py` | `completar_stream` | 149 | 14 | Extraer gestión de contexto conversacional |
| 🟠 6 | `skills/recordatorios.py` | `intentar` | 96 | 14 | Separar parseo de fecha/hora de la lógica de scheduling |
| 🟡 7 | `cerebro.py` | `preguntar_flujo` | 220 | 13 | Simplificar árbol de decisión con tabla de despacho |
| 🟡 8 | `skills/apps_instaladas.py` | `resolver` | 166 | 13 | Desacoplar búsqueda de apps de la lógica de lanzamiento |
| 🟡 9 | `skills/multimedia.py` | `intentar` | 34 | 13 | Extraer casos por tipo de media |
| 🟡 10 | `skills/pestanas.py` | `intentar` | 36 | 13 | Dividir por acción sobre pestaña |

---

## Riesgos

| Riesgo | Probabilidad | Impacto | Acción preventiva |
|---|---|---|---|
| **DRE bajo (59,26 %)**: defectos graves llegan a producción sin detectarse | Alta | Alto | Ampliar suite con pruebas de integración orientadas a flujos de usuario reales; añadir mutation testing |
| **MTTD elevado (16,7 días)**: detección tardía de fallos | Alta | Alto | Implementar monitoreo activo en producción (logs estructurados + alertas automáticas) |
| **Cobertura insuficiente en módulos clave** (`app_desktop.py` 49 %, `voice.py` 73 %, `deepseek_ia.py` 63 %) | Media | Alto | Crear pruebas unitarias con mocks de hardware/API para elevar cobertura ≥ 80 % en cada archivo |
| **Defectos concentrados en `main.py` y `servidor.py`** (7 de 27 en módulos centrales) | Media | Alto | Revisión de código obligatoria (mínimo 2 revisores) para PRs que modifiquen estos archivos |
| **Desviación de estimación alta en sprints críticos** (Sprint 5: +60 %, Sprint 1: +40 %) | Media | Medio | Aplicar estimación por tres puntos con histórico propio; usar velocidad real de 7,45 pts/sprint como línea base |
| **Funciones con CC=16 sin cobertura de ramas completa** | Media | Medio | Exigir cobertura de ramas (branch coverage) ≥ 80 % en funciones con CC ≥ 10 como gate de CI |
| **10 defectos en producción vs. 10 en pruebas** | Alta | Medio | Incorporar pruebas de regresión automáticas tras cada hotfix de producción |
| **`skills/_compat.py` con 53,85 % de cobertura** (módulo de compatibilidad) | Baja | Alto | Incluir pruebas para rutas de compatibilidad de plataforma; documentar supuestos de entorno Windows |

---

## Plan de mejora

> Priorización: **P1** = bloqueante para liberación completa · **P2** = crítica para próximo sprint · **P3** = mejora continua

### P1 — Elevar el DRE al 85 %+ antes de la siguiente release
**Métrica que mejora:** `dre_porcentaje` (actual: 59,26 % → objetivo: ≥ 85 %)

Implementar **mutation testing** (con `mutmut` o `cosmic-ray`) sobre los módulos con defectos graves históricos (`cerebro.py`, `gemini.py`, `servidor.py`). Configurar como gate obligatorio en GitHub Actions: si el score de mutación cae por debajo del 70 %, el pipeline falla. Esto fuerza a que las pruebas existentes sean capaces de detectar variaciones de comportamiento reales, no solo ejecutar líneas.

---

### P2 — Reducir el MTTD de 16,7 días a menos de 5 días
**Métrica que mejora:** `mttd_horas` (actual: 399,88 h → objetivo: ≤ 120 h)

Integrar un sistema de **observabilidad en producción**: logging estructurado con `structlog`, captura de excepciones no manejadas con `Sentry` (plan gratuito disponible) y un dashboard mínimo de errores. Configurar alertas automáticas para excepciones no controladas y para tiempos de respuesta del asistente superiores a umbrales definidos. El MTTD caerá drásticamente al pasar de detección manual/reporte de usuario a detección automática.

---

### P3 — Elevar la cobertura de los 5 módulos por debajo del 75 %
**Métrica que mejora:** `cobertura.total` (actual: 89,28 % → objetivo: ≥ 92 %) y cobertura individual de `app_desktop.py`, `skills/_compat.py`, `deepseek_ia.py`, `voice.py`, `skills/web.py`

Crear pruebas unitarias con **mocking de dependencias externas** (`unittest.mock`, `pytest-mock`): simular el micrófono (`voice.py`), las respuestas de DeepSeek (`deepseek_ia.py`) y el navegador (`skills/web.py`). Para `app_desktop.py`, usar `pytest-qt` o mocks de `tkinter`/`wx`. Establecer como gate de CI que ningún archivo puede bajar del 75 % de cobertura de línea.

---

### P4 — Refactorizar las 3 funciones con CC=16 antes del siguiente release
**Métrica que mejora:** `complejidad.maxima` (actual: 16 → objetivo: ≤ 10) y `mantenibilidad_promedio` (actual: 66,35 → estimado: ≥ 70)

Aplicar las siguientes técnicas de refactorización a `gemini.completar_stream`, `tematicas._sintetizar` y `skills/tiempo._pronostico`: (a) **Extract Method** para separar bloques `if/elif` extensos en funciones con nombre semántico, (b) **Replace Conditional with Polymorphism** o tabla de despacho donde aplique. Cada refactorización debe ir acompañada de su prueba unitaria antes de modificar el código (TDD inverso). Meta: CC ≤ 10 en todas las funciones del top-10.

---

### P5 — Institucionalizar la estimación por tres puntos con histórico propio
**Métrica que mejora:** `desviacion.desviacion_porcentaje` (actual: 19,61 % → objetivo: ≤ 10 %)

Crear una **tabla de velocidad histórica** por categoría de módulo (núcleo, skills, DevOps, etc.) usando los datos reales de este proyecto (horas/punto por sprint: 0,88–2,0). En futuros proyectos, usar estos rangos como O/M/P en la estimación por tres puntos en lugar de juicio puro. Automatizar la captura de horas reales en el pipeline para actualizar la tabla al cierre de cada sprint, generando un activo organizacional de estimación.

---

## Estimación (juicio experto de la IA)

### Comparativa de técnicas

| Técnica | Total estimado (h) | Real (h) | Error absoluto | Error relativo |
|---|---|---|---|---|
| Juicio de expertos (promedio) | 110,5 | 122,0 | 11,5 h | 9,43 % |
| **Tres puntos (PERT)** | **114,68** | **122,0** | **7,32 h** | **6,00 %** |
| Puntos de función | 146,38 | 122,0 | 24,38 h | 19,98 % |
| Analogía | 245,18 | 122,0 | 123,18 h | 100,97 % |

### Técnica más cercana: **Tres puntos (PERT)**

La estimación por tres puntos PERT, con **114,68 horas** frente a las 122 reales, produjo el **menor error relativo (6,0 %)**, siendo además la única técnica cuyo intervalo de confianza al 95 % (104,03 h – 125,33 h) **contiene el valor real de 122 horas**.

**¿Por qué fue la más precisa?** Tres razones estructurales lo explican:

1. **Captura la incertidumbre por diseño.** Al solicitar estimaciones optimista, más probable y pesimista, el equipo articula explícitamente el riesgo técnico de cada módulo. En Azmuth, los módulos con mayor incertidumbre real (Interfaz/servidor, Núcleo de voz) tenían los rangos O–P más amplios, lo que permitió que la fórmula PERT "absorbiera" las desviaciones sin inflar el total.

2. **Combina juicio experto con cálculo estadístico**, mitigando el sesgo optimista que se observa en el alumno desarrollador (estimó 102 h, un 16,4 % por debajo de la realidad) al ponderar más el escenario pesimista.

3. **La analogía falló** porque el factor de ajuste de ×1,1 sobre un proyecto de referencia de 1 800 SLOC no fue suficiente para escalar a 5 015 SLOC con integraciones de APIs de voz e IA, subestimando la diferencia cualitativa de complejidad. Los **puntos de función** sobreestimaron posiblemente por una calibración conservadora del factor horas/PF (0,45 h/PF). La estimación por **tres puntos**, al partir de módulos reales y no de analogías externas, fue más sensible al contexto específico del proyecto.

> **Recomendación:** Para el siguiente proyecto, usar tres puntos como técnica primaria y ajustar el valor de M (más probable) con la velocidad histórica real (tabla del plan de mejora P5), lo que debería llevar el error por debajo del 5 %.
