# Requisitos y especificación

## 1. Propósito y alcance

Lukas es una app de finanzas personales para Colombia que muestra **cuánto tienes, cuánto debes y en qué orden pagar**. Este documento especifica el Sprint 1 (alpha técnica) y deja anotados los requisitos de los siguientes sprints.

**Dentro del alcance del Sprint 1:** cuentas y saldos, importación de extractos CSV, categorización automática con reglas y un modelo de ML gestionado con MLflow, corrección de categorías, gastos por categoría y cuadre básico.

**Fuera del alcance del Sprint 1:** usuarios y autenticación, deudas con tasas y plan de pago (S2), extractos en PDF, conexión con bancos, despliegue en la nube.

**Agregado en el Sprint 2:** deudas, plan para salir de deudas, patrimonio con inversiones, Docker Compose y soporte de PostgreSQL. Las reglas del plan de pago están en la sección 10.

## 2. Usuarios

| Usuario | Descripción | Necesidad principal |
|---|---|---|
| Camila (persona principal) | Profesional de 25 a 40 años en Bogotá, Medellín o Cali, con salario, dos o más tarjetas o créditos y cuentas en varios bancos y billeteras | Saber cuánto debe de verdad y en qué orden pagar para salir antes y pagar menos intereses |
| Equipo de Lukas | Quien entrena, evalúa y opera el modelo | Entrenar de forma reproducible y llevar a producción solo modelos que cumplan la meta |

## 3. Requisitos funcionales

| ID | Requisito | Historia | Sprint | Estado |
|---|---|---|---|---|
| RF-01 | El sistema debe permitir crear cuentas de tipo ahorros, corriente, tarjeta de crédito, billetera digital y efectivo, con nombre, entidad y saldo inicial | HU-01 | S1 | ✅ |
| RF-02 | El sistema debe calcular el saldo actual de cada cuenta como saldo inicial más la suma de sus movimientos | HU-02 | S1 | ✅ |
| RF-03 | El sistema debe mostrar el cuadre: lo que tienes (cuentas), lo que debes (tarjetas) y el neto | HU-02 | S1 | ✅ |
| RF-04 | El sistema debe leer extractos CSV con el formato de la sección 6 e informar las filas que no pudo leer, con su número de línea | HU-03 | S1 | ✅ |
| RF-05 | El sistema debe mostrar una vista previa categorizada del extracto sin guardar nada | HU-04 | S1 | ✅ |
| RF-06 | El sistema no debe duplicar movimientos al importar el mismo extracto más de una vez, pero sí debe conservar movimientos idénticos del mismo día dentro de un archivo | HU-05 | S1 | ✅ |
| RF-07 | El sistema debe asignar a cada movimiento una de las 17 categorías de Lukas, con su confianza y su fuente (regla o modelo) | HU-06 | S1 | ✅ |
| RF-08 | El sistema debe aplicar primero las reglas de comercios colombianos y usar el modelo solo cuando ninguna regla coincida | TEC-05 | S1 | ✅ |
| RF-09 | El sistema debe marcar "por revisar" los movimientos cuya confianza del modelo sea menor que el umbral configurado (0,55) | HU-07 | S1 | ✅ |
| RF-10 | El sistema debe permitir corregir la categoría de un movimiento y guardar la corrección como etiqueta para reentrenar | HU-08 | S1 | ✅ |
| RF-11 | El sistema debe mostrar las salidas por categoría, filtrables por cuenta y mes | HU-09 | S1 | ✅ |
| RF-12 | El pipeline debe entrenar varios modelos candidatos, compararlos en validación y evaluar el mejor en un conjunto de prueba aparte y en el conjunto colombiano | TEC-01 | S1 | ✅ |
| RF-13 | El pipeline debe registrar el modelo solo si pasa la puerta de calidad y promoverlo a `@champion` solo si iguala o supera al modelo actual en el mismo conjunto de prueba | TEC-02 | S1 | ✅ |
| RF-14 | La API debe poder recargar el modelo `@champion` sin reiniciarse | TEC-03 | S1 | ✅ |
| RF-15 | La API debe registrar cada predicción con su versión de modelo | TEC-16 | S1 | ✅ |
| RF-18 | El sistema debe leer extractos en PDF con texto usando un modelo de lenguaje local y devolver fecha, descripción y valor con la convención de signos de Lukas | HU-21 | S1+ | 🔄 |
| RF-19 | Cada llamada al modelo de lenguaje debe quedar trazada con modelo, tokens, latencia, entrada y salida | TEC-17 | S1+ | ✅ |
| RF-16 | El sistema debe permitir registrar tarjetas y créditos con tasa, cuota, fechas de corte y pago, y vincular una tarjeta a su cuenta | HU-10, HU-11 | S2 | ✅ |
| RF-17 | El sistema debe comparar las estrategias avalancha y bola de nieve, con mes libre de deudas e intereses totales, frente a pagar solo mínimos | HU-13, HU-14 | S2 | ✅ |
| RF-20 | El sistema debe calcular la deuda total, los intereses estimados del mes y alertar si una tasa supera la usura vigente | HU-12 | S2 | ✅ |
| RF-21 | El cuadre debe incluir inversiones y créditos y mostrar el patrimonio neto | HU-15 | S2 | ✅ |

## 4. Requisitos no funcionales

| ID | Atributo | Requisito | Cómo se verifica | Estado |
|---|---|---|---|---|
| RNF-01 | Calidad del modelo | F1 macro ≥ 0,85 en el conjunto de prueba | Puerta de calidad en el pipeline | ✅ 0,9985 |
| RNF-02 | Calidad en Colombia | Exactitud del sistema híbrido ≥ 75 % en el conjunto colombiano (meta S3: ≥ 90 % con datos reales) | Métrica `co_hibrido_accuracy` en MLflow | ✅ 79,5 % |
| RNF-03 | Latencia | p95 ≤ 200 ms para categorizar un lote de 100 movimientos | Métrica `latencia_p95_ms` | ✅ 4,8 ms |
| RNF-04 | Reproducibilidad | Cada modelo se puede rastrear a su commit, datos (huella), parámetros y reglas | Etiquetas del run en MLflow | ✅ |
| RNF-05 | Disponibilidad | Si el modelo no carga, la API sigue funcionando con reglas | `test_api_funciona_solo_con_reglas_si_no_hay_modelo` | ✅ |
| RNF-06 | Mantenibilidad | Código con estilo verificado y pruebas automáticas en CI | `ruff check`, `pytest` en GitHub Actions | ✅ |
| RNF-07 | Robustez de la importación | Archivos de hasta 2 MB y 5.000 filas; codificaciones UTF-8, Windows-1252 y Latin-1 | `tests/test_extractos.py` | ✅ |
| RNF-08 | Usabilidad | Una persona importa su primer extracto en menos de 5 minutos | Prueba con 5 usuarios en S3 | ⏳ |
| RNF-09 | Privacidad | No se piden claves bancarias; borrado real de datos; política de datos conforme a la Ley 1581 de 2012 | Revisión en S5 | ⏳ |
| RNF-10 | Seguridad | Autenticación y aislamiento de datos por usuario | Pruebas de acceso cruzado en S5 | ⏳ |
| RNF-11 | Portabilidad | Corre en Windows, macOS y Linux con Python 3.12 o 3.13, y en Docker | [instalacion.md](instalacion.md), [despliegue.md](despliegue.md) | ✅ |
| RNF-12 | Base de datos | SQLite en local o PostgreSQL con el mismo código (`DATABASE_URL`) | Pruebas de la base de datos en los dos motores (CI) | ✅ |

## 5. Especificación de la API

Base: `http://localhost:8000`. Documentación interactiva en `/docs` (OpenAPI).

| Método | Ruta | Descripción | Respuesta |
|---|---|---|---|
| GET | `/salud` | Estado de la API y del modelo | `{estado, version_api, modelo_cargado, modelo_version}` |
| GET | `/modelo` | Información del modelo cargado y de las reglas | URI, versión, run, F1 de prueba, número y versión de reglas, umbral |
| POST | `/modelo/recargar` | Vuelve a cargar `@champion` desde MLflow | Igual que `/modelo` |
| GET | `/monitoreo` | Total de predicciones, cobertura de reglas, confianza media del modelo y correcciones | JSON |
| GET | `/categorias` | Las 17 categorías | Lista |
| POST | `/categorizar` | Categoriza de 1 a 1.000 movimientos | `{resultados: [...], modelo_version}` |
| GET | `/cuentas` | Lista de cuentas con saldo actual | Lista |
| POST | `/cuentas` | Crea una cuenta | 201 con la cuenta |
| GET | `/cuadre` | Tienes, debes y neto | `{tienes, debes, neto}` |
| POST | `/cuentas/{id}/extractos` | Lee, categoriza y (si `vista_previa=false`) guarda un CSV o un PDF (multipart, campo `archivo`). El PDF se lee con el modelo de Ollama configurado; responde 503 si Ollama no está disponible | Columnas detectadas (o el modelo que leyó el PDF), errores, movimientos, filas nuevas y duplicadas |
| GET | `/movimientos` | Filtros: `cuenta_id`, `categoria`, `desde`, `hasta`, `solo_revision`, `limite` | Lista |
| PATCH | `/movimientos/{id}` | Corrige la categoría `{categoria}` | Movimiento actualizado |
| GET | `/resumen` | Entradas y salidas por categoría; filtros `cuenta_id`, `mes` (AAAA-MM) | Lista |
| GET | `/deudas` | Deudas con saldo efectivo, tasa mensual, interés del mes y alerta de usura | Lista |
| POST | `/deudas` | Registra una tarjeta o crédito (`cuenta_id` opcional para vincular una tarjeta) | 201 con la deuda |
| DELETE | `/deudas/{id}` | Elimina una deuda | 204 |
| GET | `/deudas/resumen` | Deuda total, intereses del mes, cuotas mínimas y usura vigente | JSON |
| POST | `/plan-pago` | `{pago_mensual}` → avalancha, bola de nieve y solo mínimos, con mes libre, intereses, orden de pago y saldo mes a mes | JSON; 422 si no alcanza para los mínimos |

**Ejemplo**

```http
POST /categorizar
{"movimientos": [{"descripcion": "COMPRA EN EXITO CALI 4521", "valor": -185400},
                 {"descripcion": "GITHUB INC", "valor": -16000}]}
```

```json
{"resultados": [
   {"descripcion": "COMPRA EN EXITO CALI 4521", "valor": -185400, "categoria": "Mercado",
    "confianza": 1.0, "fuente": "regla", "requiere_revision": false, "detalle": "exito"},
   {"descripcion": "GITHUB INC", "valor": -16000, "categoria": "Suscripciones",
    "confianza": 0.98, "fuente": "modelo", "requiere_revision": false,
    "detalle": "2.ª opción: Entretenimiento (0.00)"}],
 "modelo_version": "1"}
```

**Errores:** 404 si la cuenta o el movimiento no existe; 422 si el archivo no se puede leer, si faltan columnas o si la categoría no existe.

## 6. Formato de los extractos CSV

| Elemento | Se acepta |
|---|---|
| Codificación | UTF-8 (con o sin BOM), Windows-1252, Latin-1 |
| Separador | `,` `;` `\|` o tabulador (se detecta solo) |
| Columna de fecha | `fecha`, `fecha transaccion`, `fecha movimiento`, `fecha operacion`, `date` |
| Columna de descripción | `descripcion`, `concepto`, `detalle`, `movimiento`, `transaccion`, `description` |
| Valor | Una columna `valor`, `monto`, `importe` o `amount` (negativo = sale plata), **o** dos columnas `debito`/`cargo`/`retiro` y `credito`/`abono`/`deposito` |
| Montos | `1.234.567,89` · `-45.000` · `$ -45.000` · `(12.000)` · `45.000-` · `1,234.56` |
| Fechas | `dd/mm/aaaa`, `dd-mm-aaaa`, `aaaa-mm-dd`, `aaaa/mm/dd`, `dd/mm/aa`, `aaaammdd` (se asume día antes que mes) |
| Límites | 2 MB y 5.000 movimientos por archivo |

Los encabezados se comparan sin tildes ni mayúsculas. Ejemplos en [`data/ejemplos/`](../data/ejemplos/).

**Ambigüedades conocidas:** `123.456` se interpreta como ciento veintitrés mil (convención colombiana) y `03/04/2026` como 3 de abril. Las plantillas por banco del Sprint 3 eliminan estas ambigüedades.

## 7. Especificación del modelo

| Aspecto | Especificación |
|---|---|
| Tarea | Clasificación de texto corto en 17 categorías |
| Entrada | `"[debit] " + descripción` si el valor es negativo o desconocido; `"[credit] " + descripción` si es positivo |
| Salida | Probabilidad por categoría (`predict_proba`) |
| Datos de entrenamiento | `DoDataThings/us-bank-transaction-categories-v2` (Hugging Face, MIT): 68.000 filas sintéticas en formato de extractos de EE. UU., 17 categorías; 45.995 únicas tras quitar duplicados |
| División | 70 % entrenamiento, 15 % validación, 15 % prueba; estratificada; semilla 42 |
| Candidatos | Naive Bayes complementario (línea base), TF-IDF de palabras + regresión logística, TF-IDF de caracteres + regresión logística, TF-IDF de palabras + SVM lineal calibrada |
| Selección | Mayor F1 macro en validación |
| Puerta de calidad | F1 macro en prueba ≥ 0,85 y latencia p95 ≤ 200 ms |
| Evaluación adicional | Conjunto colombiano de 151 descripciones etiquetadas por el equipo: modelo solo, sistema híbrido y cobertura de reglas |
| Umbral de revisión | 0,55 (`configs/entrenamiento.yaml`) |

## 8. Taxonomía

Ingresos · Mercado · Restaurantes · Transporte · Vivienda · Servicios · Suscripciones · Compras · Entretenimiento · Salud · Seguros · Educación · Cuidado personal · Viajes · Transferencias · Pago de deudas · Comisiones e intereses.

El mapeo desde las categorías del dataset y la descripción de cada una están en [`configs/categorias.yaml`](../configs/categorias.yaml). **Pago de deudas** y **Comisiones e intereses** son las categorías clave para el plan de pago del Sprint 2.

## 9. Supuestos y restricciones

- Los datos de entrenamiento son sintéticos y de EE. UU.; las métricas en prueba son optimistas y no representan el desempeño en Colombia.
- El conjunto colombiano lo escribió el equipo; mide cobertura y comportamiento, no es una muestra estadística de extractos reales.
- Una sola persona desarrolla unas 15 horas por semana.
- Lukas no es una entidad vigilada y no presta asesoría financiera.

## 10. Especificación del plan de pago (Sprint 2)

| Aspecto | Regla |
|---|---|
| Tasa mensual | (1 + E.A.)^(1/12) − 1, mes vencido |
| Interés del mes | saldo × tasa mensual, sobre el saldo al inicio del mes |
| Pago mínimo | La cuota mínima de cada deuda es fija (la que escribe la persona) |
| Avalancha | Después de los mínimos, el dinero que sobra va a la deuda con mayor tasa |
| Bola de nieve | El dinero que sobra va a la deuda con menor saldo |
| Solo mínimos | Cada deuda recibe solo su cuota; al saldarse una, su cuota no pasa a las demás |
| Cuota liberada | En avalancha y bola de nieve, al saldar una deuda su cuota se suma a las siguientes (el pago mensual total no cambia) |
| Inicio | El primer pago es el mes siguiente al actual |
| Límite | Si en 600 meses no se salda, el plan se reporta como "no alcanza" |
| Usura | Se alerta si la tasa supera la usura de consumo y ordinario vigente (`configs/finanzas.yaml`, 28,34 % E.A. en noviembre de 2026); se debe actualizar cada mes |
| Simplificación | Las tarjetas reales cobran intereses por compra y por día, y su pago mínimo baja con el saldo. El plan es una estimación para comparar estrategias, no una liquidación del banco |
