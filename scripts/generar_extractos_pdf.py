"""Genera extractos bancarios FICTICIOS en PDF con su respuesta correcta en JSON.

Sirven para comparar modelos de extracción. Ningún documento corresponde a un banco
ni a una persona real: los bancos, cuentas y titulares son inventados y cada página
lo dice en el encabezado.

Uso: python scripts/generar_extractos_pdf.py   (requiere reportlab)
"""

from __future__ import annotations

import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import letter  # noqa: E402
from reportlab.lib.styles import getSampleStyleSheet  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle  # noqa: E402

from lukas.config import RAIZ  # noqa: E402

SALIDA = RAIZ / "data" / "evaluacion" / "extractos_pdf"
AVISO = "DOCUMENTO FICTICIO PARA PRUEBAS. No es un extracto real."
ESTILOS = getSampleStyleSheet()


def pesos(v: int, signo: bool = False) -> str:
    texto = f"{abs(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if signo and v < 0:
        return f"$ -{texto}"
    return f"$ {texto}" if signo else texto


def _pool() -> tuple[list[tuple[str, int]], list[tuple[str, int]]]:
    co = pd.read_csv(RAIZ / "data" / "evaluacion" / "conjunto_co.csv")
    gastos = [(d, int(v)) for d, v in zip(co.descripcion, co.valor, strict=True) if v < 0 and abs(v) < 2_000_000]
    ingresos = [(d, int(v)) for d, v in zip(co.descripcion, co.valor, strict=True) if v > 0]
    return gastos, ingresos


def _movimientos(rng: random.Random, n: int, inicio: date, dias: int, con_ingresos: bool) -> list[dict]:
    gastos, ingresos = _pool()
    filas = []
    for _ in range(n):
        if con_ingresos and rng.random() < 0.15:
            desc, base = rng.choice(ingresos)
        else:
            desc, base = rng.choice(gastos)
        valor = int(round(base * rng.uniform(0.6, 1.4), -2)) or base
        filas.append({"fecha": inicio + timedelta(days=rng.randrange(dias)), "descripcion": desc, "valor": valor})
    filas.sort(key=lambda f: f["fecha"])
    return filas


def _tabla(datos: list[list[str]], anchos: list[float], alinear_derecha: list[int]) -> Table:
    t = Table(datos, colWidths=[a * cm for a in anchos], repeatRows=1)
    estilo = [
        ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8),
        ("FONT", (0, 1), (-1, -1), "Helvetica", 8),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.black),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E6EFE8")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
    ]
    estilo += [("ALIGN", (c, 0), (c, -1), "RIGHT") for c in alinear_derecha]
    t.setStyle(TableStyle(estilo))
    return t


def _encabezado(codigo: str, lineas: list[str]) -> list:
    partes = [Paragraph(f"<b>{lineas[0]}</b>", ESTILOS["Title"]), Paragraph(AVISO, ESTILOS["Italic"])]
    partes += [Paragraph(f"Extracto N.º {codigo}", ESTILOS["Normal"])]
    partes += [Paragraph(linea, ESTILOS["Normal"]) for linea in lineas[1:]]
    return partes + [Spacer(1, 0.4 * cm)]


def ahorros(codigo: str, n: int, semilla: int) -> dict:
    """Plantilla A: fecha sin año, columnas de débitos, créditos y saldo."""
    rng = random.Random(semilla)
    filas = _movimientos(rng, n, date(2026, 10, 1), 31, con_ingresos=True)
    saldo = 2_350_000
    datos = [["Fecha", "Descripción", "Referencia", "Débitos", "Créditos", "Saldo"]]
    for f in filas:
        saldo += f["valor"]
        datos.append(
            [
                f["fecha"].strftime("%d/%m"),
                f["descripcion"],
                f"{rng.randrange(10**7, 10**8)}",
                pesos(f["valor"]) if f["valor"] < 0 else "",
                pesos(f["valor"]) if f["valor"] > 0 else "",
                pesos(saldo),
            ]
        )
    historia = _encabezado(
        codigo,
        [
            "Banco Ficticio del Valle",
            "Cuenta de ahorros N.º 000-12345-00 · Titular: Persona de Prueba",
            "Periodo: octubre de 2026 · Saldo anterior: 2.350.000,00",
        ],
    )
    historia.append(_tabla(datos, [1.4, 6.4, 2.4, 2.4, 2.4, 2.6], [3, 4, 5]))
    historia += [Spacer(1, 0.3 * cm), Paragraph(f"Saldo final: {pesos(saldo)}", ESTILOS["Normal"])]
    return {"filas": filas, "historia": historia, "plantilla": "A-ahorros", "periodo": "2026-10"}


def corriente(codigo: str, n: int, semilla: int) -> dict:
    """Plantilla B: fecha ISO, una columna de valor con signo y saldo."""
    rng = random.Random(semilla)
    filas = _movimientos(rng, n, date(2026, 9, 1), 30, con_ingresos=True)
    saldo = 5_100_000
    datos = [["Fecha", "Concepto", "Valor", "Saldo"]]
    for f in filas:
        saldo += f["valor"]
        datos.append(
            [f["fecha"].isoformat(), f["descripcion"], pesos(f["valor"], signo=True), pesos(saldo, signo=True)]
        )
    historia = _encabezado(
        codigo,
        [
            "Cooperativa Demo Pacífico",
            "Cuenta corriente N.º 99-000777 · Titular: Persona de Prueba",
            "Movimientos del 1 al 30 de septiembre de 2026",
        ],
    )
    historia.append(_tabla(datos, [2.4, 8.6, 3.4, 3.4], [2, 3]))
    return {"filas": filas, "historia": historia, "plantilla": "B-corriente", "periodo": "2026-09"}


def tarjeta(codigo: str, n: int, semilla: int) -> dict:
    """Plantilla C: tarjeta de crédito. El banco imprime compras en positivo y pagos en negativo;
    en Lukas las compras son negativas (sale plata) y los pagos positivos."""
    rng = random.Random(semilla)
    compras = _movimientos(rng, n - 3, date(2026, 9, 16), 30, con_ingresos=False)
    extras = [
        {"fecha": date(2026, 9, 28), "descripcion": "PAGO RECIBIDO GRACIAS", "valor": 850_000},
        {"fecha": date(2026, 10, 15), "descripcion": "INTERESES CORRIENTES", "valor": -rng.randrange(80, 190) * 1000},
        {"fecha": date(2026, 10, 15), "descripcion": "CUOTA DE MANEJO", "valor": -24_900},
    ]
    filas = sorted(compras + extras, key=lambda f: f["fecha"])
    datos = [["Fecha", "Descripción", "Cuotas", "Valor"]]
    for f in filas:
        es_cargo_banco = f["descripcion"] in ("INTERESES CORRIENTES", "CUOTA DE MANEJO")
        cuotas = "" if f["valor"] > 0 or es_cargo_banco else rng.choice(["1/1", "1/1", "1/3", "2/12", "1/36"])
        datos.append([f["fecha"].strftime("%d/%m/%Y"), f["descripcion"], cuotas, pesos(-f["valor"])])
    total_compras = -sum(f["valor"] for f in filas if f["valor"] < 0)
    resumen = Table(
        [
            ["Saldo anterior", pesos(3_200_000)],
            ["(+) Compras y cargos", pesos(total_compras)],
            ["(-) Pagos", pesos(850_000)],
            ["Nuevo saldo", pesos(3_200_000 + total_compras - 850_000)],
            ["Pago mínimo", pesos(int((3_200_000 + total_compras - 850_000) * 0.08))],
            ["Fecha límite de pago", "30/10/2026"],
        ],
        colWidths=[5 * cm, 4 * cm],
    )
    resumen.setStyle(
        TableStyle(
            [
                ("FONT", (0, 0), (-1, -1), "Helvetica", 8),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.black),
            ]
        )
    )
    historia = _encabezado(
        codigo,
        [
            "Tarjeta de crédito Demo Ficticia",
            "Tarjeta terminada en 0000 · Titular: Persona de Prueba",
            "Fecha de corte: 15/10/2026 · Periodo facturado: 16/09/2026 a 15/10/2026",
        ],
    )
    historia += [resumen, Spacer(1, 0.4 * cm), _tabla(datos, [2.4, 9.0, 1.8, 3.4], [2, 3])]
    return {"filas": filas, "historia": historia, "plantilla": "C-tarjeta", "periodo": "2026-10"}


def main() -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    plantillas = {"A": ahorros, "B": corriente, "C": tarjeta}
    tamanos = [10, 18, 34]
    for letra, fn in plantillas.items():
        for i, n in enumerate(tamanos, start=1):
            codigo = f"{letra}-{i:02d}"
            doc = fn(codigo, n, semilla=ord(letra) * 1000 + i * 97)
            ruta_pdf = SALIDA / f"extracto_{codigo}.pdf"
            SimpleDocTemplate(
                str(ruta_pdf),
                pagesize=letter,
                leftMargin=1.5 * cm,
                rightMargin=1.5 * cm,
                topMargin=1.5 * cm,
                bottomMargin=1.5 * cm,
                title=f"Extracto ficticio {codigo}",
                author="Lukas · datos de prueba",
            ).build(doc["historia"])
            verdad = {
                "codigo": codigo,
                "plantilla": doc["plantilla"],
                "periodo": doc["periodo"],
                "movimientos": [
                    {"fecha": f["fecha"].isoformat(), "descripcion": f["descripcion"], "valor": f["valor"]}
                    for f in doc["filas"]
                ],
            }
            (SALIDA / f"extracto_{codigo}.json").write_text(json.dumps(verdad, ensure_ascii=False, indent=2), "utf-8")
            print(f"{ruta_pdf.name}: {len(doc['filas'])} movimientos")


if __name__ == "__main__":
    main()
