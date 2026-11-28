# Imagen única de Lukas: API, interfaz, entrenamiento y servidor de MLflow.
# El comando de cada servicio se define en docker-compose.yml.
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    MLFLOW_DISABLE_AGENT_HINT=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Usuario sin privilegios y carpetas de datos que se montan como volúmenes.
RUN useradd --create-home --uid 10001 lukas \
    && mkdir -p /data/mlartifacts /app/data/raw /app/reportes \
    && chown -R lukas:lukas /data /app/data /app/reportes
USER lukas

EXPOSE 8000 8501 5000
CMD ["uvicorn", "lukas.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
