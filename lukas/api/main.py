"""API de Lukas: categorización, cuentas, extractos y movimientos.

Correr:  uvicorn lukas.api.main:app --reload
Docs:    http://localhost:8000/docs
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import date

from fastapi import FastAPI, File, HTTPException, Query, UploadFile

from lukas import __version__
from lukas.api import esquemas as e
from lukas.config import nombres_categorias, sin_categoria
from lukas.finanzas.db import Repositorio
from lukas.finanzas.extractos import ErrorExtracto, leer_extracto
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


@app.post("/cuentas/{cuenta_id}/extractos", response_model=e.RespuestaImportacion, tags=["extractos"])
async def importar_extracto(
    cuenta_id: int,
    archivo: UploadFile = File(..., description="CSV con fecha, descripción y valor"),
    vista_previa: bool = Query(False, description="Solo leer y categorizar, sin guardar"),
) -> e.RespuestaImportacion:
    s = _estado()
    if not s.repo.obtener_cuenta(cuenta_id):
        raise HTTPException(404, f"No existe la cuenta {cuenta_id}")
    try:
        lectura = leer_extracto(await archivo.read())
    except ErrorExtracto as ex:
        raise HTTPException(422, str(ex)) from ex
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
