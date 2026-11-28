"""Reglas de comercios colombianos: la primera capa del categorizador."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import yaml

from lukas.config import RAIZ, nombres_categorias
from lukas.texto import normalizar

RUTA_REGLAS = RAIZ / "configs" / "reglas_co.yaml"


@dataclass(frozen=True)
class Regla:
    categoria: str
    patron: str
    signo: str | None
    expresion: re.Pattern


class MotorReglas:
    def __init__(self, ruta: Path = RUTA_REGLAS):
        contenido = Path(ruta).read_text(encoding="utf-8")
        self.version = hashlib.sha256(contenido.encode()).hexdigest()[:12]
        datos = yaml.safe_load(contenido)
        validas = set(nombres_categorias())
        self.reglas: list[Regla] = []
        for grupo in datos["reglas"]:
            categoria = grupo["categoria"]
            if categoria not in validas:
                raise ValueError(f"Categoría desconocida en las reglas: {categoria}")
            signo = grupo.get("signo")
            if signo not in (None, "credito", "debito"):
                raise ValueError(f"Signo inválido en {categoria}: {signo}")
            for patron in grupo["patrones"]:
                limpio = normalizar(patron)
                expresion = re.compile(rf"(?<![a-z0-9]){re.escape(limpio)}(?![a-z0-9])")
                self.reglas.append(Regla(categoria, limpio, signo, expresion))

    def buscar(self, descripcion: str, valor: float | int | None = None) -> Regla | None:
        """Devuelve la primera regla que coincide, o None."""
        texto = normalizar(descripcion)
        signo = None if valor is None else ("credito" if valor > 0 else "debito")
        for regla in self.reglas:
            if regla.signo and signo and regla.signo != signo:
                continue
            if regla.signo and signo is None:
                continue
            if regla.expresion.search(texto):
                return regla
        return None

    def __len__(self) -> int:
        return len(self.reglas)
