# Arquitectura

Este documento describe la arquitectura del Sprint 1 y hacia dónde va. Los diagramas usan Mermaid, que GitHub muestra directamente.

## 1. Contexto

```mermaid
flowchart LR
    camila(["Camila<br/>persona con tarjetas y créditos"])
    banco["Portal de su banco"]
    lukas["Lukas"]
    hf["Hugging Face<br/>dataset público"]
    dev(["Equipo de Lukas"])

    banco -- "descarga el extracto CSV" --> camila
    camila -- "sube el extracto, corrige categorías" --> lukas
    lukas -- "cuadre, gastos por categoría" --> camila
    hf -- "datos de entrenamiento" --> lukas
    dev -- "entrena, revisa métricas, promueve modelos" --> lukas
```

Lukas **no se conecta a los bancos** ni pide claves: la persona descarga su extracto y lo sube. La conexión por finanzas abiertas (Decreto 0368 de 2026) queda para una versión futura.

## 2. Contenedores del Sprint 1

```mermaid
flowchart TB
    subgraph usuario["Navegador"]
        ui["Interfaz Streamlit<br/>ui/app.py · :8501"]
    end

    subgraph servidor["Servidor (local en el Sprint 1)"]
        api["API FastAPI<br/>lukas/api/main.py · :8000"]
        cat["Categorizador híbrido<br/>reglas + modelo"]
        db[("SQLite (local) o PostgreSQL (Docker)")]
    end

    subgraph mlops["MLOps"]
        train["Pipeline de entrenamiento<br/>python -m lukas.ml.entrenar"]
        mlf[("MLflow<br/>mlflow.db + mlruns/")]
        reg["Registro de modelos<br/>lukas-categorizador@champion"]
    end

    hf["Hugging Face<br/>us-bank-transaction-categories-v2"]
    reglas["configs/reglas_co.yaml"]
    ollama["Ollama (local, GPU)<br/>qwen3.5 · gemma3 · llama3.2"]

    ui -- "HTTP/JSON" --> api
    api --> cat
    api --> db
    cat -- "1.º" --> reglas
    cat -- "2.º · carga al iniciar" --> reg
    hf --> train
    api -- "PDF: texto por página" --> ollama
    ollama -. "trazas de cada llamada" .-> mlf
    train -- "parámetros, métricas, artefactos" --> mlf
    train -- "registra si pasa la puerta" --> reg
    reg --- mlf
```

| Contenedor | Tecnología | Responsabilidad |
|---|---|---|
| Interfaz | Streamlit 1.67 | Cuentas, importación con vista previa, movimientos con corrección, cuadre y gastos por categoría. No tiene lógica de negocio: todo pasa por la API |
| API | FastAPI 0.165, Pydantic 2 | Contratos de entrada y salida, lectura de extractos, categorización, persistencia y registro de predicciones |
| Categorizador | scikit-learn 1.9 + reglas YAML | Reglas colombianas primero; modelo de MLflow para lo que no coincide; marca "por revisar" si la confianza es baja |
| Base de datos | SQLite | Cuentas, importaciones, movimientos, correcciones y predicciones |
| Seguimiento y registro | MLflow 3.18 | Experimentos, métricas, artefactos y versiones del modelo con alias `@champion` |
| Pipeline | Python | Ingesta, validación, preparación, entrenamiento, evaluación, puerta de calidad y promoción |

## 3. El categorizador híbrido

```mermaid
flowchart LR
    entrada["descripción + valor"] --> norm["Normalizar<br/>minúsculas, sin tildes ni signos"]
    norm --> r{"¿Coincide una regla<br/>(y su signo)?"}
    r -- sí --> salida1["categoría · confianza 1,0<br/>fuente: regla"]
    r -- no --> pref["Prefijo según el signo<br/>[debit] / [credit]"]
    pref --> m["Modelo @champion<br/>TF-IDF de caracteres + regresión logística"]
    m --> u{"confianza ≥ 0,55"}
    u -- sí --> salida2["categoría · confianza<br/>fuente: modelo"]
    u -- no --> salida3["categoría · confianza<br/>fuente: modelo · por revisar"]
```

**Por qué híbrido.** El dataset público es de EE. UU. En descripciones colombianas el modelo solo acierta 36,4 %; con las reglas el sistema llega a 79,5 % (ver [pruebas](pruebas.md)). Las reglas resuelven los comercios frecuentes con precisión total y el modelo cubre la cola larga. Es el orden que define el plan de la startup: primero reglas, después modelo.

**Contrato del modelo.** Entrada: texto con el prefijo de signo, por ejemplo `[debit] COMPRA EN EXITO CALI`. Salida: probabilidades para las 17 categorías de [`configs/categorias.yaml`](../configs/categorias.yaml). La normalización vive en `lukas/texto.py` y la usan el entrenamiento y la API, así no hay diferencias entre lo que el modelo vio al entrenar y lo que recibe en producción.

## 4. Ciclo de vida del modelo (MLOps)

```mermaid
flowchart TB
    A["Cargar<br/>HF · muestra · CSV"] --> B["Validar contrato<br/>columnas, nulos,<br/>categorías, mínimo por clase"]
    B --> C["Preparar<br/>traducir categorías,<br/>quitar duplicados, huella"]
    C --> D["Dividir 70/15/15<br/>estratificado, semilla 42"]
    D --> E["Entrenar 4 candidatos<br/>runs anidados en MLflow"]
    E --> F["Elegir el mejor<br/>F1 macro en validación"]
    F --> G["Reentrenar con<br/>entrenamiento + validación"]
    G --> H["Evaluar<br/>prueba · latencia ·<br/>conjunto colombiano"]
    H --> I{"Puerta de calidad<br/>F1 ≥ 0,85 · p95 ≤ 200 ms"}
    I -- no --> X["Rechazado<br/>queda el run, no se registra"]
    I -- sí --> J["Registrar versión"]
    J --> K{"¿Le gana al champion<br/>en el mismo conjunto<br/>de prueba?"}
    K -- sí --> L["Mover alias @champion"]
    K -- no --> M["Queda registrada<br/>sin promover"]
    L --> N["API: POST /modelo/recargar"]
```

Cada ejecución registra en MLflow:

- **Etiquetas:** commit de git, huella de los datos, fuente, versión de las reglas, tipo de run y resultado de la puerta.
- **Parámetros:** tamaños de los conjuntos e hiperparámetros del vectorizador y del clasificador.
- **Métricas:** `val_*` por candidato; `test_*`, `latencia_p95_ms` y `co_*` (conjunto colombiano) en el modelo final.
- **Artefactos:** matriz de confusión, reporte por categoría, archivos de reglas y categorías, y el modelo con firma y ejemplo de entrada.
- **Dataset:** se registra como entrada del run con su huella.

## 5. Flujo de importación de un extracto

```mermaid
sequenceDiagram
    actor C as Camila
    participant UI as Streamlit
    participant API as FastAPI
    participant L as Lector de extractos
    participant K as Categorizador
    participant DB as SQLite

    C->>UI: elige cuenta y sube CSV
    UI->>API: POST /cuentas/{id}/extractos?vista_previa=true
    API->>L: detectar codificación, separador y columnas
    L-->>API: filas + errores por línea
    API->>K: categorizar_lote(descripción, valor)
    K-->>API: categoría, confianza, fuente, revisar
    API-->>UI: vista previa (no guarda)
    C->>UI: Guardar
    UI->>API: POST /cuentas/{id}/extractos
    API->>DB: registrar predicciones
    API->>DB: insertar movimientos (omite huellas repetidas)
    API-->>UI: filas nuevas y duplicadas
    C->>UI: corrige una categoría
    UI->>API: PATCH /movimientos/{id}
    API->>DB: actualizar + guardar corrección (etiqueta para reentrenar)
```

## 6. Modelo de datos

```mermaid
erDiagram
    CUENTAS ||--o{ MOVIMIENTOS : tiene
    CUENTAS ||--o{ IMPORTACIONES : recibe
    IMPORTACIONES ||--o{ MOVIMIENTOS : crea
    MOVIMIENTOS ||--o{ CORRECCIONES : genera
    CUENTAS ||--o| DEUDAS : "tarjeta vinculada"

    CUENTAS {
        int id PK
        text nombre
        text tipo "ahorros, corriente, tarjeta_credito, billetera, efectivo"
        text entidad
        int saldo_inicial "pesos; deuda en negativo"
    }
    MOVIMIENTOS {
        int id PK
        int cuenta_id FK
        text fecha
        text descripcion
        int valor "negativo = sale plata"
        text categoria
        real confianza
        text fuente "regla, modelo, usuario, ninguna"
        int requiere_revision
        text huella UK "evita duplicados"
    }
    IMPORTACIONES {
        int id PK
        int cuenta_id FK
        text archivo
        int filas_leidas
        int filas_nuevas
        int duplicadas
    }
    CORRECCIONES {
        int id PK
        int movimiento_id FK
        text categoria_anterior
        text categoria_nueva
        text fuente_anterior
    }
    DEUDAS {
        int id PK
        int cuenta_id FK "opcional: tarjeta vinculada"
        text nombre
        text tipo "tarjeta_credito, libre_inversion, vehiculo, vivienda, libranza, educativo, otro"
        int saldo "pesos; si hay cuenta vinculada sale de sus movimientos"
        real tasa_ea "porcentaje efectivo anual"
        int cuota_minima
        int dia_corte
        int dia_pago
    }
    PREDICCIONES {
        int id PK
        text descripcion
        text categoria
        real confianza
        text fuente
        text modelo_version
    }
```

Los montos se guardan como **enteros en pesos**: el peso colombiano no usa centavos en la práctica y así se evitan errores de punto flotante.

## 7. Estructura del repositorio

```
lukas/
├── configs/            categorías, reglas colombianas y configuración del entrenamiento
├── data/               muestra versionada, conjunto colombiano y extractos de ejemplo
├── lukas/
│   ├── texto.py        normalización compartida entre entrenamiento y API
│   ├── reglas.py       motor de reglas
│   ├── ml/             datos, modelos, evaluación, entrenamiento y categorizador
│   ├── llm/            lectura de PDF con Ollama, evaluación y comparación de modelos
│   ├── finanzas/       lectura de extractos, base de datos y cálculo de deudas
│   └── api/            FastAPI y esquemas
├── ui/                 interfaz Streamlit
├── tests/              101 pruebas (111 con PostgreSQL)
├── scripts/            análisis del conjunto colombiano
└── docs/               backlog, sprints, arquitectura, requisitos, pruebas, negocio, artículo y pitch
```

## 8. Decisiones de arquitectura

| # | Decisión | Alternativas | Por qué |
|---|---|---|---|
| 1 | Solo Python en el Sprint 1 (FastAPI, Streamlit, MLflow) | Next.js + Supabase, como propone el plan de la startup | El curso evalúa MLOps; un solo lenguaje acelera. La interfaz se reemplaza por una PWA en Beta sin tocar la API |
| 2 | Reglas antes que el modelo | Solo modelo; solo LLM | El modelo no conoce comercios colombianos (36,4 %). Las reglas son baratas, explicables y precisas |
| 3 | TF-IDF + modelos lineales | Transformers (DistilBERT, BETO) | Con 46.000 frases cortas un modelo lineal logra F1 0,998 en milisegundos y sin GPU. Los embeddings quedan como experimento (EXP-07) |
| 4 | MLflow con SQLite local | Servidor MLflow, Weights & Biases | Cero infraestructura para correr y calificar. En S4 pasa a un servidor en Docker |
| 5 | Promoción por alias `@champion` comparando en el mismo conjunto de prueba | Promover siempre la última versión | Evita regresiones; la API siempre carga `models:/lukas-categorizador@champion` |
| 6 | Sin claves bancarias: importación de extractos | Agregadores (Belvo, Prometeo), scraping | Confianza del usuario, costo cero y sin dependencia de terceros mientras se valida |
| 7 | Correcciones guardadas como etiquetas | Encuesta aparte | El uso normal genera datos colombianos reales para reentrenar (S3) |
| 8 | La API funciona sin modelo (solo reglas) | Fallar al iniciar | Disponibilidad: una falla del registro no tumba la app |
| 9 | Leer PDF con modelos de lenguaje locales en Ollama | Bedrock u otra API en la nube; reglas por banco | Los extractos no salen del computador y no cuesta por uso. Se comparan tres modelos que caben en 6 GB de VRAM ([llmops.md](llmops.md)) |
| 11 | SQLAlchemy Core con SQL portable; SQLite por defecto y PostgreSQL con `DATABASE_URL` | Solo SQLite; ORM completo | Cero instalación para desarrollar y la misma base que se usaría en un servidor. Las pruebas de la base corren en los dos motores |
| 12 | Una sola imagen de Docker para API, app, MLflow y entrenamiento | Una imagen por servicio | Menos mantenimiento y las mismas versiones en todos los servicios ([despliegue.md](despliegue.md)) |
| 10 | Observabilidad de LLM con las trazas de MLflow | Langfuse | Un solo servidor para el modelo clásico y los LLM; Langfuse en local exige Postgres, ClickHouse, Redis y S3, y su nube recibiría datos bancarios |

## 9. Arquitectura objetivo (Sprint 4 y Beta)

```mermaid
flowchart TB
    pwa["PWA (Next.js)<br/>Beta"] --> gw["API FastAPI<br/>contenedor"]
    st["Streamlit<br/>uso interno"] --> gw
    gw --> pg[("PostgreSQL")]
    gw --> cat["Categorizador"]
    cat --> reg["MLflow Server<br/>registro + artefactos"]
    gw -- "/metrics" --> prom["Prometheus"]
    prom --> graf["Grafana<br/>latencia, confianza,<br/>cobertura, correcciones"]
    pg -- "predicciones y correcciones" --> drift["Reporte de drift<br/>PSI semanal"]
    drift --> alert["Alerta si PSI > 0,2"]
    pg -- "correcciones" --> train["Reentrenamiento<br/>(manual en S3, programado después)"]
    train --> reg
```

## 10. Seguridad y privacidad (estado actual)

- En el Sprint 1 todo corre en local y con datos de ejemplo; **no hay usuarios ni autenticación** (llega en S5, HU-18).
- La API no guarda los archivos subidos, solo los movimientos leídos.
- La tabla `predicciones` guarda descripciones, que pueden incluir nombres de personas en transferencias. Antes de la beta se anonimizan o se guardan con hash (TEC-07, NEG-03).
- Lukas informa y calcula; no recomienda productos financieros.
