from datetime import date

import pytest

from lukas.finanzas.extractos import ErrorExtracto, leer_extracto, parsear_fecha, parsear_monto


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("45.000", 45000),
        ("-45.000", -45000),
        ("$ -45.000", -45000),
        ("(12.000)", -12000),
        ("45.000-", -45000),
        ("1.234.567,89", 1234568),
        ("1,234.56", 1235),
        ("COP 9.900,00", 9900),
        ("2.500.000", 2500000),
        ("0", 0),
    ],
)
def test_parsear_monto(texto, esperado):
    assert parsear_monto(texto) == esperado


@pytest.mark.parametrize("texto", ["", "abc", "4-5"])
def test_parsear_monto_invalido(texto):
    with pytest.raises(ValueError):
        parsear_monto(texto)


@pytest.mark.parametrize("texto", ["03/11/2026", "2026-11-03", "2026/11/03", "03-11-2026", "20261103"])
def test_parsear_fecha(texto):
    assert parsear_fecha(texto) == date(2026, 11, 3)


def test_leer_extracto_con_punto_y_coma(extracto_csv):
    r = leer_extracto(extracto_csv)
    assert len(r.filas) == 5 and not r.errores
    assert r.columnas == {"fecha": "Fecha", "descripcion": "Descripción", "valor": "Valor"}
    assert r.filas[0].valor == 4_500_000 and r.filas[1].valor == -185_400


def test_leer_extracto_con_debito_y_credito():
    csv = "Fecha,Concepto,Débito,Crédito\n2026-11-02,AVIANCA,540000,\n2026-11-12,PAGO TARJETA,,850000\n"
    r = leer_extracto(csv.encode())
    assert [f.valor for f in r.filas] == [-540000, 850000]


def test_leer_extracto_en_latin1():
    csv = "Fecha;Descripción;Valor\n01/11/2026;DROGUERÍA;-1.000\n"
    r = leer_extracto(csv.encode("latin-1"))
    assert r.filas[0].descripcion == "DROGUERÍA"


def test_reporta_filas_con_errores_sin_detenerse():
    csv = "fecha,descripcion,valor\n2026-11-01,UBER,-10.000\nayer,EXITO,-5.000\n2026-11-03,,-1.000\n"
    r = leer_extracto(csv.encode())
    assert len(r.filas) == 1
    assert len(r.errores) == 2 and r.errores[0].startswith("Línea 3")


def test_falla_si_faltan_columnas():
    with pytest.raises(ErrorExtracto, match="No encontré las columnas"):
        leer_extracto(b"dia,texto\n1,hola\n")


def test_falla_si_esta_vacio():
    with pytest.raises(ErrorExtracto):
        leer_extracto(b"")
