# Categorización híbrida de movimientos bancarios colombianos con reglas y aprendizaje automático en un ciclo MLOps: el caso de Lukas

**Juan José Betancourt Osorio**
Maestría en Inteligencia Artificial y Ciencia de Datos, Universidad Autónoma de Occidente, Cali, Colombia

*Borrador de las secciones iniciales (resumen, introducción, estado del arte y metodología). Versión del 28 de noviembre de 2026. Las secciones de resultados, discusión y conclusiones se completan con los Sprints 3 y 4.*

---

## Resumen

En Colombia más de 8,5 millones de personas tienen tarjeta de crédito y los hogares destinan el 27,4 % de su ingreso a pagar créditos, pero cada entidad muestra solo sus propios productos y nadie suma la deuda total ni indica en qué orden pagarla. Este artículo presenta Lukas, una aplicación de finanzas personales que construye ese panorama a partir de los extractos que la persona descarga de su banco, sin pedir credenciales. El primer componente es un categorizador de movimientos que asigna cada descripción bancaria a una de 17 categorías. Se propone un enfoque híbrido: un diccionario de reglas de comercios y conceptos colombianos se aplica primero y un clasificador lineal sobre representaciones TF-IDF resuelve el resto y marca para revisión las predicciones de baja confianza. El modelo se entrena con un conjunto público y sintético de 68.000 descripciones de extractos estadounidenses y se gestiona con un ciclo MLOps (seguimiento de experimentos, puerta de calidad y registro de modelos en MLflow, servicio con FastAPI y registro de predicciones) desarrollado con Scrum en sprints semanales. En el conjunto de prueba del dataset público el mejor candidato, TF-IDF de n-gramas de caracteres con regresión logística, alcanza un F1 macro de 0,9985. Sin embargo, en un conjunto de 151 descripciones al estilo colombiano el modelo solo acierta el 36,4 %, mientras que el sistema híbrido llega al 79,5 %. Estos resultados preliminares muestran que el cambio de dominio, más que la elección del algoritmo, es el problema central, y motivan un ciclo de mejora basado en las correcciones de los usuarios.

**Palabras clave:** finanzas personales, clasificación de texto corto, transacciones bancarias, cambio de dominio, MLOps, MLflow, Colombia.

## Abstract

More than 8.5 million people in Colombia hold a credit card and households spend 27.4% of their income on loan payments, yet each bank shows only its own products and no one adds up total debt or suggests a repayment order. This paper presents Lukas, a personal finance application that builds that picture from the statements people download from their banks, without asking for credentials. Its first component is a transaction categorizer that maps each bank description to one of 17 categories. We propose a hybrid approach: a dictionary of Colombian merchant and banking-concept rules is applied first, and a linear classifier over TF-IDF features handles the rest and flags low-confidence predictions for review. The model is trained on a public synthetic dataset of 68,000 U.S. statement descriptions and managed through an MLOps cycle (experiment tracking, quality gate and model registry in MLflow, serving with FastAPI and prediction logging) built with weekly Scrum sprints. On the public test set the best candidate, character n-gram TF-IDF with logistic regression, reaches a macro F1 of 0.9985. However, on 151 Colombian-style descriptions the model alone is right only 36.4% of the time, while the hybrid system reaches 79.5%. These preliminary results show that domain shift, rather than the choice of algorithm, is the central problem, and they motivate an improvement loop driven by user corrections.

**Keywords:** personal finance, short-text classification, bank transactions, domain shift, MLOps, MLflow, Colombia.

---

## 1. Introducción

El endeudamiento de los hogares colombianos es alto y caro. A comienzos de 2026 había más de 8,5 millones de personas con al menos una tarjeta de crédito (Superintendencia Financiera, citada por Infobae, 2026), los hogares destinaban el 27,4 % de su ingreso al pago de créditos (Banco de la República, citado por La República, 2026) y la tasa de usura, que funciona como techo para las tarjetas, estaba en 26,76 % efectivo anual en abril de ese año (La República, 2026). En ese contexto, pagar las deudas en un orden poco conveniente o desconocer cuánto se debe en total tiene un costo que se repite cada mes.

La información para tomar mejores decisiones existe, pero está dispersa. Cada banco muestra sus propios productos y la cuota del mes; nadie suma las tarjetas y los créditos de distintas entidades ni estima cuánto se paga en intereses. Las aplicaciones de finanzas personales intentan resolverlo, pero muchas dependen del registro manual, que se abandona, o de la conexión directa con los bancos, que exige entregar credenciales o acuerdos con agregadores. En Colombia, el Decreto 0368 de 2026 hizo obligatorio el sistema de finanzas abiertas para las entidades vigiladas por la Superintendencia Financiera (Ministerio de Hacienda y Crédito Público, 2026), lo que a mediano plazo facilitará el acceso a los datos con autorización del usuario; mientras tanto, el extracto que la persona descarga sigue siendo la fuente más accesible.

Convertir un extracto en información útil exige categorizar cada movimiento. Las descripciones bancarias son textos muy cortos, con abreviaturas, números de tienda, referencias y nombres de comercios ("COMPRA EN EXITO CALI 4521", "IMPTO GOBIERNO 4X1000", "PAGO PSE EMCALI EICE ESP"). Además, mezclan conceptos propios del sistema colombiano, como el gravamen a los movimientos financieros (4x1000), la cuota de manejo, las compras a cuotas o las billeteras digitales, que un modelo entrenado con datos de otros países no conoce. Los datos etiquetados en español y de bancos colombianos son escasos y no hay, hasta donde se pudo revisar, un conjunto público de referencia.

Este trabajo presenta **Lukas**, una aplicación de finanzas personales cuyo propósito es que una persona sepa cuánto tiene, cuánto debe y en qué orden pagar. El artículo se concentra en su primer componente técnico, el categorizador de movimientos, y en el proceso con el que se construye y se opera. Sus contribuciones son:

1. Un **categorizador híbrido** que combina reglas de comercios y conceptos colombianos con un clasificador de texto entrenado con datos públicos, y que marca para revisión las predicciones de baja confianza.
2. Una **taxonomía de 17 categorías** orientada a la gestión de deudas, que separa explícitamente el pago de deudas y las comisiones e intereses.
3. Un **ciclo MLOps reproducible** con seguimiento de experimentos, puerta de calidad, promoción por comparación con el modelo en producción y registro de predicciones y correcciones como base para el reentrenamiento.
4. Una **evaluación que separa el desempeño en el dominio de origen del desempeño en el dominio colombiano**, y que cuantifica el cambio de dominio.

El resto del artículo se organiza así: la sección 2 revisa el estado del arte en gestión de deudas, clasificación de transacciones y MLOps; la sección 3 describe la metodología. Los resultados completos, la discusión y las conclusiones se presentarán al terminar los Sprints 3 y 4.

## 2. Estado del arte

### 2.1 Finanzas personales y gestión de deudas

La literatura de comportamiento del consumidor muestra que las personas no siempre pagan sus deudas de la forma que minimiza los intereses. Amar et al. (2011) diseñaron un juego incentivado de manejo de deudas y encontraron que los participantes tienden a pagar primero las deudas pequeñas aunque las grandes tengan mayor tasa, un sesgo que llamaron aversión a las cuentas de deuda. Gal y McShane (2012), con datos de una firma de liquidación de deudas, encontraron que cerrar cuentas pequeñas se asocia con una mayor probabilidad de eliminar toda la deuda, lo que sugiere que las "pequeñas victorias" tienen un valor motivacional. Estas dos líneas corresponden a las estrategias conocidas como avalancha (pagar primero la mayor tasa) y bola de nieve (pagar primero el menor saldo). Para Lukas, la implicación es de diseño: el plan de pago debe mostrar ambas estrategias y el costo de cada una, en lugar de imponer una.

En el mercado, la experiencia de Mint en Estados Unidos es ilustrativa: la aplicación, que vivía de recomendar productos financieros, cerró el 23 de marzo de 2024 (NerdWallet, 2024), mientras que alternativas como Monarch se sostienen con suscripción. Lukas adopta el modelo de suscripción y descarta la venta de datos y la publicidad.

### 2.2 Clasificación de descripciones de transacciones

La categorización de transacciones es un problema de clasificación de texto corto con particularidades: textos de pocas palabras, vocabulario abierto de comercios, ruido (números de tienda, referencias, ciudades) y etiquetas que dependen del contexto del usuario.

Lesner et al. (2019) describen el sistema de Intuit que recomienda categorías contables personalizadas para millones de pequeñas empresas en seis países y miles de millones de transacciones al año, combinando información de muchos usuarios para sugerir categorías incluso cuando un usuario nunca ha clasificado una transacción similar. Su trabajo muestra el valor de aprender de las decisiones de los propios usuarios, que es la idea detrás del ciclo de correcciones de Lukas.

García-Méndez et al. (2024) abordan la clasificación de descripciones bancarias para una aplicación de gestión de finanzas personales con un corpus etiquetado especializado y máquinas de soporte vectorial en un clasificador de dos etapas, y señalan que el tamaño de los conjuntos de descripciones bancarias desaconseja técnicas de aprendizaje profundo. Toran et al. (2023) proponen supervisión débil, procesamiento de lenguaje natural y redes profundas para categorizar transacciones a escala con pocas etiquetas manuales.

En clasificación de texto en general, los modelos lineales sobre n-gramas son líneas base difíciles de superar en textos cortos (Wang y Manning, 2012) y pueden ser tan precisos como redes profundas siendo órdenes de magnitud más rápidos (Joulin et al., 2017). Los n-gramas de caracteres son especialmente útiles cuando hay abreviaturas y palabras fuera del vocabulario, situación típica de las descripciones bancarias.

Un problema que la literatura de transacciones menciona poco es el **cambio de dominio**: un modelo entrenado con descripciones de un país, idioma o conjunto de bancos se enfrenta en producción a otra distribución (Quiñonero-Candela et al., 2009). Es el caso de Lukas, que no dispone de datos colombianos etiquetados y debe partir de un conjunto público de Estados Unidos.

### 2.3 MLOps y procesos para proyectos de aprendizaje automático

Sculley et al. (2015) mostraron que el código del modelo es una parte pequeña de un sistema de aprendizaje automático y que la deuda técnica se acumula en la configuración, los datos, las dependencias y el monitoreo. Amershi et al. (2019) documentaron en Microsoft que los proyectos de aprendizaje automático exigen gestionar datos, versionar modelos y evaluar continuamente, diferencias que el proceso de software tradicional no cubre. Kreuzberger et al. (2023) propusieron una definición de MLOps con sus principios (automatización CI/CD, versionado, seguimiento de experimentos, monitoreo, ciclos de retroalimentación), componentes y roles. CRISP-ML(Q) (Studer et al., 2021) adapta el proceso CRISP-DM a aplicaciones de aprendizaje automático y agrega métodos de aseguramiento de calidad en cada fase, desde la comprensión del negocio y los datos hasta el monitoreo y mantenimiento.

Entre las herramientas, MLflow (Zaharia et al., 2018) ofrece seguimiento de experimentos, empaquetado de modelos y un registro de modelos con versiones y alias, y scikit-learn (Pedregosa et al., 2011) provee los algoritmos y la canalización de preprocesamiento.

**Brecha.** Los trabajos revisados se centran en mercados de Norteamérica y Europa, en empresas con grandes volúmenes de datos etiquetados o en un solo banco. No se encontró trabajo que documente cómo construir un categorizador para personas en Colombia sin datos locales etiquetados, ni que integre esa construcción con un ciclo MLOps y con la medición explícita del cambio de dominio. Este trabajo aborda esa brecha.

## 3. Metodología

### 3.1 Enfoque y proceso

El proyecto combina **Scrum** en sprints de una semana con las fases de **CRISP-ML(Q)**. Se mantienen dos backlogs, uno de producto (historias de usuario) y otro de experimentos (hipótesis con una métrica y un umbral), además de spikes de investigación con tiempo fijo. Cada sprint termina con una demo y la actualización del Data Innovation Board, que conecta las necesidades del usuario con los datos disponibles y la idea de datos.

| Fase de CRISP-ML(Q) | Implementación en Lukas |
|---|---|
| Comprensión del negocio y de los datos | Plan de startup, persona, Data Innovation Board, selección del dataset |
| Preparación de los datos | Validación de contrato, traducción de categorías, eliminación de duplicados, huella de datos |
| Modelado | Cuatro candidatos comparados en validación |
| Evaluación | Conjunto de prueba, latencia, conjunto colombiano y puerta de calidad |
| Despliegue | Registro de modelos con alias `@champion` y API |
| Monitoreo y mantenimiento | Registro de predicciones y correcciones; drift y reentrenamiento en los Sprints 3 y 4 |

### 3.2 Datos

**Entrenamiento.** Se usa el conjunto público `DoDataThings/us-bank-transaction-categories-v2`, publicado en Hugging Face con licencia MIT. Tiene 68.000 descripciones sintéticas en el formato de seis tipos de extractos de bancos estadounidenses, con comercios, números de tienda y referencias aleatorios, distribuidas en 17 categorías (4.000 por categoría). Cada descripción lleva el prefijo `[debit]` o `[credit]` según la dirección del dinero. Tras eliminar duplicados exactos quedan 45.995 descripciones únicas. En el entorno de desarrollo del primer sprint el conjunto se regeneró con el generador abierto que publicó su autor, con la misma distribución; las métricas se recalculan con el conjunto publicado.

**Evaluación en el dominio colombiano.** Se construyó un conjunto de 151 descripciones con el estilo de los extractos colombianos, etiquetadas por el autor, con su valor y signo. Incluye a propósito 43 descripciones de comercios y conceptos que no están en el diccionario de reglas (por ejemplo, "SURTIFRUVER DE LA SABANA", "TRASLADO ENTRE CUENTAS PROPIAS" o "AMORTIZACION PRESTAMO"), para medir el comportamiento del modelo sin ayuda de reglas. Al haberse escrito junto con las reglas, este conjunto se usa como prueba de regresión y medida del cambio de dominio, no como estimación del desempeño real; en el Sprint 3 se reemplaza por movimientos reales anonimizados de entre 10 y 15 personas.

**Contrato de datos.** Antes de entrenar se verifica que existan las columnas de descripción y categoría, que no haya nulos, que todas las categorías sean conocidas y que cada una tenga al menos 50 filas. Cada conjunto preparado se identifica con un hash de su contenido.

### 3.3 Taxonomía

Las 17 categorías del conjunto público se traducen a una taxonomía en español pensada para el objetivo de la aplicación. La categoría *Mortgage* se convierte en **Pago de deudas**, que en Colombia agrupa pagos de tarjeta, créditos de consumo, de vivienda y libranzas, y *Fees* en **Comisiones e intereses**, que incluye cuota de manejo, intereses y el 4x1000. Estas dos categorías alimentan el plan de pago del segundo sprint. Las demás son Ingresos, Mercado, Restaurantes, Transporte, Vivienda, Servicios, Suscripciones, Compras, Entretenimiento, Salud, Seguros, Educación, Cuidado personal, Viajes y Transferencias.

### 3.4 Modelos candidatos

Todos los candidatos son canalizaciones de scikit-learn que reciben el texto con el prefijo de signo y devuelven probabilidades por categoría:

1. **Línea base:** conteo de unigramas y bigramas de palabras con Naive Bayes complementario (α = 0,3).
2. **TF-IDF de palabras** (unigramas y bigramas, solo tokens alfabéticos de dos o más letras, frecuencia sublineal) con regresión logística multinomial (C = 10).
3. **TF-IDF de n-gramas de caracteres** de 2 a 5 dentro de los límites de palabra, con regresión logística multinomial (C = 10).
4. **TF-IDF de palabras** con máquina de soporte vectorial lineal calibrada mediante validación cruzada de tres pliegues.

Las representaciones ignoran mayúsculas y tildes. La elección de modelos lineales responde al tamaño de los datos, a la latencia requerida y a la evidencia de que son líneas base fuertes en textos cortos; los embeddings multilingües quedan como experimento posterior.

### 3.5 Sistema híbrido

El categorizador procesa cada movimiento así:

1. **Normalización:** minúsculas, sin tildes y sin signos de puntuación.
2. **Reglas:** se buscan, en orden, 270 patrones agrupados por categoría (por ejemplo, "exito", "tiendas d1", "4x1000", "cuota de manejo", "pago tarjeta"), siempre como palabra o frase completa. Algunas reglas exigen un signo (por ejemplo, "nómina" solo si el dinero entra). Las frases específicas van antes que las generales ("uber eats" antes que "uber"). La primera coincidencia determina la categoría con confianza 1.
3. **Modelo:** si no hay regla, se construye la entrada con el prefijo `[debit]` o `[credit]` según el signo del valor y se usa la categoría de mayor probabilidad.
4. **Revisión:** si la probabilidad es menor que un umbral (0,55 en la versión inicial), el movimiento se marca "por revisar".

Cuando la persona corrige una categoría, la corrección se guarda con la descripción, el valor, la categoría anterior y su fuente; estas correcciones son las etiquetas colombianas para reentrenar.

### 3.6 Protocolo de evaluación

Las descripciones únicas se dividen en entrenamiento, validación y prueba (70/15/15), de forma estratificada y con semilla fija. Los candidatos se entrenan con el conjunto de entrenamiento y se comparan por **F1 macro en validación**, que pondera por igual todas las categorías. El ganador se reentrena con entrenamiento y validación y se evalúa una sola vez en prueba. Se reportan exactitud, precisión, exhaustividad y F1 macro y ponderado, la matriz de confusión normalizada y la **latencia p95** de categorizar un lote de 100 descripciones.

En el conjunto colombiano se reportan tres configuraciones: solo modelo, solo reglas (cobertura y precisión) y sistema híbrido, además de la exactitud del modelo en las descripciones sin regla, la proporción marcada para revisión y la exactitud de lo no marcado.

### 3.7 Ciclo MLOps

El ciclo se implementa con MLflow 3.18, FastAPI y GitHub Actions:

- **Seguimiento.** Cada ejecución del pipeline crea un run padre con un run anidado por candidato y otro para el modelo final. Se registran parámetros, métricas, el conjunto de datos con su hash, el commit de git, la versión de las reglas y artefactos (matriz de confusión, reporte por clase, configuración y modelo con su firma).
- **Puerta de calidad.** El modelo final solo se registra si alcanza F1 macro ≥ 0,85 en prueba y latencia p95 ≤ 200 ms.
- **Promoción.** El modelo registrado recibe el alias `@champion` solo si iguala o supera al modelo actual evaluado en el mismo conjunto de prueba, lo que evita regresiones.
- **Servicio.** La API carga `models:/lukas-categorizador@champion`, permite recargarlo sin reiniciar y sigue funcionando con reglas si el modelo no está disponible.
- **Monitoreo.** Cada predicción se guarda con su categoría, confianza, fuente y versión del modelo; junto con las correcciones, permiten calcular la cobertura de reglas, la confianza media y la tasa de corrección, y en el Sprint 4 el drift mediante el índice de estabilidad poblacional.
- **Integración continua.** Cada cambio ejecuta análisis de estilo, 101 pruebas automáticas (unitarias, de integración del pipeline y de la API) y un entrenamiento de humo.

### 3.8 Extracción de extractos en PDF con modelos de lenguaje locales

Para los extractos que llegan en PDF se compara la capacidad de tres modelos de lenguaje abiertos y pequeños, ejecutados localmente con Ollama en una GPU de 6 GB, de extraer los movimientos: qwen3.5:4b, gemma3:4b y llama3.2:3b. El texto de cada página se obtiene con pdfplumber conservando la posición de las columnas, y el modelo debe devolver un JSON con fecha, descripción y valor, restringido por un esquema y validado con Pydantic, con un reintento si la respuesta no es válida. La evaluación usa nueve extractos ficticios de tres plantillas (cuenta de ahorros, cuenta corriente y tarjeta de crédito) con 186 movimientos etiquetados. Un movimiento es correcto si coinciden fecha, monto, signo y descripción (similitud de al menos 0,6); se reportan precisión, exhaustividad y F1, la proporción de extractos cuya suma cuadra, la validez del JSON y la latencia. Cada llamada se registra como traza en MLflow con sus tokens y su latencia.

### 3.9 Consideraciones éticas y de privacidad

Lukas no solicita credenciales bancarias. Las descripciones pueden contener nombres de personas en transferencias, por lo que antes de usar datos reales para entrenar se anonimizan y se aplica la Ley 1581 de 2012 de protección de datos personales, con consentimiento explícito y borrado real. La aplicación informa y calcula, pero no recomienda productos financieros. El conjunto de evaluación colombiano real incluirá personas de varios bancos y ciudades para reducir sesgos.

### 3.10 Hipótesis

- **H1.** Un clasificador lineal sobre TF-IDF alcanza un F1 macro ≥ 0,85 en el conjunto público.
- **H2.** Ese modelo pierde buena parte de su desempeño en descripciones colombianas por cambio de dominio.
- **H3.** Un sistema híbrido con reglas locales recupera la mayor parte de esa pérdida.
- **H4.** Reentrenar con las correcciones de los usuarios mejora el desempeño en Colombia sin deteriorar el desempeño en el conjunto público (Sprint 3).
- **H5.** Un modelo de lenguaje local de 4B parámetros o menos extrae los movimientos de un extracto en PDF con F1 ≥ 0,90, lo que permite leer PDF sin enviar datos a servicios externos.

Los resultados preliminares del primer sprint apoyan H1 (F1 macro de 0,9985), H2 (36,4 % de exactitud del modelo solo) y H3 (79,5 % con el sistema híbrido). H4 se evaluará con datos reales y H5 con la comparación de los tres modelos.

---

## Referencias

Amar, M., Ariely, D., Ayal, S., Cryder, C. E., y Rick, S. I. (2011). Winning the battle but losing the war: The psychology of debt management. *Journal of Marketing Research, 48*(SPL), S38–S50.

Amershi, S., Begel, A., Bird, C., DeLine, R., Gall, H., Kamar, E., Nagappan, N., Nushi, B., y Zimmermann, T. (2019). Software engineering for machine learning: A case study. En *2019 IEEE/ACM 41st International Conference on Software Engineering: Software Engineering in Practice (ICSE-SEIP)* (pp. 291–300). IEEE.

DoDataThings. (s. f.). *us-bank-transaction-categories-v2* [Conjunto de datos]. Hugging Face. https://huggingface.co/datasets/DoDataThings/us-bank-transaction-categories-v2

Gal, D., y McShane, B. B. (2012). Can small victories help win the war? Evidence from consumer debt management. *Journal of Marketing Research, 49*(4), 487–501.

García-Méndez, S., Fernández-Gavilanes, M., Juncal-Martínez, J., González-Castaño, F. J., y Barba Seara, Ó. (2024). *Identifying banking transaction descriptions via support vector machine short-text classification based on a specialized labelled corpus* (arXiv:2404.08664). arXiv. https://arxiv.org/abs/2404.08664

Infobae. (2026, 30 de abril). *Pagos con tarjetas de crédito serán más caros en mayo de 2026 debido a movida del Gobierno Petro: así quedaron los intereses*. https://www.infobae.com/colombia/2026/04/30/pagos-con-tarjetas-de-credito-seran-mas-caros-en-mayo-de-2026-debido-a-movida-del-gobierno-petro-asi-quedaron-los-intereses/

Joulin, A., Grave, E., Bojanowski, P., y Mikolov, T. (2017). Bag of tricks for efficient text classification. En *Proceedings of the 15th Conference of the European Chapter of the Association for Computational Linguistics: Volume 2, Short Papers* (pp. 427–431). ACL.

Kreuzberger, D., Kühl, N., y Hirschl, S. (2023). Machine Learning Operations (MLOps): Overview, definition, and architecture. *IEEE Access, 11*, 31866–31879. https://doi.org/10.1109/ACCESS.2023.3262138

La República. (2026). *Los hogares colombianos destinan 27 de cada 100 al pago de créditos*. https://www.larepublica.co/finanzas-personales/los-hogares-colombianos-destinan-27-de-cada-100-al-pago-de-creditos-4431172

La República. (2026). *Estas son las tarjetas de crédito con las tasas más caras y más baratas para compras*. https://www.larepublica.co/finanzas/estas-son-las-tarjetas-de-creditos-con-las-tasas-mas-caras-y-mas-baratas-para-compras-4362110

Lesner, C., Ran, A., Rukonic, M., y Wang, W. (2019). Large scale personalized categorization of financial transactions. *Proceedings of the AAAI Conference on Artificial Intelligence, 33*(1), 9365–9372. https://doi.org/10.1609/aaai.v33i01.33019365

Ministerio de Hacienda y Crédito Público. (2026). *Decreto 0368 del 7 de abril de 2026, por medio del cual se modifica el Decreto 2555 de 2010 en lo relacionado con el Sistema de Finanzas Abiertas*.

NerdWallet. (2024). *Mint app closing: What it means and how to pick a new budget service*. https://www.nerdwallet.com/finance/news/mint-app-closing-what-it-means-how-to-pick-a-new-budget-service

Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M., y Duchesnay, É. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research, 12*, 2825–2830.

Quiñonero-Candela, J., Sugiyama, M., Schwaighofer, A., y Lawrence, N. D. (Eds.). (2009). *Dataset shift in machine learning*. MIT Press.

Sculley, D., Holt, G., Golovin, D., Davydov, E., Phillips, T., Ebner, D., Chaudhary, V., Young, M., Crespo, J.-F., y Dennison, D. (2015). Hidden technical debt in machine learning systems. En *Advances in Neural Information Processing Systems 28* (pp. 2503–2511).

Studer, S., Bui, T. B., Drescher, C., Hanuschkin, A., Winkler, L., Peters, S., y Müller, K.-R. (2021). Towards CRISP-ML(Q): A machine learning process model with quality assurance methodology. *Machine Learning and Knowledge Extraction, 3*(2), 392–413. https://doi.org/10.3390/make3020020

Toran, L., Van Der Walt, C., Sammarone, A., y Keller, A. (2023). *Scalable and weakly supervised bank transaction classification* (arXiv:2305.18430). arXiv. https://arxiv.org/abs/2305.18430

Wang, S., y Manning, C. D. (2012). Baselines and bigrams: Simple, good sentiment and topic classification. En *Proceedings of the 50th Annual Meeting of the Association for Computational Linguistics: Volume 2, Short Papers* (pp. 90–94). ACL.

Zaharia, M., Chen, A., Davidson, A., Ghodsi, A., Hong, S. A., Konwinski, A., Murching, S., Nykodym, T., Ogilvie, P., Parkhe, M., Xie, F., y Zumar, C. (2018). Accelerating the machine learning lifecycle with MLflow. *IEEE Data Engineering Bulletin, 41*(4), 39–45.

---

## Secciones pendientes

- **4. Resultados:** tablas de la sección 3.2 de [pruebas.md](../pruebas.md) recalculadas con el dataset publicado, y resultados del conjunto colombiano real (Sprint 3).
- **5. Discusión:** cambio de dominio, aporte de las reglas frente al modelo, umbral de revisión y valor de las correcciones.
- **6. Conclusiones y trabajo futuro:** embeddings multilingües, LLM de respaldo y finanzas abiertas.

**Revisar antes de entregar:** confirmar con el profesor la plantilla y el idioma requeridos, verificar cada referencia en su fuente original y actualizar las cifras con el run hecho con el dataset publicado.
