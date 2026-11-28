# Plan por sprints

**Ritmo:** sprints de una semana, de lunes a sábado. Equipo de una persona (Juan José Betancourt), unas 15 horas por semana, en paralelo al empleo.

**Ceremonias adaptadas a una persona**

| Ceremonia | Cuándo | Qué se hace |
|---|---|---|
| Planeación | Lunes, 30 min | Elegir historias del backlog según la meta del sprint y la velocidad |
| Revisión diaria | Cada sesión de trabajo, 5 min | Qué hice, qué sigue, qué me bloquea (nota en el issue del sprint) |
| Demo | Sábado | Demo grabada de 3 minutos y actualización del Data Innovation Board |
| Retrospectiva | Sábado, 15 min | Qué funcionó, qué cambiar, una acción concreta |

**Herramienta:** GitHub Projects (tablero Kanban: Backlog → Listo → En curso → Revisión → Hecho), con un issue por historia. No se usa Jira.

**Velocidad:** el Sprint 1 cerró 60 puntos con ayuda de IA para escribir código. Para planear se usa una velocidad conservadora de **35 puntos por sprint**.

## Calendario

| Sprint | Fechas | Meta | Etapa |
|---|---|---|---|
| S1 | 23 – 28 nov 2026 | Del notebook a alpha: categorizador con MLOps y app mínima | 30 – 70 % |
| S2 | 30 nov – 5 dic | Deudas, plan de pago y patrimonio | Alpha |
| S3 | 7 – 12 dic (8 dic festivo) | Comercios colombianos reales y reentrenamiento con correcciones | Alpha |
| S4 | 14 – 19 dic | Monitoreo, drift y Docker | Alpha → Beta |
| — | 21 dic – 2 ene | Pausa de fin de año | |
| S5 | 4 – 9 ene 2027 | Beta cerrada: cuentas de usuario, privacidad y despliegue | Beta |
| S6 | 12 – 16 ene (11 ene festivo) | Preventa y medición de KPI | Beta |

En paralelo a S2, S3 y S4 corren las **15 entrevistas** de validación (5 por sprint).

---

## Sprint 1 · 23 – 28 nov 2026 ✅

**Meta:** que la IA salga del notebook. Un categorizador entrenado y versionado con MLflow, servido por una API y usado por una app donde se crean cuentas y se importa un extracto.

| Entregado | Puntos |
|---|---|
| TEC-01 Pipeline de entrenamiento con MLflow | 8 |
| TEC-02 Puerta de calidad y registro `@champion` | 5 |
| TEC-03 API FastAPI | 5 |
| TEC-04 Pruebas y CI | 5 |
| TEC-05 Reglas de comercios colombianos | 3 |
| TEC-16 Registro de predicciones | 2 |
| HU-01, HU-02, HU-03, HU-04, HU-05 Cuentas, cuadre e importación | 20 |
| HU-06, HU-07, HU-08, HU-09 Categorización, revisión, corrección y gastos | 12 |
| ACA-01, ACA-02, ACA-03 Pitch, negocio y artículo | — |
| **Total** | **60** |

**Resultados medidos** (detalle en [pruebas.md](pruebas.md)):

- F1 macro en prueba: **0,9985** con `lr_caracteres` (puerta: ≥ 0,85). Latencia p95: 4,8 ms por lote de 100.
- Conjunto colombiano (151 descripciones): modelo solo **36,4 %**, sistema híbrido **79,5 %**, reglas con 100 % de precisión y 71,5 % de cobertura.
- 69 pruebas automáticas al cierre del sprint (86 con el incremento de LLMOps); ruff sin observaciones.

**Incremento del 28 de noviembre: LLMOps.** Lectura de extractos en PDF con tres modelos locales de Ollama (qwen3.5:4b, gemma3:4b y llama3.2:3b), comparados en MLflow con 9 extractos ficticios y 186 movimientos; cada llamada queda como traza. Integrado en la API y en la app. 17 pruebas nuevas con un Ollama simulado (86 en total). Detalle en [llmops.md](llmops.md).

**Retrospectiva**

- Funcionó: empezar por las reglas (como pedía el plan de la startup) salvó la demo con datos colombianos.
- A mejorar: el dataset público es sintético y de EE. UU.; las métricas del modelo son optimistas. Se necesita un conjunto de evaluación colombiano real.
- Acción: en S3, recoger extractos anonimizados de los testers y medir con ellos.

## Sprint 2 · 30 nov – 5 dic

**Meta:** que Camila vea su deuda total y un plan para salir de deudas con el mes en que queda libre.

| Historia | Puntos |
|---|---|
| SPK-02 Cálculo de intereses en Colombia | (4 h) |
| SPK-04 Revisión del contrato laboral | (externo) |
| HU-10 Tarjetas con tasa, corte y pago | 5 |
| HU-11 Créditos | 5 |
| HU-12 Deuda total e intereses del mes | 5 |
| HU-13 Plan avalancha vs. bola de nieve | 8 |
| HU-14 Mes libre de deudas e intereses ahorrados | 5 |
| HU-15 Patrimonio neto | 3 |
| NEG-01 5 entrevistas | 3 |
| **Total** | **34** |

**Demo esperada:** Camila registra dos tarjetas y un crédito y ve que con la avalancha queda libre de deudas en el mes X y ahorra $Y frente a la bola de nieve.

## Sprint 3 · 7 – 12 dic

**Meta:** que 7 de cada 10 importaciones reales no necesiten correcciones.

| Historia | Puntos |
|---|---|
| SPK-01 Formatos reales de extractos | (4 h) |
| HU-16 Plantillas por banco | 8 |
| TEC-07 Exportar correcciones | 3 |
| TEC-08 Reentrenar con correcciones | 5 |
| HU-17 Reglas personales | 5 |
| EXP-03 Umbral de confianza | 3 |
| EXP-04 Datos sintéticos colombianos | 5 |
| EXP-05 y EXP-06 Correcciones y validación externa | 3 |
| NEG-01 5 entrevistas | 3 |
| **Total** | **35** |

**Criterio de éxito:** exactitud del sistema híbrido ≥ 90 % en un conjunto colombiano real de al menos 300 movimientos.

## Sprint 4 · 14 – 19 dic

**Meta:** operar el modelo como un producto: contenedores, métricas, drift y alertas.

| Historia | Puntos |
|---|---|
| TEC-09 Docker Compose | 5 |
| TEC-10 Prometheus y Grafana | 5 |
| TEC-11 Reporte de drift | 5 |
| TEC-12 PostgreSQL | 5 |
| EXP-07 Embeddings multilingües | 5 |
| ACA-04 Resultados y discusión del artículo | 5 |
| NEG-01 5 entrevistas (total 15) | 3 |
| **Total** | **33** |

## Sprint 5 · 4 – 9 ene 2027

**Meta:** beta cerrada con 10 testers usando sus propios datos de forma segura.

HU-18 Cuentas de usuario (8) · HU-19 Borrar mis datos (3) · NEG-03 Política de datos (3) · TEC-14 Despliegue (5) · HU-20 Avisos de pago (5) · SPK-03 Finanzas abiertas (3 h). **Total: 24 + spike.**

## Sprint 6 · 12 – 16 ene 2027

**Meta:** decidir si se sigue, con la puerta de la startup: 10 preventas y 40 % de testers activos en la semana 4.

NEG-02 Preventa (3) · NEG-04 Tablero de KPI (3) · HU-21 Importar PDF (13) · deuda técnica (8). **Total: 27.**
