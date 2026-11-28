import json

import mlflow
import pytest

from lukas.config import RAIZ
from lukas.llm import evaluacion
from lukas.llm.comparar import cargar_conjunto, comparar
from lukas.llm.extraccion import extraer_pdf, interpretar
from lukas.llm.ollama import ClienteOllama, ErrorOllama
from lukas.llm.pdf import ErrorPDF, leer_pdf
from tests.ollama_falso import OllamaFalso

CARPETA = RAIZ / "data" / "evaluacion" / "extractos_pdf"


def _pdf(codigo: str) -> bytes:
    return (CARPETA / f"extracto_{codigo}.pdf").read_bytes()


def _verdad(codigo: str) -> list[dict]:
    return json.loads((CARPETA / f"extracto_{codigo}.json").read_text(encoding="utf-8"))["movimientos"]


@pytest.fixture(scope="module")
def ollama():
    with OllamaFalso() as url:
        yield url


# Lectura del PDF ----------------------------------------------------------------


def test_conjunto_de_prueba_completo():
    conjunto = cargar_conjunto()
    assert len(conjunto) == 9
    assert {v["plantilla"] for _, v in conjunto} == {"A-ahorros", "B-corriente", "C-tarjeta"}


def test_leer_pdf_por_paginas_y_encabezado():
    doc = leer_pdf(_pdf("C-03"))
    assert len(doc.paginas) == 2
    assert "Extracto N.º C-03" in doc.encabezado and "Fecha de corte" in doc.encabezado


def test_leer_pdf_rechaza_lo_que_no_es_pdf():
    with pytest.raises(ErrorPDF):
        leer_pdf(b"fecha,descripcion,valor\n")


# Interpretación de la respuesta del modelo --------------------------------------


@pytest.mark.parametrize(
    "texto",
    [
        '{"movimientos": [{"fecha": "2026-10-05", "descripcion": "EXITO", "valor": -1000}]}',
        '```json\n{"movimientos": [{"fecha": "2026-10-05", "descripcion": "EXITO", "valor": -1000}]}\n```',
        'Aquí está: {"movimientos": [{"fecha": "05/10/2026", "descripcion": "EXITO", "valor": "-1.000,00"}]} listo',
    ],
)
def test_interpretar_respuestas_tolerantes(texto):
    m = interpretar(texto).movimientos[0]
    assert (m.fecha.isoformat(), m.descripcion, m.valor) == ("2026-10-05", "EXITO", -1000)


def test_interpretar_rechaza_respuestas_sin_json():
    with pytest.raises(ValueError):
        interpretar("no hay movimientos")


# Métricas ---------------------------------------------------------------------


def test_evaluar_documento_perfecto_y_con_errores():
    verdad = [
        {"fecha": "2026-10-01", "descripcion": "EXITO CALI", "valor": -1000},
        {"fecha": "2026-10-02", "descripcion": "NOMINA", "valor": 5000},
    ]
    assert evaluacion.evaluar_documento(verdad, verdad)["f1"] == 1.0
    con_signo_malo = [verdad[0] | {"valor": 1000}, verdad[1]]
    m = evaluacion.evaluar_documento(con_signo_malo, verdad)
    assert m["signo_correcto"] == 0.5 and m["f1"] == 0.5 and m["cuadra"] == 0.0
    con_saldo_de_mas = verdad + [{"fecha": "2026-10-31", "descripcion": "SALDO FINAL", "valor": 99}]
    assert evaluacion.evaluar_documento(con_saldo_de_mas, verdad)["precision"] == pytest.approx(2 / 3)


# Extracción contra el Ollama simulado -------------------------------------------


@pytest.mark.parametrize("codigo", ["A-03", "B-02", "C-03"])
def test_extraccion_perfecta_en_todas_las_plantillas(ollama, codigo):
    r = extraer_pdf(_pdf(codigo), "perfecto:1b", ClienteOllama(ollama))
    predichos = [{"fecha": f.fecha.isoformat(), "descripcion": f.descripcion, "valor": f.valor} for f in r.filas]
    assert evaluacion.evaluar_documento(predichos, _verdad(codigo))["f1"] == 1.0
    assert r.tasa_json_valido == 1.0 and r.tokens_salida > 0


def test_reintento_cuando_la_respuesta_no_es_json(ollama):
    r = extraer_pdf(_pdf("A-01"), "roto:1b", ClienteOllama(ollama))
    assert r.reintentos == 1 and r.json_valido_primer_intento == 0 and len(r.filas) == 10


def test_think_se_quita_si_el_modelo_no_lo_soporta(ollama):
    r = extraer_pdf(_pdf("B-01"), "perfecto:1b", ClienteOllama(ollama), think=False)
    assert len(r.filas) == 10


def test_errores_claros_de_ollama(ollama):
    with pytest.raises(ErrorOllama, match="ollama pull"):
        ClienteOllama(ollama).chat("no-existe:7b", [{"role": "user", "content": "hola"}])
    with pytest.raises(ErrorOllama, match="No pude conectarme"):
        ClienteOllama("http://127.0.0.1:9").version()


def test_comparacion_registra_runs_y_trazas_en_mlflow(ollama):
    modelos = [{"nombre": m, "think": None} for m in ("perfecto:1b", "ruidoso:1b", "roto:1b")]
    tabla = comparar(modelos, limite=None, url=ollama)
    f1 = dict(zip(tabla["modelo"], tabla["f1"], strict=True))
    assert f1["perfecto:1b"] == 1.0 and f1["roto:1b"] == 1.0
    assert f1["ruidoso:1b"] < 0.9
    assert tabla.iloc[0]["modelo"] in ("perfecto:1b", "roto:1b")

    experimento = mlflow.get_experiment_by_name("lukas-extraccion-llm")
    runs = mlflow.search_runs([experimento.experiment_id])
    assert len(runs) == 4  # comparación + 3 modelos
    trazas = mlflow.search_traces(locations=[experimento.experiment_id])
    assert len(trazas) >= 27  # al menos una traza por extracto y modelo


# PDF desde la API ---------------------------------------------------------------


def test_api_importa_pdf_con_el_modelo_local(ollama, monkeypatch):
    from fastapi.testclient import TestClient

    from lukas.api.main import app

    monkeypatch.setenv("LUKAS_OLLAMA_URL", ollama)
    monkeypatch.setenv("LUKAS_LLM_MODELO", "perfecto:1b")
    with TestClient(app) as cliente:
        cuenta = cliente.post("/cuentas", json={"nombre": "Visa", "tipo": "tarjeta_credito", "saldo_inicial": 0}).json()
        archivo = {"archivo": ("extracto_C-01.pdf", _pdf("C-01"), "application/pdf")}
        vista = cliente.post(f"/cuentas/{cuenta['id']}/extractos", params={"vista_previa": True}, files=archivo)
        assert vista.status_code == 200
        datos = vista.json()
        assert datos["filas_leidas"] == 10 and datos["columnas"] == {"lector": "PDF leído con perfecto:1b"}
        assert {m["categoria"] for m in datos["movimientos"]} - {"Sin categoría"}  # se categorizan
        guardado = cliente.post(f"/cuentas/{cuenta['id']}/extractos", files=archivo).json()
        assert guardado["filas_nuevas"] == 10
        pago = next(m for m in cliente.get("/movimientos").json() if m["descripcion"] == "PAGO RECIBIDO GRACIAS")
        assert pago["valor"] == 850_000


def test_api_pdf_sin_ollama_responde_503(monkeypatch):
    from fastapi.testclient import TestClient

    from lukas.api.main import app

    monkeypatch.setenv("LUKAS_OLLAMA_URL", "http://127.0.0.1:9")
    with TestClient(app) as cliente:
        cuenta = cliente.post("/cuentas", json={"nombre": "A", "tipo": "ahorros", "saldo_inicial": 0}).json()
        r = cliente.post(
            f"/cuentas/{cuenta['id']}/extractos",
            files={"archivo": ("a.pdf", _pdf("A-01"), "application/pdf")},
        )
        assert r.status_code == 503 and "Ollama" in r.json()["detail"]
