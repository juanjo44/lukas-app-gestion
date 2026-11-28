"""Métricas, puerta de calidad y gráficos de evaluación."""

from __future__ import annotations

import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from sklearn.metrics import (  # noqa: E402
    ConfusionMatrixDisplay,
    accuracy_score,
    classification_report,
    f1_score,
    precision_score,
    recall_score,
)


def metricas(y_real, y_pred) -> dict[str, float]:
    return {
        "accuracy": float(accuracy_score(y_real, y_pred)),
        "f1_macro": float(f1_score(y_real, y_pred, average="macro", zero_division=0)),
        "f1_ponderado": float(f1_score(y_real, y_pred, average="weighted", zero_division=0)),
        "precision_macro": float(precision_score(y_real, y_pred, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(y_real, y_pred, average="macro", zero_division=0)),
    }


def reporte(y_real, y_pred) -> str:
    return classification_report(y_real, y_pred, digits=3, zero_division=0)


def latencia_p95_ms(modelo, textos: list[str], lote: int = 100, repeticiones: int = 30) -> float:
    """Percentil 95 del tiempo de predecir un lote de descripciones."""
    muestra = (textos * (lote // max(len(textos), 1) + 1))[:lote]
    modelo.predict_proba(muestra)  # calentamiento
    tiempos = []
    for _ in range(repeticiones):
        inicio = time.perf_counter()
        modelo.predict_proba(muestra)
        tiempos.append((time.perf_counter() - inicio) * 1000)
    return float(np.percentile(tiempos, 95))


def evaluar_puerta(resultado: dict[str, float], puerta: dict[str, float]) -> tuple[bool, list[str]]:
    """Revisa la puerta de calidad. Devuelve si pasa y los motivos si no pasa."""
    motivos = []
    if resultado["test_f1_macro"] < puerta["f1_macro_min"]:
        motivos.append(f"F1 macro {resultado['test_f1_macro']:.3f} < {puerta['f1_macro_min']}")
    if resultado["latencia_p95_ms"] > puerta["latencia_p95_ms_max"]:
        motivos.append(f"latencia p95 {resultado['latencia_p95_ms']:.1f} ms > {puerta['latencia_p95_ms_max']} ms")
    return not motivos, motivos


def figura_confusion(y_real, y_pred, etiquetas: list[str], titulo: str):
    fig, ax = plt.subplots(figsize=(11, 9))
    ConfusionMatrixDisplay.from_predictions(
        y_real,
        y_pred,
        labels=etiquetas,
        normalize="true",
        values_format=".2f",
        cmap="Greens",
        xticks_rotation=60,
        colorbar=False,
        ax=ax,
    )
    for texto in ax.texts:
        texto.set_fontsize(7)
    ax.set_title(titulo)
    ax.set_xlabel("Categoría predicha")
    ax.set_ylabel("Categoría real")
    fig.tight_layout()
    return fig
