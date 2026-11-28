# Guion del pitch de Lukas (3 minutos)

El pitch vende la idea: problema, solución, producto, mercado, cómo gana plata y qué pido. La tecnología queda en el anexo (A1 a A5), para las preguntas. Lo que pide el curso sigue ahí: el estado actual y la documentación están en la diapositiva 8, y la demo en la 4.

Ritmo de referencia: unas 150 palabras por minuto. En la demo hablas más despacio porque estás haciendo clic. Los tiempos son acumulados.

| Diapositiva | Tiempo | Acumulado |
|---|---|---|
| 1. Portada | 8 s | 0:08 |
| 2. Problema | 25 s | 0:33 |
| 3. Solución | 15 s | 0:48 |
| 4. Producto (demo) | 40 s | 1:28 |
| 5. Mercado | 20 s | 1:48 |
| 6. Modelo de negocio | 25 s | 2:13 |
| 7. Plan de monetización | 27 s | 2:40 |
| 8. Estado y lo que pido | 20 s | 3:00 |

Andrea es una persona de ejemplo. Sus deudas son las de la demo y sus cifras salen de la app.

---

## Antes de empezar

### Datos de la demo

Prepáralos una vez, con la API y la app corriendo (con Docker o sin él):

1. Entrena el categorizador si no lo has hecho: `python -m lukas.ml.entrenar` (con Docker: `docker compose --profile entrenar run --rm entrenar`).
2. En **Cuentas**, crea «Ahorros nómina» (ahorros, Bancolombia, saldo 2.500.000) y «Visa Oro» (tarjeta de crédito, Davivienda, saldo −4.200.000).
3. En **Importar extracto**, sube `data/ejemplos/extracto_tarjeta_noviembre.csv` a «Visa Oro» y guárdalo.
4. En **Deudas**, registra estas tres:

   | Deuda | Tipo | Saldo | Tasa E.A. | Cuota mínima |
   |---|---|---|---|---|
   | Visa Oro | Tarjeta de crédito, vinculada a la cuenta «Visa Oro» | Sale de la cuenta: 5.274.700 | 27,9 % | 420.000 |
   | Libre inversión | Libre inversión | 8.500.000 | 19,5 % | 380.000 |
   | Tarjeta Éxito | Tarjeta de crédito, sin vincular | 950.000 | 23,5 % | 90.000 |

5. En el plan debe aparecer 1.070.000 al mes (es el valor sugerido). Revisa que diga **16 meses** con avalancha, **28 meses** pagando solo mínimos y **$826.665** de ahorro. Si ves otras cifras, en el pitch di las que estén en pantalla.

En vivo solo subes el extracto de ahorros para ver la vista previa: **no lo guardes**, así puedes repetir la demo las veces que quieras.

### Pestañas abiertas, en este orden

1. La app en **Importar extracto**, con «Ahorros nómina» elegida y `data/ejemplos/extracto_ahorros_noviembre.csv` a mano.
2. La app en **Deudas**, con el plan a la vista.
3. Para las preguntas: MLflow en el run `final-lr_caracteres`, el repositorio en GitHub y VS Code con los archivos de [Si pide ver código](#si-pide-ver-código).

Para el pitch no necesitas Ollama.

---

## 1. Portada · 8 s

> ¿Sabes cuánto debes en total, sumando todas tus tarjetas y créditos? Soy Juan José y les presento Lukas.

## 2. Problema · 25 s

> Andrea tiene dos tarjetas y un crédito. Cada mes paga 890.000 pesos de mínimos y no sabe que así tarda 28 meses en salir. No es la única: 7,6 millones de colombianos deben en su tarjeta, y los hogares ya destinan el 27 % de su ingreso a cuotas. Cada banco te muestra su cuota; nadie te muestra el total.

## 3. Solución · 15 s

> Lukas arma tu cuadre en cinco minutos, sin pedirte las claves del banco. Subes el extracto, la IA ordena cada movimiento y ves tu deuda total y tu plan para salir. No competimos por anotar gastos: entramos por la deuda.

## 4. Producto · 40 s

Cambia a la app. Lo que está entre paréntesis es lo que haces mientras hablas.

> *(Pestaña Importar extracto, subes `extracto_ahorros_noviembre.csv`)* Andrea sube su extracto tal como sale del banco, y en segundos Lukas ordena sus 24 movimientos.
>
> *(Pestaña Deudas)* Y aquí está lo que ningún banco le muestra: debe 14,7 millones y paga 253.000 pesos de intereses al mes. Con 180.000 pesos más al mes y en el orden correcto, sale en 16 meses, no en 28, y se ahorra 826.000 pesos.

Vuelve a las diapositivas.

**Si la demo falla:** no la arregles en vivo. La diapositiva 4 tiene la pantalla real con las mismas cifras: muéstrala y di lo mismo.

## 5. Mercado · 20 s

> Andrea no está sola. 13,4 millones de colombianos tienen saldo en algún crédito, y 7,6 millones en su tarjeta: ese es nuestro primer cliente. Si cada uno pagara el plan anual, serían casi un billón de pesos al año. Nuestra meta a dos años es modesta: 1.500 suscriptores.

## 6. Modelo de negocio · 25 s

> Lukas gana con suscripciones, no con publicidad ni vendiendo datos. Lo gratis te muestra el problema: cuánto debes y cuánto tardas pagando mínimos. Premium, a 14.900 pesos al mes, te da el plan. Para Andrea, eso es menos del 6 % de lo que paga de intereses cada mes, y se ahorra 3,5 veces lo que le cuesta.

## 7. Plan de monetización · 27 s

> El plan va por etapas. Primero, una preventa: 10 planes fundador antes de construir más. Luego la suscripción: con 157 suscriptores, Lukas cubre sus costos. Después, los fondos de empleados, que pagan 5.000 pesos por cada asociado que lo use, y son 1,3 millones de asociados. En el escenario base, a los dos años, son 23 millones de pesos al mes.

## 8. Estado y lo que pido · 20 s

> Lukas ya funciona: está en alpha, con dos sprints, 101 pruebas y todo documentado en GitHub. Ahora busco a los primeros clientes: personas con tarjeta que quieran el plan fundador y un contacto en un fondo de empleados para el primer piloto. Gracias.

---

## Preguntas probables

### Sobre el negocio

| Pregunta | Respuesta corta | Apóyate en |
|---|---|---|
| ¿Por qué pagaría alguien si hay apps gratis? | Anotar gastos ya es gratis. Lo que vale es dejar de perder plata en intereses: Premium cuesta menos del 6 % de los intereses que Andrea paga cada mes. | Diapositiva 6 |
| ¿De dónde sale el ahorro de $826.665? | De pagar $180.000 más al mes y en el orden correcto. Lukas lo hace visible y dice el orden; el que paga es la persona. | Diapositiva 4 |
| ¿Cuánto le queda a Lukas por suscriptor? | $9.600 al mes. Es un supuesto de la hoja de números: lo que queda del precio después de impuestos, la comisión de la pasarela y los costos variables. Con costos fijos de $1.500.000, el equilibrio son 157 suscriptores. | A5 |
| ¿Qué pasa cuando la persona sale de deudas? | El camino dura entre 12 y 28 meses. Al terminar, Lukas pasa a metas de ahorro, inversiones y el cuadre semanal, y el plan anual también ayuda a retener. | `docs/negocio/monetizacion.md` |
| ¿Por qué pagaría un fondo de empleados? | Los fondos les prestan plata a sus asociados: les conviene que manejen bien sus deudas. Para una empresa, el estrés financiero se traduce en ausentismo y rotación. Y nunca ven los datos de una persona, solo cifras agregadas. | Diapositiva 7 |
| ¿Por qué no cobrar comisión por créditos o compra de cartera? | El incentivo sería empujar más deuda. Mint vivía de eso y cerró en 2024; las que crecieron después cobran suscripción. | `docs/negocio/bmc.md` |
| ¿Cómo van a conseguir usuarios? | Contenido corto sobre «cuánto te cuesta pagar el mínimo», una calculadora gratuita, referidos y afiliados. Tope: $28.800 por suscriptor, tres meses de ingreso. | `docs/negocio/monetizacion.md` |
| ¿1.500 suscriptores en dos años es realista? | Es el 0,02 % de quienes deben en tarjeta. Antes de eso hay una puerta: 10 preventas. Si no se venden, se replantea. | Diapositivas 5 y 7 |
| ¿En qué se diferencia de Bolsio o de la app del banco? | El banco ve solo sus productos. Bolsio se enfoca en el presupuesto. Lukas se enfoca en la deuda total y el orden para pagarla. | Diapositiva 3 |
| ¿Por qué no conectarse directo a los bancos? | Exige convenios y agregadores pagos; con el decreto de finanzas abiertas llegará en unos años. El extracto funciona hoy y no pide claves. | — |
| ¿Es asesoría financiera? | No. Lukas informa y calcula; no recomienda productos. | — |

### Sobre la tecnología

| Pregunta | Respuesta corta | Apóyate en |
|---|---|---|
| ¿Dónde está la IA? | Un categorizador híbrido: reglas de comercios colombianos y un modelo de texto entrenado con 68.000 descripciones públicas. Solo pasa a producción si logra F1 de 0,85 y le gana al actual. | A1 |
| ¿Un F1 de 0,998 no es sobreajuste? | Es optimista porque los datos son sintéticos. Por eso medimos aparte en descripciones colombianas: el modelo solo da 36 %, y con reglas primero, 79,5 %. | A1 |
| ¿Cómo categoriza un extracto? | 21 de 24 movimientos salen por regla, 3 por el modelo, y lo dudoso queda por revisar. La corrección se guarda para reentrenar. | A2 |
| ¿Por qué MLflow y no Langfuse? | MLflow maneja el modelo clásico y también traza LLM: un solo servidor. Langfuse en local exige Postgres, ClickHouse y Redis, y en la nube recibiría datos bancarios. | — |
| ¿Qué modelos leen los PDF? | Tres modelos locales en Ollama que caben en una GPU de 6 GB: qwen3.5:4b, gemma3:4b y llama3.2:3b, comparados sobre 9 extractos ficticios. Si ya corriste `python -m lukas.llm.comparar`, di el ganador; si no, el modelo por defecto es qwen3.5:4b. | — |
| ¿Cómo calculan el plan? | La tasa E.A. se pasa a mensual, el interés se cobra sobre el saldo de cada mes y la cuota mínima es fija. Avalancha paga primero la de mayor tasa; bola de nieve, la de menor saldo. | `lukas/finanzas/deudas.py` |
| ¿Qué base de datos usan? | SQLite en local y PostgreSQL en Docker, con el mismo código (SQLAlchemy). | — |
| ¿En qué etapa está? | Alpha según las reglas del curso: funciona fuera de Jupyter. | A3 |

---

## Si el profesor pregunta por el repositorio

### Cómo está organizado

```
lukas-app-gestion/
├── README.md              qué es, estado, arranque rápido y mapa de la documentación
├── lukas/                 el código de Python, por módulos
│   ├── texto.py           limpia las descripciones del banco
│   ├── reglas.py          motor de las 270 reglas colombianas
│   ├── ml/                categorizador: datos, 4 modelos, entrenamiento con MLflow y puerta de calidad
│   ├── llm/               lectura de PDF con Ollama: cliente, extracción, evaluación y comparación
│   ├── finanzas/          base de datos, lectura de extractos CSV y plan de deudas
│   └── api/               API con FastAPI (18 endpoints)
├── ui/                    app en Streamlit
├── configs/               parámetros en YAML: categorías, reglas, entrenamiento, extracción y usura
├── data/                  muestra de entrenamiento, conjunto colombiano, PDF de prueba y extractos de ejemplo
├── tests/                 101 pruebas con pytest
├── scripts/               análisis del conjunto colombiano y generador de los PDF de prueba
├── docs/                  Scrum, arquitectura, requisitos, pruebas, negocio (BMC, monetización, DIB), artículo y pitch
├── Dockerfile, docker-compose.yml, docker/    contenedores: PostgreSQL, MLflow, API y app
└── .github/workflows/ci.yml                    CI: ruff, pruebas contra PostgreSQL y construcción de la imagen
```

### Cómo se trabajó

- **Scrum en Markdown.** `docs/backlog.md` tiene las épicas y los ítems con su código: HU (historias de usuario), TEC (técnicos), EXP (experimentos), SPK (spikes), NEG (negocio) y ACA (entregables académicos). `docs/sprints.md` tiene los sprints de una semana, con sus puntos.
- **Un pull request por incremento.** El commit inicial trae el Sprint 1. El PR #1 agregó LLMOps, el #2 la explicación de los comandos y el #3 el Sprint 2 con Docker.
- **CI en cada cambio.** GitHub Actions corre ruff y las pruebas contra PostgreSQL, y además construye la imagen de Docker y arranca la API.
- **Lo que no está en Git, a propósito:**
  - El dataset de 68.000 filas se descarga de Hugging Face en cada entrenamiento y su huella queda en MLflow.
  - Los modelos quedan en el registro de MLflow, y la API carga el que tenga el alias `@champion`.
  - Las bases de datos y el `.env` con contraseñas.

### Recorrido de 60 segundos, si te pide mostrarlo

1. **README:** «Aquí está qué es Lukas, en qué va y cómo correrlo con un solo comando de Docker».
2. **`docs/backlog.md` y `docs/sprints.md`:** «El backlog con historias y criterios de aceptación, y los sprints de una semana con sus puntos».
3. **`docs/negocio/monetizacion.md`:** «El plan de monetización: precios, fases, escenarios y el canal de empresas».
4. **`lukas/`:** «El código va por módulos: `ml` para el categorizador, `llm` para los PDF, `finanzas` para la base de datos y las deudas, y `api` para FastAPI».
5. **Pull requests y Actions:** «Cada incremento entró por un pull request, y las pruebas corren solas en cada cambio».

## Si pide ver código

Explica cada archivo en una frase; no lo leas línea por línea.

| Archivo | Qué mostrar |
|---|---|
| `lukas/ml/categorizador.py`, líneas 76 a 100 | Primero buscan las reglas colombianas y después el modelo. Si la confianza queda por debajo de 0,55, el movimiento se marca para revisar. |
| `lukas/ml/entrenar.py`, líneas 209 a 217 | Un modelo solo se registra si pasa la puerta de calidad (`configs/entrenamiento.yaml`: F1 de 0,85 y p95 de 200 ms). Queda como `@champion` solo si iguala o supera al actual en el mismo conjunto de prueba. |
| `lukas/finanzas/deudas.py`, línea 69 | `_siguiente_objetivo`: la avalancha ataca la deuda con mayor tasa y la bola de nieve la de menor saldo. Esas cuatro líneas explican el Sprint 2. |

---

## Fuentes de las cifras

- 7,6 millones de personas con saldo en tarjeta, 1,9 tarjetas en promedio, y 13,4 millones con saldo en algún crédito: TransUnion, Indicador de la Industria de Crédito, segundo trimestre de 2026.
- 27,4 % del ingreso en cuotas: Banco de la República, citado por La República (2026).
- Tasa de usura de 28,34 % E.A. para noviembre de 2026: Superintendencia Financiera, Resolución 1707 de 2026, citada por Portafolio.
- 1,3 millones de asociados en unos 1.500 fondos de empleados: Analfe, citada por Portafolio.
- Precios, costos, punto de equilibrio y escenarios: supuestos propios del plan de startup, detallados en `docs/negocio/monetizacion.md`.
- Cifras de Andrea: salida de la app con las deudas de `docs/instalacion.md`.
