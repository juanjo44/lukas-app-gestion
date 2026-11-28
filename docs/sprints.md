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
| S2 | 28 nov – 5 dic | Deudas, plan de pago, patrimonio, Docker y PostgreSQL ✅ | Alpha |
| S3 | 7 – 12 dic (8 dic festivo) | Comercios colombianos reales y reentrenamiento con correcciones | Alpha |
| S4 | 14 – 19 dic | Monitoreo, drift y despliegue de prueba | Alpha → Beta |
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

## Sprint 2 · 28 nov – 5 dic ✅ (adelantado)

**Meta:** que Camila vea su deuda total y un plan para salir de deudas con el mes en que queda libre.

| Entregado | Puntos |
|---|---|
| SPK-02 Cálculo de intereses en Colombia (simplificación documentada) | (4 h) |
| HU-10 Tarjetas con tasa, cuota, corte, pago y alerta de usura | 5 |
| HU-11 Créditos | 5 |
| HU-12 Deuda total e intereses del mes | 5 |
| HU-13 Plan avalancha vs. bola de nieve (y solo mínimos como referencia) | 8 |
| HU-14 Mes libre de deudas e intereses ahorrados | 5 |
| HU-15 Patrimonio neto con inversiones (sin historial) | 3 |
| TEC-09 Docker Compose (adelantado del S4) | 5 |
| TEC-12 PostgreSQL además de SQLite (adelantado del S4) | 5 |
| **Total** | **41** |

**Pendiente del sprint:** NEG-01 (5 entrevistas) y SPK-04 (revisión del contrato laboral), que no son de código.

**Demo:** Camila registra su Visa (vinculada a la cuenta de la tarjeta), un crédito de libre inversión y la tarjeta de un almacén. Con $1.070.000 al mes queda libre de deudas en 16 meses con cualquiera de las dos estrategias; la avalancha paga $13.596 menos de intereses y la bola de nieve cierra la primera deuda en el mes 4 en lugar del 10. Frente a pagar solo mínimos, se ahorra $826.665 y 12 meses.

**Resultado técnico:** 101 pruebas (111 con PostgreSQL), API con 18 endpoints, imagen de Docker única para todos los servicios.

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

**Meta:** operar el modelo como un producto: métricas, drift, alertas y un despliegue de prueba. Docker y PostgreSQL ya se adelantaron en el S2.

| Historia | Puntos |
|---|---|
| TEC-10 Prometheus y Grafana | 5 |
| TEC-11 Reporte de drift | 5 |
| TEC-14 Despliegue de prueba en un servidor (sin datos reales) | 5 |
| HU-15 Historial mensual del patrimonio | 3 |
| EXP-07 Embeddings multilingües | 5 |
| ACA-04 Resultados y discusión del artículo | 5 |
| NEG-01 5 entrevistas (total 15) | 3 |
| **Total** | **31** |

## Sprint 5 · 4 – 9 ene 2027

**Meta:** beta cerrada con 10 testers usando sus propios datos de forma segura.

HU-18 Cuentas de usuario (8) · HU-19 Borrar mis datos (3) · NEG-03 Política de datos (3) · TEC-14 Despliegue (5) · HU-20 Avisos de pago (5) · SPK-03 Finanzas abiertas (3 h). **Total: 24 + spike.**

## Sprint 6 · 12 – 16 ene 2027

**Meta:** decidir si se sigue, con la puerta de la startup: 10 preventas y 40 % de testers activos en la semana 4.

NEG-02 Preventa (3) · NEG-04 Tablero de KPI (3) · HU-21 Importar PDF (13) · deuda técnica (8). **Total: 27.**
