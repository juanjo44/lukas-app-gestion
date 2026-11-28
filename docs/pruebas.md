# Plan y resultados de pruebas

Este documento cubre dos cosas distintas: las **pruebas del software** (¿hace lo que debe?) y la **evaluación del modelo** (¿categoriza bien?).

## 1. Plan de pruebas

| Nivel | Qué se prueba | Herramienta | Cuándo corre |
|---|---|---|---|
| Unitarias | Normalización de texto, reglas, lectura de montos, fechas y CSV, base de datos, validación y preparación de datos, puerta de calidad | pytest | En cada commit (CI) |
| Integración | Pipeline completo de entrenamiento con MLflow: registro, promoción a `@champion` y rechazo por la puerta | pytest + MLflow en una carpeta temporal | En cada commit (CI) |
| API | Endpoints con un modelo real y sin modelo, flujo completo de importación, errores 404 y 422 | pytest + `fastapi.testclient` | En cada commit (CI) |
| Entrenamiento de humo | El pipeline corre de punta a punta con la muestra del repo | `python -m lukas.ml.entrenar --fuente muestra --sin-registro` | En cada commit (CI) |
| Evaluación del modelo | F1 macro en prueba, latencia, conjunto colombiano | Pipeline + MLflow | Cada entrenamiento |
| Estilo | Errores comunes, importaciones, formato | ruff | En cada commit (CI) |
| Aceptación | Demo de las historias del sprint con los extractos de ejemplo | Manual, guion en [instalacion.md](instalacion.md#7-demo-en-2-minutos) | Al cierre del sprint |
| Usabilidad | Primer extracto importado en menos de 5 minutos | 5 personas | Sprint 3 |

**Aislamiento:** cada prueba usa su propia base SQLite y su propio MLflow en una carpeta temporal (`tests/conftest.py`), así las pruebas no tocan los datos locales ni dependen del orden.

**Criterio de salida del sprint:** todas las pruebas en verde, ruff sin observaciones y el modelo final aprobado por la puerta de calidad.

## 2. Resultados de las pruebas del software (28 de noviembre de 2026)

```
$ pytest
101 passed

$ LUKAS_TEST_POSTGRES_URL=postgresql+psycopg://... pytest
111 passed   # las 10 pruebas de la base de datos también en PostgreSQL 16

$ ruff check . && ruff format --check .
All checks passed!
50 files already formatted
```

| Archivo | Pruebas | Cubre | Resultado |
|---|---|---|---|
| `test_extractos.py` | 24 | Montos colombianos e ingleses, fechas, separadores, débito y crédito, Latin-1, filas con error, columnas faltantes, archivo vacío | ✅ 24/24 |
| `test_texto_y_reglas.py` | 16 | Normalización, prefijo de signo, comercios conocidos, orden de las reglas (*Uber Eats* antes que *Uber*), palabra completa, signo, precisión y cobertura en el conjunto colombiano | ✅ 16/16 |
| `test_ml.py` | 14 | Contrato de datos, traducción y duplicados, huella, división sin fugas, categorizador con y sin modelo, puerta de calidad, registro y promoción | ✅ 14/14 |
| `test_api.py` | 8 | Salud, modo solo reglas, categorizar, validación, flujo completo (vista previa, guardar, reimportar, corregir, resumen), errores, cuadre | ✅ 8/8 |
| `test_db.py` | 10 (×2 motores) | Saldos, tipo inválido, duplicados y ocurrencias, cuadre con inversiones y créditos, deuda vinculada a tarjeta, validaciones de deudas, correcciones, resumen, estadísticas | ✅ 10/10 en SQLite y en PostgreSQL |
| `test_deudas.py` | 12 | Tasa mensual, amortización contra la fórmula, avalancha vs. bola de nieve, más pago termina antes, mes libre, pago insuficiente, mínimos que no cubren intereses, usura, API de deudas y plan | ✅ 12/12 |
| `test_llm.py` | 17 | Lectura de PDF, respuestas tolerantes, métricas, extracción perfecta en las 3 plantillas, reintento, parámetro `think`, errores de Ollama, runs y trazas en MLflow, PDF desde la API (con un Ollama simulado) | ✅ 17/17 |
| **Total** | **101** (111 con PostgreSQL) | | **✅ 101/101** |

**Trazabilidad con los requisitos**

| Requisito | Prueba que lo verifica |
|---|---|
| RF-04 Leer CSV e informar errores | `test_reporta_filas_con_errores_sin_detenerse`, `test_falla_si_faltan_columnas` |
| RF-05 Vista previa sin guardar | `test_flujo_completo_de_importacion` |
| RF-06 Sin duplicados | `test_importar_dos_veces_no_duplica_pero_respeta_movimientos_repetidos` |
| RF-08 Reglas antes que el modelo | `test_categorizador_usa_reglas_antes_que_el_modelo` |
| RF-09 Por revisar | `test_categorizador_marca_para_revision_la_baja_confianza` |
| RF-10 Corrección como etiqueta | `test_correccion_queda_registrada_como_etiqueta` |
| RF-13 Puerta y promoción | `test_pipeline_registra_y_promueve_solo_si_pasa_la_puerta` |
| RNF-05 Funciona sin modelo | `test_api_funciona_solo_con_reglas_si_no_hay_modelo` |

## 3. Evaluación del modelo

### 3.1 Datos usados

| Conjunto | Filas | Origen |
|---|---|---|
| Dataset completo | 68.000 → **45.995 únicas** | Generador abierto del dataset `DoDataThings/us-bank-transaction-categories-v2` (ver nota) |
| Entrenamiento / validación / prueba | 32.195 / 6.900 / 6.900 | División estratificada 70/15/15, semilla 42 |
| Conjunto colombiano | 151 | Escrito y etiquetado por el equipo: 108 con comercios del diccionario y 43 sin regla, a propósito |
| Muestra del repo | 2.040 (120 por categoría) | Para pruebas y CI |

> **Nota sobre los datos.** El entorno donde se preparó el Sprint 1 no tenía acceso a Hugging Face, así que estos números salen de una copia regenerada con el [generador abierto](https://github.com/wnstnb/foliome) que publicó el autor del dataset (misma distribución y formato, 68.000 filas). Al correr `python -m lukas.ml.entrenar` con internet se usa el dataset publicado y los resultados pueden variar en milésimas. **Actualiza esta tabla con tu propio run.**

### 3.2 Comparación de candidatos (validación)

| Modelo | Representación | F1 macro | Accuracy | Tiempo de entrenamiento |
|---|---|---|---|---|
| `nb_palabras` (línea base) | Conteo de palabras 1-2 gramas + Naive Bayes complementario | 0,9912 | 0,9896 | 0,3 s |
| `lr_palabras` | TF-IDF de palabras 1-2 gramas + regresión logística | 0,9948 | 0,9941 | 2,6 s |
| `svm_palabras` | TF-IDF de palabras + SVM lineal calibrada | 0,9950 | 0,9942 | 7,5 s |
| **`lr_caracteres`** | **TF-IDF de caracteres 2-5 + regresión logística** | **0,9976** | **0,9975** | 18,3 s |

### 3.3 Modelo final en prueba

`lr_caracteres`, reentrenado con entrenamiento + validación y evaluado en las 6.900 filas de prueba:

| Métrica | Valor | Puerta |
|---|---|---|
| F1 macro | **0,9985** | ≥ 0,85 ✅ |
| Accuracy | 0,9984 | |
| Precisión macro / recall macro | 0,9984 / 0,9986 | |
| Latencia p95 (lote de 100) | **4,8 ms** | ≤ 200 ms ✅ |

Las categorías con algún error son Suscripciones (F1 0,991), Transferencias (0,994), Salud (0,995), Compras (0,996) y Servicios (0,999). Las 12 restantes tienen F1 de 1,000.

![Matriz de confusión](img/matriz_confusion.png)

**Lectura honesta:** un F1 de 0,998 no significa que Lukas categorice perfecto. Los datos son sintéticos y salen de plantillas, así que el conjunto de prueba se parece mucho al de entrenamiento. Por eso existe el conjunto colombiano.

### 3.4 Conjunto colombiano

| Configuración | Exactitud | F1 macro |
|---|---|---|
| Solo modelo | **36,4 %** | 0,300 |
| Solo reglas (sobre lo que cubren) | 100 % en el 71,5 % cubierto | |
| **Híbrido: reglas + modelo** | **79,5 %** | 0,801 |

En las 43 descripciones sin regla:

- el modelo acierta **27,9 %**;
- marca para revisión 26 (60,5 %);
- de las 17 que no marca, acierta 64,7 %.

En total, **21,2 %** de los movimientos necesitarían que la persona los revise o corrija. La meta de la startup para pasar a Beta es que 7 de cada 10 importaciones no necesiten correcciones.

**Errores típicos del modelo** (salida de `python scripts/analizar_conjunto_co.py`):

| Descripción | Real | Predicho | Confianza | ¿Marcado? |
|---|---|---|---|---|
| COMPRA EN TIENDA DON CHEPE | Mercado | Restaurantes | 0,74 | No |
| MONTALLANTAS EL CHINO | Transporte | Restaurantes | 0,86 | No |
| TENNIS SA CHIPICHAPE | Compras | Restaurantes | 0,84 | No |
| ACADEMIA DE INGLES SMART | Educación | Mercado | 0,79 | No |
| TRASLADO ENTRE CUENTAS PROPIAS | Transferencias | Salud | 0,24 | Sí |
| AMORTIZACION PRESTAMO | Pago de deudas | Compras | 0,27 | Sí |

El modelo no conoce el vocabulario en español ("tienda", "traslado", "amortización") y se confía de más con nombres que no ha visto. Esto confirma **EXP-02** y motiva el Sprint 3: datos colombianos reales, correcciones de usuarios y un mejor umbral (EXP-03, EXP-04, EXP-05).

**Limitación:** el conjunto colombiano lo escribió el mismo equipo que escribió las reglas, así que la cobertura de las reglas es optimista. Sirve como prueba de regresión, no como estimación del desempeño real.

### 3.5 La puerta de calidad funcionando

Con la muestra del repo (2.040 filas) el mejor modelo logra F1 macro 0,840 y la puerta lo **rechaza** (< 0,85): el run queda en MLflow con la etiqueta `puerta_calidad: rechazada` y no se registra. Con el dataset completo pasa y se promueve. La prueba `test_pipeline_registra_y_promueve_solo_si_pasa_la_puerta` verifica los tres casos: aprobado y promovido, empate con el champion (se promueve el más reciente) y rechazado.

![Runs en MLflow](img/mlflow_runs.png)

![Run final con sus métricas](img/mlflow_run_final.png)

![Modelo registrado con alias champion](img/mlflow_registro.png)

## 4. Pruebas de aceptación del Sprint 1

| Historia | Escenario | Resultado |
|---|---|---|
| HU-01, HU-02 | Crear "Ahorros nómina" (2.500.000) y "Visa Oro" (−4.200.000); el cuadre muestra lo que se tiene, lo que se debe y el neto | ✅ |
| HU-03, HU-04 | Subir `extracto_ahorros_noviembre.csv`: 24 movimientos leídos, 21 por regla, 1 por revisar, sin guardar | ✅ |
| HU-03 | Subir `extracto_tarjeta_noviembre.csv` con columnas de débito y crédito | ✅ |
| HU-05 | Subir el mismo extracto otra vez: 0 nuevos, 24 duplicados; los dos *UBER \*TRIP* del 7 de noviembre se conservan | ✅ |
| HU-07, HU-08 | *GALERIA ALAMEDA PUESTO 23* sale como Restaurantes (0,41) y por revisar; se corrige a Mercado y queda en `correcciones` | ✅ |
| HU-09 | El resumen ordena las salidas por categoría | ✅ |
| HU-10 a HU-14 | Visa vinculada a su cuenta, crédito de libre inversión y tarjeta de almacén; con $1.070.000 al mes: 16 meses con las dos estrategias, avalancha $13.596 más barata, bola de nieve cierra la primera deuda en el mes 4 (vs. 10), ahorro de $826.665 frente a solo mínimos | ✅ |

![Resumen](img/app_resumen.png)

![Importar extracto](img/app_importar.png)

![Movimientos](img/app_movimientos.png)

![Deudas y plan de pago](img/app_deudas.png)

![API](img/api_docs.png)

## 5. Extracción de PDF con modelos de lenguaje

El plan, las métricas y la tabla de resultados están en [llmops.md](llmops.md). La comparación de los tres modelos se corre en una GPU local con `python -m lukas.llm.comparar`; las pruebas automáticas usan un Ollama simulado.

## 6. Pendiente para los siguientes sprints

- Conjunto colombiano **real** de al menos 300 movimientos, anonimizado, con testers (S3).
- Prueba de usabilidad con 5 personas (S3).
- Pruebas de carga de la API y del drift con datos simulados (S4).
- Pruebas de seguridad: acceso cruzado entre usuarios y borrado de datos (S5).
