# Calidad: SonarQube + Selenium

Carpeta del **informe técnico de calidad** de Azmuth.

| Carpeta / archivo | Qué contiene | Quién lo genera |
|---|---|---|
| `sonarqube/preparar_servidor.sh` | Cambia la contraseña inicial, crea el proyecto, el token y la puerta de calidad **Azmuth** | pipeline `sonarqube.yml` |
| `sonarqube/exportar_resultados.py` | Descarga de la API de SonarQube la puerta de calidad, medidas, issues, hotspots y medidas por archivo | pipeline |
| `sonarqube/capturas_sonarqube.py` | Capturas del panel web de SonarQube con Selenium | pipeline |
| `sonarqube/resultados/` | `resumen.md`, JSON y `capturas/*.png` del último análisis | pipeline (commit automático `[skip ci]`) |
| `selenium/evidencias/` | Capturas de los 12 casos CP-SEL de `tests/selenium/` | pipeline |
| `pruebas/` | `pruebas.xml` (JUnit) y `coverage.json` de la suite completa | pipeline |

## Puerta de calidad "Azmuth" (umbrales de aprobación)

| Métrica de SonarQube | Condición para aprobar |
|---|---|
| Cobertura (`coverage`) | ≥ 80 % |
| Líneas duplicadas (`duplicated_lines_density`) | ≤ 3 % |
| Fiabilidad (`reliability_rating`) | A |
| Seguridad (`security_rating`) | A |
| Mantenibilidad (`sqale_rating`) | A |

## Correr SonarQube en la VM (opcional, para la demostración en clase)

```bash
docker run -d --name sonarqube -p 9000:9000 -e SONAR_ES_BOOTSTRAP_CHECKS_DISABLE=true sonarqube:community
NUEVA_CLAVE='Una-Clave-Larga-2026!' bash calidad/sonarqube/preparar_servidor.sh   # imprime SONAR_TOKEN
pytest --cov --cov-report=xml:reports/coverage.xml --junitxml=reports/pruebas.xml
pip install pysonar && pysonar -Dsonar.host.url=http://localhost:9000 -Dsonar.token=<SONAR_TOKEN>
```
