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
}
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

    c1, c2, c3 = st.columns(3)
    c1.metric("Tienes", pesos(cuadre["tienes"]))
    c2.container(key="debe").metric("Debes en tarjetas", pesos(cuadre["debes"]))
    c3.container(key="neto").metric("Tu plata", pesos(cuadre["neto"]))
    st.caption("Créditos, inversiones y el plan para salir de deudas llegan en el Sprint 2.")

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
    ]
)
navegacion.run()
