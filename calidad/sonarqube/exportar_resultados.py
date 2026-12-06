"""
Exporta los resultados del análisis de SonarQube a archivos del repositorio
(para el informe de calidad): puerta de calidad, medidas globales, issues,
security hotspots y medidas por archivo, más un resumen en Markdown.

Uso:  python calidad/sonarqube/exportar_resultados.py --url http://localhost:9000 \
          --usuario admin --clave ... --salida calidad/sonarqube/resultados
"""
import argparse
import json
import os
import time
from collections import Counter

import requests

PROYECTO = "azmuth"
METRICAS = [
    "alert_status", "quality_gate_details", "ncloc", "lines", "files", "functions", "classes", "statements",
    "complexity", "cognitive_complexity", "bugs", "vulnerabilities", "code_smells", "security_hotspots",
    "security_hotspots_reviewed", "reliability_rating", "security_rating", "security_review_rating",
    "sqale_rating", "sqale_index", "sqale_debt_ratio", "coverage", "line_coverage", "branch_coverage",
    "lines_to_cover", "uncovered_lines", "conditions_to_cover", "uncovered_conditions",
    "duplicated_lines_density", "duplicated_lines", "duplicated_blocks", "comment_lines_density",
    "tests", "test_errors", "test_failures", "skipped_tests", "test_success_density", "test_execution_time",
    "reliability_remediation_effort", "security_remediation_effort",
    "software_quality_reliability_rating", "software_quality_security_rating",
    "software_quality_maintainability_rating", "software_quality_reliability_issues",
    "software_quality_security_issues", "software_quality_maintainability_issues",
]
METRICAS_ARCHIVO = "ncloc,complexity,cognitive_complexity,coverage,bugs,vulnerabilities,code_smells,duplicated_lines_density"


class Sonar:
    def __init__(self, url, usuario, clave):
        self.url, self.s = url.rstrip("/"), requests.Session()
        self.s.auth = (usuario, clave)

    def get(self, ruta, **params):
        r = self.s.get(f"{self.url}/api/{ruta}", params=params, timeout=60)
        r.raise_for_status()
        return r.json()


def esperar_analisis(sonar, tarea=None, limite=600):
    """Espera a que el Compute Engine termine de procesar el análisis."""
    fin = time.time() + limite
    while time.time() < fin:
        if tarea:
            estado = sonar.get("ce/task", id=tarea)["task"]["status"]
        else:
            datos = sonar.get("ce/component", component=PROYECTO)
            estado = "PENDING" if datos.get("queue") else (datos.get("current") or {}).get("status", "PENDING")
        if estado in ("SUCCESS", "FAILED", "CANCELED"):
            print("Análisis procesado:", estado)
            return estado
        time.sleep(3)
    raise TimeoutError("SonarQube no terminó de procesar el análisis")


def tarea_del_scanner():
    ruta = os.path.join(".scannerwork", "report-task.txt")
    if os.path.exists(ruta):
        for linea in open(ruta, encoding="utf-8"):
            if linea.startswith("ceTaskId="):
                return linea.split("=", 1)[1].strip()
    return None


def todos(sonar, ruta, clave_lista, **params):
    pagina, salida = 1, []
    while True:
        datos = sonar.get(ruta, p=pagina, ps=500, **params)
        salida += datos.get(clave_lista, [])
        total = datos.get("paging", datos).get("total", 0)
        if pagina * 500 >= total or not datos.get(clave_lista):
            return salida, datos
        pagina += 1


def exportar(sonar, salida):
    """Descarga todo de la API y lo guarda en `salida`; devuelve lo necesario para el resumen."""
    def guardar(nombre, datos):
        with open(os.path.join(salida, nombre), "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)

    gate = sonar.get("qualitygates/project_status", projectKey=PROYECTO)
    guardar("puerta_calidad.json", gate)
    guardar("puerta_calidad_definicion.json", sonar.get("qualitygates/show", name="Azmuth"))

    disponibles = {m["key"] for m in todos(sonar, "metrics/search", "metrics")[0]}
    pedir = [m for m in METRICAS if m in disponibles]
    comp = sonar.get("measures/component", component=PROYECTO, metricKeys=",".join(pedir))
    medidas = {m["metric"]: m.get("value") for m in comp["component"]["measures"]}
    version = requests.get(f"{sonar.url}/api/server/version", timeout=30).text
    guardar("medidas.json", {"version_sonarqube": version, "medidas": medidas})

    issues, datos_issues = todos(sonar, "issues/search", "issues", componentKeys=PROYECTO,
                                 resolved="false", facets="types,severities,rules,impactSeverities")
    campos = ("key", "rule", "severity", "type", "component", "line", "message", "effort", "tags", "impacts",
              "cleanCodeAttributeCategory")
    guardar("issues.json", {"total": len(issues), "facetas": datos_issues.get("facets", []),
                            "issues": [{k: i.get(k) for k in campos} for i in issues]})

    try:
        hotspots, _ = todos(sonar, "hotspots/search", "hotspots", projectKey=PROYECTO)
    except requests.HTTPError:
        hotspots = []
    campos_h = ("key", "component", "line", "message", "vulnerabilityProbability", "securityCategory", "status", "ruleKey")
    guardar("hotspots.json", [{k: h.get(k) for k in campos_h} for h in hotspots])

    archivos, _ = todos(sonar, "measures/component_tree", "components", component=PROYECTO,
                        qualifiers="FIL", metricKeys=METRICAS_ARCHIVO)
    por_archivo = [{"archivo": c["path"], **{m["metric"]: m.get("value") for m in c.get("measures", [])}}
                   for c in archivos]
    guardar("archivos.json", sorted(por_archivo, key=lambda x: -float(x.get("ncloc") or 0)))
    return version, gate, pedir, medidas, issues, hotspots


def resumen(version, gate, pedir, medidas, issues, hotspots) -> str:
    nota = {"1.0": "A", "2.0": "B", "3.0": "C", "4.0": "D", "5.0": "E"}
    lineas = [f"# Resultados de SonarQube {version} — proyecto azmuth", "",
              f"**Puerta de calidad (Azmuth): {gate['projectStatus']['status']}**", "",
              "| Condición | Valor real | Umbral | Estado |", "|---|---|---|---|"]
    lineas += [f"| {c['metricKey']} | {c.get('actualValue')} | {c['comparator']} {c.get('errorThreshold')} | {c['status']} |"
               for c in gate["projectStatus"].get("conditions", [])]
    lineas += ["", "| Medida | Valor |", "|---|---|"]
    lineas += [f"| {k} | {nota.get(medidas[k], medidas[k]) if k.endswith('rating') else medidas[k]} |"
               for k in pedir if k in medidas and k != "quality_gate_details"]
    lineas += ["", f"Issues abiertos: {len(issues)} — por tipo {dict(Counter(i.get('type') for i in issues))}"
                   f" — por severidad {dict(Counter(i.get('severity') for i in issues))}",
               f"Security hotspots: {len(hotspots)}", "", "Reglas más frecuentes:"]
    lineas += [f"- {r}: {n}" for r, n in Counter(i.get("rule") for i in issues).most_common(10)]
    return "\n".join(lineas) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:9000")
    ap.add_argument("--usuario", default="admin")
    ap.add_argument("--clave", required=True)
    ap.add_argument("--salida", default="calidad/sonarqube/resultados")
    a = ap.parse_args()
    os.makedirs(a.salida, exist_ok=True)
    sonar = Sonar(a.url, a.usuario, a.clave)
    esperar_analisis(sonar, tarea_del_scanner())
    texto = resumen(*exportar(sonar, a.salida))
    with open(os.path.join(a.salida, "resumen.md"), "w", encoding="utf-8") as f:
        f.write(texto)
    print(texto)


if __name__ == "__main__":
    main()
