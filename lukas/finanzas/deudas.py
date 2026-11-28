"""Cálculos de deudas y plan para salir de ellas (Sprint 2).

Convenciones:
- Tasas en porcentaje efectivo anual (E.A.), como las publica la Superfinanciera.
- La tasa mensual equivalente es (1 + E.A.)^(1/12) − 1 (mes vencido).
- Simplificación: la cuota mínima de cada deuda es fija y el interés se cobra sobre el saldo
  al inicio de cada mes. Las tarjetas reales calculan intereses por compra y por día; el plan
  es una estimación para comparar estrategias, no una liquidación del banco.

Estrategias con el mismo pago mensual total:
- avalancha: el dinero extra va a la deuda con mayor tasa (paga menos intereses).
- bola de nieve: el extra va a la deuda con menor saldo (cierra deudas antes).
- solo mínimos: cada deuda recibe su cuota mínima y nada más (punto de comparación).
Cuando una deuda se salda, su cuota se suma al extra de las siguientes (salvo en "solo mínimos").
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from lukas.config import finanzas

ESTRATEGIAS = ("avalancha", "bola_de_nieve", "solo_minimos")


class PlanInvalido(ValueError):
    """El pago mensual no alcanza o los datos no permiten calcular un plan."""


def tasa_mensual(tasa_ea: float) -> float:
    return (1 + tasa_ea / 100) ** (1 / 12) - 1


def interes_mes(saldo: float, tasa_ea: float) -> float:
    return saldo * tasa_mensual(tasa_ea)


def supera_usura(tasa_ea: float) -> bool:
    return tasa_ea > finanzas()["usura"]["tasa_ea"]


def sumar_meses(inicio: date, meses: int) -> date:
    total = inicio.year * 12 + (inicio.month - 1) + meses
    return date(total // 12, total % 12 + 1, 1)


@dataclass
class DeudaPlan:
    id: int
    nombre: str
    saldo: float
    tasa_ea: float
    cuota_minima: float


@dataclass
class ResultadoPlan:
    estrategia: str
    alcanza: bool
    meses: int
    mes_libre: str | None  # "AAAA-MM" del último pago
    intereses_totales: int
    total_pagado: int
    orden: list[dict] = field(default_factory=list)  # [{"deuda", "id", "mes", "mes_calendario"}]
    saldo_por_mes: list[int] = field(default_factory=list)  # saldo total al final de cada mes


def _siguiente_objetivo(activas: list[DeudaPlan], estrategia: str) -> DeudaPlan:
    if estrategia == "avalancha":
        return max(activas, key=lambda d: (d.tasa_ea, -d.saldo))
    return min(activas, key=lambda d: (d.saldo, -d.tasa_ea))


def simular(
    deudas: list[DeudaPlan],
    pago_mensual: float,
    estrategia: str,
    inicio: date | None = None,
    max_meses: int | None = None,
) -> ResultadoPlan:
    if estrategia not in ESTRATEGIAS:
        raise PlanInvalido(f"Estrategia desconocida: {estrategia}")
    inicio = inicio or sumar_meses(date.today().replace(day=1), 1)
    max_meses = max_meses or finanzas()["plan_pago"]["max_meses"]
    saldos = [
        DeudaPlan(d.id, d.nombre, float(d.saldo), d.tasa_ea, float(d.cuota_minima)) for d in deudas if d.saldo > 0
    ]
    if not saldos:
        return ResultadoPlan(estrategia, True, 0, None, 0, 0)
    minimos = sum(d.cuota_minima for d in saldos)
    if estrategia != "solo_minimos" and pago_mensual < minimos:
        raise PlanInvalido(f"El pago mensual no alcanza para las cuotas mínimas ({round(minimos):,} pesos)")

    intereses = pagado = 0.0
    orden: list[dict] = []
    saldo_por_mes: list[int] = []
    mes = 0
    while any(d.saldo > 0.5 for d in saldos) and mes < max_meses:
        mes += 1
        activas = [d for d in saldos if d.saldo > 0.5]
        for d in activas:
            i = interes_mes(d.saldo, d.tasa_ea)
            d.saldo += i
            intereses += i
        disponible = pago_mensual if estrategia != "solo_minimos" else float("inf")
        for d in activas:
            pago = min(d.cuota_minima, d.saldo, disponible)
            d.saldo -= pago
            disponible -= pago
            pagado += pago
        if estrategia != "solo_minimos":
            while disponible > 0.5:
                pendientes = [d for d in saldos if d.saldo > 0.5]
                if not pendientes:
                    break
                objetivo = _siguiente_objetivo(pendientes, estrategia)
                pago = min(disponible, objetivo.saldo)
                objetivo.saldo -= pago
                disponible -= pago
                pagado += pago
        for d in activas:
            if d.saldo <= 0.5:
                d.saldo = 0.0
                orden.append(
                    {
                        "deuda": d.nombre,
                        "id": d.id,
                        "mes": mes,
                        "mes_calendario": sumar_meses(inicio, mes - 1).isoformat()[:7],
                    }
                )
        saldo_por_mes.append(round(sum(d.saldo for d in saldos)))

    alcanza = all(d.saldo <= 0.5 for d in saldos)
    return ResultadoPlan(
        estrategia=estrategia,
        alcanza=alcanza,
        meses=mes,
        mes_libre=sumar_meses(inicio, mes - 1).isoformat()[:7] if alcanza else None,
        intereses_totales=round(intereses),
        total_pagado=round(pagado),
        orden=orden,
        saldo_por_mes=saldo_por_mes,
    )


def comparar(deudas: list[DeudaPlan], pago_mensual: float, inicio: date | None = None) -> dict:
    """Avalancha y bola de nieve con el mismo pago mensual, frente a pagar solo los mínimos."""
    resultados = {e: simular(deudas, pago_mensual, e, inicio) for e in ESTRATEGIAS}
    av, bn, mi = resultados["avalancha"], resultados["bola_de_nieve"], resultados["solo_minimos"]
    return {
        "resultados": resultados,
        "minimo_requerido": round(sum(d.cuota_minima for d in deudas if d.saldo > 0)),
        "diferencia_intereses_bola_vs_avalancha": bn.intereses_totales - av.intereses_totales,
        "ahorro_avalancha_vs_minimos": (mi.intereses_totales - av.intereses_totales) if mi.alcanza else None,
        "primera_deuda_saldada": {
            "avalancha": av.orden[0]["mes"] if av.orden else None,
            "bola_de_nieve": bn.orden[0]["mes"] if bn.orden else None,
        },
    }
