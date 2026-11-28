"""Lectura de extractos bancarios en CSV.

Lukas no asume el formato de un banco en particular. Acepta un CSV con:
- una columna de fecha,
- una columna de descripción,
- y una columna de valor (negativo = sale plata) o dos columnas de débito y crédito.

Reconoce separadores `,` `;` `|` y tabulador, codificación UTF-8 o Latin-1, montos
colombianos ("1.234.567,89", "$ -45.000", "(12.000)") y fechas día/mes/año o año-mes-día.
Las plantillas por banco (Bancolombia, Davivienda, Nequi…) llegan en el Sprint 3.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from datetime import date, datetime

from lukas.texto import normalizar

MAX_BYTES = 2 * 1024 * 1024
MAX_FILAS = 5000

ALIAS = {
    "fecha": {"fecha", "fecha transaccion", "fecha de transaccion", "fecha movimiento", "fecha operacion", "date"},
    "descripcion": {
        "descripcion",
        "concepto",
        "detalle",
        "descripcion movimiento",
        "movimiento",
        "description",
        "transaccion",
    },
    "valor": {"valor", "monto", "importe", "valor transaccion", "amount", "valor movimiento"},
    "debito": {"debito", "debitos", "cargo", "cargos", "retiro", "retiros", "salida"},
    "credito": {"credito", "creditos", "abono", "abonos", "deposito", "depositos", "entrada"},
}

FORMATOS_FECHA = ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%Y/%m/%d", "%d/%m/%y", "%Y%m%d", "%d.%m.%Y")


class ErrorExtracto(Exception):
    """El archivo no se puede leer como extracto."""


@dataclass
class FilaExtracto:
    linea: int
    fecha: date
    descripcion: str
    valor: int  # pesos; negativo = sale plata


@dataclass
class ResultadoLectura:
    filas: list[FilaExtracto] = field(default_factory=list)
    errores: list[str] = field(default_factory=list)
    columnas: dict[str, str] = field(default_factory=dict)


def parsear_monto(texto: str) -> int:
    """Convierte un monto escrito a la colombiana (o en formato inglés) a pesos enteros."""
    t = str(texto).strip()
    if not t:
        raise ValueError("monto vacío")
    negativo = t.startswith("(") and t.endswith(")")
    t = re.sub(r"[^\d,.\-]", "", t)
    if t.endswith("-") and not t.startswith("-"):  # algunos bancos escriben "45.000-"
        t = "-" + t[:-1]
    if t.count("-") > 1 or ("-" in t and not t.startswith("-")):
        raise ValueError(f"monto inválido: {texto!r}")
    if t.startswith("-"):
        negativo, t = True, t[1:]
    if not re.search(r"\d", t):
        raise ValueError(f"monto inválido: {texto!r}")

    if "," in t and "." in t:
        decimal = "," if t.rfind(",") > t.rfind(".") else "."
        miles = "." if decimal == "," else ","
        t = t.replace(miles, "").replace(decimal, ".")
    elif "," in t:
        partes = t.split(",")
        es_miles = len(partes) > 2 or (len(partes) == 2 and len(partes[1]) == 3)
        t = t.replace(",", "") if es_miles else t.replace(",", ".")
    elif "." in t:
        partes = t.split(".")
        es_miles = len(partes) > 2 or (len(partes) == 2 and len(partes[1]) == 3)
        if es_miles:
            t = t.replace(".", "")
    valor = round(float(t))
    return -valor if negativo else valor


def parsear_fecha(texto: str) -> date:
    t = str(texto).strip()
    for formato in FORMATOS_FECHA:
        try:
            return datetime.strptime(t, formato).date()
        except ValueError:
            continue
    raise ValueError(f"fecha inválida: {texto!r}")


def _decodificar(contenido: bytes) -> str:
    for codificacion in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return contenido.decode(codificacion)
        except UnicodeDecodeError:
            continue
    raise ErrorExtracto("No se pudo leer la codificación del archivo")


def _detectar_separador(texto: str) -> str:
    muestra = "\n".join(texto.splitlines()[:10])
    try:
        return csv.Sniffer().sniff(muestra, delimiters=",;|\t").delimiter
    except csv.Error:
        conteos = {s: muestra.count(s) for s in ";,|\t"}
        return max(conteos, key=conteos.get)


def _mapear_columnas(encabezado: list[str]) -> dict[str, int]:
    indices: dict[str, int] = {}
    for i, nombre in enumerate(encabezado):
        limpio = normalizar(nombre)
        for campo, alias in ALIAS.items():
            if limpio in alias and campo not in indices:
                indices[campo] = i
    return indices


def leer_extracto(contenido: bytes) -> ResultadoLectura:
    if len(contenido) > MAX_BYTES:
        raise ErrorExtracto("El archivo supera 2 MB")
    texto = _decodificar(contenido)
    if not texto.strip():
        raise ErrorExtracto("El archivo está vacío")
    lector = csv.reader(io.StringIO(texto), delimiter=_detectar_separador(texto))
    filas = [f for f in lector if any(c.strip() for c in f)]
    if len(filas) < 2:
        raise ErrorExtracto("El archivo no tiene movimientos")

    encabezado, datos = filas[0], filas[1:]
    indices = _mapear_columnas(encabezado)
    faltantes = [c for c in ("fecha", "descripcion") if c not in indices]
    if "valor" not in indices and not ({"debito", "credito"} & set(indices)):
        faltantes.append("valor (o débito y crédito)")
    if faltantes:
        raise ErrorExtracto(
            f"No encontré las columnas: {', '.join(faltantes)}. Columnas del archivo: {', '.join(encabezado)}"
        )
    if len(datos) > MAX_FILAS:
        raise ErrorExtracto(f"El archivo tiene más de {MAX_FILAS} movimientos")

    def celda(fila: list[str], campo: str) -> str:
        i = indices.get(campo)
        return fila[i].strip() if i is not None and i < len(fila) else ""

    resultado = ResultadoLectura(columnas={c: encabezado[i] for c, i in indices.items()})
    for n, fila in enumerate(datos, start=2):
        try:
            descripcion = celda(fila, "descripcion")
            if not descripcion:
                raise ValueError("descripción vacía")
            if "valor" in indices:
                valor = parsear_monto(celda(fila, "valor"))
            else:
                debito = abs(parsear_monto(celda(fila, "debito"))) if celda(fila, "debito") else 0
                credito = abs(parsear_monto(celda(fila, "credito"))) if celda(fila, "credito") else 0
                if not debito and not credito:
                    raise ValueError("sin débito ni crédito")
                valor = credito - debito
            resultado.filas.append(FilaExtracto(n, parsear_fecha(celda(fila, "fecha")), descripcion, valor))
        except (ValueError, IndexError) as e:
            resultado.errores.append(f"Línea {n}: {e}")
    return resultado
