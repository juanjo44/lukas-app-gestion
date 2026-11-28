"""API de Lukas: categorización, cuentas, extractos y movimientos.

Correr:  uvicorn lukas.api.main:app --reload
Docs:    http://localhost:8000/docs
"""

from __future__ import annotations

import hashlib
import logging
import os
from contextlib import asynccontextmanager
from datetime import date

import mlflow
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from starlette.concurrency import run_in_threadpool

from lukas import __version__
from lukas.api import esquemas as e
from lukas.config import finanzas, nombres_categorias, sin_categoria, tracking_uri
from lukas.finanzas import deudas as calc
from lukas.finanzas.db import Repositorio
from lukas.finanzas.extractos import ErrorExtracto, ResultadoLectura, leer_extracto
from lukas.llm.extraccion import extraer_pdf
from lukas.llm.ollama import ErrorOllama
from lukas.llm.ollama import config as config_llm
from lukas.llm.pdf import ErrorPDF
from lukas.ml.categorizador import Categorizador, InfoModelo, cargar_modelo, uri_por_defecto
from lukas.reglas import MotorReglas

log = logging.getLogger("lukas.api")


class Estado:
    """Lo que la API mantiene en memoria mientras corre."""

    def __init__(self):
        self.repo = Repositorio()
        self.reglas = MotorReglas()
        self.categorizador = Categorizador(modelo=None, reglas=self.reglas)
        self.info: InfoModelo | None = None
        self.error_modelo: str | None = None
        self.cache_pdf: dict[str, ResultadoLectura] = {}

    def cargar_modelo(self) -> None:
        try:
            modelo, info = cargar_modelo()
            self.categorizador = Categorizador(modelo=modelo, reglas=self.reglas)
            self.info, self.error_modelo = info, None
            log.info("Modelo cargado: %s (versión %s)", info.uri, info.version)
        except Exception as ex:  # noqa: BLE001 - sin modelo, la API sigue con las reglas
            self.categorizador = Categorizador(modelo=None, reglas=self.reglas)
            self.info, self.error_modelo = None, f"{type(ex).__name__}: {ex}"
            log.warning("Sin modelo (%s). La API responde solo con reglas.", self.error_modelo)

    @property
    def version_modelo(self) -> str | None:
        return self.info.version if self.info else None


estado: Estado | None = None


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    global estado
    estado = Estado()
    estado.cargar_modelo()
    yield


app = FastAPI(
    title="Lukas API",
    version=__version__,
    description="Cuentas, extractos y categorización de movimientos con reglas colombianas y un modelo de MLflow.",
    lifespan=ciclo_de_vida,
)


def _estado() -> Estado:
    if estado is None:
        raise HTTPException(503, "La API está iniciando")
    return estado


# Salud y modelo -----------------------------------------------------------------


@app.get("/salud", tags=["sistema"])
def salud() -> dict:
    s = _estado()
    return {
        "estado": "ok",
        "version_api": __version__,
        "modelo_cargado": s.categorizador.modelo is not None,
        "modelo_version": s.version_modelo,
    }


@app.get("/modelo", response_model=e.InfoModeloSalida, tags=["sistema"])
def modelo() -> e.InfoModeloSalida:
    s = _estado()
    base = {
        "reglas": len(s.reglas),
        "reglas_version": s.reglas.version,
        "umbral_confianza": s.categorizador.umbral,
    }
    if s.info is None:
        return e.InfoModeloSalida(cargado=False, uri=uri_por_defecto(), error=s.error_modelo, **base)
    return e.InfoModeloSalida(cargado=True, **vars(s.info), **base)


@app.post("/modelo/recargar", response_model=e.InfoModeloSalida, tags=["sistema"])
def recargar_modelo() -> e.InfoModeloSalida:
    _estado().cargar_modelo()
    return modelo()


@app.get("/monitoreo", tags=["sistema"])
def monitoreo() -> dict:
    """Indicadores básicos de las predicciones. El monitoreo completo llega en el Sprint 4."""
    return _estado().repo.estadisticas_predicciones()


@app.get("/categorias", tags=["categorización"])
def categorias() -> list[str]:
    return nombres_categorias()


@app.post("/categorizar", response_model=e.RespuestaCategorizar, tags=["categorización"])
def categorizar(solicitud: e.SolicitudCategorizar) -> e.RespuestaCategorizar:
    s = _estado()
    items = [(m.descripcion, m.valor) for m in solicitud.movimientos]
    resultados = s.categorizador.categorizar_lote(items)
    s.repo.registrar_predicciones(items, resultados, s.version_modelo)
    return e.RespuestaCategorizar(
        resultados=[
            e.ResultadoCategoria(descripcion=d, valor=v, **r.a_dict())
            for (d, v), r in zip(items, resultados, strict=True)
        ],
        modelo_version=s.version_modelo,
    )


# Cuentas ----------------------------------------------------------------------


@app.get("/cuentas", response_model=list[e.Cuenta], tags=["cuentas"])
def listar_cuentas() -> list[dict]:
    return _estado().repo.listar_cuentas()


@app.post("/cuentas", response_model=e.Cuenta, status_code=201, tags=["cuentas"])
def crear_cuenta(cuenta: e.CuentaEntrada) -> dict:
    return _estado().repo.crear_cuenta(cuenta.nombre, cuenta.tipo, cuenta.entidad, cuenta.saldo_inicial)


@app.get("/cuadre", response_model=e.Cuadre, tags=["cuentas"])
def cuadre() -> dict:
    return _estado().repo.cuadre()


# Extractos --------------------------------------------------------------------


def modelo_llm() -> str:
    return os.getenv("LUKAS_LLM_MODELO") or config_llm()["modelo_por_defecto"]


def _leer_pdf_con_llm(s: Estado, contenido: bytes) -> ResultadoLectura:
    """Lee un PDF con el modelo local. Guarda el resultado para no repetir la llamada al guardar."""
    clave = hashlib.sha256(contenido).hexdigest()
    if clave in s.cache_pdf:
        return s.cache_pdf[clave]
    modelo = modelo_llm()
    think = next((m.get("think") for m in config_llm()["modelos"] if m["nombre"] == modelo), None)
    mlflow.set_tracking_uri(tracking_uri())
    mlflow.set_experiment(config_llm()["mlflow"]["experimento_api"])
    r = extraer_pdf(contenido, modelo, think=think)
    lectura = ResultadoLectura(filas=r.filas, errores=r.errores, columnas={"lector": f"PDF leído con {modelo}"})
    if len(s.cache_pdf) > 20:
        s.cache_pdf.clear()
    s.cache_pdf[clave] = lectura
    return lectura


@app.post("/cuentas/{cuenta_id}/extractos", response_model=e.RespuestaImportacion, tags=["extractos"])
async def importar_extracto(
    cuenta_id: int,
    archivo: UploadFile = File(..., description="CSV con fecha, descripción y valor, o PDF con texto"),
    vista_previa: bool = Query(False, description="Solo leer y categorizar, sin guardar"),
) -> e.RespuestaImportacion:
    s = _estado()
    if not s.repo.obtener_cuenta(cuenta_id):
        raise HTTPException(404, f"No existe la cuenta {cuenta_id}")
    contenido = await archivo.read()
    try:
        if contenido.startswith(b"%PDF"):
            lectura = await run_in_threadpool(_leer_pdf_con_llm, s, contenido)
        else:
            lectura = leer_extracto(contenido)
    except (ErrorExtracto, ErrorPDF) as ex:
        raise HTTPException(422, str(ex)) from ex
    except ErrorOllama as ex:
        raise HTTPException(503, f"Para leer PDF, Lukas necesita Ollama. {ex}") from ex
    if not lectura.filas:
        raise HTTPException(422, "Ninguna fila se pudo leer. " + " · ".join(lectura.errores[:5]))

    items = [(f.descripcion, f.valor) for f in lectura.filas]
    resultados = s.categorizador.categorizar_lote(items)
    movimientos = [
        e.MovimientoImportado(linea=f.linea, fecha=f.fecha, descripcion=f.descripcion, valor=f.valor, **r.a_dict())
        for f, r in zip(lectura.filas, resultados, strict=True)
    ]
    respuesta = e.RespuestaImportacion(
        vista_previa=vista_previa,
        columnas=lectura.columnas,
        filas_leidas=len(lectura.filas),
        errores=lectura.errores,
        movimientos=movimientos,
    )
    if not vista_previa:
        s.repo.registrar_predicciones(items, resultados, s.version_modelo)
        guardado = s.repo.importar(
            cuenta_id,
            archivo.filename or "extracto.csv",
            [m.model_dump() for m in movimientos],
            errores=len(lectura.errores),
        )
        respuesta.filas_nuevas = guardado["filas_nuevas"]
        respuesta.duplicadas = guardado["duplicadas"]
        respuesta.importacion_id = guardado["importacion_id"]
    return respuesta


# Movimientos ------------------------------------------------------------------


@app.get("/movimientos", response_model=list[e.Movimiento], tags=["movimientos"])
def listar_movimientos(
    cuenta_id: int | None = None,
    categoria: str | None = None,
    desde: date | None = None,
    hasta: date | None = None,
    solo_revision: bool = False,
    limite: int = Query(500, ge=1, le=5000),
) -> list[dict]:
    return _estado().repo.listar_movimientos(cuenta_id, categoria, desde, hasta, solo_revision, limite)


@app.patch("/movimientos/{movimiento_id}", response_model=e.Movimiento, tags=["movimientos"])
def corregir_movimiento(movimiento_id: int, correccion: e.CorreccionEntrada) -> dict:
    validas = set(nombres_categorias()) | {sin_categoria()}
    if correccion.categoria not in validas:
        raise HTTPException(422, f"Categoría inválida: {correccion.categoria}")
    try:
        return _estado().repo.corregir_categoria(movimiento_id, correccion.categoria)
    except LookupError as ex:
        raise HTTPException(404, str(ex)) from ex


@app.get("/resumen", response_model=list[e.ResumenCategoria], tags=["movimientos"])
def resumen(
    cuenta_id: int | None = None,
    mes: str | None = Query(None, pattern=r"^\d{4}-\d{2}$", examples=["2026-11"]),
) -> list[dict]:
    return _estado().repo.resumen_por_categoria(cuenta_id, mes)


# Deudas y plan de pago (Sprint 2) ----------------------------------------------


def _deuda_salida(d: dict) -> dict:
    return d | {
        "tasa_mensual": round(calc.tasa_mensual(d["tasa_ea"]) * 100, 4),
        "interes_mes": round(calc.interes_mes(d["saldo"], d["tasa_ea"])),
        "supera_usura": calc.supera_usura(d["tasa_ea"]),
    }


@app.get("/deudas", response_model=list[e.Deuda], tags=["deudas"])
def listar_deudas() -> list[dict]:
    return [_deuda_salida(d) for d in _estado().repo.listar_deudas()]


@app.post("/deudas", response_model=e.Deuda, status_code=201, tags=["deudas"])
def crear_deuda(deuda: e.DeudaEntrada) -> dict:
    try:
        return _deuda_salida(_estado().repo.crear_deuda(deuda.model_dump()))
    except LookupError as ex:
        raise HTTPException(404, str(ex)) from ex
    except ValueError as ex:
        raise HTTPException(422, str(ex)) from ex


@app.delete("/deudas/{deuda_id}", status_code=204, tags=["deudas"])
def eliminar_deuda(deuda_id: int) -> None:
    try:
        _estado().repo.eliminar_deuda(deuda_id)
    except LookupError as ex:
        raise HTTPException(404, str(ex)) from ex


@app.get("/deudas/resumen", response_model=e.ResumenDeudas, tags=["deudas"])
def resumen_deudas() -> dict:
    lista = [_deuda_salida(d) for d in _estado().repo.listar_deudas()]
    usura = finanzas()["usura"]
    return {
        "deuda_total": sum(d["saldo"] for d in lista),
        "intereses_mes": sum(d["interes_mes"] for d in lista),
        "cuotas_minimas": sum(d["cuota_minima"] for d in lista if d["saldo"] > 0),
        "usura_ea": usura["tasa_ea"],
        "usura_vigencia": usura["vigencia"],
        "deudas": lista,
    }


@app.post("/plan-pago", response_model=e.RespuestaPlan, tags=["deudas"])
def plan_pago(solicitud: e.SolicitudPlan) -> dict:
    lista = _estado().repo.listar_deudas()
    plan = [calc.DeudaPlan(d["id"], d["nombre"], d["saldo"], d["tasa_ea"], d["cuota_minima"]) for d in lista]
    if not any(d.saldo > 0 for d in plan):
        raise HTTPException(422, "No tienes deudas con saldo. Registra tus tarjetas y créditos primero.")
    try:
        r = calc.comparar(plan, solicitud.pago_mensual)
    except calc.PlanInvalido as ex:
        raise HTTPException(422, str(ex)) from ex
    return {
        "pago_mensual": solicitud.pago_mensual,
        "minimo_requerido": r["minimo_requerido"],
        **{nombre: vars(res) for nombre, res in r["resultados"].items()},
        "diferencia_intereses_bola_vs_avalancha": r["diferencia_intereses_bola_vs_avalancha"],
        "ahorro_avalancha_vs_minimos": r["ahorro_avalancha_vs_minimos"],
    }
