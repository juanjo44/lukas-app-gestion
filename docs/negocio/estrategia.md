# Misión, visión, OKR y KPI

## Misión

Que cada persona en Colombia sepa cuánto tiene y cuánto debe de verdad, y salga de deudas pagando menos intereses.

## Visión

En 2030, ser en Latinoamérica la app de confianza para salir de deudas: la que millones de personas abren cada semana para cuadrar su plata, sin entregar sus claves ni vender sus datos.

## Valores

- **Claridad:** cifras que se entienden, sin letra pequeña.
- **Confianza:** sin claves bancarias, sin publicidad y sin venta de datos; borrado real.
- **Hecho para Colombia:** 4x1000, cuotas, cortes, Nequi.
- **Informar, no vender:** Lukas calcula y muestra opciones; no recomienda productos financieros.

---

## OKR (diciembre de 2026 a enero de 2027)

### O1 · Probar que las personas quieren y pagan por un plan para salir de deudas

| Resultado clave | Meta | Hoy |
|---|---|---|
| KR1.1 Entrevistas a personas con dos o más deudas | 15 | 0 |
| KR1.2 Preventas del plan fundador ($99.000 al año) | 10 | 0 |
| KR1.3 Personas en la lista de espera | 100 | 0 |

### O2 · Categorizar bien los movimientos colombianos

| Resultado clave | Meta | Hoy |
|---|---|---|
| KR2.1 Exactitud del sistema híbrido en un conjunto colombiano real de ≥ 300 movimientos | ≥ 90 % | 79,5 % (conjunto del equipo, 151) |
| KR2.2 Importaciones que no necesitan ninguna corrección | ≥ 70 % | Sin medir |
| KR2.3 Movimientos marcados por revisar | ≤ 15 % | 17,2 % (26 de 151) |

### O3 · Operar el modelo como un producto

| Resultado clave | Meta | Hoy |
|---|---|---|
| KR3.1 Reentrenar y promover con un solo comando, solo si mejora | Sí | ✅ |
| KR3.2 Tablero de monitoreo y alerta de drift funcionando | Sí | Registro de predicciones y `/monitoreo` |
| KR3.3 Builds de `main` en verde | 100 % | 100 % (101 pruebas) |

### O4 · Cerrar bien el curso

| Resultado clave | Meta | Hoy |
|---|---|---|
| KR4.1 Demo day con demo en vivo de 3 minutos | Sí | Pitch y guion listos |
| KR4.2 Artículo con resultados del Sprint 3 | Completo | Secciones iniciales |

---

## KPI

### Estrella del norte

**Personas con el cuadre al día:** usuarios que importaron o actualizaron sus movimientos en los últimos 7 días. Resume que Lukas es útil (hay algo que cuadrar) y que vuelven (retención).

### Producto y negocio

| KPI | Definición | Meta | Desde |
|---|---|---|---|
| Activación | % de registros que crean una cuenta e importan un extracto el primer día | ≥ 60 % | S5 |
| Retención semana 4 | % de usuarios activos en la cuarta semana | ≥ 40 % (puerta para Alpha) | S5 |
| Importaciones sin corrección | % de importaciones en las que la persona no corrige nada | ≥ 70 % (puerta para Beta) | S5 |
| Conversión a pago | % de usuarios activos que pagan | ≥ 5 % | S6 |
| Preventas | Planes fundador vendidos | 10 (puerta para el MVP) | S6 |
| Suscriptores | Suscriptores que pagan | 157 (punto de equilibrio) | Versión 1 |
| Costo por suscriptor | Gasto en adquisición ÷ suscriptores nuevos | ≤ 3 meses de suscripción (~$29.000) | Beta |

### Modelo y operación

| KPI | Definición | Meta | Hoy |
|---|---|---|---|
| F1 macro en prueba | Desempeño en el conjunto de prueba del dataset | ≥ 0,85 | 0,9985 |
| Exactitud híbrida en Colombia | Reglas + modelo en el conjunto colombiano | ≥ 90 % | 79,5 % |
| Cobertura de reglas | % de movimientos resueltos por reglas | Informativo | 71,5 % |
| Tasa de corrección | Correcciones ÷ movimientos importados | ≤ 10 % | Sin usuarios |
| Confianza media del modelo | Promedio de la confianza en lo que no cubren las reglas | Vigilar caídas > 10 % | `/monitoreo` |
| Drift (PSI) | Distribución de categorías y confianza vs. referencia | < 0,2 | S4 |
| Latencia p95 | Tiempo para categorizar 100 movimientos | ≤ 200 ms | 4,8 ms |
