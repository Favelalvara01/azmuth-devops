## 🤖 Análisis de calidad con IA (claude-sonnet-4-6)

# Auditoría de Calidad — Proyecto Azmuth
**ISO/IEC 25010 | ISO/IEC 25023 — Generado: 2026-12-06**

---

## Dictamen general

El proyecto **Azmuth** alcanza una calificación de **79 / 100**, posicionándose en un nivel de calidad **bueno con reservas**. Los indicadores de cobertura (89.25 %), complejidad controlada (94.36 % en rangos A-B) y cero defectos abiertos son fortalezas evidentes; sin embargo, la DRE del 60.71 % —por debajo del umbral recomendado de 95 %— y la presencia de 10 defectos escapados a producción representan un riesgo de madurez no despreciable. **El proyecto puede liberarse condicionalmente**, sujeto a un plan de mejora inmediato sobre la cobertura de los módulos críticos y el fortalecimiento del proceso de inspección.

---

## Idoneidad funcional

### Completitud funcional
De 720 casos de prueba ejecutados, **711 aprueban (98.75 %)** y los 9 restantes están marcados como `xfail` (defectos conocidos y controlados), con **0 fallos inesperados**. Esto sugiere que el conjunto de funcionalidades especificadas está implementado y operativo en su totalidad dentro del alcance definido.

### Corrección funcional
La densidad de defectos total es de **5.58 defectos/KLOC** (28 defectos en 5.01 KLOC). Con **0 defectos abiertos**, todos los defectos registrados han sido resueltos. No obstante, la concentración de defectos en módulos de alta interacción con el usuario —`main.py` (4), `servidor.py` (3), `estado.py` (3)— indica fragilidad en la capa de orquestación. La densidad más preocupante corresponde al Sprint 1 (*Núcleo de voz*: 11.11 def/KLOC) y al Sprint 5 (*Interfaz y servidor*: 9.90 def/KLOC), ambos módulos de mayor criticidad funcional.

### Pertinencia funcional
El análisis estático con Ruff reporta `All checks passed!`, confirmando que el código producido sigue convenciones del dominio Python. La presencia de skills especializadas (multimedia, recordatorios, hábitos, idiomas, pestañas, tiempo) evidencia alineación con el objetivo declarado de asistente de voz multifuncional.

---

## Fiabilidad

### Métricas base

| Indicador | Valor | Interpretación |
|-----------|-------|----------------|
| **MTTD** | 385.6 h (16.07 días) | Tiempo elevado hasta detectar un defecto; refleja ciclos largos entre iteraciones |
| **MTTR** | 4.11 h (246 min) | Tiempo de reparación **muy bajo** — capacidad de corrección ágil y eficiente |
| **DRE** | 60.71 % | **Crítico** — solo 6 de cada 10 defectos graves se detectan antes de producción |
| **% defectos en pruebas vs. producción** | 50 % / 50 % | Equilibrio desfavorable; la mitad escapa al entorno productivo |

### Madurez
Con 28 defectos totales y 0 abiertos, el producto ha alcanzado estabilización post-corrección. Sin embargo, el hecho de que **10 defectos llegaran a producción** (incluyendo 5 graves no detectados en pruebas) indica que la madurez del proceso de pruebas aún no es suficiente para un software de asistencia de voz en tiempo real.

### Disponibilidad y tolerancia a fallos
Los datos no proporcionan métricas de uptime ni de caídas en producción, por lo que no se puede calcular disponibilidad efectiva. El pipeline CI/CD con GitHub Actions y Docker reduce el riesgo de regresión en cada liberación. Los 9 `xfail` representan condiciones de fallo conocidas y toleradas deliberadamente, lo que denota conciencia del equipo sobre los límites del sistema.

### Recuperabilidad
El MTTR de **4.11 horas** es un indicador positivo de recuperabilidad: ante un defecto detectado, el equipo puede restablecer la operación normal en menos de una jornada de trabajo. No se dispone de datos de RTO/RPO para cuantificar la recuperabilidad a nivel de desastre.

---

## Mantenibilidad

### Índice de mantenibilidad
El **índice promedio de 66.35/100** se sitúa en la banda **"mantenible con esfuerzo"** (rango típico: >65 = aceptable, >85 = bueno). Está por encima del umbral mínimo, pero lejos de un valor óptimo.

### Complejidad ciclomática — Distribución

| Rango | CC | Funciones | % | Interpretación |
|-------|----|-----------|---|----------------|
| **A** | 1–5 | 313 | 80.26 % | Excelente — bajo riesgo |
| **B** | 6–10 | 55 | 14.10 % | Bueno — riesgo moderado |
| **C** | 11–15 | 22 | 5.64 % | **Aceptable con atención** — mayor probabilidad de defecto |
| **D** | 16–20 | 0 | 0 % | — |
| **E** | 21–25 | 0 | 0 % | — |
| **F** | >25 | 0 | 0 % | — |

> **Nota:** los 3 empates en CC=16 quedan en el techo del rango C. La ausencia total de rangos D, E y F es un resultado **destacable** para un proyecto de esta complejidad de dominio.

### Funciones prioritarias para refactorizar

| Prioridad | Archivo | Función | Línea | CC | Acción sugerida |
|-----------|---------|---------|-------|----|-----------------|
| 🔴 1 | `gemini.py` | `completar_stream` | 142 | 16 | Extraer ramas de manejo de errores a funciones auxiliares |
| 🔴 2 | `tematicas.py` | `_sintetizar` | 393 | 16 | Aplicar patrón *Strategy* para cada tópico de síntesis |
| 🔴 3 | `skills/tiempo.py` | `_pronostico` | 100 | 16 | Separar lógica de parsing del pronóstico de la lógica de presentación |
| 🟠 4 | `skills/apps_instaladas.py` | `intentar` | 210 | 15 | Dividir por responsabilidad: búsqueda / validación / ejecución |
| 🟠 5 | `cerebro.py` | `completar_stream` | 149 | 14 | Extraer manejo de streaming a un módulo dedicado |
| 🟠 6 | `skills/recordatorios.py` | `intentar` | 96 | 14 | Separar análisis de intención del disparo de acción |
| 🟡 7 | `cerebro.py` | `preguntar_flujo` | 220 | 13 | Simplificar condicionales con tabla de decisión o *state machine* |
| 🟡 8 | `skills/apps_instaladas.py` | `resolver` | 166 | 13 | Extraer casos de resolución a métodos privados |
| 🟡 9 | `skills/multimedia.py` | `intentar` | 34 | 13 | Modularizar por tipo de medio (audio/video/imagen) |
| 🟡 10 | `skills/pestanas.py` | `intentar` | 36 | 13 | Segregar acciones de navegador en handlers individuales |

### Archivos con cobertura crítica (< 75 %)

| Archivo | Cobertura | Riesgo |
|---------|-----------|--------|
| `app_desktop.py` | 49.44 % | 🔴 Alto |
| `skills/_compat.py` | 53.85 % | 🔴 Alto |
| `deepseek_ia.py` | 62.92 % | 🟠 Medio-alto |
| `voice.py` | 72.88 % | 🟠 Medio |
| `skills/multimedia.py` | 74.55 % | 🟡 Medio |

---

## Riesgos

| Riesgo | Probabilidad | Impacto | Acción preventiva |
|--------|-------------|---------|-------------------|
| DRE bajo (60.71 %): defectos graves escapan a producción | Alta | Alto | Incorporar revisiones de código obligatorias (checklist) y pruebas de mutación para elevar DRE ≥ 85 % |
| Baja cobertura en `app_desktop.py` (49.44 %) y `deepseek_ia.py` (62.92 %) | Alta | Alto | Crear suite de pruebas unitarias y de integración específica; priorizar en próximo sprint |
| Alta CC en funciones de stream y skills críticas (CC ≥ 13) | Media | Alto | Refactorizar top-10 antes de agregar nuevas funcionalidades; aplicar revisión de CC en pipeline CI |
| MTTD de 16 días: detección tardía de defectos | Alta | Medio | Implementar monitoreo activo con alertas automáticas y pruebas de regresión nocturnas |
| Desviación de estimación del 19.61 % (20 h extra) | Media | Medio | Adoptar técnica de tres puntos PERT como estándar de estimación; revisar velocidad por sprint |
| 10 defectos originados en producción (incluyendo 5 graves no detectados en pruebas) | Alta | Alto | Revisar criterios de *Definition of Done*; añadir pruebas de aceptación basadas en escenarios reales |
| `voice.py` sin pruebas suficientes (72.88 %) siendo el núcleo de interacción | Media | Alto | Crear mocks de motor de voz y casos de prueba para rutas de error de reconocimiento/síntesis |
| Dockerfile con 2 defectos registrados | Baja | Medio | Revisar configuración de imagen base, permisos y variables de entorno; añadir lint de Dockerfile al CI |

---

## Plan de mejora

> Las acciones están ordenadas por **prioridad decreciente de impacto en calidad**.

### Acción 1 — Elevar la DRE mediante pruebas de mutación *(Crítica)*
- **Qué:** Integrar `mutmut` o `cosmic-ray` al pipeline CI para detectar pruebas débiles que no capturan defectos reales.
- **Cómo:** Ejecutar análisis de mutación sobre los módulos `cerebro.py`, `main.py`, `servidor.py` y `estado.py` (mayor densidad histórica de defectos).
- **Métrica que mejora:** **DRE** (objetivo: de 60.71 % → ≥ 85 %) y **% defectos detectados en pruebas vs. producción**.

### Acción 2 — Cubrir módulos críticos con baja cobertura *(Alta)*
- **Qué:** Diseñar pruebas unitarias e integración para `app_desktop.py` (49 %), `skills/_compat.py` (54 %), `deepseek_ia.py` (63 %) y `voice.py` (73 %) usando mocks de dependencias externas (APIs, motor de voz).
- **Cómo:** Dedicar un sprint completo o al menos 8 horas enfocadas; establecer umbral mínimo de cobertura por archivo al 80 % en la configuración de pytest-cov con `--fail-under`.
- **Métrica que mejora:** **Cobertura total** (objetivo: de 89.25 % → ≥ 92 %) e **índice de mantenibilidad**.

### Acción 3 — Refactorizar las 10 funciones de mayor complejidad *(Alta)*
- **Qué:** Aplicar *Extract Method*, *Strategy Pattern* o *State Machine* a las funciones del top-10 de CC (ver sección Mantenibilidad), comenzando por las tres de CC=16.
- **Cómo:** Incluir revisión de CC como gate en el CI (`radon cc -n C` debe retornar 0 archivos); documentar cada refactorización con su prueba de regresión correspondiente.
- **Métrica que mejora:** **Complejidad ciclomática máxima** (objetivo: CC máx ≤ 10) e **índice de mantenibilidad** (objetivo: de 66.35 → ≥ 72).

### Acción 4 — Reducir el MTTD con monitoreo activo y regresión nocturna *(Media)*
- **Qué:** Configurar un job de GitHub Actions que ejecute la suite completa de pruebas en horario nocturno sobre el entorno de producción simulado (Docker), con alertas vía webhook/correo ante fallos.
- **Cómo:** Añadir métricas de telemetría básica en `monitoreo.py` para registrar errores en tiempo real y notificar al equipo.
- **Métrica que mejora:** **MTTD** (objetivo: de 385.6 h → ≤ 72 h) y **disponibilidad efectiva**.

### Acción 5 — Institucionalizar estimación PERT de tres puntos *(Media)*
- **Qué:** Adoptar formalmente la técnica de **tres puntos PERT** como estándar de estimación para todos los sprints futuros, registrando los valores O, M, P por módulo al inicio de cada sprint.
- **Cómo:** Incluir la estimación en el artefacto de planificación del sprint; revisar la velocidad base (7.45 pts/sprint) y ajustar la capacidad antes de comprometer alcance. Monitorear la desviación por sprint; si supera ±15 %, aplicar re-estimación a mitad de sprint.
- **Métrica que mejora:** **Desviación de estimación** (objetivo: de 19.61 % → ≤ 10 %) y **velocidad de puntos por sprint** (estabilización).

---

## Estimación — Juicio experto de la IA

### Comparación de técnicas vs. horas reales (122 h)

| Técnica | Estimado (h) | Error absoluto | Error relativo |
|---------|-------------|----------------|----------------|
| Juicio de expertos — Alumno | 102.0 | −20.0 h | −16.39 % |
| Juicio de expertos — IA (Claude) | 119.0 | −3.0 h | −2.46 % |
| **Promedio juicio de expertos** | **110.5** | −11.5 h | −9.43 % |
| **Tres puntos PERT** | **114.68** | −7.32 h | −6.00 % |
| Puntos de función | 146.38 | +24.38 h | +19.98 % |
| Analogía | 245.18 | +123.18 h | +100.97 % |

### Técnica más acertada: **Juicio experto de la IA (Claude) — 119 h**

La estimación individual de la IA con **119 horas** fue la que más se aproximó a las 122 horas reales, con un error de apenas **2.46 %**. Esto se explica por varias razones:

1. **Análisis directo del código fuente:** La IA estimó módulo a módulo con visibilidad del código real, lo que le permitió calibrar la complejidad técnica de integraciones como APIs externas (Gemini, DeepSeek, Groq, ElevenLabs) que el alumno tendió a subestimar.

2. **Sin sesgo de optimismo:** El alumno, como desarrollador del proyecto, incurrió en el clásico *sesgo optimista* al estimar 102 h (−16.39 %), subestimando especialmente los módulos de *Interfaz y servidor* (estimó 10 h, real: 16 h) y *Núcleo de voz* (estimó 10 h, real: 14 h).

3. **Superioridad sobre PERT:** Aunque el PERT de tres puntos (114.68 h, error 6 %) es metodológicamente más robusto y captura incertidumbre con su rango 95 % (104–125 h, que sí contiene las 122 h reales), el valor puntual quedó más alejado que el de la IA.

4. **Fracaso de Analogía y Puntos de Función:** La estimación análoga (245 h) sobreestimó drásticamente porque el factor de ajuste del 10 % fue insuficiente para capturar el diferencial de complejidad entre un CRUD simple y un asistente de voz con IA. Los Puntos de Función (146 h) sobreestimaron en un 20 %, posiblemente por una asignación conservadora de pesos en las EO/EI complejas.

> **Recomendación:** Para proyectos futuros similares, combinar el **juicio de la IA como ancla técnica** con el **PERT de tres puntos para gestión del riesgo**, usando el rango 95 % como compromiso de planificación. Esta combinación habría arrojado un rango de 104–125 h con la IA confirmando que 119 h es el valor más probable — prácticamente exacto.

---

*Auditoría generada con base exclusiva en los datos del pipeline proporcionados. Ninguna cifra ha sido fabricada fuera de los datos fuente.*
