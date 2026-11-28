# Lukas

**Cuánto tienes, cuánto debes y en qué orden pagar.**

Lukas es una app de finanzas personales para Colombia. Subes el extracto de tu banco, sin entregar tus claves, y Lukas categoriza tus movimientos con IA, suma lo que tienes y lo que debes, y (desde el Sprint 2) te dice en qué orden pagar tus deudas para salir antes y pagar menos intereses.

Proyecto del curso **Gestión de Proyecto en IA y Ciencia de Datos**, Maestría en Inteligencia Artificial y Ciencia de Datos, Universidad Autónoma de Occidente (Cali). Autor: Juan José Betancourt Osorio.

![Resumen de la app](docs/img/app_resumen.png)

## Estado: Sprint 1 terminado (alpha técnica)

| Qué | Resultado |
|---|---|
| Categorizador híbrido: 270 reglas de comercios colombianos + modelo de texto | ✅ |
| Pipeline de entrenamiento con MLflow, puerta de calidad y registro `@champion` | ✅ F1 macro 0,9985 en prueba |
| Desempeño en descripciones colombianas | Modelo solo 36,4 % · **híbrido 79,5 %** |
| API FastAPI (categorizar, cuentas, extractos, movimientos, monitoreo) | ✅ 13 endpoints |
| App Streamlit: cuentas, importar CSV con vista previa, corregir categorías, cuadre | ✅ |
| Lectura de extractos en PDF con 3 modelos locales (Ollama) comparados y trazados en MLflow | ✅ código y conjunto de prueba; [resultados en tu GPU](docs/llmops.md#7-resultados) |
| Pruebas y CI | ✅ 86 pruebas, ruff, GitHub Actions |

Siguiente: **Sprint 2**, deudas y plan para salir de deudas. Ver el [plan por sprints](docs/sprints.md).

## Arranque rápido

```bash
python -m venv .venv && source .venv/bin/activate   # en Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest                                    # 86 pruebas
python -m lukas.ml.entrenar               # entrena y registra el modelo en MLflow
uvicorn lukas.api.main:app --reload       # API en http://localhost:8000/docs
streamlit run ui/app.py                   # app en http://localhost:8501
mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5000   # experimentos
python -m lukas.llm.comparar              # compara 3 modelos de Ollama leyendo PDF (requiere Ollama)
```

Para probar, importa `data/ejemplos/extracto_ahorros_noviembre.csv`. Guía completa y demo de 2 minutos: [docs/instalacion.md](docs/instalacion.md).

## Cómo funciona

```mermaid
flowchart LR
    csv["Extracto CSV"] --> api["API FastAPI"]
    api --> r{"¿Regla colombiana?"}
    r -- sí --> ok["Categoría"]
    r -- no --> m["Modelo @champion<br/>(MLflow)"]
    m --> ok
    m -. "confianza baja" .-> rev["Por revisar"]
    rev -- "la persona corrige" --> corr[("Correcciones =<br/>etiquetas para reentrenar")]
    ok --> db[("Cuentas y movimientos")]
    db --> ui["App Streamlit:<br/>cuadre y gastos"]
```

El modelo se entrena con el dataset público [`DoDataThings/us-bank-transaction-categories-v2`](https://huggingface.co/datasets/DoDataThings/us-bank-transaction-categories-v2) (MIT). Como ese dataset es de EE. UU., Lukas aplica primero reglas de comercios y conceptos colombianos (Éxito, D1, Emcali, Nequi, 4x1000, cuota de manejo…) y usa el modelo para el resto. Detalle en [arquitectura](docs/arquitectura.md).

## Documentación

| Documento | Contenido |
|---|---|
| [Backlog](docs/backlog.md) | Backlog de producto, backlog de experimentos, spikes, DoR y DoD |
| [Plan por sprints](docs/sprints.md) | Seis sprints de una semana, metas, puntos y retrospectiva del S1 |
| [Arquitectura](docs/arquitectura.md) | Contexto, contenedores, categorizador, ciclo MLOps, datos y decisiones |
| [Requisitos y especificación](docs/requisitos.md) | Requisitos funcionales y no funcionales, API, formato de extractos y modelo |
| [Instalación y uso](docs/instalacion.md) | Paso a paso, demo y problemas frecuentes |
| [Plan y resultados de pruebas](docs/pruebas.md) | 86 pruebas, evaluación del modelo y del conjunto colombiano |
| [LLMOps](docs/llmops.md) | Lectura de PDF con tres modelos locales de Ollama, comparación y trazas en MLflow |
| [Business Model Canvas](docs/negocio/bmc.md) | Modelo de negocio y números |
| [Data Innovation Board](docs/negocio/data-innovation-board.md) | Usuario, necesidades, datos, idea de datos, riesgos y tablero |
| [Misión, visión, OKR y KPI](docs/negocio/estrategia.md) | Estrategia y métricas |
| [Artículo científico](docs/articulo/articulo.md) | Resumen, introducción, estado del arte y metodología |
| [Pitch](docs/pitch/) | Diapositivas en PDF y guion de 3 minutos |

## Estructura

```
configs/      categorías, reglas colombianas y configuración del entrenamiento
data/         muestra versionada, conjunto colombiano y extractos de ejemplo
lukas/        código: texto, reglas, ml/, llm/, finanzas/, api/
ui/           app Streamlit
tests/        pruebas automáticas
scripts/      análisis del conjunto colombiano
docs/         documentación del proyecto
```

## Datos y licencias

- Dataset de entrenamiento: `DoDataThings/us-bank-transaction-categories-v2`, licencia MIT. La muestra de `data/muestra/` se generó con el [generador abierto del dataset](https://github.com/wnstnb/foliome) (Apache 2.0).
- Fuente Archivo (Omnibus-Type), licencia SIL Open Font License 1.1, en `ui/static/` y `docs/pitch/fonts/`.
- El conjunto colombiano y los extractos de ejemplo son ficticios y los escribió el autor.

Este repositorio no incluye una licencia de software: por defecto, todos los derechos quedan reservados al autor.

Lukas informa y calcula; no presta asesoría financiera.
