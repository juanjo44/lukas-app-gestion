"""Contratos de entrada y salida de la API."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

TipoCuenta = Literal["ahorros", "corriente", "tarjeta_credito", "billetera", "efectivo", "inversion"]
TipoDeuda = Literal["tarjeta_credito", "libre_inversion", "vehiculo", "vivienda", "libranza", "educativo", "otro"]
Estrategia = Literal["avalancha", "bola_de_nieve", "solo_minimos"]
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
    tienes: int = Field(description="Cuentas, billeteras y efectivo")
    inversiones: int
    debes_tarjetas: int = Field(description="Saldo de las cuentas de tarjeta de crédito (negativo)")
    debes_creditos: int = Field(description="Deudas registradas sin cuenta vinculada (negativo)")
    debes: int
    neto: int = Field(description="Patrimonio: tienes + inversiones + debes")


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


class DeudaEntrada(BaseModel):
    nombre: str = Field(min_length=1, max_length=80, examples=["Visa Oro"])
    tipo: TipoDeuda
    entidad: str | None = Field(default=None, max_length=80)
    cuenta_id: int | None = Field(default=None, description="Tarjeta registrada como cuenta: el saldo sale de ella")
    saldo: int = Field(default=0, ge=0, description="Pesos que debes hoy (si no hay cuenta vinculada)")
    tasa_ea: float = Field(gt=0, le=200, description="Tasa efectiva anual en porcentaje, p. ej. 27.5")
    cuota_minima: int = Field(gt=0, description="Pago mínimo o cuota mensual en pesos")
    plazo_meses: int | None = Field(default=None, ge=1, le=600)
    dia_corte: int | None = Field(default=None, ge=1, le=31)
    dia_pago: int | None = Field(default=None, ge=1, le=31)


class Deuda(BaseModel):
    id: int
    nombre: str
    tipo: TipoDeuda
    entidad: str | None
    cuenta_id: int | None
    saldo: int
    tasa_ea: float
    tasa_mensual: float
    interes_mes: int
    cuota_minima: int
    plazo_meses: int | None
    dia_corte: int | None
    dia_pago: int | None
    supera_usura: bool


class ResumenDeudas(BaseModel):
    deuda_total: int
    intereses_mes: int
    cuotas_minimas: int
    usura_ea: float
    usura_vigencia: str
    deudas: list[Deuda]


class SolicitudPlan(BaseModel):
    pago_mensual: int = Field(gt=0, description="Lo que puedes pagar cada mes entre todas las deudas")


class PasoPlan(BaseModel):
    deuda: str
    id: int
    mes: int
    mes_calendario: str


class ResultadoEstrategia(BaseModel):
    estrategia: Estrategia
    alcanza: bool
    meses: int
    mes_libre: str | None
    intereses_totales: int
    total_pagado: int
    orden: list[PasoPlan]
    saldo_por_mes: list[int]


class RespuestaPlan(BaseModel):
    pago_mensual: int
    minimo_requerido: int
    avalancha: ResultadoEstrategia
    bola_de_nieve: ResultadoEstrategia
    solo_minimos: ResultadoEstrategia
    diferencia_intereses_bola_vs_avalancha: int
    ahorro_avalancha_vs_minimos: int | None
    aviso: str = "Lukas informa y calcula; no es asesoría financiera. Las cifras son estimaciones."
