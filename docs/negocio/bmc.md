# Business Model Canvas de Lukas

Versión 2 (noviembre de 2026), rehecha a partir del plan de startup. Reemplaza la versión inicial del curso.

**En una frase:** Lukas cobra una suscripción por decirte cuánto debes de verdad y en qué orden pagar para salir de deudas pagando menos intereses, sin pedirte las claves del banco ni vender tus datos.

| Socios clave | Actividades clave | Propuesta de valor | Relación con clientes | Segmentos |
|---|---|---|---|---|
| Pasarelas de pago (Wompi, Mercado Pago) · Proveedores de nube · Datos abiertos (Hugging Face) · Fondos de empleados y empresas (desde la Versión 1) · Creadores de contenido de finanzas personales (afiliados) · Abogado y contador · A futuro: proveedores de finanzas abiertas (Decreto 0368 de 2026) | Desarrollo del producto en sprints semanales · Entrenar, evaluar y monitorear el categorizador (MLOps) · Mantener las reglas colombianas · Contenido corto sobre deudas · Entrevistas y pruebas con usuarios · Cumplimiento de la Ley 1581 | **Cuadre completo en 5 minutos y sin claves:** subes el extracto y la IA ordena tus movimientos · **Deuda total real** sumando tarjetas y créditos · **Plan para salir de deudas:** orden de pago, mes en que quedas libre e intereses que te ahorras · **Entiende lo colombiano:** 4x1000, cuota de manejo, compras a cuotas, Nequi · **Tus datos no se venden** | Autoservicio en la app · Avisos antes de cada pago · Comunidad alrededor del contenido · Soporte por correo y WhatsApp · Transparencia: qué se guarda y borrado real | **Primero:** profesionales de 25 a 40 años en Bogotá, Medellín y Cali, con salario, dos o más tarjetas o créditos y cuentas en varios bancos y billeteras · **Después:** empleados de empresas y asociados de fondos de empleados (B2B2C) · **Más adelante:** Chile y Argentina |
| | **Recursos clave** | | **Canales** | |
| | Categorizador híbrido (reglas + modelo) y las correcciones de los usuarios como datos propios · Plataforma: API, app y pipeline de MLOps · Conocimiento del sistema financiero colombiano · Marca y lista de espera | | Videos cortos en TikTok, Instagram y YouTube ("cuánto te cuesta pagar el mínimo") · Comunidades de finanzas personales · Calculadoras gratuitas que atraen búsquedas · Referidos (un mes de Premium) · Afiliados con comisión · Venta directa a fondos de empleados | |

| Estructura de costos | Fuentes de ingreso |
|---|---|
| Costos fijos de unos **$1.500.000 al mes**: nube, dominio, herramientas, contador y registro de marca (amortizado) · Costos variables: comisión de la pasarela y, desde Alpha, el LLM de respaldo para movimientos difíciles · El tiempo del fundador (15 horas por semana mientras se valida) · Sin pauta paga hasta probar retención y conversión | **Premium:** $14.900 al mes o $129.000 al año · **Fundador (preventa):** $99.000 al año, congelado mientras siga activo, con cupos limitados · **Empresas y fondos de empleados (Versión 1):** $5.000 + IVA por usuario activo al mes (propuesto), después de un piloto gratis de 3 meses · **Gratis:** cuentas, patrimonio y una importación al mes, para atraer · **Lo que no hace:** publicidad ni venta de datos |

## Números que sostienen el modelo

| Indicador | Valor | Fuente |
|---|---|---|
| Personas con tarjeta de crédito en Colombia | Más de 8,5 millones | [Superfinanciera vía Infobae](https://www.infobae.com/colombia/2026/04/30/pagos-con-tarjetas-de-credito-seran-mas-caros-en-mayo-de-2026-debido-a-movida-del-gobierno-petro-asi-quedaron-los-intereses/) |
| Parte del ingreso de los hogares que se va en cuotas | 27,4 % | [Banco de la República vía La República](https://www.larepublica.co/finanzas-personales/los-hogares-colombianos-destinan-27-de-cada-100-al-pago-de-creditos-4431172) |
| Personas con saldo en tarjeta de crédito | 7,6 millones, con 1,9 tarjetas en promedio | [TransUnion, segundo trimestre de 2026](https://www.transunion.co/content/dam/transunion/co/business/collateral/q2-26-ciir-report.pdf) |
| Asociados a fondos de empleados | 1,3 millones en unos 1.500 fondos | [Analfe vía Portafolio](https://www.portafolio.co/contenido-patrocinado/fondos-de-empleados-el-poder-de-crecer-unidos-499806) |
| Tasa de usura (noviembre de 2026) | 28,34 % E.A. | [Superfinanciera, Resolución 1707, vía Portafolio](https://www.portafolio.co/economia/finanzas/creditos-de-consumo-tendran-nuevo-tope-de-usura-en-noviembre-superfinanciera-lo-certifico-en-28-34-efectivo-anual-505461) |
| Ingreso neto por suscriptor al mes | $9.600 | Hoja de números del plan (supuestos propios) |
| Suscriptores para cubrir costos | **157** | $1.500.000 ÷ $9.600 |
| Usuarios activos necesarios si paga el 5 % | 3.140 | |
| Suscriptores si paga 1 de cada 1.000 personas con tarjeta | 8.500 | |
| Referencia de precio | Bolsio: $15.000 al mes | Competencia en Colombia |

El detalle de precios, fases, escenarios y canales está en el [plan de monetización](monetizacion.md).

## Por qué este modelo y no otro

- **Suscripción y no comisiones.** Mint, una de las apps gratuitas más usadas de EE. UU., vivía de recomendar productos financieros y cerró el 23 de marzo de 2024; las que crecieron después, como Monarch, cobran suscripción. Lukas cobra desde la preventa.
- **Entra por la deuda.** Anotar gastos ya es gratis en muchas apps. Lo que la gente paga es dejar de perder plata en intereses.
- **La IA es un medio.** El categorizador reduce el trabajo de cuadrar; el valor está en el plan para salir de deudas que se construye encima.

## Supuestos por validar

| Supuesto | Cómo se valida | Cuándo |
|---|---|---|
| Las personas con varias deudas no saben cuánto deben en total | 15 entrevistas | S2 – S4 |
| Pagarían $14.900 al mes por el plan | 10 preventas del plan fundador | S6 |
| Subir un extracto es aceptable (no exigen conexión automática) | Activación y abandono en la beta | S5 – S6 |
| 7 de cada 10 importaciones no necesitan correcciones | Métrica de la app con testers | S3 – S5 |
