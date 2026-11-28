"""Analiza el modelo @champion en el conjunto de descripciones colombianas.

Uso: python scripts/analizar_conjunto_co.py
Escribe reportes/conjunto_co_detalle.csv con la predicción de cada fila.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd  # noqa: E402

from lukas.config import RAIZ  # noqa: E402
from lukas.ml.categorizador import Categorizador, cargar_modelo  # noqa: E402
from lukas.ml.datos import cargar_evaluacion_co  # noqa: E402
from lukas.texto import entrada_modelo  # noqa: E402


def main() -> None:
    modelo, info = cargar_modelo()
    co = cargar_evaluacion_co()
    items = list(zip(co["descripcion"], co["valor"], strict=True))
    hibrido = Categorizador(modelo=modelo).categorizar_lote(items)
    co["solo_modelo"] = modelo.predict([entrada_modelo(d, v) for d, v in items])
    co["hibrido"] = [r.categoria for r in hibrido]
    co["fuente"] = [r.fuente for r in hibrido]
    co["confianza"] = [r.confianza for r in hibrido]
    co["revisar"] = [r.requiere_revision for r in hibrido]
    co["acierto"] = co["hibrido"] == co["categoria"]

    sin_regla = co[co["fuente"] == "modelo"]
    confiados = sin_regla[~sin_regla["revisar"]]
    print(f"Modelo v{info.version} · {len(co)} filas")
    print(f"Solo modelo:            {(co['solo_modelo'] == co['categoria']).mean():.1%}")
    print(f"Híbrido (reglas+modelo): {co['acierto'].mean():.1%}")
    reglas = co[co["fuente"] == "regla"]
    print(f"Cubiertas por reglas:    {len(reglas) / len(co):.1%} (aciertan {reglas['acierto'].mean():.1%})")
    print(f"Sin regla:               {len(sin_regla)} filas, el modelo acierta {sin_regla['acierto'].mean():.1%}")
    print(f"  marcadas por revisar:  {sin_regla['revisar'].sum()} ({sin_regla['revisar'].mean():.1%})")
    if len(confiados):
        print(f"  sin marcar, aciertan:  {confiados['acierto'].mean():.1%} de {len(confiados)}")
    print(f"Filas que el usuario debe revisar o corregir: {(co['revisar'] | ~co['acierto']).mean():.1%}")

    salida = RAIZ / "reportes" / "conjunto_co_detalle.csv"
    salida.parent.mkdir(exist_ok=True)
    co.to_csv(salida, index=False)
    print(f"\nDetalle: {salida}")
    with pd.option_context("display.width", 160, "display.max_rows", 100):
        print(sin_regla[["descripcion", "categoria", "hibrido", "confianza", "revisar"]].to_string(index=False))


if __name__ == "__main__":
    main()
