# Backlog de Lukas

Lukas lleva **dos backlogs**, como se recomienda en Scrum para proyectos de ML:

1. **Backlog de producto**: historias de usuario y tareas técnicas que entregan valor visible.
2. **Backlog de experimentos**: hipótesis sobre datos y modelos, cada una con una métrica y un umbral de éxito. Un experimento puede fallar y aun así ser un buen resultado, porque decide qué construir.

Además hay **spikes**: investigaciones cortas y con tiempo fijo para reducir incertidumbre antes de estimar.

**Convenciones**

- Prioridad MoSCoW: **M** (debe), **S** (debería), **C** (podría), **W** (no por ahora).
- Puntos de historia en Fibonacci (1, 2, 3, 5, 8, 13).
- Estado: ✅ hecho · 🔄 en curso · ⏳ pendiente.
- Persona principal: **Camila**, 31 años, profesional en Cali con salario, dos tarjetas de crédito, un crédito de libre inversión y cuentas en dos bancos y Nequi (ver [Data Innovation Board](negocio/data-innovation-board.md)).

## Definición de listo (DoR)

Una historia entra a un sprint cuando:

- tiene el formato "Como… quiero… para…" y criterios de aceptación verificables;
- está estimada y cabe en un sprint;
- si depende de datos o de un modelo, el experimento o spike que la habilita ya terminó.

## Definición de hecho (DoD)

Una historia está hecha cuando:

- el código está en `main`, pasa `ruff` y todas las pruebas (`pytest`) en CI;
- tiene pruebas automáticas de sus criterios de aceptación;
- si toca el modelo: el entrenamiento quedó registrado en MLflow y pasó la puerta de calidad;
- la documentación afectada está actualizada (README, requisitos o arquitectura);
- se mostró funcionando en la demo del sprint.

---

## 1. Backlog de producto

### Épica E1 · Categorización con IA y MLOps

| ID | Historia o tarea | Criterios de aceptación | Prior. | Pts | Sprint | Estado |
|---|---|---|---|---|---|---|
| TEC-01 | Como equipo, quiero un pipeline de entrenamiento reproducible para entrenar el categorizador con un solo comando | `python -m lukas.ml.entrenar` carga, valida, prepara, divide, entrena y evalúa; cada ejecución queda en MLflow con parámetros, métricas, huella de datos y commit | M | 8 | S1 | ✅ |
| TEC-02 | Como equipo, quiero una puerta de calidad y un registro de modelos para que a producción solo llegue un modelo que cumpla la meta | Solo se registra si F1 macro ≥ 0,85 y latencia p95 ≤ 200 ms; el alias `@champion` cambia solo si el retador le gana al actual en el mismo conjunto de prueba | M | 5 | S1 | ✅ |
| TEC-05 | Como Camila, quiero que Lukas reconozca los comercios colombianos para no corregir lo obvio | Diccionario de reglas editable (`configs/reglas_co.yaml`); 100 % de precisión de las reglas en el conjunto colombiano; cobertura ≥ 65 % | M | 3 | S1 | ✅ |
| HU-06 | Como Camila, quiero que mis movimientos se categoricen solos para no clasificarlos a mano | Reglas primero y modelo después; cada resultado trae categoría, confianza y fuente (`regla`, `modelo`) | M | 5 | S1 | ✅ |
| HU-07 | Como Camila, quiero ver cuáles movimientos debo revisar para confiar en el resto | Si la confianza del modelo es menor que el umbral (0,55), el movimiento queda "por revisar" | M | 2 | S1 | ✅ |
| HU-08 | Como Camila, quiero corregir una categoría para que Lukas aprenda | La corrección cambia la categoría, marca la fuente como `usuario` y queda guardada como etiqueta en la tabla `correcciones` | M | 3 | S1 | ✅ |
| TEC-07 | Como equipo, quiero exportar las correcciones como datos de entrenamiento para reentrenar con casos reales | Comando que genera un CSV versionado con huella; se excluyen datos personales (nombres en transferencias) | M | 3 | S3 | ⏳ |
| TEC-08 | Como equipo, quiero reentrenar con datos públicos más correcciones y comparar contra el champion | El pipeline acepta varias fuentes; el reporte muestra el F1 en el conjunto colombiano antes y después | M | 5 | S3 | ⏳ |
| HU-17 | Como Camila, quiero crear mis propias reglas ("si dice DON CHEPE, es Mercado") para no corregir dos veces lo mismo | Reglas por usuario que se aplican antes que las globales; se pueden borrar | S | 5 | S3 | ⏳ |
| TEC-15 | Como equipo, quiero un LLM de respaldo para los movimientos de baja confianza | Solo se llama si el modelo duda; costo por 1.000 movimientos medido; nunca se envían nombres ni números de cuenta | C | 8 | Alpha | ⏳ |

### Épica E2 · Cuentas, movimientos y cuadre

| ID | Historia | Criterios de aceptación | Prior. | Pts | Sprint | Estado |
|---|---|---|---|---|---|---|
| HU-01 | Como Camila, quiero crear mis cuentas (ahorros, corriente, tarjeta, billetera, efectivo) para ver todo en un solo lugar | Nombre, tipo, entidad y saldo inicial; en tarjetas la deuda se registra en negativo | M | 3 | S1 | ✅ |
| HU-02 | Como Camila, quiero ver cuánto tengo, cuánto debo y la diferencia para saber dónde estoy parada | El cuadre suma cuentas y billeteras (tienes), tarjetas (debes) y el neto; los saldos incluyen los movimientos importados | M | 3 | S1 | ✅ |
| HU-09 | Como Camila, quiero ver en qué se me fue la plata para decidir dónde recortar | Gráfico de salidas por categoría, de mayor a menor, filtrable por cuenta y mes (API) | M | 2 | S1 | ✅ |
| HU-15 | Como Camila, quiero ver mi patrimonio neto (cuentas + inversiones − deudas) para medir mi progreso | Incluye créditos e inversiones (nuevo tipo de cuenta); historial mensual | S | 3 | S2 | ✅ Patrimonio actual; el historial mensual pasa a S3 |

### Épica E3 · Importación de extractos

| ID | Historia | Criterios de aceptación | Prior. | Pts | Sprint | Estado |
|---|---|---|---|---|---|---|
| HU-03 | Como Camila, quiero subir el extracto en CSV para no digitar movimientos | Reconoce `,` `;` `\|` y tabulador; UTF-8 y Latin-1; montos colombianos; fecha día/mes/año o año-mes-día; columna de valor o columnas de débito y crédito; informa las filas con error sin detenerse | M | 8 | S1 | ✅ |
| HU-04 | Como Camila, quiero ver una vista previa categorizada antes de guardar para confirmar que está bien | La vista previa no guarda nada y muestra categoría, confianza y fuente | M | 3 | S1 | ✅ |
| HU-05 | Como Camila, quiero poder subir el mismo extracto dos veces sin duplicar movimientos | Huella por cuenta, fecha, descripción, valor y ocurrencia; movimientos idénticos el mismo día se respetan | M | 3 | S1 | ✅ |
| HU-16 | Como Camila, quiero subir el archivo tal como lo descarga mi banco (Bancolombia, Davivienda, Nequi) | Plantillas por banco detectadas automáticamente; probadas con extractos reales anonimizados | M | 8 | S3 | ⏳ |
| HU-21 | Como Camila, quiero subir el extracto en PDF porque es lo que me llega al correo | Un modelo local (Ollama) extrae fecha, descripción y valor por página; F1 ≥ 0,90 en los extractos de prueba y luego en PDF reales de 2 bancos | M | 13 | S1+ | 🔄 Lectura con LLM local integrada en la API y la app; falta validar con PDF reales |

### Épica E4 · Deudas y plan de pago (la cuña de Lukas)

| ID | Historia | Criterios de aceptación | Prior. | Pts | Sprint | Estado |
|---|---|---|---|---|---|---|
| HU-10 | Como Camila, quiero registrar mis tarjetas con tasa E.A., cuota mínima, fecha de corte y fecha de pago | Alerta si la tasa supera la usura vigente (28,34 % E.A., noviembre de 2026); convierte E.A. a mensual vencida; la tarjeta se puede vincular a su cuenta para que el saldo salga de los movimientos | M | 5 | S2 | ✅ |
| HU-11 | Como Camila, quiero registrar mis créditos con saldo, cuota, tasa y plazo | Calcula el saldo proyectado mes a mes | M | 5 | S2 | ✅ |
| HU-12 | Como Camila, quiero ver mi deuda total y cuánto pago de intereses al mes | Suma por producto y total; intereses del mes estimados con la tasa registrada | M | 5 | S2 | ✅ |
| HU-13 | Como Camila, quiero un plan para salir de deudas que me diga en qué orden pagar | Compara avalancha (mayor tasa primero) y bola de nieve (menor saldo primero) con el mismo pago mensual, y solo mínimos como referencia | M | 8 | S2 | ✅ |
| HU-14 | Como Camila, quiero saber en qué mes quedo libre de deudas y cuánto me ahorro en intereses | Mes libre de deudas e intereses totales por estrategia; diferencia entre ambas y ahorro frente a pagar solo mínimos | M | 5 | S2 | ✅ |
| HU-20 | Como Camila, quiero un aviso antes de la fecha de pago para no pagar mora | Correo 3 días antes; en Premium, también por WhatsApp | S | 5 | S5 | ⏳ |

### Épica E5 · Operación, monitoreo y despliegue

| ID | Tarea | Criterios de aceptación | Prior. | Pts | Sprint | Estado |
|---|---|---|---|---|---|---|
| TEC-03 | API con FastAPI para categorizar, cuentas, extractos y movimientos | Documentación OpenAPI en `/docs`; validación con Pydantic; si no hay modelo, responde solo con reglas | M | 5 | S1 | ✅ |
| TEC-04 | Pruebas automáticas e integración continua | Pruebas unitarias, de integración y de API; GitHub Actions corre ruff, pytest y un entrenamiento de humo | M | 5 | S1 | ✅ |
| TEC-17 | Trazas de las llamadas al LLM en MLflow (prompt, respuesta, tokens, latencia) | Cada llamada a Ollama es un span `LLM` dentro de una traza `extraer_movimientos_pdf` | M | 3 | S1+ | ✅ |
| TEC-16 | Registro de predicciones para monitoreo | Tabla `predicciones` con categoría, confianza, fuente y versión del modelo; endpoint `/monitoreo` | M | 2 | S1 | ✅ |
| TEC-09 | Contenedores con Docker Compose (MLflow, API, interfaz, PostgreSQL) | `docker compose up` levanta todo; el modelo se carga desde el registro; la imagen se construye en CI | M | 5 | S2 | ✅ Adelantado del S4 ([despliegue.md](despliegue.md)) |
| TEC-10 | Métricas de Prometheus y tablero en Grafana | Latencia, volumen, confianza media, cobertura de reglas y tasa de corrección | M | 5 | S4 | ⏳ |
| TEC-11 | Reporte de drift | Compara la distribución de confianza y de categorías de la última semana contra la de referencia (PSI); alerta si PSI > 0,2 | M | 5 | S4 | ⏳ |
| TEC-12 | Soportar PostgreSQL además de SQLite | Mismas pruebas pasando contra PostgreSQL (SQLAlchemy, `DATABASE_URL`) | S | 5 | S2 | ✅ Adelantado del S4 |
| TEC-14 | Desplegar la versión beta en la nube | URL pública con HTTPS; copias de seguridad diarias | M | 5 | S5 | ⏳ |

### Épica E6 · Privacidad, seguridad y cumplimiento

| ID | Historia o tarea | Criterios de aceptación | Prior. | Pts | Sprint | Estado |
|---|---|---|---|---|---|---|
| HU-18 | Como Camila, quiero una cuenta con correo y contraseña para que solo yo vea mis datos | Contraseñas con hash; cada consulta filtra por usuario; pruebas de acceso cruzado | M | 8 | S5 | ⏳ |
| HU-19 | Como Camila, quiero borrar todos mis datos con un botón | Borrado real de cuentas, movimientos, correcciones y predicciones; confirmación por correo | M | 3 | S5 | ⏳ |
| NEG-03 | Política de tratamiento de datos y términos (Ley 1581 de 2012), con el aviso de que Lukas no es asesoría financiera | Publicada antes de recibir datos de testers | M | 3 | S5 | ⏳ |

### Épica E7 · Validación del negocio y monetización

| ID | Tarea | Criterios de aceptación | Prior. | Pts | Sprint | Estado |
|---|---|---|---|---|---|---|
| NEG-01 | 15 entrevistas a personas con 2 o más deudas | Guion fijo; hallazgos en el DIB; 5 por sprint entre S2 y S4 | M | 5 | S2–S4 | ⏳ |
| NEG-02 | Preventa del plan fundador con links de pago | 10 preventas de $99.000 al año como puerta para seguir | M | 3 | S6 | ⏳ |
| NEG-04 | Tablero de KPI de producto y negocio | Activación, retención semana 4, importaciones sin corrección y conversión (ver [estrategia](negocio/estrategia.md)) | S | 3 | S6 | ⏳ |

### Épica E8 · Entregables académicos

| ID | Tarea | Criterio | Sprint | Estado |
|---|---|---|---|---|
| ACA-01 | Pitch de 3 minutos con demo | [docs/pitch](pitch/) | S1 | ✅ |
| ACA-02 | Business Model Canvas, Data Innovation Board, misión, visión, OKR y KPI | [docs/negocio](negocio/) | S1 | ✅ |
| ACA-03 | Artículo científico: resumen, introducción, estado del arte y metodología | [docs/articulo](articulo/articulo.md) | S1 | ✅ |
| ACA-04 | Artículo: resultados, discusión y conclusiones | Con los resultados de S3 y S4 | S4 | ⏳ |

**Fuera de alcance por ahora (W):** app nativa, conexión directa con bancos por finanzas abiertas, asesoría o recomendación de productos financieros, otros países.

---

## 2. Backlog de experimentos

Cada experimento queda registrado en MLflow (experimento `lukas-categorizador`) o en este documento si es de negocio.

| ID | Hipótesis | Métrica y umbral | Sprint | Resultado |
|---|---|---|---|---|
| EXP-01 | Un modelo lineal sobre TF-IDF basta para categorizar descripciones del dataset público | F1 macro en prueba ≥ 0,85 | S1 | ✅ Confirmada. `lr_caracteres` gana en validación (0,9976) y logra F1 macro 0,9985 en prueba, con latencia p95 de 4,8 ms por lote de 100. Los datos son sintéticos, así que el resultado es optimista |
| EXP-02 | Un modelo entrenado con descripciones de EE. UU. no generaliza a extractos colombianos | Exactitud en el conjunto colombiano (151 filas) | S1 | ✅ Confirmada. Solo modelo: 36,4 %. Con reglas colombianas: 79,5 %. Sin regla, el modelo acierta 27,9 % |
| EXP-03 | Se puede elegir un umbral de confianza que marque casi todos los errores sin marcar casi todo | ≥ 90 % de aciertos entre lo no marcado, marcando ≤ 30 % | S3 | ⏳ Hoy, sin regla, lo no marcado acierta 64,7 % |
| EXP-04 | Generar descripciones sintéticas colombianas (plantillas de bancos y comercios locales) sube el desempeño del modelo en Colombia | Exactitud del modelo solo en el conjunto CO ≥ 70 % | S3 | ⏳ |
| EXP-05 | Reentrenar con las correcciones de los testers mejora el sistema sin dañar el dataset público | +10 puntos en el conjunto CO real con ≤ 1 punto de pérdida en el público | S3 | ⏳ |
| EXP-06 | Validación externa con descripciones reales (520 filas del dataset de Surge AI, mapeadas a la taxonomía de Lukas) | Exactitud ≥ 80 % en las categorías comparables | S3 | ⏳ |
| EXP-07 | Embeddings multilingües (sentence-transformers) superan a TF-IDF en descripciones en español | +5 puntos en el conjunto CO con latencia p95 ≤ 200 ms | S4 | ⏳ |
| EXP-08 | Un LLM de respaldo para baja confianza sube la exactitud a un costo aceptable | ≥ 90 % en el conjunto CO con costo ≤ $20 COP por cada 1.000 movimientos | Alpha | ⏳ |
| EXP-09 | Un modelo local pequeño (≤ 4B, cabe en 6 GB de VRAM) extrae bien los movimientos de un PDF | F1 ≥ 0,90 en los 9 extractos de prueba; comparar qwen3.5:4b, gemma3:4b y llama3.2:3b | S1+ | 🔄 Código y conjunto listos ([llmops.md](llmops.md)); falta correr en la GPU |
| EXP-N1 | Las personas con deudas pagan por un plan para salir de ellas | 10 preventas fundador después de 15 entrevistas | S6 | ⏳ |

## 3. Spikes

| ID | Pregunta | Tiempo | Sprint | Estado |
|---|---|---|---|---|
| SPK-01 | ¿Cómo se ven los CSV y PDF reales de Bancolombia, Davivienda, Nequi y Daviplata? | 4 h | S2 | ⏳ |
| SPK-02 | ¿Cómo calculan los bancos los intereses de tarjeta en Colombia (tasa E.A., compras a cuotas, pago mínimo)? | 4 h | S2 | ✅ Se usa tasa mensual equivalente sobre el saldo y cuota mínima fija; el cálculo por compra y por día queda documentado como simplificación |
| SPK-03 | ¿Qué exige el Decreto 0368 de 2026 (finanzas abiertas) a un tercero no vigilado y cuándo aplicaría a Lukas? | 3 h | S5 | ⏳ |
| SPK-04 | ¿Qué cláusulas del contrato laboral afectan a Lukas (exclusividad, propiedad intelectual)? | Revisión con abogado | S2 | ⏳ |
