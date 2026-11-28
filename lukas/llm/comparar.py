"""Compara tres modelos locales de Ollama extrayendo movimientos de extractos en PDF.

Uso:
    python -m lukas.llm.comparar                       # los modelos de configs/extraccion.yaml
    python -m lukas.llm.comparar --modelos qwen3.5:4b,llama3.2:3b
    python -m lukas.llm.comparar --limite 3            # solo los 3 primeros extractos (prueba rápida)

Cada modelo es un run de MLflow (experimento lukas-extraccion-llm) con sus métricas, y cada
llamada al modelo queda como traza (pestaña Traces) con tokens y latencia.
"""

from __future__ import annotations

import argparse
import json
import logging
import tempfile
from datetime import datetime
from pathlib import Path

import mlflow
import pandas as pd

from lukas.config import RAIZ, ruta, tracking_uri
from lukas.llm import evaluacion
from lukas.llm.extraccion import INSTRUCCIONES, VERSION_PROMPT, extraer_pdf
from lukas.llm.ollama import ClienteOllama, ErrorOllama, config

log = logging.getLogger("lukas.llm")


def cargar_conjunto(limite: int | None = None) -> list[tuple[Path, dict]]:
    carpeta = ruta(config()["evaluacion"]["ruta"])
    pares = []
    for pdf in sorted(carpeta.glob("*.pdf")):
        verdad = json.loads(pdf.with_suffix(".json").read_text(encoding="utf-8"))
        pares.append((pdf, verdad))
    return pares[:limite] if limite else pares


def evaluar_modelo(
    cliente: ClienteOllama, modelo: dict, conjunto: list[tuple[Path, dict]]
) -> tuple[dict, pd.DataFrame]:
    umbral = config()["evaluacion"]["similitud_descripcion"]
    filas, por_doc = [], []
    for pdf, verdad in conjunto:
        log.info("  %s · %s", modelo["nombre"], pdf.name)
        try:
            r = extraer_pdf(pdf.read_bytes(), modelo["nombre"], cliente, think=modelo.get("think"))
        except ErrorOllama as e:
            raise SystemExit(str(e)) from e
        predichos = [{"fecha": f.fecha.isoformat(), "descripcion": f.descripcion, "valor": f.valor} for f in r.filas]
        m = evaluacion.evaluar_documento(predichos, verdad["movimientos"], umbral)
        m |= {
            "segundos": r.segundos,
            "tokens_entrada": r.tokens_entrada,
            "tokens_salida": r.tokens_salida,
            "paginas": r.paginas,
            "json_valido_primer_intento": r.json_valido_primer_intento,
            "reintentos": r.reintentos,
        }
        por_doc.append(m)
        filas.append({"documento": verdad["codigo"], "plantilla": verdad["plantilla"], **m})

    detalle = pd.DataFrame(filas)
    total = evaluacion.agregar(por_doc)
    paginas = detalle["paginas"].sum()
    segundos = detalle["segundos"].sum()
    total |= {
        "json_valido_primer_intento": detalle["json_valido_primer_intento"].sum() / paginas if paginas else 0.0,
        "reintentos": float(detalle["reintentos"].sum()),
        "segundos_por_documento": segundos / len(detalle),
        "segundos_por_pagina": segundos / paginas if paginas else 0.0,
        "tokens_salida_por_segundo": detalle["tokens_salida"].sum() / segundos if segundos else 0.0,
        "tokens_totales": float(detalle["tokens_entrada"].sum() + detalle["tokens_salida"].sum()),
    }
    for plantilla, grupo in detalle.groupby("plantilla"):
        c, v, p = grupo["correctos"].sum(), grupo["verdaderos"].sum(), grupo["extraidos"].sum()
        prec, rec = (c / p if p else 0.0), (c / v if v else 0.0)
        total[f"f1_{plantilla.split('-')[0]}"] = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return total, detalle


def comparar(modelos: list[dict], limite: int | None = None, url: str | None = None) -> pd.DataFrame:
    cliente = ClienteOllama(url)
    version = cliente.version()
    instalados = cliente.modelos_instalados()
    faltan = [m["nombre"] for m in modelos if m["nombre"] not in instalados]
    if faltan:
        raise SystemExit(
            "Faltan modelos en Ollama. Descárgalos con:\n" + "\n".join(f"  ollama pull {m}" for m in faltan)
        )

    conjunto = cargar_conjunto(limite)
    mlflow.set_tracking_uri(tracking_uri())
    mlflow.set_experiment(config()["mlflow"]["experimento"])
    resumen = []
    with mlflow.start_run(run_name=f"comparacion-{datetime.now():%Y%m%d-%H%M}"):
        mlflow.set_tags({"tipo": "comparacion", "ollama_version": version, "prompt_version": VERSION_PROMPT})
        mlflow.log_params({"documentos": len(conjunto), "modelos": ",".join(m["nombre"] for m in modelos)})
        mlflow.log_text(INSTRUCCIONES, "prompt/instrucciones.txt")
        for modelo in modelos:
            with mlflow.start_run(run_name=modelo["nombre"], nested=True):
                mlflow.set_tags({"tipo": "modelo", "familia": modelo.get("familia", ""), "ollama_version": version})
                mlflow.log_params(
                    {"modelo": modelo["nombre"], "think": str(modelo.get("think")), "prompt_version": VERSION_PROMPT}
                    | {f"opcion.{k}": v for k, v in config()["opciones"].items()}
                )
                metricas, detalle = evaluar_modelo(cliente, modelo, conjunto)
                mlflow.log_metrics(metricas)
                with tempfile.TemporaryDirectory() as tmp:
                    archivo = Path(tmp) / f"detalle_{modelo['nombre'].replace(':', '_')}.csv"
                    detalle.to_csv(archivo, index=False)
                    mlflow.log_artifact(str(archivo), artifact_path="detalle")
                resumen.append({"modelo": modelo["nombre"], "familia": modelo.get("familia", "")} | metricas)
                log.info(
                    "%s → F1 %.3f · %.1f s por documento",
                    modelo["nombre"],
                    metricas["f1"],
                    metricas["segundos_por_documento"],
                )

        tabla = pd.DataFrame(resumen).sort_values(["f1", "segundos_por_documento"], ascending=[False, True])
        ganador = tabla.iloc[0]["modelo"]
        mlflow.set_tag("ganador", ganador)
        mlflow.log_table(tabla, artifact_file="comparacion.json")

    # Las trazas se envían en segundo plano: esperar a que terminen antes de salir.
    if hasattr(mlflow, "flush_trace_async_logging"):
        mlflow.flush_trace_async_logging()

    salida = RAIZ / "reportes" / "comparacion_llm.csv"
    salida.parent.mkdir(exist_ok=True)
    tabla.to_csv(salida, index=False)
    return tabla


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    for ruidoso in ("mlflow", "alembic", "urllib3", "pdfminer"):
        logging.getLogger(ruidoso).setLevel(logging.WARNING)
    parser = argparse.ArgumentParser(description="Compara modelos de Ollama extrayendo movimientos de PDF")
    parser.add_argument("--modelos", help="Lista separada por comas (por defecto, los de configs/extraccion.yaml)")
    parser.add_argument("--limite", type=int, help="Usar solo los N primeros extractos")
    parser.add_argument("--url", help="URL de Ollama (por defecto http://localhost:11434)")
    args = parser.parse_args()

    modelos = config()["modelos"]
    if args.modelos:
        pedidos = args.modelos.split(",")
        conocidos = {m["nombre"]: m for m in modelos}
        modelos = [conocidos.get(n, {"nombre": n, "think": None}) for n in pedidos]

    tabla = comparar(modelos, args.limite, args.url)
    columnas = [
        "modelo",
        "f1",
        "precision",
        "recall",
        "documentos_que_cuadran",
        "json_valido_primer_intento",
        "segundos_por_documento",
        "tokens_salida_por_segundo",
    ]
    print("\n=== Comparación de modelos ===")
    print(tabla[columnas].to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    print(f"\nGanador: {tabla.iloc[0]['modelo']}. Para usarlo en la app: LUKAS_LLM_MODELO={tabla.iloc[0]['modelo']}")


if __name__ == "__main__":
    main()
