# Data Innovation Board de Lukas

El tablero conecta lo que el usuario necesita con los datos que hay y la idea de datos que lo resuelve. Se actualiza en la demo de cada sprint.

**Versión:** Sprint 1, 28 de noviembre de 2026.

## 1. Usuario

**Camila**, 31 años, profesional en Cali con salario. Tiene dos tarjetas de crédito (una en Bancolombia y otra en Davivienda), un crédito de libre inversión, cuenta de nómina y Nequi. Paga lo que el banco le dice cada mes, pero no sabe cuánto debe en total.

## 2. Necesidades del usuario

1. Saber **cuánto debe en total** entre todas sus tarjetas y créditos.
2. Saber **cuánto le cuestan los intereses** cada mes.
3. Saber **en qué orden pagar** para salir antes y pagar menos.
4. Ver **en qué se le va la plata** sin digitar ni clasificar movimientos.
5. Hacerlo **sin entregar las claves** del banco.

## 3. Insights

- Cada banco muestra **solo sus productos** y la cuota del mes; nadie suma la foto completa.
- Las apps de gastos fallan porque **registrar a mano se abandona**; la categorización automática es la condición para que la gente vuelva.
- Con tasas cerca de la usura, **pagar en el orden equivocado cuesta plata todos los meses**.
- Muchas personas prefieren pagar primero las deudas pequeñas aunque las grandes tengan mayor tasa; esa preferencia por "pequeñas victorias" está documentada (Amar et al., 2011; Gal y McShane, 2012). El plan debe mostrar las dos estrategias y lo que cuesta cada una.
- En Colombia el extracto mezcla **conceptos propios**: 4x1000, cuota de manejo, compras a cuotas, PSE, Nequi, Bre-B. Un modelo entrenado afuera no los entiende.

## 4. Hechos

| Hecho | Cifra | Fuente |
|---|---|---|
| Personas con tarjeta de crédito | Más de 8,5 millones | Superfinanciera vía Infobae (2026) |
| Ingreso de los hogares que se va en cuotas | 27,4 % | Banco de la República vía La República (2026) |
| Tasa de usura de abril de 2026 | 26,76 % E.A. | La República (2026) |
| Finanzas abiertas obligatorias | Decreto 0368 del 7 de abril de 2026 | Ministerio de Hacienda |
| Exactitud de un modelo entrenado con datos de EE. UU. en descripciones colombianas | 36,4 % | Experimento EXP-02 de Lukas |

## 5. Datos existentes

| Dato | Dónde está | Formato | Acceso |
|---|---|---|---|
| Extractos de movimientos | Portal de cada banco | CSV, Excel o PDF; varía por banco | Lo descarga la persona |
| Descripciones de transacciones etiquetadas | `DoDataThings/us-bank-transaction-categories-v2` en Hugging Face | 68.000 filas, 17 categorías, sintético, EE. UU. | Público, MIT |
| Descripciones reales etiquetadas | Dataset de Surge AI (520 filas) | CSV, categorías jerárquicas | Público |
| Tasas de usura | Superintendencia Financiera | Publicación mensual | Público |
| Saldos, tasas y cuotas de deudas | Extractos de tarjeta y certificados de crédito | PDF | Lo ingresa la persona |

## 6. Necesidades que resuelve el Sprint 1

| Necesidad | Cómo | Estado |
|---|---|---|
| 4. Ver en qué se va la plata sin clasificar a mano | Importación de CSV + categorización híbrida + gastos por categoría | ✅ |
| 5. Sin claves del banco | Se sube el extracto; no hay conexión con bancos | ✅ |
| 1. Cuánto debe en total | Cuadre con tarjetas (créditos llegan en S2) | 🔄 |
| 2 y 3. Intereses y orden de pago | Plan avalancha vs. bola de nieve | ⏳ S2 |

## 7. Datos adicionales que se necesitan

- **Extractos colombianos reales y anonimizados** de 10 a 15 testers para un conjunto de evaluación de al menos 300 movimientos (S3).
- **Correcciones de los usuarios** dentro de la app: ya se guardan como etiquetas.
- **Tasa, cuota, fecha de corte y saldo** de cada deuda, que ingresa la persona (S2).
- **Plantillas de extracto** de Bancolombia, Davivienda, Nequi y Daviplata (S3).

## 8. Idea de datos

> **Un categorizador híbrido que aprende de las correcciones.** Las reglas de comercios colombianos resuelven lo frecuente con precisión total; un modelo de texto entrenado con datos abiertos cubre la cola larga y marca lo dudoso; cada corrección de la persona se vuelve una etiqueta colombiana para reentrenar. Sobre los movimientos ya categorizados, Lukas calcula la deuda total, los intereses y el plan para salir de deudas.

El ciclo de mejora es el corazón del producto: **más uso → más correcciones → mejor modelo en Colombia → menos correcciones → más uso.**

## 9. Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| El modelo no generaliza a Colombia (confirmado: 36,4 %) | Alto | Reglas primero, umbral de revisión, reentrenar con datos reales (S3) |
| Datos sintéticos dan métricas optimistas | Medio | Reportar siempre el conjunto colombiano junto al de prueba |
| Privacidad: las descripciones pueden tener nombres de personas | Alto | Anonimizar antes de entrenar; borrado real; Ley 1581 |
| Las personas no quieren subir extractos | Alto | Medir abandono en la beta; finanzas abiertas a futuro |
| Cambio de formato de los bancos | Medio | Lector flexible y plantillas con pruebas |
| Sesgo hacia ciertos bancos o ciudades | Medio | Conjunto de evaluación con varios bancos y ciudades |
| Parecer asesoría financiera | Medio | Informar y calcular, no recomendar productos |

## 10. Datos existentes usados (Sprint 1)

- Dataset de Hugging Face para entrenar (45.995 descripciones únicas).
- Conjunto colombiano escrito por el equipo (151 descripciones) para evaluar.
- Extractos de ejemplo (35 movimientos) para la demo.

## 11. Tablero de control

| Indicador | Hoy (S1) | Meta | Dónde se mide |
|---|---|---|---|
| F1 macro en prueba | 0,9985 | ≥ 0,85 | MLflow |
| Exactitud híbrida en el conjunto colombiano | 79,5 % | ≥ 90 % con datos reales (S3) | MLflow, `co_hibrido_accuracy` |
| Cobertura de reglas | 71,5 % | Informativo | MLflow, `/monitoreo` |
| Movimientos por revisar o corregir | 21,2 % | ≤ 15 % | `scripts/analizar_conjunto_co.py` |
| Importaciones sin corrección | — | ≥ 70 % para Beta | App (S5) |
| Latencia p95 por lote de 100 | 4,8 ms | ≤ 200 ms | MLflow |
| Correcciones acumuladas | — | 300 para reentrenar | `/monitoreo` |

En el Sprint 4 este tablero pasa a Grafana.
