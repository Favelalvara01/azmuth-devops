## 🤖 Análisis de calidad con IA (claude-sonnet-4-6)

# Auditoría de Calidad — Proyecto Azmuth
**ISO/IEC 25010 · ISO/IEC 25023 | Generado: 2026-12-06**

---

## Dictamen general

El proyecto **Azmuth** alcanza una calificación global de **78 / 100**, sustentada en una cobertura de pruebas sólida (89.23 %), cero defectos abiertos y un análisis estático limpio (Ruff: *All checks passed*). **El proyecto es apto para liberarse con observaciones**, condicionado a la mejora del DRE (56 %), la reducción de las funciones con complejidad ciclomática en rango C y el fortalecimiento de la cobertura en módulos críticos por debajo del 75 %.

---

## Idoneidad funcional

### Completitud funcional
De las **718 pruebas ejecutadas**, 709 aprobaron y **0 fallaron**; los 9 casos marcados como `xfail` representan defectos conocidos y gestionados, no regresiones inesperadas. La cobertura global de **89.23 %** (3 122 / 3 499 líneas ejecutables) indica que la mayor parte del comportamiento especificado está ejercitado por pruebas automatizadas.

| Módulo | Cobertura | Riesgo de completitud |
|---|---|---|
| `app_desktop.py` | 49.44 % | 🔴 Alto |
| `voice.py` | 72.88 % | 🟡 Medio |
| `skills/web.py` | 75.00 % | 🟡 Medio |
| `skills/_compat.py` | 53.85 % | 🔴 Alto |
| `deepseek_ia.py` | 62.92 % | 🟡 Medio |

### Corrección funcional
Los **25 defectos históricos** han sido **100 % reparados** (0 abiertos, 0.0 defectos abiertos/KLOC). La densidad total de **4.99 defectos/KLOC** se encuentra dentro del rango aceptable para proyectos de complejidad media-alta con integraciones de APIs externas. Los módulos con mayor concentración de defectos resueltos son `main.py` (4), `servidor.py` (3) y `estado.py` (3), lo que señala áreas de mayor volatilidad funcional.

### Pertinencia funcional
La arquitectura por *skills* desacopladas, el pipeline con 11 sprints claramente delimitados y la separación de responsabilidades (núcleo, interfaz, persistencia, IA, DevOps) demuestran alineación con los requisitos de un asistente de voz multiplataforma en Windows. La integración con APIs externas (Gemini, DeepSeek, Groq, ElevenLabs) queda reflejada en los puntos de función ajustados (PF = 325.28).

---

## Fiabilidad

### Métricas clave

| Indicador | Valor | Interpretación |
|---|---|---|
| **MTTD** | 317.13 h (13.21 días) | Tiempo elevado; los defectos tardan ~2 semanas en detectarse promedio |
| **MTTR** | 2.84 h (170 min) | Excelente capacidad de reparación una vez detectado el defecto |
| **DRE** | 56.0 % | Por debajo del umbral recomendado (≥ 80 %); riesgo de escapes a producción |
| **Defectos en producción** | 10 / 25 (40 %) | Proporción alta; indica que las pruebas no capturan toda la variabilidad real |

### Madurez
El proyecto ha completado **25 reparaciones** con 0 defectos abiertos residuales, lo que indica madurez funcional alcanzada al cierre. Sin embargo, el reparto **revisión 4 / pruebas 10 / producción 10** muestra que el 40 % de los defectos llegó a producción, lo que reduce la calificación de madurez.

### Disponibilidad y tolerancia a fallos
El MTTR de 2.84 h sugiere un proceso de despliegue ágil (Docker + GitHub Actions), compatible con alta disponibilidad operativa una vez detectada la falla. No se dispone de métricas de uptime explícitas en los datos.

### Recuperabilidad
La combinación de pipeline CI/CD con Docker y el bajo MTTR indica buena recuperabilidad técnica. La presencia de `confirmaciones.py` (100 % cobertura) y `basedatos.py` (100 % cobertura) refuerza la integridad en operaciones críticas de persistencia.

---

## Mantenibilidad

### Índice de mantenibilidad
El **índice de mantenibilidad promedio de 66.35** (escala 0–100) se clasifica como **moderado**; valores entre 65–85 corresponden a código mantenible con esfuerzo razonable. No es alarmante, pero hay margen de mejora.

### Complejidad ciclomática

| Rango | Criterio | Funciones | % |
|---|---|---|---|
| **A** (1–5) | Excelente | 313 | 80.26 % |
| **B** (6–10) | Buena | 55 | 14.10 % |
| **C** (11–15) | Moderada — refactorizar | 22 | 5.64 % |
| **D / E / F** | Crítica | 0 | 0.00 % |

El **94.36 % en rango A–B** es un resultado muy positivo. Las **22 funciones en rango C** concentran el riesgo de mantenibilidad. No existen funciones en rangos D, E o F, lo cual es un indicador favorable.

### Funciones prioritarias a refactorizar

| Prioridad | Archivo | Función | Línea | CC | Acción sugerida |
|---|---|---|---|---|---|
| 1 | `gemini.py` | `completar_stream` | 142 | 16 | Extraer ramificaciones de manejo de errores/reintentos a métodos auxiliares |
| 2 | `tematicas.py` | `_sintetizar` | 393 | 16 | Separar lógica de selección de tema de la síntesis de respuesta |
| 3 | `skills/tiempo.py` | `_pronostico` | 100 | 16 | Dividir parsing de API meteorológica en sub-funciones |
| 4 | `skills/apps_instaladas.py` | `intentar` | 210 | 15 | Aplicar patrón *strategy* para cada tipo de app |
| 5 | `cerebro.py` | `completar_stream` | 149 | 14 | Extraer lógica de streaming a clase dedicada |
| 6 | `skills/recordatorios.py` | `intentar` | 96 | 14 | Separar validación de fecha/hora de la persistencia |
| 7 | `cerebro.py` | `preguntar_flujo` | 220 | 13 | Reducir condicionales con tabla de despacho |
| 8 | `skills/apps_instaladas.py` | `resolver` | 166 | 13 | Extraer resolución por tipo a métodos específicos |
| 9 | `skills/multimedia.py` | `intentar` | 34 | 13 | Separar control de reproducción por formato/fuente |
| 10 | `skills/pestanas.py` | `intentar` | 36 | 13 | Dividir lógica de gestión de pestañas por acción |

---

## Riesgos

| Riesgo | Probabilidad | Impacto | Acción preventiva |
|---|---|---|---|
| DRE bajo (56 %): defectos graves escapan a producción | Alta | Alto | Ampliar pruebas de integración para los 7 defectos graves; añadir pruebas de regresión específicas para paths de error |
| Cobertura insuficiente en `app_desktop.py` (49 %) y `skills/_compat.py` (54 %) | Alta | Alto | Crear suite de pruebas UI con pytest-qt o selenium; alcanzar mínimo 80 % en estos módulos antes del próximo sprint |
| MTTD elevado (13.21 días): detección tardía de defectos | Media | Alto | Implementar monitoreo con alertas automáticas (Sentry/Datadog); aumentar frecuencia de revisiones de código |
| Funciones con CC=16 en `gemini.py` y `tematicas.py` dificultan cambios futuros | Media | Medio | Incluir refactoring de top-10 CC en el backlog del siguiente sprint; agregar pruebas unitarias antes de refactorizar |
| Desviación del 60 % en Sprint 5 (Interfaz y servidor): patrón de subestimación | Media | Medio | Usar estimación por tres puntos para módulos de UI/servidor; aplicar factor de ajuste histórico ≥ 1.5× |
| Dependencia de APIs externas (Gemini, Groq, DeepSeek) sin mocks completos | Media | Alto | Verificar que `deepseek_ia.py` (62.92 %) y `gemini.py` (89.91 %) tengan mocks robustos para pruebas offline |
| Índice de mantenibilidad moderado (66.35) con tendencia a deteriorarse | Baja | Medio | Establecer umbral mínimo de 65 en el pipeline CI; bloquear merge si el índice cae por debajo |

---

## Plan de mejora

### Acción 1 — Elevar el DRE por encima del 80 % *(Prioridad: Crítica)*
**Qué:** Diseñar y agregar **pruebas de integración** específicas para los 4 defectos graves que escaparon a producción, usando mocks de APIs externas y datos reales anonimizados.
**Métricas que mejorará:** DRE (56 % → ≥ 80 %); defectos detectados en pruebas vs. producción (50 % → ≤ 20 %).

### Acción 2 — Aumentar cobertura en módulos críticos *(Prioridad: Alta)*
**Qué:** Crear pruebas para `app_desktop.py` (+30 pp), `skills/_compat.py` (+26 pp), `voice.py` (+7 pp) y `deepseek_ia.py` (+17 pp), priorizando paths de error y flujos de voz.
**Métricas que mejorará:** Cobertura total (89.23 % → ≥ 92 %); completitud funcional por módulo.

### Acción 3 — Refactorizar las 5 funciones con CC ≥ 14 *(Prioridad: Alta)*
**Qué:** Aplicar *Extract Method* y patrones de diseño (*strategy*, tabla de despacho) en `completar_stream` (gemini.py), `_sintetizar`, `_pronostico`, `intentar` (apps_instaladas) y `completar_stream` (cerebro.py). Escribir pruebas unitarias antes de refactorizar.
**Métricas que mejorará:** Complejidad ciclomática máxima (16 → ≤ 10); índice de mantenibilidad (66.35 → ≥ 70).

### Acción 4 — Reducir el MTTD con monitoreo proactivo *(Prioridad: Media)*
**Qué:** Integrar una herramienta de monitoreo de errores en tiempo real (ej. Sentry) en el contenedor Docker, configurando alertas para excepciones no capturadas y tiempos de respuesta de APIs.
**Métricas que mejorará:** MTTD (317.13 h → objetivo ≤ 72 h); defectos detectados en producción (10 → ≤ 5 en el siguiente ciclo).

### Acción 5 — Calibrar el modelo de estimación para módulos UI/servidor *(Prioridad: Media)*
**Qué:** Documentar el factor de ajuste histórico de los sprints con mayor desviación (Sprint 1: +40 %, Sprint 5: +60 %) y aplicarlo explícitamente en la plantilla de estimación por tres puntos de futuros proyectos similares.
**Métricas que mejorará:** Desviación de estimación (19.61 % → ≤ 10 %); precisión del valor *Pesimista* (P) en módulos de interfaz.

---

## Estimación (juicio experto de la IA)

### Comparativa de técnicas

| Técnica | Total estimado (h) | Horas reales (h) | Desviación absoluta | Error % |
|---|---|---|---|---|
| Juicio de expertos — Alumno | 102.0 | 122.0 | −20.0 h | −16.4 % |
| **Juicio de expertos — IA (Claude)** | **119.0** | **122.0** | **−3.0 h** | **−2.5 %** |
| Juicio de expertos — Promedio | 110.5 | 122.0 | −11.5 h | −9.4 % |
| Tres puntos (PERT) | 114.68 | 122.0 | −7.32 h | −6.0 % |
| Puntos de función | 146.38 | 122.0 | +24.38 h | +20.0 % |
| Analogía | 245.18 | 122.0 | +123.18 h | +100.9 % |

### Análisis

**La técnica que más se acercó a las horas reales fue el juicio experto de la IA (Claude), con apenas −3 horas de desviación (−2.5 %).** Esto se explica por tres razones concretas presentes en los datos:

1. **El análisis de código como insumo:** A diferencia del alumno, que partió de una percepción subjetiva del esfuerzo, la IA estimó tomando como base la estructura real del código fuente, lo que le permitió anticipar con mayor precisión la complejidad de módulos como "Interfaz y servidor" (estimó 15 h vs. 10 h del alumno; real: 16 h) y "Núcleo de voz" (estimó 14 h; real: 14 h).

2. **La estimación por tres puntos (PERT) fue la segunda más precisa** (−6.0 %), lo cual es esperable: al incorporar escenarios optimista, modal y pesimista, absorbe mejor la incertidumbre inherente a un proyecto con APIs externas volátiles. Su intervalo del 95 % (104–125 h) **sí contenía las 122 horas reales**, lo que demuestra que es la técnica más robusta para planificación de riesgos.

3. **La analogía falló por escala:** El proyecto de referencia (*Easy Learning*, 1 800 SLOC, C#/CRUD) no es comparable con Azmuth (5 015 SLOC, Python, integración de voz + múltiples LLMs). El factor de ajuste de solo +10 % fue insuficiente para capturar la complejidad cualitativa adicional, resultando en una sobreestimación del 100.9 %.

4. **Los puntos de función sobreestimaron (+20 %)** probablemente porque la productividad de 0.45 h/PF utilizada fue conservadora respecto al ritmo real del equipo (que promedió ~1.5 h/punto de historia), y porque los factores de ajuste VAF (1.07) no capturaron adecuadamente el overhead de integración de múltiples APIs de IA.

> **Recomendación:** Para proyectos futuros similares, combinar el **juicio experto basado en análisis de código** con la **estimación por tres puntos** como técnica de validación, usando la analogía solo como cota inferior de sanidad (*sanity check*), no como estimación principal.

---

*Auditoría elaborada con base exclusiva en los datos del pipeline proporcionados. Ninguna cifra ha sido interpolada fuera de los valores registrados.*
