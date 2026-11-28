"""Lectura del texto de un extracto en PDF, página por página."""

from __future__ import annotations

import io
from dataclasses import dataclass

import pdfplumber

MAX_PAGINAS = 20
LINEAS_ENCABEZADO = 8


class ErrorPDF(Exception):
    """El PDF no se puede leer o no tiene texto."""


@dataclass
class DocumentoPDF:
    paginas: list[str]

    @property
    def encabezado(self) -> str:
        """Primeras líneas de la página 1: banco, tipo de cuenta y periodo (dan el año y el contexto)."""
        lineas = [linea for linea in self.paginas[0].splitlines() if linea.strip()]
        return "\n".join(lineas[:LINEAS_ENCABEZADO])


def _limpiar(texto: str) -> str:
    """Quita líneas vacías y la sangría común, conservando la alineación de las columnas."""
    lineas = [linea.rstrip() for linea in texto.splitlines() if linea.strip()]
    if not lineas:
        return ""
    sangria = min(len(linea) - len(linea.lstrip()) for linea in lineas)
    return "\n".join(linea[sangria:] for linea in lineas)


def leer_pdf(contenido: bytes) -> DocumentoPDF:
    if not contenido.startswith(b"%PDF"):
        raise ErrorPDF("El archivo no es un PDF")
    try:
        with pdfplumber.open(io.BytesIO(contenido)) as pdf:
            if len(pdf.pages) > MAX_PAGINAS:
                raise ErrorPDF(f"El PDF tiene más de {MAX_PAGINAS} páginas")
            paginas = [_limpiar(p.extract_text(layout=True) or "") for p in pdf.pages]
    except ErrorPDF:
        raise
    except Exception as e:  # noqa: BLE001 - pdfminer lanza muchos tipos distintos
        raise ErrorPDF(f"No se pudo leer el PDF: {e}") from e
    if not any(paginas):
        raise ErrorPDF("El PDF no tiene texto (puede ser escaneado). Por ahora Lukas solo lee PDF con texto.")
    return DocumentoPDF(paginas=paginas)
