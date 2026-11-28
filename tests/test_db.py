from datetime import date

import pytest

from lukas.finanzas.db import Repositorio


def _fila(dia, descripcion, valor, categoria="Mercado", fuente="regla"):
    return {
        "fecha": date(2026, 11, dia),
        "descripcion": descripcion,
        "valor": valor,
        "categoria": categoria,
        "confianza": 1.0,
        "fuente": fuente,
        "requiere_revision": False,
    }


@pytest.fixture
def repo(tmp_path):
    return Repositorio(tmp_path / "prueba.db")


def test_crear_cuenta_y_saldo(repo):
    c = repo.crear_cuenta("Ahorros", "ahorros", "Bancolombia", 1_000_000)
    repo.importar(c["id"], "x.csv", [_fila(1, "EXITO", -200_000), _fila(2, "NOMINA", 500_000, "Ingresos")])
    assert repo.obtener_cuenta(c["id"])["saldo_actual"] == 1_300_000


def test_tipo_de_cuenta_invalido(repo):
    with pytest.raises(ValueError):
        repo.crear_cuenta("X", "cripto", None, 0)


def test_importar_dos_veces_no_duplica_pero_respeta_movimientos_repetidos(repo):
    c = repo.crear_cuenta("Ahorros", "ahorros", None, 0)
    filas = [_fila(7, "UBER *TRIP", -18_500, "Transporte"), _fila(7, "UBER *TRIP", -18_500, "Transporte")]
    primera = repo.importar(c["id"], "a.csv", filas)
    segunda = repo.importar(c["id"], "a.csv", filas)
    assert primera["filas_nuevas"] == 2
    assert segunda == {"importacion_id": segunda["importacion_id"], "filas_nuevas": 0, "duplicadas": 2}


def test_cuadre_separa_lo_que_tienes_y_lo_que_debes(repo):
    repo.crear_cuenta("Ahorros", "ahorros", None, 3_000_000)
    repo.crear_cuenta("Visa", "tarjeta_credito", None, -5_000_000)
    assert repo.cuadre() == {"tienes": 3_000_000, "debes": -5_000_000, "neto": -2_000_000}


def test_correccion_queda_registrada_como_etiqueta(repo):
    c = repo.crear_cuenta("Ahorros", "ahorros", None, 0)
    repo.importar(c["id"], "a.csv", [_fila(1, "GALERIA ALAMEDA", -42_000, "Restaurantes", "modelo")])
    mov = repo.listar_movimientos()[0]
    corregido = repo.corregir_categoria(mov["id"], "Mercado")
    assert corregido["categoria"] == "Mercado" and corregido["fuente"] == "usuario"
    (correccion,) = repo.listar_correcciones()
    assert correccion["categoria_anterior"] == "Restaurantes" and correccion["fuente_anterior"] == "modelo"


def test_resumen_por_categoria(repo):
    c = repo.crear_cuenta("Ahorros", "ahorros", None, 0)
    repo.importar(c["id"], "a.csv", [_fila(1, "EXITO", -100), _fila(2, "D1", -50), _fila(3, "NOMINA", 900, "Ingresos")])
    resumen = {r["categoria"]: r for r in repo.resumen_por_categoria(mes="2026-11")}
    assert resumen["Mercado"]["salidas"] == 150 and resumen["Ingresos"]["entradas"] == 900


def test_importar_en_cuenta_inexistente(repo):
    with pytest.raises(LookupError):
        repo.importar(99, "a.csv", [])
