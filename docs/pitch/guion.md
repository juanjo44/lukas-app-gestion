# Guion del pitch de Lukas (3 minutos)

Estructura del curso: **problema, solución, estado actual y documentación**, con una demo en vivo.
Ritmo de referencia: unas 150 palabras por minuto. En la demo hablas más despacio porque estás haciendo clic. Los tiempos son acumulados.

| Diapositiva | Tiempo | Acumulado |
|---|---|---|
| 1. Portada | 8 s | 0:08 |
| 2. Problema | 22 s | 0:30 |
| 3. Solución | 16 s | 0:46 |
| 4. IA y MLOps | 23 s | 1:09 |
| 5. Demo | 65 s | 2:14 |
| 6. Estado actual | 19 s | 2:33 |
| 7. Modelo de negocio | 13 s | 2:46 |
| 8. Documentación y cierre | 14 s | 3:00 |

---

## Antes de empezar

### Datos de la demo

Prepáralos una vez, con la API y la app corriendo (con Docker o sin él):

1. Entrena el categorizador si no lo has hecho: `python -m lukas.ml.entrenar` (con Docker: `docker compose --profile entrenar run --rm entrenar`). Sin el modelo, en la columna Fuente no aparece «Modelo · 0,98».
2. En **Cuentas**, crea «Ahorros nómina» (ahorros, Bancolombia, saldo 2.500.000) y «Visa Oro» (tarjeta de crédito, Davivienda, saldo −4.200.000).
3. En **Importar extracto**, sube `data/ejemplos/extracto_tarjeta_noviembre.csv` a «Visa Oro». El extracto de ahorros lo subes en vivo.
4. En **Deudas**, registra estas tres:

   | Deuda | Tipo | Saldo | Tasa E.A. | Cuota mínima |
   |---|---|---|---|---|
   | Visa Oro | Tarjeta de crédito, vinculada a la cuenta «Visa Oro» | Sale de la cuenta: 5.274.700 | 27,9 % | 420.000 |
   | Libre inversión | Libre inversión | 8.500.000 | 19,5 % | 380.000 |
   | Tarjeta Éxito | Tarjeta de crédito, sin vincular | 950.000 | 23,5 % | 90.000 |

5. En el plan debe aparecer 1.070.000 al mes (es el valor sugerido). Revisa que diga **16 meses** (marzo de 2028), **28 meses** pagando solo mínimos y **$826.665** de ahorro. Si ves otras cifras, en el pitch di las que estén en pantalla.

Si ya subiste el extracto de ahorros en un ensayo, Lukas lo va a marcar como duplicado. Para la demo, crea otra cuenta de ahorros (por ejemplo, «Ahorros demo») y súbelo ahí.

### Pestañas abiertas, en este orden

1. La app en **Importar extracto**, con la cuenta de ahorros elegida.
2. La app en **Deudas**, con el plan a la vista.
3. MLflow en el run `final-lr_caracteres`.
4. El repositorio en GitHub, por si preguntan.
5. VS Code con los tres archivos de [Si pide ver código](#si-pide-ver-código).

Para el pitch no necesitas Ollama.

---

## 1. Portada · 8 s

> Soy Juan José y les presento Lukas: una app que te dice cuánto tienes, cuánto debes y en qué orden pagar.

## 2. Problema · 22 s

> En Colombia, 8,5 millones de personas tienen tarjeta de crédito y los hogares ya destinan el 27 % de su ingreso a cuotas, con tasas cerca de la usura, que este mes es 28,34 %. Cada banco te muestra su cuota, pero nadie te dice cuánto debes en total ni en qué orden pagar para salir antes.

## 3. Solución · 16 s

> Lukas arma tu cuadre en cinco minutos y sin pedirte las claves del banco. Subes el extracto, la IA categoriza cada movimiento y ves tu patrimonio y tu plan para salir de deudas. No competimos por anotar gastos: entramos por la deuda.

## 4. IA y MLOps · 23 s

> La IA no se queda en un notebook. Comparo cuatro modelos con 68.000 descripciones públicas, cada experimento queda en MLflow y un modelo solo pasa a producción si logra F1 de 0,85 y le gana al actual. Sacó 0,998, pero en descripciones colombianas acierta solo 36 %. Con reglas colombianas primero llegamos a 79,5 %.

## 5. Demo · 65 s

Cambia a la app. Lo que está entre paréntesis es lo que haces mientras hablas.

> *(Pestaña Importar extracto, subes `extracto_ahorros_noviembre.csv`)* Ya creé mi cuenta de ahorros. Subo el extracto de noviembre, tal como sale del banco.
>
> De 24 movimientos, 21 los resuelven las reglas y 3 el modelo. Este de la galería quedó por revisar. *(Guardas, vas a Movimientos, activas «Solo por revisar», lo cambias a Mercado y guardas)* Lo corrijo a Mercado, y esa corrección queda para reentrenar.
>
> *(Pestaña Deudas)* Ahora el Sprint 2: dos tarjetas y un crédito, 14,7 millones. Con 1.070.000 al mes salgo en 16 meses, no en 28 como pagando solo mínimos, y me ahorro 826.000 pesos de intereses. Aquí comparo la avalancha y la bola de nieve.
>
> *(Pestaña MLflow)* Y en MLflow están los cuatro modelos y la versión champion.

**Si la demo falla:** no la arregles en vivo. Vuelve a la diapositiva 5, que tiene la salida real y las cifras del plan, y di: «Así se ve el resultado; el repositorio tiene las instrucciones para correrlo».

## 6. Estado actual · 19 s

> Según las reglas del curso, Lukas está en alpha: funciona fuera de Jupyter. Van dos sprints, con Docker, PostgreSQL, 101 pruebas y CI en GitHub. Para leer PDF comparé tres modelos locales con Ollama, trazados en MLflow. Sigue entrenar con extractos colombianos reales y monitorear el modelo.

## 7. Modelo de negocio · 13 s

> Lukas gana con suscripciones, no vendiendo datos: un plan gratis y uno Premium de 14.900 pesos al mes. Con 157 suscriptores cubre sus costos.

## 8. Documentación y cierre · 14 s

> Todo está en el repositorio de GitHub: backlog, sprints, arquitectura, pruebas, despliegue y el borrador del artículo. Busco personas con tarjeta de crédito que quieran probar Lukas. Gracias.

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
├── docs/                  documentación del curso: Scrum, arquitectura, requisitos, pruebas, negocio, artículo y pitch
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
3. **`lukas/`:** «El código va por módulos: `ml` para el categorizador, `llm` para los PDF, `finanzas` para la base de datos y las deudas, y `api` para FastAPI».
4. **Pull requests:** «Cada incremento entró por un pull request…».
5. **Actions:** «…y las pruebas corren solas en cada cambio».

## Si pide ver código

Explica cada archivo en una frase; no lo leas línea por línea.

| Archivo | Qué mostrar |
|---|---|
| `lukas/ml/categorizador.py`, líneas 76 a 100 | Primero buscan las reglas colombianas y después el modelo. Si la confianza queda por debajo de 0,55, el movimiento se marca para revisar. |
| `lukas/ml/entrenar.py`, líneas 209 a 217 | Un modelo solo se registra si pasa la puerta de calidad (`configs/entrenamiento.yaml`: F1 de 0,85 y p95 de 200 ms). Queda como `@champion` solo si iguala o supera al actual en el mismo conjunto de prueba. |
| `lukas/finanzas/deudas.py`, línea 69 | `_siguiente_objetivo`: la avalancha ataca la deuda con mayor tasa y la bola de nieve la de menor saldo. Esas cuatro líneas explican el Sprint 2. |

---

## Preguntas probables

| Pregunta | Respuesta corta |
|---|---|
| ¿Por qué no conectarse directo a los bancos? | Exige convenios y agregadores pagos; con el decreto de finanzas abiertas eso llegará en unos años. Mientras tanto, el extracto funciona hoy y no pide claves. |
| ¿Con qué datos entrenaron? | Un dataset público de Hugging Face: 68.000 descripciones sintéticas de extractos de EE. UU., licencia MIT. El Sprint 3 agrega extractos colombianos reales anonimizados y las correcciones de los usuarios. |
| ¿Un F1 de 0,998 no es sobreajuste? | Es optimista porque los datos son sintéticos y salen de plantillas. Por eso medimos aparte en descripciones colombianas: ahí el modelo solo da 36 %. Esa es la cifra que importa y la que vamos a subir. |
| ¿Por qué reglas si tienen un modelo? | Porque el modelo no conoce comercios colombianos. Las reglas son baratas, explicables y aciertan en todo lo que cubren; el modelo cubre el resto. |
| ¿Qué pasa si el modelo se equivoca? | La persona corrige la categoría, esa corrección se guarda como etiqueta y el modelo se reentrena; solo reemplaza al actual si no empeora la métrica. |
| ¿Por qué MLflow y no Langfuse? | MLflow ya maneja el modelo clásico y ahora también traza LLM: un solo servidor para los dos. Langfuse en local exige Postgres, ClickHouse y Redis, y en la nube recibiría datos bancarios. |
| ¿Qué modelos usaron para extraer datos de los PDF? | Tres modelos locales en Ollama que caben en una GPU de 6 GB: qwen3.5:4b, gemma3:4b y llama3.2:3b. Se comparan con F1 sobre 9 extractos PDF ficticios con 186 movimientos, y cada llamada queda como traza en MLflow. |
| ¿Cuál de los tres ganó? | Si ya corriste `python -m lukas.llm.comparar`, di el ganador y su F1. Si no: «Por defecto uso qwen3.5:4b; la comparación completa corre en mi GPU y el resultado queda en MLflow». |
| ¿Cómo calculan el plan? | La tasa E.A. se pasa a mensual, el interés se cobra sobre el saldo de cada mes y la cuota mínima es fija. Lo que sobra va a la deuda objetivo; cuando una se salda, su cuota pasa a la siguiente. |
| ¿Avalancha o bola de nieve? | La avalancha paga primero la de mayor tasa y paga menos intereses. La bola de nieve paga primero la más pequeña y cierra deudas antes, lo que motiva. Lukas muestra las dos y la persona decide. |
| ¿Qué base de datos usan? | SQLite en local y PostgreSQL en Docker. Es el mismo código con SQLAlchemy; lo decide la variable `DATABASE_URL`. |
| ¿Para qué Docker? | Para que corra igual en cualquier máquina: un comando levanta PostgreSQL, MLflow, la API y la app, y el CI construye la misma imagen. |
| ¿Está publicado en internet? | Todavía no. Se puede subir a un servidor con Docker Compose, pero no hay inicio de sesión hasta el Sprint 5, así que no lo publico con datos reales. |
| ¿En qué se diferencia de Bolsio o de la app del banco? | El banco ve solo sus productos. Bolsio se enfoca en el presupuesto. Lukas se enfoca en la deuda total y el orden para pagarla. |
| ¿Es asesoría financiera? | No. Lukas informa y calcula; no recomienda productos. |

## Fuentes de las cifras

- 8,5 millones de personas con tarjeta: Superintendencia Financiera, citada por Infobae (abril de 2026).
- 27,4 % del ingreso en cuotas: Banco de la República, citado por La República (2026).
- Tasa de usura de 28,34 % E.A. para noviembre de 2026: Superintendencia Financiera, Resolución 1707 de 2026, citada por Portafolio.
- 157 suscriptores para el punto de equilibrio: hoja de números del plan de startup (supuestos propios).
- Cifras de la demo: salida de la app con los extractos de `data/ejemplos/` y las deudas de `docs/instalacion.md`.
