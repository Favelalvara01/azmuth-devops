@echo off
cd /d "C:\Users\osiel\OneDrive\Escritorio\asistente\jarvis-agent"

:: Levantamos Ngrok
start /B ngrok http --domain=epiphany-bottling-dilation.ngrok-free.dev 8080 >nul 2>&1
:: (sin pausa: Ngrok y Azmuth arrancan al mismo tiempo, Ngrok espera solo a que haya servidor)

:: Usamos python con consola para ver el error exacto si se cierra
python app_desktop.py

:: Solo se queda abierto si Azmuth se cerró con error
if errorlevel 1 pause