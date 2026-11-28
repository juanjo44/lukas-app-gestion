import math
from datetime import date

import pytest
from fastapi.testclient import TestClient

from lukas.finanzas import deudas as calc

INICIO = date(2026, 12, 1)


def _deudas():
    return [
        calc.DeudaPlan(1, "Visa", 4_000_000, 28.0, 200_000),
        calc.DeudaPlan(2, "Libre inversión", 6_000_000, 18.0, 250_000),
        calc.DeudaPlan(3, "Tarjeta tienda", 600_000, 24.0, 50_000),
    ]


# Cálculos ---------------------------------------------------------------------


def test_tasa_mensual_equivalente():
    assert calc.tasa_mensual(28.34) == pytest.approx(0.02101, abs=1e-5)
    assert (1 + calc.tasa_mensual(12)) ** 12 == pytest.approx(1.12)


def test_una_deuda_coincide_con_la_formula_de_amortizacion():
    saldo, tasa_ea, cuota = 5_000_000, 24.0, 300_000
    r = calc.tasa_mensual(tasa_ea)
    meses_formula = math.ceil(-math.log(1 - r * saldo / cuota) / math.log(1 + r))
    res = calc.simular([calc.DeudaPlan(1, "X", saldo, tasa_ea, cuota)], cuota, "avalancha", INICIO)
    assert res.alcanza and res.meses == meses_formula
    assert res.total_pagado == pytest.approx(saldo + res.intereses_totales, abs=2)


def test_avalancha_paga_menos_intereses_y_bola_de_nieve_cierra_antes():
    r = calc.comparar(_deudas(), 700_000, INICIO)
    av, bn = r["resultados"]["avalancha"], r["resultados"]["bola_de_nieve"]
    assert av.intereses_totales <= bn.intereses_totales
    assert bn.orden[0]["deuda"] == "Tarjeta tienda"  # menor saldo primero
    assert av.orden[-1]["deuda"] != "Visa"  # la de mayor tasa no queda de última en avalancha
    assert r["diferencia_intereses_bola_vs_avalancha"] >= 0
    assert r["ahorro_avalancha_vs_minimos"] > 0


def test_pagar_mas_termina_antes():
    pocos = calc.simular(_deudas(), 600_000, "avalancha", INICIO)
    mas = calc.simular(_deudas(), 1_200_000, "avalancha", INICIO)
    assert mas.meses < pocos.meses and mas.intereses_totales < pocos.intereses_totales


def test_mes_libre_y_orden_con_fechas_de_calendario():
    res = calc.simular([calc.DeudaPlan(1, "X", 100_000, 12.0, 60_000)], 60_000, "avalancha", INICIO)
    assert res.meses == 2 and res.mes_libre == "2027-01"
    assert res.orden == [{"deuda": "X", "id": 1, "mes": 2, "mes_calendario": "2027-01"}]
    assert res.saldo_por_mes[-1] == 0


def test_pago_insuficiente():
    with pytest.raises(calc.PlanInvalido, match="no alcanza"):
        calc.simular(_deudas(), 300_000, "avalancha", INICIO)


def test_solo_minimos_que_no_cubren_intereses_nunca_termina():
    res = calc.simular([calc.DeudaPlan(1, "X", 10_000_000, 28.0, 100_000)], 0, "solo_minimos", INICIO, max_meses=120)
    assert not res.alcanza and res.mes_libre is None and res.meses == 120


def test_sin_deudas_y_estrategia_invalida():
    assert calc.simular([], 100, "avalancha", INICIO).meses == 0
    with pytest.raises(calc.PlanInvalido):
        calc.simular(_deudas(), 1_000_000, "aleatoria", INICIO)


def test_usura_configurada():
    assert calc.supera_usura(35.0) and not calc.supera_usura(20.0)


def test_sumar_meses_cruza_el_anio():
    assert calc.sumar_meses(date(2026, 11, 1), 3) == date(2027, 2, 1)


# API --------------------------------------------------------------------------


@pytest.fixture
def cliente(monkeypatch, tmp_path):
    monkeypatch.setenv("LUKAS_MODELO_URI", str(tmp_path / "sin-modelo"))
    from lukas.api.main import app

    with TestClient(app) as c:
        yield c


def test_api_deudas_resumen_y_plan(cliente):
    visa = cliente.post("/cuentas", json={"nombre": "Visa", "tipo": "tarjeta_credito", "saldo_inicial": -4_000_000})
    r = cliente.post(
        "/deudas",
        json={
            "nombre": "Visa",
            "tipo": "tarjeta_credito",
            "cuenta_id": visa.json()["id"],
            "tasa_ea": 28.0,
            "cuota_minima": 200_000,
            "dia_corte": 15,
            "dia_pago": 30,
        },
    )
    assert r.status_code == 201 and r.json()["saldo"] == 4_000_000 and r.json()["interes_mes"] > 0
    cliente.post(
        "/deudas",
        json={
            "nombre": "Libre",
            "tipo": "libre_inversion",
            "saldo": 6_000_000,
            "tasa_ea": 18.0,
            "cuota_minima": 250_000,
        },
    )
    caro = cliente.post(
        "/deudas",
        json={"nombre": "Gota a gota", "tipo": "otro", "saldo": 500_000, "tasa_ea": 60, "cuota_minima": 50_000},
    ).json()
    assert caro["supera_usura"] is True

    resumen = cliente.get("/deudas/resumen").json()
    assert resumen["deuda_total"] == 10_500_000 and resumen["cuotas_minimas"] == 500_000
    assert resumen["usura_ea"] == 28.34

    plan = cliente.post("/plan-pago", json={"pago_mensual": 900_000})
    assert plan.status_code == 200
    p = plan.json()
    assert p["avalancha"]["alcanza"] and p["bola_de_nieve"]["alcanza"]
    assert p["avalancha"]["intereses_totales"] <= p["bola_de_nieve"]["intereses_totales"]
    assert p["avalancha"]["orden"][0]["deuda"] == "Gota a gota"  # mayor tasa primero
    assert "no es asesoría" in p["aviso"]

    assert cliente.post("/plan-pago", json={"pago_mensual": 100_000}).status_code == 422

    cuadre = cliente.get("/cuadre").json()
    assert cuadre["debes_tarjetas"] == -4_000_000 and cuadre["debes_creditos"] == -6_500_000

    assert cliente.delete(f"/deudas/{caro['id']}").status_code == 204
    assert cliente.delete(f"/deudas/{caro['id']}").status_code == 404


def test_api_plan_sin_deudas_y_validaciones(cliente):
    assert cliente.post("/plan-pago", json={"pago_mensual": 500_000}).status_code == 422
    sin_tasa = {"nombre": "X", "tipo": "otro", "saldo": 1000, "tasa_ea": 0, "cuota_minima": 100}
    assert cliente.post("/deudas", json=sin_tasa).status_code == 422
    con_cuenta_inexistente = sin_tasa | {"tasa_ea": 10, "cuenta_id": 999}
    assert cliente.post("/deudas", json=con_cuenta_inexistente).status_code == 404
