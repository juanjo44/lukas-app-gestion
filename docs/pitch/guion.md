# Guion del pitch de Lukas (3 minutos)

Estructura del curso: **problema, solución, estado actual y documentación**, con un minuto de demo del Sprint 1.
Ritmo de referencia: unas 150 palabras por minuto. Los tiempos son acumulados.

| Diapositiva | Tiempo | Acumulado |
|---|---|---|
| 1. Portada | 8 s | 0:08 |
| 2. Problema | 25 s | 0:33 |
| 3. Solución | 18 s | 0:51 |
| 4. IA y MLOps | 27 s | 1:18 |
| 5. Demo | 55 s | 2:13 |
| 6. Estado actual | 20 s | 2:33 |
| 7. Modelo de negocio | 15 s | 2:48 |
| 8. Documentación y cierre | 12 s | 3:00 |

---

## 1. Portada · 8 s

> Soy Juan José y les presento Lukas: una app que te dice cuánto tienes, cuánto debes y en qué orden pagar.

## 2. Problema · 25 s

> En Colombia hay más de 8,5 millones de personas con tarjeta de crédito, y los hogares ya destinan el 27 % de su ingreso a pagar cuotas. Las tarjetas cobran cerca de la tasa de usura. El problema es que cada banco te muestra su cuota del mes, pero nadie te dice cuánto debes en total, cuánto estás pagando de intereses ni en qué orden pagar para salir antes.

## 3. Solución · 18 s

> Lukas arma tu cuadre en cinco minutos y sin pedirte las claves del banco. Subes el extracto, unas reglas de comercios colombianos y un modelo de machine learning categorizan cada movimiento, y ves tu patrimonio y tu plan para salir de deudas. No competimos por anotar gastos: entramos por la deuda.

## 4. IA y MLOps · 27 s

> La IA no se queda en un notebook. Entrenamos cuatro modelos con 68.000 descripciones públicas, cada experimento queda en MLflow, y el mejor solo pasa a producción si logra F1 de 0,85 y le gana al actual. En datos de prueba sacó 0,998. Pero en descripciones colombianas el modelo solo acierta 36 %: no conoce el Éxito ni el 4x1000. Con reglas colombianas primero llegamos a 79,5 %, y lo dudoso queda para revisar.

## 5. Demo · 55 s

Abre la app de Streamlit antes de empezar el pitch, con el extracto de ejemplo a mano.

Antes de empezar, deja abiertas tres pestañas: la app en **Importar extracto** con la cuenta "Ahorros nómina" ya creada, la app en **Movimientos**, y MLflow en el run `final-lr_caracteres`.

> Les muestro el Sprint 1. Ya creé mi cuenta de ahorros; ahora subo el extracto de noviembre, tal como sale del banco. *(10 s)*
> De 24 movimientos, 21 los resolvieron las reglas, como el Éxito o el 4x1000, y 3 el modelo. Este de la galería quedó por revisar porque el modelo dudó. *(15 s)*
> Lo guardo, voy a Movimientos y lo corrijo a Mercado. Esa corrección queda guardada para reentrenar. *(15 s)*
> Y aquí, en MLflow, está el experimento: los cuatro modelos, sus métricas y la versión que quedó como champion. *(15 s)*

**Si la demo falla:** no la arregles en vivo. Pasa a la diapositiva 5, que muestra el mismo flujo, y di: "Así se ve el resultado; el repositorio tiene las instrucciones para correrlo".

**En el simulacro de esta noche:** si no alcanzas a montar el repo en tu computador, usa la diapositiva 5 (tiene la salida real) y narra el flujo en 20 segundos. Te sobran 35 segundos para pedir retroalimentación.

## 6. Estado actual · 20 s

> Según las reglas del curso, Lukas está entrando en alpha: ya funciona fuera de Jupyter, con API, app, 86 pruebas e integración continua. Y para los extractos en PDF comparé tres modelos locales con Ollama, trazados en MLflow, sin que los datos salgan del computador. Los siguientes sprints son las deudas, los comercios colombianos con datos reales y el monitoreo, y en paralelo voy a validar con 15 entrevistas.

## 7. Modelo de negocio · 15 s

> Lukas gana con suscripciones, no vendiendo datos. Hay un plan gratis y un Premium de 14.900 pesos al mes. Con 157 suscriptores cubre sus costos.

## 8. Documentación y cierre · 12 s

> Todo está documentado en el repositorio: backlog, sprints, arquitectura, pruebas y el borrador del artículo. Busco personas con tarjeta de crédito que quieran probar Lukas. Gracias.

---

## Preguntas probables

| Pregunta | Respuesta corta |
|---|---|
| ¿Por qué no conectarse directo a los bancos? | Exige convenios y agregadores pagos; con el decreto de finanzas abiertas eso llegará en unos años. Mientras tanto, el extracto funciona hoy y no pide claves. |
| ¿Con qué datos entrenaron? | Un dataset público de Hugging Face: 68.000 descripciones sintéticas de extractos de EE. UU., licencia MIT. El Sprint 3 agrega extractos colombianos reales anonimizados y las correcciones de los usuarios. |
| ¿Un F1 de 0,998 no es sobreajuste? | Es optimista porque los datos son sintéticos y salen de plantillas, por eso medimos aparte en descripciones colombianas: ahí el modelo solo da 36 %. Esa es la cifra que importa y la que vamos a subir. |
| ¿Por qué MLflow y no Langfuse? | MLflow ya maneja el modelo clásico y ahora también traza LLM: un solo servidor para los dos mundos. Langfuse en local exige Postgres, ClickHouse y Redis, y en la nube recibiría datos bancarios. |
| ¿Qué modelos usaron para extraer datos? | Tres modelos locales en Ollama que caben en una GPU de 6 GB: qwen3.5:4b, gemma3:4b y llama3.2:3b. Se comparan con F1 sobre 9 extractos PDF ficticios con 186 movimientos. |
| ¿Por qué reglas si tienen un modelo? | Porque el modelo no conoce comercios colombianos. Las reglas son baratas, explicables y aciertan en todo lo que cubren; el modelo cubre la cola larga. |
| ¿Qué pasa si el modelo se equivoca? | La persona corrige la categoría, esa corrección se guarda como etiqueta y el modelo se reentrena; solo reemplaza al actual si mejora la métrica. |
| ¿En qué se diferencia de Bolsio o de la app del banco? | El banco ve solo sus productos. Bolsio se enfoca en el presupuesto. Lukas se enfoca en la deuda total y el orden para pagarla. |
| ¿Es asesoría financiera? | No. Lukas informa y calcula; no recomienda productos. |

## Fuentes de las cifras

- 8,5 millones de personas con tarjeta: Superintendencia Financiera, citada por Infobae (abril de 2026).
- 27,4 % del ingreso en cuotas: Banco de la República, citado por La República (2026).
- Tasa de usura de 26,76 % E.A.: abril de 2026, La República.
- 157 suscriptores para el punto de equilibrio: hoja de números del plan de startup (supuestos propios).
