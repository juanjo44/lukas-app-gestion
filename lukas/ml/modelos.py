"""Modelos candidatos del categorizador.

Todos son pipelines de scikit-learn que reciben el texto crudo
("[debit] COMPRA EN EXITO CALI") y devuelven probabilidades por categoría.
"""

from __future__ import annotations

from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

# Solo palabras de 2 o más letras: los números de tienda, referencias y fechas son ruido.
PATRON_PALABRAS = r"(?u)\b[^\W\d_]{2,}\b"


def _palabras(tipo=TfidfVectorizer, **extra):
    return tipo(
        lowercase=True,
        strip_accents="unicode",
        token_pattern=PATRON_PALABRAS,
        ngram_range=(1, 2),
        min_df=2,
        **extra,
    )


def construir(nombre: str, semilla: int = 42) -> Pipeline:
    if nombre == "nb_palabras":
        return Pipeline([("vector", _palabras(CountVectorizer)), ("clasificador", ComplementNB(alpha=0.3))])
    if nombre == "lr_palabras":
        return Pipeline(
            [
                ("vector", _palabras(sublinear_tf=True)),
                ("clasificador", LogisticRegression(C=10, max_iter=2000, random_state=semilla)),
            ]
        )
    if nombre == "lr_caracteres":
        return Pipeline(
            [
                (
                    "vector",
                    TfidfVectorizer(
                        analyzer="char_wb",
                        ngram_range=(2, 5),
                        min_df=3,
                        lowercase=True,
                        strip_accents="unicode",
                        sublinear_tf=True,
                    ),
                ),
                ("clasificador", LogisticRegression(C=10, max_iter=2000, random_state=semilla)),
            ]
        )
    if nombre == "svm_palabras":
        return Pipeline(
            [
                ("vector", _palabras(sublinear_tf=True)),
                (
                    "clasificador",
                    CalibratedClassifierCV(LinearSVC(C=1.0, random_state=semilla), cv=3),
                ),
            ]
        )
    raise ValueError(f"Modelo desconocido: {nombre}")


# Tipos que MLflow (formato skops) necesita marcar como confiables para cargar el modelo.
TIPOS_CONFIABLES = {
    "svm_palabras": [
        "sklearn.calibration._CalibratedClassifier",
        "sklearn.calibration._SigmoidCalibration",
    ],
}


def parametros(modelo: Pipeline) -> dict[str, object]:
    """Hiperparámetros relevantes para registrar en MLflow."""
    claves = (
        "vector__analyzer",
        "vector__ngram_range",
        "vector__min_df",
        "vector__sublinear_tf",
        "clasificador__C",
        "clasificador__alpha",
        "clasificador__max_iter",
    )
    todos = modelo.get_params()
    return {k.replace("__", "."): todos[k] for k in claves if k in todos}
