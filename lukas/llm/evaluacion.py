"""Métricas para comparar la extracción de un modelo contra la respuesta correcta."""

from __future__ import annotations

from difflib import SequenceMatcher

from lukas.texto import normalizar


def similitud(a: str, b: str) -> float:
    return SequenceMatcher(None, normalizar(a), normalizar(b)).ratio()


def evaluar_documento(predichos: list[dict], verdad: list[dict], umbral: float = 0.6) -> dict[str, float]:
    """Empareja movimientos por fecha y monto (sin signo) y descripción parecida.

    - precision / recall / f1: un movimiento cuenta como correcto si coinciden fecha, monto,
      descripción (similitud ≥ umbral) y signo.
    - signo_correcto: de los emparejados, cuántos tienen el signo bien (clave en tarjetas).
    - cuadra: la suma de lo extraído es igual a la suma real (nada sobra ni falta en plata).
    """
    usados: set[int] = set()
    emparejados = correctos = 0
    for v in verdad:
        mejor, mejor_sim = None, umbral
        for i, p in enumerate(predichos):
            if i in usados or p["fecha"] != v["fecha"] or abs(p["valor"]) != abs(v["valor"]):
                continue
            s = similitud(p["descripcion"], v["descripcion"])
            if s >= mejor_sim:
                mejor, mejor_sim = i, s
        if mejor is not None:
            usados.add(mejor)
            emparejados += 1
            correctos += int((predichos[mejor]["valor"] > 0) == (v["valor"] > 0))

    precision = correctos / len(predichos) if predichos else 0.0
    recall = correctos / len(verdad) if verdad else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "verdaderos": float(len(verdad)),
        "extraidos": float(len(predichos)),
        "correctos": float(correctos),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "signo_correcto": correctos / emparejados if emparejados else 0.0,
        "cuadra": float(sum(p["valor"] for p in predichos) == sum(v["valor"] for v in verdad)),
    }


def agregar(resultados: list[dict[str, float]]) -> dict[str, float]:
    """Métricas del modelo en todo el conjunto (micro: suma de movimientos de todos los extractos)."""
    total_v = sum(r["verdaderos"] for r in resultados)
    total_p = sum(r["extraidos"] for r in resultados)
    total_c = sum(r["correctos"] for r in resultados)
    precision = total_c / total_p if total_p else 0.0
    recall = total_c / total_v if total_v else 0.0
    n = len(resultados) or 1
    return {
        "precision": precision,
        "recall": recall,
        "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
        "f1_promedio_documentos": sum(r["f1"] for r in resultados) / n,
        "documentos_que_cuadran": sum(r["cuadra"] for r in resultados) / n,
    }
