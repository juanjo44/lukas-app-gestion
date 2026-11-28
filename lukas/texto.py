"""Normalización de descripciones bancarias.

Se usa igual en el entrenamiento y en la API para evitar diferencias entre lo
que el modelo vio al entrenar y lo que recibe en producción.
"""

from __future__ import annotations

import re
import unicodedata

_NO_ALFANUMERICO = re.compile(r"[^a-z0-9]+")


def normalizar(texto: str) -> str:
    """Minúsculas, sin tildes y sin signos. 'Compra en ÉXITO #45' → 'compra en exito 45'."""
    if not texto:
        return ""
    sin_tildes = unicodedata.normalize("NFKD", str(texto))
    sin_tildes = "".join(c for c in sin_tildes if not unicodedata.combining(c))
    return _NO_ALFANUMERICO.sub(" ", sin_tildes.lower()).strip()


def entrada_modelo(descripcion: str, valor: float | int | None) -> str:
    """Texto que recibe el modelo.

    El dataset de entrenamiento antepone [debit] o [credit] a cada descripción.
    En Lukas ese prefijo sale del signo del valor: negativo es salida de plata.
    """
    signo = "[credit]" if valor is not None and valor > 0 else "[debit]"
    return f"{signo} {str(descripcion).strip()}"
