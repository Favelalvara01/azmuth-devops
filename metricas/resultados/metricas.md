## 📊 Métricas de calidad — Azmuth

_Generado: 2026-12-06 23:19_

### Métricas de producto

| Métrica | Valor |
|---|---|
| Complejidad ciclomática promedio | 3.67 (390 funciones) |
| Complejidad máxima | 16 |
| Funciones en rango A-B (simples) | 94.36 % |
| Cobertura de código | 89.28 % |
| Tamaño | 5015 SLOC (5.01 KLOC) |
| Densidad de defectos | 5.38 defectos/KLOC |
| Defectos abiertos | 0 (0.0/KLOC) |
| Índice de mantenibilidad promedio | 66.35 |

**Funciones más complejas**

| Archivo | Función | CC | Rango |
|---|---|---|---|
| gemini.py | completar_stream | 16 | C |
| tematicas.py | _sintetizar | 16 | C |
| skills/tiempo.py | _pronostico | 16 | C |
| skills/apps_instaladas.py | intentar | 15 | C |
| cerebro.py | completar_stream | 14 | C |
| skills/recordatorios.py | intentar | 14 | C |
| cerebro.py | preguntar_flujo | 13 | C |
| skills/apps_instaladas.py | resolver | 13 | C |
| skills/multimedia.py | intentar | 13 | C |
| skills/pestanas.py | intentar | 13 | C |

### Métricas de proceso

| Métrica | Valor |
|---|---|
| Tiempo medio de detección (MTTD) | 399.88 h (16.66 días) |
| Tiempo medio de reparación (MTTR) | 4.26 h (255 min) |
| Defectos detectados en pruebas | 10 |
| Eficiencia de remoción antes de producción (DRE) | 59.26 % |
| Defectos por fase | {'revision': 6, 'pruebas': 10, 'produccion': 10} |
| Pruebas automatizadas | 711/720 aprobadas, 0 fallidas, 9 defectos conocidos (xfail) |

### Métricas de proyecto

| Métrica | Valor |
|---|---|
| Eficacia de la revisión | 22.22 % (6/27) |
| Desviación total de tiempo | 19.61 % (122.0 h reales vs 102.0 h) |
| Velocidad promedio | 7.45 puntos/sprint |

| Sprint | Módulo | Est. (h) | Real (h) | Desv. % | SLOC | Defectos | Def/KLOC |
|---|---|---|---|---|---|---|---|
| 1 | Nucleo de voz | 10.0 | 14.0 | 40.0 | 450 | 5 | 11.11 |
| 2 | Skills basicas | 12.0 | 15.0 | 25.0 | 468 | 5 | 10.68 |
| 3 | Control del sistema | 14.0 | 18.0 | 28.57 | 405 | 3 | 7.41 |
| 4 | IA y memoria | 12.0 | 13.0 | 8.33 | 603 | 1 | 1.66 |
| 5 | Interfaz y servidor | 10.0 | 16.0 | 60.0 | 808 | 8 | 9.9 |
| 6 | Persistencia SQLite | 6.0 | 5.0 | -16.67 | 236 | 0 | 0.0 |
| 7 | DevOps | 8.0 | 9.0 | 12.5 | 0 | 1 | N/A |
| 8 | Modo escritorio y apps | 10.0 | 12.0 | 20.0 | 392 | 0 | 0.0 |
| 9 | Correccion de defectos | 4.0 | 3.0 | -25.0 | 0 | 0 | N/A |
| 10 | Calidad y seguridad | 8.0 | 7.0 | -12.5 | 157 | 0 | 0.0 |
| 11 | Nuevas funciones | 8.0 | 10.0 | 25.0 | 235 | 1 | 4.26 |
