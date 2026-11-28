# Datos

| Carpeta o archivo | Qué es | ¿Se versiona? |
|---|---|---|
| `muestra/transacciones_muestra.csv` | 2.040 descripciones (120 por categoría) con el mismo formato del dataset de Hugging Face. Se usa en las pruebas y en CI | Sí |
| `evaluacion/conjunto_co.csv` | 151 descripciones al estilo de los extractos colombianos, con valor y categoría, escritas y etiquetadas por el autor. 43 no tienen regla a propósito | Sí |
| `ejemplos/extracto_ahorros_noviembre.csv` | Extracto ficticio de una cuenta de ahorros (separador `;`, montos colombianos) para la demo | Sí |
| `ejemplos/extracto_tarjeta_noviembre.csv` | Extracto ficticio de una tarjeta de crédito con columnas de débito y crédito | Sí |
| `raw/` | Copia local del dataset descargado de Hugging Face | No |
| `lukas.db` | Base de datos SQLite de la app | No |

## Dataset de entrenamiento

- **Nombre:** [`DoDataThings/us-bank-transaction-categories-v2`](https://huggingface.co/datasets/DoDataThings/us-bank-transaction-categories-v2)
- **Licencia:** MIT
- **Contenido:** 68.000 descripciones sintéticas con el formato de extractos de bancos de EE. UU., 17 categorías (4.000 por categoría), columnas `description` y `category`. Cada descripción empieza por `[debit]` o `[credit]`.
- **Origen:** generado con un script abierto ([github.com/wnstnb/foliome](https://github.com/wnstnb/foliome), Apache 2.0). La muestra de este repo se generó con ese mismo script.
- **Limitaciones:** es sintético y de EE. UU.; tiene muchos duplicados (quedan 45.995 únicos) y no conoce comercios ni conceptos colombianos.

## Contrato de datos

El pipeline rechaza los datos si:

- faltan las columnas `description` o `category`;
- hay valores nulos;
- aparece una categoría que no está en `configs/categorias.yaml`;
- alguna categoría tiene menos de 50 filas.

## Datos personales

Ningún archivo de este repositorio contiene datos reales de personas. Los extractos reales de testers (Sprint 3) se anonimizarán antes de usarlos y no se versionarán.
