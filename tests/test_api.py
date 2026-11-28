import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def cliente(modelo_muestra, monkeypatch):
    _, ruta_modelo = modelo_muestra
    monkeypatch.setenv("LUKAS_MODELO_URI", ruta_modelo)
    from lukas.api.main import app

    with TestClient(app) as c:
        yield c


@pytest.fixture
def cliente_sin_modelo(monkeypatch, tmp_path):
    monkeypatch.setenv("LUKAS_MODELO_URI", str(tmp_path / "no-existe"))
    from lukas.api.main import app

    with TestClient(app) as c:
        yield c


def _crear_cuenta(cliente, **extra):
    datos = {"nombre": "Ahorros", "tipo": "ahorros", "entidad": "Bancolombia", "saldo_inicial": 1_000_000} | extra
    r = cliente.post("/cuentas", json=datos)
    assert r.status_code == 201
    return r.json()


def test_salud_y_modelo(cliente):
    assert cliente.get("/salud").json()["modelo_cargado"] is True
    info = cliente.get("/modelo").json()
    assert info["cargado"] and info["reglas"] > 200


def test_api_funciona_solo_con_reglas_si_no_hay_modelo(cliente_sin_modelo):
    info = cliente_sin_modelo.get("/modelo").json()
    assert info["cargado"] is False and info["error"]
    r = cliente_sin_modelo.post("/categorizar", json={"movimientos": [{"descripcion": "EXITO", "valor": -1}]})
    assert r.json()["resultados"][0]["categoria"] == "Mercado"


def test_categorizar(cliente):
    r = cliente.post(
        "/categorizar",
        json={
            "movimientos": [
                {"descripcion": "COMPRA EN EXITO CALI", "valor": -185400},
                {"descripcion": "SHELL OIL 57444", "valor": -50000},
            ]
        },
    )
    assert r.status_code == 200
    a, b = r.json()["resultados"]
    assert a["fuente"] == "regla" and a["categoria"] == "Mercado"
    assert b["fuente"] == "modelo"


def test_categorizar_valida_la_entrada(cliente):
    assert cliente.post("/categorizar", json={"movimientos": []}).status_code == 422
    assert cliente.post("/categorizar", json={"movimientos": [{"descripcion": ""}]}).status_code == 422


def test_flujo_completo_de_importacion(cliente, extracto_csv):
    cuenta = _crear_cuenta(cliente)
    archivo = {"archivo": ("extracto.csv", extracto_csv, "text/csv")}

    vista = cliente.post(f"/cuentas/{cuenta['id']}/extractos", params={"vista_previa": True}, files=archivo)
    assert vista.status_code == 200 and vista.json()["filas_leidas"] == 5
    assert cliente.get("/movimientos").json() == []  # la vista previa no guarda

    guardado = cliente.post(f"/cuentas/{cuenta['id']}/extractos", files=archivo).json()
    assert guardado["filas_nuevas"] == 5 and guardado["duplicadas"] == 0
    otra_vez = cliente.post(f"/cuentas/{cuenta['id']}/extractos", files=archivo).json()
    assert otra_vez["filas_nuevas"] == 0 and otra_vez["duplicadas"] == 5

    saldo = cliente.get("/cuentas").json()[0]["saldo_actual"]
    assert saldo == 1_000_000 + 4_500_000 - 185_400 - 2 * 18_500 - 42_000

    galeria = next(m for m in cliente.get("/movimientos").json() if m["descripcion"].startswith("GALERIA"))
    corregido = cliente.patch(f"/movimientos/{galeria['id']}", json={"categoria": "Mercado"}).json()
    assert corregido["categoria"] == "Mercado" and corregido["fuente"] == "usuario"
    assert cliente.get("/monitoreo").json()["correcciones"] == 1

    resumen = {r["categoria"]: r for r in cliente.get("/resumen", params={"mes": "2026-11"}).json()}
    assert resumen["Mercado"]["salidas"] == 185_400 + 42_000


def test_errores_de_importacion(cliente):
    cuenta = _crear_cuenta(cliente)
    malo = {"archivo": ("x.csv", b"dia,texto\n1,hola\n", "text/csv")}
    assert cliente.post(f"/cuentas/{cuenta['id']}/extractos", files=malo).status_code == 422
    bueno = {"archivo": ("x.csv", b"fecha,descripcion,valor\n2026-11-01,EXITO,-1\n", "text/csv")}
    assert cliente.post("/cuentas/999/extractos", files=bueno).status_code == 404


def test_correccion_con_categoria_invalida(cliente):
    assert cliente.patch("/movimientos/1", json={"categoria": "Criptomonedas"}).status_code == 422
    assert cliente.patch("/movimientos/999", json={"categoria": "Mercado"}).status_code == 404


def test_cuadre_con_tarjeta(cliente):
    _crear_cuenta(cliente, saldo_inicial=3_000_000)
    _crear_cuenta(cliente, nombre="Visa", tipo="tarjeta_credito", saldo_inicial=-5_000_000)
    cuadre = cliente.get("/cuadre").json()
    assert (cuadre["tienes"], cuadre["debes"], cuadre["neto"]) == (3_000_000, -5_000_000, -2_000_000)
