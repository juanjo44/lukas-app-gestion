"""Contratos de entrada y salida de la API."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

TipoCuenta = Literal["ahorros", "corriente", "tarjeta_credito", "billetera", "efectivo"]
Fuente = Literal["regla", "modelo", "usuario", "ninguna"]


class MovimientoEntrada(BaseModel):
    descripcion: str = Field(min_length=1, max_length=300, examples=["COMPRA EN EXITO CALI 4521"])
    valor: int | None = Field(default=None, description="Pesos. Negativo = sale plata", examples=[-185400])


class SolicitudCategorizar(BaseModel):
    movimientos: list[MovimientoEntrada] = Field(min_length=1, max_length=1000)


class ResultadoCategoria(BaseModel):
    descripcion: str
    valor: int | None
    categoria: str
    confianza: float
    fuente: Fuente
    requiere_revision: bool
    detalle: str | None = None


class RespuestaCategorizar(BaseModel):
    resultados: list[ResultadoCategoria]
    modelo_version: str | None


class CuentaEntrada(BaseModel):
    nombre: str = Field(min_length=1, max_length=80, examples=["Ahorros Bancolombia"])
    tipo: TipoCuenta
    entidad: str | None = Field(default=None, max_length=80, examples=["Bancolombia"])
    saldo_inicial: int = Field(default=0, description="Pesos. En tarjetas, la deuda va en negativo")


class Cuenta(BaseModel):
    id: int
    nombre: str
    tipo: TipoCuenta
    entidad: str | None
    saldo_inicial: int
    saldo_actual: int
    movimientos: int
    creada_en: str


class Cuadre(BaseModel):
    tienes: int
    debes: int
    neto: int


class MovimientoImportado(BaseModel):
    linea: int
    fecha: date
    descripcion: str
    valor: int
    categoria: str
    confianza: float
    fuente: Fuente
    requiere_revision: bool
    detalle: str | None = None


class RespuestaImportacion(BaseModel):
    vista_previa: bool
    columnas: dict[str, str]
    filas_leidas: int
    errores: list[str]
    movimientos: list[MovimientoImportado]
    filas_nuevas: int = 0
    duplicadas: int = 0
    importacion_id: int | None = None


class Movimiento(BaseModel):
    id: int
    cuenta_id: int
    cuenta: str
    fecha: date
    descripcion: str
    valor: int
    categoria: str
    confianza: float
    fuente: Fuente
    requiere_revision: bool


class CorreccionEntrada(BaseModel):
    categoria: str


class ResumenCategoria(BaseModel):
    categoria: str
    movimientos: int
    salidas: int
    entradas: int


class InfoModeloSalida(BaseModel):
    cargado: bool
    uri: str | None = None
    nombre: str | None = None
    version: str | None = None
    run_id: str | None = None
    f1_macro_prueba: float | None = None
    reglas: int
    reglas_version: str
    umbral_confianza: float
    error: str | None = None
