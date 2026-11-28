# LLMOps: lectura de extractos en PDF con tres modelos locales

Muchos bancos entregan el extracto en PDF. Lukas lo lee con un modelo de lenguaje que corre en el computador del usuario (Ollama), sin enviar el extracto a ningún servicio externo. Para escoger el modelo se comparan tres, y cada llamada queda trazada en MLflow.

Este incremento responde a la directriz del curso: usar tres modelos para la extracción de datos, compararlos y escoger una herramienta de observabilidad para un caso específico.

## 1. Decisiones

| Decisión | Elección | Por qué |
|---|---|---|
| Dónde corren los modelos | **Ollama, en local** | Los extractos no salen del computador, encaja con la promesa de Lukas ("sin claves y tus datos no se venden"). Costo cero. |
| Herramienta de observabilidad | **MLflow** (trazas de IA generativa) y no Langfuse | MLflow ya registra el categorizador clásico; con las trazas de IA generativa un solo servidor cubre los dos mundos, como mostró el profesor en el laboratorio de LLMOps. [Langfuse](https://langfuse.com/self-hosting) es muy bueno para LLM, pero instalarlo en local exige varios servicios (Postgres, ClickHouse, Redis y almacenamiento S3) y su nube gratuita implicaría enviar descripciones bancarias a un tercero. |
| API de Ollama | Nativa (`/api/chat`) con `format` = esquema JSON | Permite fijar el contexto (`num_ctx`), la semilla y el [esquema de la respuesta](https://docs.ollama.com/capabilities/structured-outputs). |
| Hardware objetivo | Portátil con RTX 3060 (6 GB de VRAM) | Con 6 GB, [un modelo de unos 7B a 4 bits es el techo práctico](https://llmrun.dev/gpu/rtx-3060-laptop); los tres elegidos caben completos en la GPU. |

## 2. Los tres modelos

| Modelo | Familia | Tamaño aprox. | Por qué |
|---|---|---|---|
| `qwen3.5:4b` | Qwen (Alibaba) | 3,4 GB | El "modelito chino" del laboratorio; buen manejo de JSON y de español |
| `gemma3:4b` | Gemma (Google) | 3,3 GB | Modelo pequeño de Google, multimodal y de 140 idiomas |
| `llama3.2:3b` | Llama (Meta) | 2,0 GB | Línea base liviana y muy usada |

Tres familias distintas para que la comparación diga algo. Se cambian en [`configs/extraccion.yaml`](../configs/extraccion.yaml).

Se prefirió `gemma3:4b` a `gemma4:e2b` porque las fuentes no coinciden en el tamaño de la versión de Ollama de `gemma4:e2b` (algunas reportan más de 7 GB, que no cabría completa en 6 GB). Si quieres probarla, descárgala y revisa con `ollama ps` que corra 100 % en la GPU.

## 3. Cómo funciona

```mermaid
flowchart LR
    pdf["PDF del banco"] --> txt["Texto por página<br/>pdfplumber (conserva columnas)"]
    txt --> llm["Modelo en Ollama<br/>prompt + esquema JSON"]
    llm --> val{"¿JSON válido<br/>(Pydantic)?"}
    val -- no --> re["Pide corrección<br/>(1 reintento)"] --> llm
    val -- sí --> filas["fecha · descripción · valor"]
    filas --> cat["Categorizador híbrido<br/>(reglas + modelo)"]
    llm -. "traza: tokens, latencia, entrada y salida" .-> mlf[("MLflow")]
```

- **Página por página.** Cada llamada lleva el encabezado del extracto (banco, tipo de cuenta, periodo) y una página. Así un modelo pequeño no se queda sin contexto y sabe el año cuando la fecha viene como "05/10".
- **Prompt con reglas colombianas:** montos con punto de miles y coma decimal, no confundir la columna *Saldo* con el valor, y en tarjetas de crédito invertir el signo (el banco imprime las compras en positivo; en Lukas una compra es negativa).
- **Esquema y validación:** Ollama restringe la salida al esquema `{"movimientos": [{"fecha", "descripcion", "valor"}]}` y Pydantic la valida. Si falla, se pide una corrección una sola vez.
- **Razonamiento apagado** (`think: false`) en Qwen para que responda más rápido. Si un modelo no admite ese parámetro, el cliente lo reintenta sin él.

Código: [`lukas/llm/`](../lukas/llm/) (`ollama.py`, `pdf.py`, `extraccion.py`, `evaluacion.py`, `comparar.py`).

## 4. Conjunto de evaluación

Nueve extractos **ficticios** en [`data/evaluacion/extractos_pdf/`](../data/evaluacion/extractos_pdf/), cada uno con su respuesta correcta en JSON (186 movimientos en total). Los genera `scripts/generar_extractos_pdf.py`. Cada página dice que es un documento de prueba; los bancos y titulares son inventados.

| Plantilla | Qué la hace difícil | Extractos |
|---|---|---|
| A · Cuenta de ahorros | Fecha sin año ("05/10"), columnas separadas de débitos y créditos, columna de saldo y número de referencia | 10, 18 y 34 movimientos |
| B · Cuenta corriente | Una sola columna de valor con signo y saldo acumulado | 10, 18 y 34 |
| C · Tarjeta de crédito | Recuadro de resumen que no se debe extraer, cuotas, compras impresas en positivo (hay que invertirlas) y dos meses en el periodo | 10, 18 y 34 (el último ocupa 2 páginas) |

## 5. Métricas

| Métrica | Qué mide |
|---|---|
| **F1** | Un movimiento cuenta como correcto si coinciden fecha, monto, signo y descripción (similitud ≥ 0,6). Es la métrica principal |
| Precisión / recall | ¿Extrajo cosas que no son movimientos (saldos, totales)? ¿Se le escaparon movimientos? |
| F1 por plantilla (`f1_A`, `f1_B`, `f1_C`) | Dónde falla cada modelo |
| Documentos que cuadran | La suma de lo extraído es exactamente la suma real |
| JSON válido al primer intento | Confiabilidad del formato |
| Segundos por documento y tokens por segundo | Velocidad en tu GPU |

El ganador es el de mayor F1; si empatan, el más rápido.

## 6. Cómo correrlo en tu portátil

1. Instala Ollama desde [ollama.com/download](https://ollama.com/download) y ábrelo.
2. Descarga los tres modelos (unos 9 GB en total; se guardan una sola vez):

   ```bash
   ollama pull qwen3.5:4b
   ollama pull gemma3:4b
   ollama pull llama3.2:3b
   ```

3. Prueba que uno corre en la GPU: `ollama run llama3.2:3b "hola"` y, en otra terminal, `ollama ps`. La columna PROCESSOR debe decir **100% GPU**.
4. Prueba rápida con 3 extractos y luego la comparación completa:

   ```bash
   python -m lukas.llm.comparar --limite 3
   python -m lukas.llm.comparar
   ```

   Este comando **no** es el mismo que `python -m lukas.ml.entrenar`. Ese entrena el categorizador con 4 modelos clásicos y no usa Ollama (ver la tabla "Dos tareas de IA, dos comandos" en el [README](../README.md)). La comparación de Ollama no lo necesita; la app sí, para categorizar los movimientos que saca del PDF.

   La salida termina con una tabla por modelo y el ganador. También queda en `reportes/comparacion_llm.csv`.
5. Abre MLflow (`mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5000`):
   - **Model training → Runs**, experimento `lukas-extraccion-llm`: un run padre con un run por modelo, sus métricas y el detalle por extracto.
   - Pestaña **Traces**: cada llamada al modelo con el prompt, la respuesta, los tokens y la latencia.
6. Usa el ganador en la app: cambia `modelo_por_defecto` en `configs/extraccion.yaml` (o define `LUKAS_LLM_MODELO`), arranca la API y en **Importar extracto** sube `data/evaluacion/extractos_pdf/extracto_C-01.pdf`.

**Si algo falla**

| Síntoma | Solución |
|---|---|
| "No pude conectarme con Ollama" | Abre la app de Ollama o corre `ollama serve` |
| "Faltan modelos en Ollama" | Corre los `ollama pull` que indica el mensaje |
| Muy lento o `ollama ps` muestra CPU | Cierra otras apps que usen la GPU o baja `num_ctx` a 4096 en `configs/extraccion.yaml` |
| Qwen devuelve texto en lugar de JSON | Hay versiones de Ollama que ignoran el esquema con `think: false` ([issue #14645](https://github.com/ollama/ollama/issues/14645)); actualiza Ollama o cambia a `think: null` |

## 7. Resultados

Pendiente: corre el paso 4 y pega aquí la tabla.

| Modelo | F1 | F1 ahorros | F1 corriente | F1 tarjeta | Cuadran | JSON válido | s por documento |
|---|---|---|---|---|---|---|---|
| qwen3.5:4b | | | | | | | |
| gemma3:4b | | | | | | | |
| llama3.2:3b | | | | | | | |

**Qué esperar:** la plantilla C (tarjeta) es la más difícil por la inversión del signo y el recuadro de resumen. Si ningún modelo supera F1 0,9 en C, la siguiente mejora es pedir al modelo el signo tal como aparece y corregirlo en código según el tipo de cuenta.

## 8. Pruebas automáticas

`tests/test_llm.py` (17 pruebas) usa un **Ollama simulado** (`tests/ollama_falso.py`) que conoce la respuesta correcta. Así se prueba todo sin GPU: lectura del PDF, respuestas con ```` ```json ````, reintentos, el parámetro `think`, errores claros, métricas, runs y trazas en MLflow, y la importación de PDF desde la API.

## 9. Límites

- Solo PDF con texto. Los escaneados necesitan un modelo de visión (siguiente paso).
- Los extractos de prueba son ficticios y de tres plantillas; hay que validar con PDF reales anonimizados de los testers (Sprint 3).
- Los tiempos dependen de la GPU; en CPU un extracto puede tardar minutos.
