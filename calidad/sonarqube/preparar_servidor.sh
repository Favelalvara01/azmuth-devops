#!/usr/bin/env bash
# Prepara un SonarQube recién creado (contenedor del pipeline o de la VM):
#   1) espera a que arranque   2) cambia la contraseña inicial de admin
#   3) crea el proyecto, el token de análisis y la puerta de calidad "Azmuth"
# Uso: SONAR_URL=http://localhost:9000 NUEVA_CLAVE=... bash preparar_servidor.sh
set -euo pipefail
URL="${SONAR_URL:-http://localhost:9000}"
CLAVE="${NUEVA_CLAVE:?Defina NUEVA_CLAVE}"

echo "Esperando a SonarQube en $URL ..."
for i in $(seq 1 90); do
  estado=$(curl -fs "$URL/api/system/status" | python3 -c "import sys,json;print(json.load(sys.stdin)['status'])" 2>/dev/null || true)
  [ "$estado" = "UP" ] && break
  sleep 5
done
[ "$estado" = "UP" ] || { echo "SonarQube no arrancó"; exit 1; }
curl -fs "$URL/api/server/version"; echo " <- versión de SonarQube"

curl -fs -u admin:admin -X POST "$URL/api/users/change_password" \
     --data-urlencode "login=admin" --data-urlencode "previousPassword=admin" \
     --data-urlencode "password=$CLAVE" || echo "(la contraseña ya estaba cambiada)"
A=(-fs -u "admin:$CLAVE")

# Modo "Standard Experience": bugs, vulnerabilidades y code smells (si existe la opción)
curl "${A[@]}" -X POST "$URL/api/settings/set" -d "key=sonar.multi-quality-mode.enabled&value=false" || true

curl "${A[@]}" -X POST "$URL/api/projects/create" -d "project=azmuth&name=Azmuth&visibility=public" >/dev/null || true

# Puerta de calidad propia (umbrales de aprobación del informe) sobre TODO el código
curl "${A[@]}" -X POST "$URL/api/qualitygates/create" -d "name=Azmuth" >/dev/null || true
condicion () {  # métrica  operador  umbral
  curl "${A[@]}" -X POST "$URL/api/qualitygates/create_condition" \
       -d "gateName=Azmuth&metric=$1&op=$2&error=$3" >/dev/null && echo "  condición: $1 $2 $3" \
       || echo "  (no se pudo crear la condición $1)"
}
condicion coverage LT 80                 # cobertura >= 80 %
condicion duplicated_lines_density GT 3  # duplicación <= 3 %
condicion reliability_rating GT 1        # fiabilidad A (sin bugs)
condicion security_rating GT 1           # seguridad A (sin vulnerabilidades)
condicion sqale_rating GT 1              # mantenibilidad A (deuda <= 5 %)
curl "${A[@]}" -X POST "$URL/api/qualitygates/select" -d "gateName=Azmuth&projectKey=azmuth" >/dev/null

TOKEN=$(curl "${A[@]}" -X POST "$URL/api/user_tokens/generate" \
        -d "name=ci-$(date +%s)&type=PROJECT_ANALYSIS_TOKEN&projectKey=azmuth" \
        | python3 -c "import sys,json;print(json.load(sys.stdin)['token'])")
echo "::add-mask::$TOKEN" 2>/dev/null || true
if [ -n "${GITHUB_ENV:-}" ]; then echo "SONAR_TOKEN=$TOKEN" >> "$GITHUB_ENV"; else echo "SONAR_TOKEN=$TOKEN"; fi
echo "SonarQube listo: proyecto azmuth con la puerta de calidad Azmuth"
