"""Configuración común de las pruebas: todo corre en carpetas temporales."""

from __future__ import annotations

import os

import pandas as pd
import pytest


@pytest.fixture(autouse=True)
def entorno_aislado(tmp_path, monkeypatch):
    """Cada prueba usa su propia base de datos y su propio MLflow."""
    monkeypatch.setenv("LUKAS_DB_PATH", str(tmp_path / "lukas.db"))
    monkeypatch.setenv("MLFLOW_TRACKING_URI", f"sqlite:///{tmp_path / 'mlflow.db'}")
    monkeypatch.delenv("LUKAS_MODELO_URI", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)


BACKENDS = ["sqlite"] + (["postgres"] if os.getenv("LUKAS_TEST_POSTGRES_URL") else [])


@pytest.fixture(params=BACKENDS)
def repo(request, tmp_path):
    """Repositorio vacío en SQLite y, si se define LUKAS_TEST_POSTGRES_URL, también en PostgreSQL."""
    from lukas.finanzas.db import Repositorio, metadata

    if request.param == "sqlite":
        return Repositorio(tmp_path / "prueba.db")
    url = os.environ["LUKAS_TEST_POSTGRES_URL"]
    r = Repositorio(url)
    metadata.drop_all(r.motor)
    metadata.create_all(r.motor)
    return r


@pytest.fixture(scope="session")
def modelo_muestra(tmp_path_factory):
    """Modelo pequeño entrenado con la muestra del repo y guardado en formato MLflow."""
    import mlflow.sklearn

    from lukas.ml import datos, modelos

    df = datos.preparar(datos.cargar("muestra")[0])
    modelo = modelos.construir("lr_palabras")
    modelo.fit(df["texto"], df["categoria"])
    ruta = tmp_path_factory.mktemp("modelo") / "lr_palabras"
    mlflow.sklearn.save_model(modelo, str(ruta))
    return modelo, str(ruta)


@pytest.fixture
def extracto_csv() -> bytes:
    return (
        "Fecha;Descripción;Valor\n"
        "03/11/2026;PAGO NOMINA ACME SAS;4.500.000,00\n"
        "05/11/2026;COMPRA EN EXITO CALI 4521;-185.400,00\n"
        "07/11/2026;UBER *TRIP;-18.500,00\n"
        "07/11/2026;UBER *TRIP;-18.500,00\n"
        "22/11/2026;GALERIA ALAMEDA PUESTO 23;-42.000,00\n"
    ).encode()


@pytest.fixture
def df_crudo() -> pd.DataFrame:
    filas = []
    for categoria, palabra in [("Groceries", "kroger"), ("Restaurants", "wendys"), ("Income", "payroll")]:
        filas += [{"description": f"[debit] {palabra} store {i}", "category": categoria} for i in range(60)]
    return pd.DataFrame(filas)
