"""Interfaz de Lukas (Sprint 1): cuentas, importación de extractos y movimientos.

Correr:  streamlit run ui/app.py
Requiere la API corriendo en LUKAS_API_URL (por defecto http://localhost:8000).
"""

from __future__ import annotations

import os
from datetime import date

import altair as alt
import pandas as pd
import requests
import streamlit as st

API = os.getenv("LUKAS_API_URL", "http://localhost:8000").rstrip("/")

TIPOS = {
    "ahorros": "Cuenta de ahorros",
    "corriente": "Cuenta corriente",
    "tarjeta_credito": "Tarjeta de crédito",
    "billetera": "Billetera digital",
    "efectivo": "Efectivo",
    "inversion": "Inversión (CDT, fondo, acciones)",
}
TIPOS_DEUDA = {
    "tarjeta_credito": "Tarjeta de crédito",
    "libre_inversion": "Crédito de libre inversión",
    "vehiculo": "Crédito de vehículo",
    "vivienda": "Crédito de vivienda",
    "libranza": "Libranza",
    "educativo": "Crédito educativo",
    "otro": "Otra deuda",
}
MESES = [
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
]
FUENTES = {"regla": "Regla", "modelo": "Modelo", "usuario": "Tú", "ninguna": "Sin datos"}

st.set_page_config(page_title="Lukas", layout="wide")

st.markdown(
    """
    <style>
    h1, h2, h3 { font-stretch: 125%; font-weight: 800 !important; letter-spacing: -0.01em; }
    [data-testid="stMetricValue"] { font-stretch: 125%; font-weight: 800; font-variant-numeric: tabular-nums; }
    .st-key-debe [data-testid="stMetricValue"] { color: #B3361F; }
    .st-key-neto [data-testid="stMetricValue"] > div {
        background: linear-gradient(transparent 58%, #E9B730 58%); display: inline; padding: 0 .1em;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# Utilidades -------------------------------------------------------------------


def pesos(valor: float | int | None) -> str:
    if valor is None:
        return ""
    signo = "−" if valor < 0 else ""
    return f"{signo}${abs(valor):,.0f}".replace(",", ".")


class ErrorApi(Exception):
    pass


def api(metodo: str, ruta: str, timeout: int = 60, **kwargs):
    try:
        r = requests.request(metodo, f"{API}{ruta}", timeout=timeout, **kwargs)
    except requests.ConnectionError as ex:
        raise ErrorApi(
            f"No pude conectarme con la API en {API}. Arráncala con `uvicorn lukas.api.main:app` y recarga la página."
        ) from ex
    if not r.ok:
        try:
            detalle = r.json().get("detail")
        except ValueError:
            detalle = r.text
        raise ErrorApi(detalle if isinstance(detalle, str) else str(detalle))
    return r.json()


def mostrar_error(ex: ErrorApi) -> None:
    st.error(str(ex))


@st.cache_data(ttl=60)
def categorias() -> list[str]:
    return api("GET", "/categorias") + ["Sin categoría"]


def cuentas() -> list[dict]:
    return api("GET", "/cuentas")


def nombre_cuenta(c: dict) -> str:
    entidad = f" · {c['entidad']}" if c.get("entidad") else ""
    return f"{c['nombre']}{entidad}"


def tabla_movimientos(movs: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(movs)
    if df.empty:
        return df
    df["fuente"] = df["fuente"].map(FUENTES)
    df["valor"] = df["valor"].map(pesos)
    return df


# Páginas ----------------------------------------------------------------------


def pagina_resumen():
    st.title("Tu cuadre")
    try:
        cuadre = api("GET", "/cuadre")
        lista = cuentas()
    except ErrorApi as ex:
        return mostrar_error(ex)

    if not lista:
        st.info("Todavía no tienes cuentas. Crea la primera en **Cuentas** y luego importa su extracto.")
        return

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Tienes", pesos(cuadre["tienes"]))
    c2.metric("Inversiones", pesos(cuadre["inversiones"]))
    c3.container(key="debe").metric("Debes", pesos(cuadre["debes"]))
    c4.container(key="neto").metric("Tu patrimonio", pesos(cuadre["neto"]))
    st.caption(
        f"Debes = tarjetas {pesos(cuadre['debes_tarjetas'])} + créditos {pesos(cuadre['debes_creditos'])}. "
        "Registra tus créditos y mira tu plan en **Deudas**."
    )

    st.subheader("Cuentas")
    df = pd.DataFrame(lista)
    df["tipo"] = df["tipo"].map(TIPOS)
    df["saldo"] = df["saldo_actual"].map(pesos)
    st.dataframe(
        df[["nombre", "tipo", "entidad", "saldo", "movimientos"]],
        hide_index=True,
        column_config={
            "nombre": "Cuenta",
            "tipo": "Tipo",
            "entidad": "Entidad",
            "saldo": "Saldo",
            "movimientos": "Movimientos",
        },
        width="stretch",
    )

    st.subheader("En qué se fue la plata")
    resumen = api("GET", "/resumen")
    if not resumen:
        st.info("Importa un extracto para ver tus gastos por categoría.")
        return
    gastos = pd.DataFrame(resumen)
    gastos = gastos[gastos["salidas"] > 0].copy()
    gastos["texto"] = gastos["salidas"].map(pesos)
    barras = (
        alt.Chart(gastos)
        .mark_bar(color="#0A7A50", cornerRadiusEnd=3)
        .encode(
            x=alt.X("salidas:Q", title=None, axis=alt.Axis(format="~s", grid=False)),
            y=alt.Y("categoria:N", sort="-x", title=None),
            tooltip=[alt.Tooltip("categoria:N", title="Categoría"), alt.Tooltip("texto:N", title="Salidas")],
        )
    )
    etiquetas = barras.mark_text(align="left", dx=6, color="#43584E").encode(text="texto:N")
    st.altair_chart((barras + etiquetas).properties(height=32 * len(gastos)), width="stretch")


def pagina_cuentas():
    st.title("Cuentas")
    with st.form("nueva_cuenta", clear_on_submit=True):
        st.subheader("Nueva cuenta")
        a, b = st.columns(2)
        nombre = a.text_input("Nombre", placeholder="Ahorros nómina")
        entidad = b.text_input("Banco o entidad", placeholder="Bancolombia")
        tipo = a.selectbox("Tipo", list(TIPOS), format_func=TIPOS.get)
        saldo = b.number_input("Saldo de hoy (en tarjetas, lo que debes en negativo)", value=0, step=10000, format="%d")
        if st.form_submit_button("Crear cuenta", type="primary"):
            if not nombre.strip():
                st.warning("Ponle un nombre a la cuenta.")
            else:
                try:
                    api(
                        "POST",
                        "/cuentas",
                        json={"nombre": nombre, "tipo": tipo, "entidad": entidad or None, "saldo_inicial": int(saldo)},
                    )
                    st.success(f"Cuenta «{nombre}» creada.")
                except ErrorApi as ex:
                    mostrar_error(ex)
    try:
        lista = cuentas()
    except ErrorApi as ex:
        return mostrar_error(ex)
    for c in lista:
        st.markdown(
            f"**{nombre_cuenta(c)}** — {TIPOS[c['tipo']]} · saldo {pesos(c['saldo_actual'])}"
            f" · {c['movimientos']} movimientos"
        )


def pagina_importar():
    st.title("Importar extracto")
    try:
        lista = cuentas()
    except ErrorApi as ex:
        return mostrar_error(ex)
    if not lista:
        st.info("Primero crea una cuenta en **Cuentas**.")
        return

    cuenta = st.selectbox("Cuenta", lista, format_func=nombre_cuenta)
    archivo = st.file_uploader(
        "Extracto en CSV o PDF",
        type=["csv", "txt", "pdf"],
        help="CSV: fecha, descripción y valor (o débito y crédito). PDF: se lee con un modelo local de Ollama.",
    )
    st.caption(
        "Ejemplos: `data/ejemplos/extracto_ahorros_noviembre.csv` y los PDF ficticios de "
        "`data/evaluacion/extractos_pdf/`. Para leer PDF, Ollama debe estar abierto."
    )
    if not archivo:
        return

    es_pdf = archivo.name.lower().endswith(".pdf")
    tipo = "application/pdf" if es_pdf else "text/csv"
    clave = f"vista_{cuenta['id']}_{archivo.name}_{archivo.size}"
    if clave not in st.session_state:
        try:
            with st.spinner("Leyendo el PDF con el modelo local…" if es_pdf else "Leyendo el extracto…"):
                st.session_state[clave] = api(
                    "POST",
                    f"/cuentas/{cuenta['id']}/extractos",
                    params={"vista_previa": True},
                    timeout=600,
                    files={"archivo": (archivo.name, archivo.getvalue(), tipo)},
                )
        except ErrorApi as ex:
            return mostrar_error(ex)
    vista = st.session_state[clave]

    movs = pd.DataFrame(vista["movimientos"])
    por_revisar = int(movs["requiere_revision"].sum())
    por_regla = int((movs["fuente"] == "regla").sum())
    if "lector" in vista["columnas"]:
        st.caption(vista["columnas"]["lector"])
    a, b, c = st.columns(3)
    a.metric("Movimientos leídos", vista["filas_leidas"])
    b.metric("Categorizados por regla", f"{por_regla} de {len(movs)}")
    c.metric("Por revisar", por_revisar)
    for error in vista["errores"]:
        st.warning(error)

    movs["fuente"] = movs["fuente"].map(FUENTES)
    movs["valor"] = movs["valor"].map(pesos)
    st.dataframe(
        movs[["fecha", "descripcion", "valor", "categoria", "confianza", "fuente", "requiere_revision"]],
        hide_index=True,
        width="stretch",
        column_config={
            "fecha": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY"),
            "descripcion": "Descripción",
            "valor": "Valor",
            "categoria": "Categoría",
            "confianza": st.column_config.ProgressColumn("Confianza", min_value=0.0, max_value=1.0, format="%.2f"),
            "fuente": "Fuente",
            "requiere_revision": st.column_config.CheckboxColumn("Revisar"),
        },
    )
    if st.button(f"Guardar {len(movs)} movimientos en {cuenta['nombre']}", type="primary"):
        try:
            r = api(
                "POST",
                f"/cuentas/{cuenta['id']}/extractos",
                timeout=600,
                files={"archivo": (archivo.name, archivo.getvalue(), tipo)},
            )
            st.success(f"Guardados {r['filas_nuevas']} movimientos nuevos. {r['duplicadas']} ya estaban.")
            if por_revisar:
                st.info(f"Revisa los {por_revisar} marcados en **Movimientos**: cada corrección enseña al modelo.")
        except ErrorApi as ex:
            mostrar_error(ex)


def pagina_movimientos():
    st.title("Movimientos")
    try:
        lista = cuentas()
        cats = categorias()
    except ErrorApi as ex:
        return mostrar_error(ex)

    a, b, c = st.columns([2, 2, 1])
    opciones = [None] + lista
    cuenta = a.selectbox("Cuenta", opciones, format_func=lambda x: "Todas" if x is None else nombre_cuenta(x))
    categoria = b.selectbox("Categoría", [None] + cats, format_func=lambda x: "Todas" if x is None else x)
    solo_revision = c.toggle("Solo por revisar")
    params = {"solo_revision": solo_revision}
    if cuenta:
        params["cuenta_id"] = cuenta["id"]
    if categoria:
        params["categoria"] = categoria
    movs = api("GET", "/movimientos", params=params)
    if not movs:
        st.info("No hay movimientos con estos filtros.")
        return

    df = tabla_movimientos(movs)
    st.caption(
        "Cambia la categoría en la tabla y guarda. Las correcciones quedan como etiquetas para reentrenar el modelo."
    )
    editado = st.data_editor(
        df[["id", "fecha", "cuenta", "descripcion", "valor", "categoria", "confianza", "fuente", "requiere_revision"]],
        hide_index=True,
        width="stretch",
        disabled=["id", "fecha", "cuenta", "descripcion", "valor", "confianza", "fuente", "requiere_revision"],
        column_config={
            "id": None,
            "fecha": st.column_config.DateColumn("Fecha", format="DD/MM/YYYY"),
            "cuenta": "Cuenta",
            "descripcion": "Descripción",
            "valor": "Valor",
            "categoria": st.column_config.SelectboxColumn("Categoría", options=cats, required=True),
            "confianza": st.column_config.ProgressColumn("Confianza", min_value=0.0, max_value=1.0, format="%.2f"),
            "fuente": "Fuente",
            "requiere_revision": st.column_config.CheckboxColumn("Revisar"),
        },
        key=f"editor_{params}",
    )
    cambios = editado[editado["categoria"] != df["categoria"]]
    if st.button(f"Guardar {len(cambios)} correcciones", type="primary", disabled=cambios.empty):
        try:
            for _, fila in cambios.iterrows():
                api("PATCH", f"/movimientos/{int(fila['id'])}", json={"categoria": fila["categoria"]})
            st.success(f"Listo: {len(cambios)} correcciones guardadas.")
            st.rerun()
        except ErrorApi as ex:
            mostrar_error(ex)


def mes_texto(aaaa_mm: str | None, corto: bool = False) -> str:
    if not aaaa_mm:
        return "Nunca"
    anio, mes = aaaa_mm.split("-")
    nombre = MESES[int(mes) - 1]
    return f"{nombre[:3]} {anio}" if corto else f"{nombre} de {anio}"


def pagina_deudas():
    st.title("Deudas")
    try:
        resumen = api("GET", "/deudas/resumen")
        lista_cuentas = cuentas()
    except ErrorApi as ex:
        return mostrar_error(ex)

    with st.expander("Registrar una deuda", expanded=not resumen["deudas"]):
        tarjetas = [c for c in lista_cuentas if c["tipo"] == "tarjeta_credito"]
        with st.form("nueva_deuda", clear_on_submit=True):
            a, b = st.columns(2)
            nombre = a.text_input("Nombre", placeholder="Visa Oro")
            tipo = b.selectbox("Tipo", list(TIPOS_DEUDA), format_func=TIPOS_DEUDA.get)
            entidad = a.text_input("Banco o entidad", placeholder="Davivienda")
            vincular = b.selectbox(
                "Tarjeta registrada en Cuentas (opcional)",
                [None] + tarjetas,
                format_func=lambda c: "No vincular: escribo el saldo" if c is None else nombre_cuenta(c),
                help="Si la vinculas, el saldo se calcula con los movimientos que importes de esa tarjeta.",
            )
            saldo = a.number_input("Saldo que debes hoy", min_value=0, value=0, step=50_000, format="%d")
            tasa = b.number_input(
                "Tasa efectiva anual (% E.A.)", min_value=0.0, max_value=200.0, value=26.0, step=0.1, format="%.2f"
            )
            cuota = a.number_input("Cuota o pago mínimo mensual", min_value=0, value=0, step=10_000, format="%d")
            c1, c2 = b.columns(2)
            corte = c1.number_input("Día de corte", min_value=0, max_value=31, value=0, help="0 = no aplica")
            pago = c2.number_input("Día de pago", min_value=0, max_value=31, value=0, help="0 = no aplica")
            if st.form_submit_button("Guardar deuda", type="primary"):
                if not nombre.strip() or cuota <= 0 or tasa <= 0:
                    st.warning("Escribe el nombre, la tasa y la cuota mensual.")
                else:
                    try:
                        api(
                            "POST",
                            "/deudas",
                            json={
                                "nombre": nombre,
                                "tipo": tipo,
                                "entidad": entidad or None,
                                "cuenta_id": vincular["id"] if vincular else None,
                                "saldo": int(saldo),
                                "tasa_ea": float(tasa),
                                "cuota_minima": int(cuota),
                                "dia_corte": int(corte) or None,
                                "dia_pago": int(pago) or None,
                            },
                        )
                        st.success(f"Deuda «{nombre}» guardada.")
                        st.rerun()
                    except ErrorApi as ex:
                        mostrar_error(ex)

    if not resumen["deudas"]:
        st.info("Registra tus tarjetas y créditos para ver cuánto debes y tu plan para salir de deudas.")
        return

    c1, c2, c3 = st.columns(3)
    c1.container(key="debe").metric("Debes en total", pesos(resumen["deuda_total"]))
    c2.metric("Intereses de este mes (estimado)", pesos(resumen["intereses_mes"]))
    c3.metric("Cuotas mínimas al mes", pesos(resumen["cuotas_minimas"]))

    df = pd.DataFrame(resumen["deudas"])
    df["tipo"] = df["tipo"].map(TIPOS_DEUDA)
    for col in ("saldo", "interes_mes", "cuota_minima"):
        df[col] = df[col].map(pesos)
    df["tasa"] = df["tasa_ea"].map(lambda t: f"{t:.2f} %".replace(".", ","))
    st.dataframe(
        df[["nombre", "tipo", "entidad", "saldo", "tasa", "interes_mes", "cuota_minima", "supera_usura"]],
        hide_index=True,
        width="stretch",
        column_config={
            "nombre": "Deuda",
            "tipo": "Tipo",
            "entidad": "Entidad",
            "saldo": "Saldo",
            "tasa": "Tasa E.A.",
            "interes_mes": "Interés del mes",
            "cuota_minima": "Cuota mínima",
            "supera_usura": st.column_config.CheckboxColumn("Supera la usura"),
        },
    )
    if df["supera_usura"].any():
        st.warning(
            f"Alguna tasa supera la usura vigente ({resumen['usura_ea']:.2f} % E.A., {resumen['usura_vigencia']}). "
            "Revisa el dato o consulta con tu banco."
        )

    with st.expander("Eliminar una deuda"):
        borrar = st.selectbox("Deuda", resumen["deudas"], format_func=lambda d: d["nombre"], key="borrar")
        if st.button("Eliminar"):
            api("DELETE", f"/deudas/{borrar['id']}")
            st.rerun()

    st.subheader("Plan para salir de deudas")
    minimo = resumen["cuotas_minimas"]
    sugerido = int(round(minimo * 1.2, -4))
    pago = st.number_input(
        "¿Cuánto puedes pagar al mes entre todas tus deudas?",
        min_value=0,
        value=sugerido,
        step=50_000,
        format="%d",
        help=f"Debe ser al menos la suma de las cuotas mínimas: {pesos(minimo)}.",
    )
    try:
        plan = api("POST", "/plan-pago", json={"pago_mensual": int(pago)})
    except ErrorApi as ex:
        return mostrar_error(ex)

    av, bn, mi = plan["avalancha"], plan["bola_de_nieve"], plan["solo_minimos"]
    a, b, c = st.columns(3)
    with a:
        st.markdown("**Avalancha** · primero la de mayor tasa")
        st.metric(f"Libre de deudas en {av['meses']} meses", mes_texto(av["mes_libre"], corto=True))
        st.metric("Intereses", pesos(av["intereses_totales"]))
    with b:
        st.markdown("**Bola de nieve** · primero la de menor saldo")
        st.metric(f"Libre de deudas en {bn['meses']} meses", mes_texto(bn["mes_libre"], corto=True))
        st.metric("Intereses", pesos(bn["intereses_totales"]))
    with c:
        st.markdown("**Solo mínimos** · para comparar")
        etiqueta = f"Libre de deudas en {mi['meses']} meses" if mi["alcanza"] else "Con solo mínimos no terminas"
        st.metric(etiqueta, mes_texto(mi["mes_libre"], corto=True))
        st.metric("Intereses", pesos(mi["intereses_totales"]) if mi["alcanza"] else "Crecen sin fin")

    mensajes = []
    if plan["diferencia_intereses_bola_vs_avalancha"] > 0:
        mensajes.append(
            f"Con avalancha pagas {pesos(plan['diferencia_intereses_bola_vs_avalancha'])} menos de intereses "
            "que con bola de nieve."
        )
    if bn["orden"] and av["orden"] and bn["orden"][0]["mes"] < av["orden"][0]["mes"]:
        mensajes.append(
            f"Con bola de nieve cierras tu primera deuda ({bn['orden'][0]['deuda']}) en el mes "
            f"{bn['orden'][0]['mes']}, en lugar del mes {av['orden'][0]['mes']}."
        )
    if plan["ahorro_avalancha_vs_minimos"]:
        mensajes.append(
            f"Frente a pagar solo los mínimos, te ahorras {pesos(plan['ahorro_avalancha_vs_minimos'])} en intereses."
        )
    for m in mensajes:
        st.markdown(f"- {m}")

    filas = []
    for nombre, res in (("Avalancha", av), ("Bola de nieve", bn), ("Solo mínimos", mi)):
        filas += [{"mes": i + 1, "estrategia": nombre, "saldo": s} for i, s in enumerate(res["saldo_por_mes"][:240])]
    grafico = (
        alt.Chart(pd.DataFrame(filas))
        .mark_line(strokeWidth=2.5)
        .encode(
            x=alt.X("mes:Q", title="Mes"),
            y=alt.Y("saldo:Q", title="Deuda total", axis=alt.Axis(format="~s")),
            strokeDash=alt.StrokeDash(
                "estrategia:N",
                scale=alt.Scale(domain=["Avalancha", "Bola de nieve", "Solo mínimos"], range=[[1, 0], [6, 4], [1, 0]]),
                legend=None,
            ),
            color=alt.Color(
                "estrategia:N",
                scale=alt.Scale(
                    domain=["Avalancha", "Bola de nieve", "Solo mínimos"], range=["#0A7A50", "#E9B730", "#B3361F"]
                ),
                legend=alt.Legend(title=None, orient="top"),
            ),
        )
        .properties(height=300)
    )
    st.altair_chart(grafico, width="stretch")

    st.markdown("**Orden de pago con avalancha**")
    for paso in av["orden"]:
        st.markdown(f"- Mes {paso['mes']} ({mes_texto(paso['mes_calendario'])}): saldas **{paso['deuda']}**")
    st.caption(plan["aviso"] + " La cuota mínima se toma fija y el interés se calcula sobre el saldo de cada mes.")


# Barra lateral y navegación ---------------------------------------------------


def barra_lateral():
    with st.sidebar:
        st.markdown("### Lukas")
        st.caption("Cuánto tienes, cuánto debes y en qué orden pagar.")
        try:
            info = api("GET", "/modelo")
        except ErrorApi:
            st.error("API desconectada")
            return
        if info["cargado"]:
            f1 = f" · F1 {info['f1_macro_prueba']:.3f}" if info.get("f1_macro_prueba") else ""
            st.success(f"Modelo v{info['version']}{f1}")
        else:
            st.warning("Sin modelo: categoriza solo con reglas. Entrena con `python -m lukas.ml.entrenar`.")
        st.caption(f"{info['reglas']} reglas de comercios colombianos · umbral de confianza {info['umbral_confianza']}")
        if st.button("Recargar modelo"):
            api("POST", "/modelo/recargar")
            st.rerun()
        st.caption(f"API: {API} · {date.today():%d/%m/%Y}")


barra_lateral()
navegacion = st.navigation(
    [
        st.Page(pagina_resumen, title="Resumen", default=True),
        st.Page(pagina_cuentas, title="Cuentas", url_path="cuentas"),
        st.Page(pagina_importar, title="Importar extracto", url_path="importar"),
        st.Page(pagina_movimientos, title="Movimientos", url_path="movimientos"),
        st.Page(pagina_deudas, title="Deudas", url_path="deudas"),
    ]
)
navegacion.run()
