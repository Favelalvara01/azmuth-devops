"""
Toma capturas del panel web de SonarQube con Selenium (evidencia para el
informe de calidad): resumen del proyecto, issues, cobertura, duplicación,
complejidad, security hotspots, código y puerta de calidad.

Uso: python calidad/sonarqube/capturas_sonarqube.py --url http://localhost:9000 --clave ... \
         --salida calidad/sonarqube/resultados/capturas
"""
import argparse
import os
import time

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

PAGINAS = [
    ("01_resumen_proyecto", "/dashboard?id=azmuth&codeScope=overall"),
    ("02_issues", "/project/issues?id=azmuth&resolved=false"),
    ("03_cobertura", "/component_measures?id=azmuth&metric=coverage&view=list"),
    ("04_duplicacion", "/component_measures?id=azmuth&metric=duplicated_lines_density&view=list"),
    ("05_complejidad", "/component_measures?id=azmuth&metric=complexity&view=list"),
    ("06_mantenibilidad", "/component_measures?id=azmuth&metric=sqale_index&view=list"),
    ("07_security_hotspots", "/security_hotspots?id=azmuth"),
    ("08_codigo", "/code?id=azmuth"),
    ("09_puerta_calidad", "/quality_gates/show/Azmuth"),
    ("10_actividad", "/project/activity?id=azmuth"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:9000")
    ap.add_argument("--usuario", default="admin")
    ap.add_argument("--clave", required=True)
    ap.add_argument("--salida", default="calidad/sonarqube/resultados/capturas")
    a = ap.parse_args()
    os.makedirs(a.salida, exist_ok=True)

    op = webdriver.ChromeOptions()
    for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--window-size=1600,1000", "--lang=es-MX"):
        op.add_argument(arg)
    d = webdriver.Chrome(options=op)
    d.set_window_size(1600, 1000)
    try:
        d.get(a.url + "/sessions/new")
        espera = WebDriverWait(d, 60)
        espera.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[name='login'], input#login-input, input#login")))
        usuario = d.find_element(By.CSS_SELECTOR, "input[name='login'], input#login-input, input#login")
        clave = d.find_element(By.CSS_SELECTOR, "input[name='password'], input#password-input, input#password")
        usuario.send_keys(a.usuario)
        clave.send_keys(a.clave)
        clave.send_keys(Keys.ENTER)
        espera.until(lambda drv: "/sessions/new" not in drv.current_url)
        print("Sesión iniciada en SonarQube")
    except Exception as e:  # se sigue como anónimo (el proyecto es público)
        print("No se pudo iniciar sesión, se capturará como anónimo:", e)

    for nombre, ruta in PAGINAS:
        d.get(a.url + ruta)
        time.sleep(8)  # la interfaz de SonarQube es React y carga por partes
        for _ in range(2):  # cierra avisos o recorridos de bienvenida
            try:
                d.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
            except Exception:
                pass
        time.sleep(1)
        ruta_png = os.path.join(a.salida, nombre + ".png")
        d.save_screenshot(ruta_png)
        print("captura:", ruta_png)
    d.quit()


if __name__ == "__main__":
    main()
