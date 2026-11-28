# Docker y despliegue

## 1. Qué base de datos usa Lukas

| Dato | En local (sin Docker) | Con Docker Compose |
|---|---|---|
| Cuentas, movimientos, deudas, correcciones y predicciones | SQLite en `data/lukas.db` | PostgreSQL 17 (servicio `db`, base `lukas`) |
| Experimentos y registro de modelos de MLflow | SQLite en `mlflow.db` | PostgreSQL 17 (base `mlflow`) |
| Artefactos de MLflow (modelos, gráficos) | Carpeta `mlruns/` | Volumen `mlartifacts`, servidos por MLflow |

El código usa SQLAlchemy con SQL portable, así que el mismo código funciona con los dos motores. La variable `DATABASE_URL` decide cuál: si no existe, se usa SQLite. Las pruebas de la base de datos corren en SQLite y, en GitHub Actions, también en PostgreSQL.

## 2. Levantar todo con Docker Compose

Requisito: [Docker Desktop](https://www.docker.com/products/docker-desktop/) (en Windows, con WSL 2).

```bash
cp .env.example .env                 # opcional: cambia POSTGRES_PASSWORD
docker compose up -d --build         # base de datos, MLflow, API y app
docker compose --profile entrenar run --rm entrenar   # entrena y registra el categorizador (≈2 min)
curl -X POST localhost:8000/modelo/recargar           # la API carga el nuevo @champion
```

| Servicio | URL | Qué es |
|---|---|---|
| `ui` | <http://localhost:8501> | App de Lukas (Streamlit) |
| `api` | <http://localhost:8000/docs> | API (FastAPI) |
| `mlflow` | <http://localhost:5000> | Experimentos, trazas y registro de modelos |
| `db` | `localhost:5432` (solo desde tu PC) | PostgreSQL |
| `entrenar` | — | Se ejecuta a pedido (perfil `entrenar`) |
| `ollama` | <http://localhost:11434> | Opcional (perfil `ollama`) |

```mermaid
flowchart LR
    nav["Navegador"] --> ui["ui · Streamlit :8501"]
    ui --> api["api · FastAPI :8000"]
    api --> db[("db · PostgreSQL<br/>bases lukas y mlflow")]
    api --> mlf["mlflow · :5000"]
    mlf --> db
    mlf --> art[("volumen mlartifacts")]
    ent["entrenar (a pedido)"] --> mlf
    api -. "PDF" .-> oll["Ollama<br/>en tu PC o perfil ollama"]
```

Todos los servicios de Python usan **una sola imagen** (`Dockerfile`) con distinto comando. Los datos quedan en volúmenes de Docker (`pgdata`, `mlartifacts`, `hfcache`, `ollama`), así que sobreviven a `docker compose down`. Para borrarlos: `docker compose down -v`.

### Ollama y los PDF

- **Ollama en tu PC (recomendado en Windows):** la API lo busca en `http://host.docker.internal:11434`. Solo abre la app de Ollama.
- **Ollama en Docker con tu GPU:** `docker compose --profile ollama up -d ollama`, luego `docker compose exec ollama ollama pull qwen3.5:4b` (y los otros dos), y en `.env` pon `LUKAS_OLLAMA_URL=http://ollama:11434`.

### Comandos útiles

```bash
docker compose ps                        # estado y salud de los servicios
docker compose logs -f api               # registros de la API
docker compose exec db pg_dump -U lukas lukas > respaldo.sql   # copia de seguridad
docker compose down                      # apagar (los datos se conservan)
```

## 3. ¿Se puede subir a un servidor?

Sí. Hay dos caminos:

| Camino | Cómo | Cuándo |
|---|---|---|
| **Un servidor virtual con Docker** | Una máquina Linux (cualquier proveedor de VPS o nube), instalar Docker, clonar el repo y correr el mismo `docker compose up -d`. Delante, un proxy con HTTPS (por ejemplo Caddy) | El más simple: es exactamente lo que ya corre en tu PC |
| **Base de datos administrada + plataforma de contenedores** | PostgreSQL administrado (por ejemplo Supabase o Neon) y la imagen de Lukas en una plataforma que corra contenedores. Se configura `DATABASE_URL` y `MLFLOW_TRACKING_URI` | Cuando haya usuarios reales y no quieras administrar copias de seguridad |

**Importante antes de publicarlo:**

1. **Todavía no hay inicio de sesión** (llega en el Sprint 5, HU-18). Cualquiera con la URL vería y cambiaría los datos. Hasta entonces, súbelo solo con datos de prueba o detrás de una red privada o una contraseña en el proxy.
2. Cambia `POSTGRES_PASSWORD` y no publiques el puerto de PostgreSQL (en `docker-compose.yml` ya escucha solo en `127.0.0.1`).
3. La mayoría de servidores en la nube no tienen GPU: la lectura de PDF con Ollama seguiría en tu PC o requeriría un servidor con GPU. El resto de la app funciona sin Ollama.
4. Antes de recibir datos reales: política de tratamiento de datos (Ley 1581 de 2012) y borrado real (NEG-03 y HU-19).

## 4. Qué se validó

- `docker compose config` sin errores.
- El mismo flujo que corre Docker se probó sin contenedores: MLflow con PostgreSQL 16 como base, entrenamiento registrado en ese servidor y la API leyendo y escribiendo en PostgreSQL (cuentas, importación sin duplicados, deudas, plan de pago y monitoreo).
- La construcción de la imagen y el arranque de la API se prueban en GitHub Actions (job `docker`), porque el entorno donde se preparó este sprint no podía descargar imágenes de Docker Hub.
