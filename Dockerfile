# Imagen de Azmuth para CI/CD: corre las pruebas y levanta la API
# FastAPI (servidor.py) sin necesidad de micrófono ni pantalla.
#
# Endurecida por el informe de calidad (DEF-026, SonarQube docker:S6470 y S6471):
#  - se copian solo las carpetas y archivos que la API y las pruebas necesitan
#    (nunca datos/, donde viven el fondo y las fotos personales del chat);
#  - el contenedor corre con un usuario sin privilegios, no como root;
#  - el código queda como propiedad de root (solo lectura para ese usuario):
#    solo datos/ es escribible (DEF-028, SonarQube docker:S6504).
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTEST_ADDOPTS="-p no:cacheprovider"

RUN useradd --create-home --uid 10001 azmuth

WORKDIR /app

COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt

COPY pyproject.toml requirements.txt azmuth.html .gitignore .dockerignore ./
COPY *.py ./
COPY skills/ ./skills/
COPY imagenes/ ./imagenes/
COPY metricas/ ./metricas/
COPY tests/ ./tests/
RUN mkdir -p /app/datos && chown azmuth:azmuth /app/datos

USER azmuth

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/estado')" || exit 1

CMD ["uvicorn", "servidor:app", "--host", "0.0.0.0", "--port", "8080"]
