# Instalación y uso

Probado con **Python 3.12 y 3.13** en Linux. Los comandos funcionan igual en macOS; en Windows cambia solo la activación del entorno virtual.

## 0. Atajo con Docker

Si tienes Docker Desktop, todo (PostgreSQL, MLflow, API y app) se levanta con `docker compose up -d --build`. Ver [despliegue.md](despliegue.md). El resto de esta guía es para correrlo sin Docker.

## 1. Requisitos

- Python 3.12 o 3.13 ([python.org](https://www.python.org/downloads/)).
- Git.
- Conexión a internet la primera vez (para instalar paquetes y descargar el dataset de Hugging Face).

## 2. Instalar

```bash
git clone https://github.com/<tu-usuario>/lukas.git
cd lukas
python -m venv .venv
```

Activa el entorno:

```bash
# macOS o Linux
source .venv/bin/activate
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
```

Instala las dependencias:

```bash
pip install -r requirements.txt
```

Comprueba que todo quedó bien:

```bash
pytest
```

Deben pasar las 101 pruebas en unos 40 segundos.

## 3. Qué comando usar

Lukas tiene dos componentes de IA con comandos distintos:

| Comando | Qué hace | Modelos que compara | Necesita Ollama | Experimento en MLflow |
|---|---|---|---|---|
| `python -m lukas.ml.entrenar` | Entrena el **categorizador**: toma la descripción de un movimiento y le asigna una categoría (Mercado, Transporte…) | 4 modelos clásicos de scikit-learn: `nb_palabras`, `lr_palabras`, `lr_caracteres` y `svm_palabras` | No | `lukas-categorizador` |
| `python -m lukas.llm.comparar` | Compara los **modelos de lenguaje** que leen un extracto en PDF y sacan fecha, descripción y valor | 3 modelos de Ollama: `qwen3.5:4b`, `gemma3:4b` y `llama3.2:3b` | Sí, con los tres modelos descargados | `lukas-extraccion-llm` |

Esta guía cubre el primero (pasos 3 a 7). El segundo, que necesita Ollama, está en la sección 7.1 y en [llmops.md](llmops.md). Son independientes; la app usa los dos cuando importas un PDF.

## 3.1 Entrenar el categorizador

```bash
python -m lukas.ml.entrenar
```

La primera vez descarga el dataset de Hugging Face (unos pocos MB) y lo guarda en `data/raw/`. Después:

1. valida y prepara los datos;
2. entrena cuatro modelos y los compara;
3. evalúa el mejor en el conjunto de prueba y en el conjunto colombiano;
4. si pasa la puerta de calidad, lo registra en MLflow y lo promueve a `@champion`.

Tarda alrededor de un minuto. Al final muestra algo así:

```
Ganador: lr_caracteres | puerta de calidad: aprobada
Prueba: F1 macro 0.9985 · accuracy 0.9984 · p95 4.8 ms
Conjunto colombiano: modelo solo 36.4% · híbrido 79.5% · cobertura de reglas 71.5%
Versión 1 promovida a @champion
```

**Otras fuentes de datos**

```bash
python -m lukas.ml.entrenar --fuente muestra                  # muestra del repo, sin internet (no pasa la puerta)
python -m lukas.ml.entrenar --fuente data/raw/mi_archivo.csv  # CSV o Parquet con columnas description y category
python -m lukas.ml.entrenar --sin-registro                    # experimentar sin registrar
python -m lukas.ml.entrenar --candidatos lr_palabras,lr_caracteres
```

**Si la descarga falla** (red corporativa, por ejemplo): descarga el archivo desde la pestaña *Files and versions* de <https://huggingface.co/datasets/DoDataThings/us-bank-transaction-categories-v2> y entrena con `--fuente <ruta>`.

## 4. Ver los experimentos en MLflow

```bash
mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5000
```

Abre <http://localhost:5000>, elige **Model training** arriba a la izquierda y entra al experimento `lukas-categorizador`. Cada entrenamiento es un run padre con los candidatos y el modelo final como runs anidados. El modelo registrado está en **Model registry → lukas-categorizador**.

## 5. Arrancar la API

En otra terminal (con el entorno activado):

```bash
uvicorn lukas.api.main:app --reload
```

- Documentación interactiva: <http://localhost:8000/docs>
- Estado: <http://localhost:8000/salud>

Si no hay modelo entrenado, la API arranca igual y categoriza solo con reglas.

## 6. Arrancar la interfaz

En una tercera terminal:

```bash
streamlit run ui/app.py
```

Abre <http://localhost:8501>.

## 7. Demo en 2 minutos

1. **Cuentas:** crea "Ahorros nómina" (cuenta de ahorros, Bancolombia, saldo 2.500.000) y "Visa Oro" (tarjeta de crédito, Davivienda, saldo −4.200.000).
2. **Importar extracto:** elige "Ahorros nómina" y sube `data/ejemplos/extracto_ahorros_noviembre.csv`. Revisa la vista previa: 21 de 24 movimientos salen por regla y 1 queda por revisar. Guarda.
3. Repite con "Visa Oro" y `data/ejemplos/extracto_tarjeta_noviembre.csv` (este usa columnas de débito y crédito).
4. **Movimientos:** activa "Solo por revisar", cambia *GALERIA ALAMEDA PUESTO 23* a **Mercado** y guarda. Esa corrección queda como etiqueta para reentrenar.
5. **Resumen:** mira el cuadre y en qué se fue la plata.
6. **Deudas:** registra la Visa vinculada a su cuenta (tasa 27,9 %, cuota 420.000), un crédito de libre inversión (8.500.000 al 19,5 %, cuota 380.000) y una tarjeta de almacén (950.000 al 23,5 %, cuota 90.000). Con 1.070.000 al mes mira el plan: avalancha frente a bola de nieve y el mes en que quedas libre de deudas.
7. En MLflow, muestra el run `final-lr_caracteres` y la versión con alias `@champion`.

## 7.1 Leer extractos en PDF (opcional, requiere Ollama)

Sigue [llmops.md](llmops.md#6-cómo-correrlo-en-tu-portátil): instala Ollama, descarga los tres modelos y corre `python -m lukas.llm.comparar`. Después puedes subir un PDF en **Importar extracto**.

## 8. Variables de entorno (opcionales)

Copia `.env.example` y ajusta si lo necesitas:

| Variable | Valor por defecto | Para qué |
|---|---|---|
| `MLFLOW_TRACKING_URI` | `sqlite:///<repo>/mlflow.db` | Dónde guarda y busca MLflow |
| `LUKAS_DB_PATH` | `data/lukas.db` | Base de datos SQLite de cuentas, movimientos y deudas |
| `DATABASE_URL` | vacío | Si se define (p. ej. `postgresql+psycopg://...`), reemplaza a SQLite |
| `LUKAS_MODELO_URI` | `models:/lukas-categorizador@champion` | Modelo que carga la API |
| `LUKAS_API_URL` | `http://localhost:8000` | API que usa la interfaz |
| `HF_TOKEN` | vacío | Token de Hugging Face (el dataset es público, no hace falta) |
| `LUKAS_OLLAMA_URL` | `http://localhost:11434` | Dónde está Ollama |
| `LUKAS_LLM_MODELO` | `qwen3.5:4b` | Modelo que lee los PDF en la app |

## 9. Comandos útiles

```bash
pytest                                   # todas las pruebas
ruff check . && ruff format --check .    # estilo
python scripts/analizar_conjunto_co.py   # detalle del modelo en el conjunto colombiano
curl -X POST localhost:8000/modelo/recargar   # cargar el nuevo @champion sin reiniciar
```

## 10. Subir el proyecto a GitHub

```bash
git init
git add .
git commit -m "Sprint 1: categorizador con MLflow, API y app mínima"
git branch -M main
git remote add origin https://github.com/<tu-usuario>/lukas.git
git push -u origin main
```

`.gitignore` ya deja por fuera `mlflow.db`, `mlruns/`, `data/raw/`, `data/lukas.db` y el entorno virtual. Al subir, GitHub Actions corre ruff, las pruebas y un entrenamiento de humo (pestaña **Actions**).

## 11. Problemas frecuentes

| Síntoma | Solución |
|---|---|
| La interfaz dice "No pude conectarme con la API" | Arranca la API (paso 5) o revisa `LUKAS_API_URL` |
| La barra lateral dice "Sin modelo" | Entrena (paso 3) y pulsa **Recargar modelo** |
| `ErrorDatos: No se pudo descargar…` | Descarga el dataset a mano (ver paso 3) |
| La puerta de calidad rechaza el modelo con `--fuente muestra` | Es lo esperado: 2.040 filas no alcanzan F1 0,85. Usa el dataset completo |
| `streamlit` no encuentra la fuente Archivo | Corre `streamlit run ui/app.py` desde la raíz del repo |
