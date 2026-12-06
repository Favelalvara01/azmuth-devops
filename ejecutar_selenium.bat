@echo off
REM ==================================================================
REM  Pruebas de AUTOMATIZACION con Selenium (Chrome real) de la
REM  interfaz web de Azmuth. Abre Chrome VISIBLE para que se vea cada
REM  clic; las capturas de evidencia quedan en reports\selenium\.
REM  Uso: doble clic.   "ejecutar_selenium.bat oculto" = sin ventana.
REM ==================================================================
chcp 65001 > nul
cd /d "%~dp0"
set PY=py -3.13 -m
%PY% pip install -q -r requirements-dev.txt
if /i "%1"=="oculto" (set SELENIUM_VISIBLE=) else (set SELENIUM_VISIBLE=1)
%PY% pytest tests\selenium -v -p no:cacheprovider --junitxml=reports\selenium.xml
echo.
echo  Evidencias: reports\selenium\   Resultados: reports\selenium.xml
start "" "%~dp0reports\selenium"
pause
