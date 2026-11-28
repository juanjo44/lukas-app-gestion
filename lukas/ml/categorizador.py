"""Categorizador híbrido: primero reglas de comercios colombianos, después el modelo."""

from __future__ import annotations

import logging
import os
from dataclasses import asdict, dataclass

from lukas.config import entrenamiento, sin_categoria, tracking_uri
from lukas.reglas import MotorReglas
from lukas.texto import entrada_modelo

log = logging.getLogger(__name__)


@dataclass
class Resultado:
    categoria: str
    confianza: float
    fuente: str  # "regla", "modelo" o "ninguna"
    requiere_revision: bool
    detalle: str | None = None  # patrón de la regla o segunda opción del modelo

    def a_dict(self) -> dict:
        return asdict(self)


@dataclass
class InfoModelo:
    uri: str
    nombre: str | None = None
    version: str | None = None
    run_id: str | None = None
    f1_macro_prueba: float | None = None


def uri_por_defecto() -> str:
    cfg = entrenamiento()["mlflow"]
    return os.getenv("LUKAS_MODELO_URI") or f"models:/{cfg['modelo_registrado']}@{cfg['alias_produccion']}"


def cargar_modelo(uri: str | None = None):
    """Carga el modelo desde MLflow. Devuelve (modelo, InfoModelo)."""
    import mlflow
    import mlflow.sklearn
    from mlflow import MlflowClient

    uri = uri or uri_por_defecto()
    mlflow.set_tracking_uri(tracking_uri())
    modelo = mlflow.sklearn.load_model(uri)
    info = InfoModelo(uri=uri)
    if uri.startswith("models:/") and "@" in uri:
        nombre, alias = uri.removeprefix("models:/").split("@", 1)
        cliente = MlflowClient()
        version = cliente.get_model_version_by_alias(nombre, alias)
        run = cliente.get_run(version.run_id)
        info = InfoModelo(
            uri=uri,
            nombre=nombre,
            version=str(version.version),
            run_id=version.run_id,
            f1_macro_prueba=run.data.metrics.get("test_f1_macro"),
        )
    return modelo, info


class Categorizador:
    def __init__(self, modelo=None, reglas: MotorReglas | None = None, umbral: float | None = None):
        self.modelo = modelo
        self.reglas = reglas or MotorReglas()
        self.umbral = umbral if umbral is not None else entrenamiento()["umbral_confianza"]

    def categorizar(self, descripcion: str, valor: float | int | None = None) -> Resultado:
        return self.categorizar_lote([(descripcion, valor)])[0]

    def categorizar_lote(self, items: list[tuple[str, float | int | None]]) -> list[Resultado]:
        resultados: list[Resultado | None] = [None] * len(items)
        pendientes: list[int] = []
        for i, (descripcion, valor) in enumerate(items):
            regla = self.reglas.buscar(descripcion, valor)
            if regla:
                resultados[i] = Resultado(regla.categoria, 1.0, "regla", False, regla.patron)
            else:
                pendientes.append(i)

        if pendientes and self.modelo is not None:
            textos = [entrada_modelo(*items[i]) for i in pendientes]
            probabilidades = self.modelo.predict_proba(textos)
            clases = list(self.modelo.classes_)
            for i, fila in zip(pendientes, probabilidades, strict=True):
                orden = fila.argsort()[::-1]
                mejor, segunda = orden[0], orden[1]
                confianza = float(fila[mejor])
                resultados[i] = Resultado(
                    categoria=clases[mejor],
                    confianza=round(confianza, 4),
                    fuente="modelo",
                    requiere_revision=confianza < self.umbral,
                    detalle=f"2.ª opción: {clases[segunda]} ({fila[segunda]:.2f})",
                )
        for i in pendientes:
            if resultados[i] is None:
                resultados[i] = Resultado(sin_categoria(), 0.0, "ninguna", True)
        return resultados  # type: ignore[return-value]
