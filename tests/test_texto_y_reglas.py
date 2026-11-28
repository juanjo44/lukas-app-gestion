import pandas as pd
import pytest

from lukas.config import nombres_categorias, ruta
from lukas.reglas import MotorReglas
from lukas.texto import entrada_modelo, normalizar


@pytest.fixture(scope="module")
def reglas():
    return MotorReglas()


def test_normalizar_quita_tildes_signos_y_mayusculas():
    assert normalizar("Compra en ÉXITO #45 - Cali") == "compra en exito 45 cali"
    assert normalizar("APPLE.COM/BILL") == "apple com bill"
    assert normalizar("") == ""


def test_entrada_modelo_usa_el_signo_del_valor():
    assert entrada_modelo("NOMINA", 100) == "[credit] NOMINA"
    assert entrada_modelo("EXITO", -100) == "[debit] EXITO"
    assert entrada_modelo("EXITO", None) == "[debit] EXITO"


@pytest.mark.parametrize(
    ("descripcion", "valor", "esperada"),
    [
        ("COMPRA EN EXITO CALI 4521", -185400, "Mercado"),
        ("UBER *EATS", -32900, "Restaurantes"),
        ("UBER *TRIP", -18500, "Transporte"),
        ("AMAZON PRIME", -21900, "Suscripciones"),
        ("AMAZON MKTPLACE PMTS", -120000, "Compras"),
        ("IMPTO GOBIERNO 4X1000", -3200, "Comisiones e intereses"),
        ("COMISION RETIRO OTRA RED", -7500, "Comisiones e intereses"),
        ("PAGO TARJETA CREDITO VISA", -850000, "Pago de deudas"),
        ("ABONO INTERESES AHORROS", 1250, "Ingresos"),
        ("PAGO PSE EMCALI EICE ESP", -186000, "Servicios"),
    ],
)
def test_reglas_comercios_conocidos(reglas, descripcion, valor, esperada):
    assert reglas.buscar(descripcion, valor).categoria == esperada


def test_reglas_respetan_palabras_completas(reglas):
    # "ara" (Tiendas Ara) no debe coincidir dentro de "para"
    assert reglas.buscar("PAGO PARA PROVEEDOR XYZ", -1000) is None


def test_reglas_respetan_el_signo(reglas):
    assert reglas.buscar("PAGO NOMINA ACME", 4_500_000).categoria == "Ingresos"
    assert reglas.buscar("PAGO NOMINA ACME", -4_500_000) is None


def test_todas_las_categorias_de_las_reglas_existen(reglas):
    assert {r.categoria for r in reglas.reglas} <= set(nombres_categorias())


def test_reglas_no_se_equivocan_en_el_conjunto_colombiano(reglas):
    co = pd.read_csv(ruta("data/evaluacion/conjunto_co.csv"))
    aciertos, cubiertas = 0, 0
    for d, v, c in zip(co["descripcion"], co["valor"], co["categoria"], strict=True):
        regla = reglas.buscar(d, v)
        if regla:
            cubiertas += 1
            aciertos += regla.categoria == c
    assert cubiertas / len(co) >= 0.65
    assert aciertos == cubiertas
