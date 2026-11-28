"""Pipeline de entrenamiento del categorizador con seguimiento en MLflow.

Uso:
    python -m lukas.ml.entrenar                 # dataset de Hugging Face
    python -m lukas.ml.entrenar --fuente muestra
    python -m lukas.ml.entrenar --fuente data/raw/mis_datos.csv

Pasos: cargar → validar → preparar → dividir → entrenar candidatos → elegir el
mejor en validación → reentrenar con entrenamiento + validación → evaluar en
prueba y en el conjunto colombiano → puerta de calidad → registrar → promover
a @champion si le gana al modelo actual en el mismo conjunto de prueba.
"""

from __future__ import annotations

import argparse
import json
import logging
import subprocess
import tempfile
import time
from datetime import datetime
from pathlib import Path

import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
from mlflow import MlflowClient
from mlflow.models import infer_signature
from sklearn.metrics import f1_score

from lukas.config import RAIZ, entrenamiento, nombres_categorias, tracking_uri
from lukas.ml import datos, evaluacion, modelos
from lukas.ml.categorizador import Categorizador
from lukas.reglas import RUTA_REGLAS, MotorReglas
from lukas.texto import entrada_modelo

log = logging.getLogger("lukas.entrenar")


def _commit_git() -> str:
    try:
        return (
            subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=RAIZ, stderr=subprocess.DEVNULL)
            .decode()
            .strip()
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "sin-git"


def _evaluar_co(modelo, co: pd.DataFrame) -> dict[str, float]:
    """Desempeño en descripciones colombianas: modelo solo, reglas y sistema híbrido."""
    reglas = MotorReglas()
    items = list(zip(co["descripcion"], co["valor"], strict=True))
    pred_modelo = modelo.predict([entrada_modelo(d, v) for d, v in items])
    hibrido = Categorizador(modelo=modelo, reglas=reglas).categorizar_lote(items)
    pred_hibrido = [r.categoria for r in hibrido]
    cobertura = float(np.mean([r.fuente == "regla" for r in hibrido]))
    sin_regla = [i for i, r in enumerate(hibrido) if r.fuente != "regla"]
    acc_sin_regla = (
        float(np.mean([pred_hibrido[i] == co["categoria"].iloc[i] for i in sin_regla])) if sin_regla else float("nan")
    )
    m_modelo = evaluacion.metricas(co["categoria"], pred_modelo)
    m_hibrido = evaluacion.metricas(co["categoria"], pred_hibrido)
    return {
        "co_modelo_accuracy": m_modelo["accuracy"],
        "co_modelo_f1_macro": m_modelo["f1_macro"],
        "co_hibrido_accuracy": m_hibrido["accuracy"],
        "co_hibrido_f1_macro": m_hibrido["f1_macro"],
        "co_cobertura_reglas": cobertura,
        "co_accuracy_sin_regla": acc_sin_regla,
        "co_filas": float(len(co)),
    }


def _f1_champion(cliente: MlflowClient, nombre: str, alias: str, prueba: pd.DataFrame) -> float | None:
    """F1 macro del modelo en producción sobre el MISMO conjunto de prueba del retador."""
    try:
        version = cliente.get_model_version_by_alias(nombre, alias)
    except mlflow.exceptions.MlflowException:
        return None
    try:
        actual = mlflow.sklearn.load_model(f"models:/{nombre}@{alias}")
        pred = actual.predict(prueba["texto"].tolist())
        return float(f1_score(prueba["categoria"], pred, average="macro", zero_division=0))
    except Exception as e:  # noqa: BLE001 - un champion ilegible no debe frenar el entrenamiento
        log.warning("No se pudo evaluar el champion v%s: %s", version.version, e)
        return None


def entrenar(
    fuente: str = "hf",
    registrar: bool = True,
    candidatos: list[str] | None = None,
    puerta: dict[str, float] | None = None,
) -> dict:
    """Corre el pipeline completo. `puerta` permite cambiar los umbrales (se usa en las pruebas)."""
    cfg = entrenamiento()
    puerta = puerta or cfg["puerta_calidad"]
    mlflow.set_tracking_uri(tracking_uri())
    mlflow.set_experiment(cfg["mlflow"]["experimento"])
    cliente = MlflowClient()

    # 1. Datos
    crudo, etiqueta_fuente = datos.cargar(fuente)
    datos.validar(crudo)
    df = datos.preparar(crudo)
    datos.validar(df.rename(columns={"texto": "description", "categoria": "category"}))
    huella = datos.huella(df)
    entreno, validacion, prueba = datos.dividir(df)
    co = datos.cargar_evaluacion_co()
    log.info(
        "Datos: %s | %d filas únicas | entrenamiento %d, validación %d, prueba %d | huella %s",
        etiqueta_fuente,
        len(df),
        len(entreno),
        len(validacion),
        len(prueba),
        huella,
    )

    nombres = candidatos or [c["nombre"] for c in cfg["candidatos"]]
    etiquetas = nombres_categorias()
    comunes = {
        "git_commit": _commit_git(),
        "datos_huella": huella,
        "datos_fuente": etiqueta_fuente,
        "reglas_version": MotorReglas().version,
    }

    with mlflow.start_run(run_name=f"sprint1-{datetime.now():%Y%m%d-%H%M}") as padre:
        mlflow.set_tags({**comunes, "tipo": "seleccion"})
        mlflow.log_params(
            {
                "filas_unicas": len(df),
                "filas_entrenamiento": len(entreno),
                "filas_validacion": len(validacion),
                "filas_prueba": len(prueba),
                "candidatos": ",".join(nombres),
            }
        )
        mlflow.log_input(mlflow.data.from_pandas(df, name=etiqueta_fuente, targets="categoria"), context="completo")

        # 2. Candidatos: entrenar en entrenamiento, comparar en validación
        resultados_val = {}
        for nombre in nombres:
            with mlflow.start_run(run_name=nombre, nested=True):
                mlflow.set_tags({**comunes, "tipo": "candidato", "modelo": nombre})
                modelo = modelos.construir(nombre, cfg["division"]["semilla"])
                mlflow.log_params(modelos.parametros(modelo))
                inicio = time.perf_counter()
                modelo.fit(entreno["texto"], entreno["categoria"])
                segundos = time.perf_counter() - inicio
                m = evaluacion.metricas(validacion["categoria"], modelo.predict(validacion["texto"]))
                mlflow.log_metrics({f"val_{k}": v for k, v in m.items()} | {"segundos_entrenamiento": segundos})
                resultados_val[nombre] = m["f1_macro"]
                log.info("  %-14s F1 macro validación = %.4f (%.1f s)", nombre, m["f1_macro"], segundos)

        ganador = max(resultados_val, key=resultados_val.get)
        log.info("Mejor candidato en validación: %s", ganador)
        mlflow.set_tag("ganador", ganador)

        # 3. Modelo final: reentrenar con entrenamiento + validación y evaluar en prueba
        with mlflow.start_run(run_name=f"final-{ganador}", nested=True) as final:
            mlflow.set_tags({**comunes, "tipo": "final", "modelo": ganador})
            modelo = modelos.construir(ganador, cfg["division"]["semilla"])
            mlflow.log_params(modelos.parametros(modelo))
            completo = pd.concat([entreno, validacion], ignore_index=True)
            modelo.fit(completo["texto"], completo["categoria"])

            pred_prueba = modelo.predict(prueba["texto"])
            resultado = {f"test_{k}": v for k, v in evaluacion.metricas(prueba["categoria"], pred_prueba).items()}
            resultado["latencia_p95_ms"] = evaluacion.latencia_p95_ms(modelo, prueba["texto"].head(100).tolist())
            resultado.update(_evaluar_co(modelo, co))
            mlflow.log_metrics(resultado)

            pasa, motivos = evaluacion.evaluar_puerta(resultado, puerta)
            mlflow.set_tag("puerta_calidad", "aprobada" if pasa else "rechazada")
            if motivos:
                mlflow.set_tag("puerta_motivos", "; ".join(motivos))

            with tempfile.TemporaryDirectory() as tmp:
                tmp = Path(tmp)
                (tmp / "reporte_prueba.txt").write_text(
                    evaluacion.reporte(prueba["categoria"], pred_prueba), encoding="utf-8"
                )
                fig = evaluacion.figura_confusion(
                    prueba["categoria"], pred_prueba, etiquetas, f"Matriz de confusión normalizada · {ganador}"
                )
                fig.savefig(tmp / "matriz_confusion.png", dpi=130)
                mlflow.log_artifacts(str(tmp), artifact_path="evaluacion")
            mlflow.log_artifact(str(RUTA_REGLAS), artifact_path="config")
            mlflow.log_artifact(str(RAIZ / "configs" / "categorias.yaml"), artifact_path="config")

            ejemplos = ["[debit] COMPRA EN EXITO CALI", "[credit] PAGO NOMINA ACME SAS"]
            info = mlflow.sklearn.log_model(
                sk_model=modelo,
                name="modelo",
                signature=infer_signature(np.array(ejemplos), modelo.predict(ejemplos)),
                input_example=np.array(ejemplos),
                skops_trusted_types=modelos.TIPOS_CONFIABLES.get(ganador),
            )

            version_registrada, promovido, f1_actual = None, False, None
            nombre_reg = cfg["mlflow"]["modelo_registrado"]
            alias = cfg["mlflow"]["alias_produccion"]
            if registrar and pasa:
                f1_actual = _f1_champion(cliente, nombre_reg, alias, prueba)
                mv = mlflow.register_model(info.model_uri, nombre_reg)
                version_registrada = str(mv.version)
                cliente.set_model_version_tag(nombre_reg, mv.version, "puerta_calidad", "aprobada")
                cliente.set_model_version_tag(nombre_reg, mv.version, "datos_huella", huella)
                if f1_actual is None or resultado["test_f1_macro"] >= f1_actual:
                    cliente.set_registered_model_alias(nombre_reg, alias, mv.version)
                    promovido = True
                if f1_actual is not None:
                    mlflow.log_metric("f1_champion_anterior", f1_actual)

        resumen = {
            "fecha": datetime.now().isoformat(timespec="seconds"),
            "fuente": etiqueta_fuente,
            "datos_huella": huella,
            "filas_unicas": len(df),
            "validacion_f1_macro": resultados_val,
            "ganador": ganador,
            "metricas_final": resultado,
            "puerta_calidad": "aprobada" if pasa else f"rechazada: {'; '.join(motivos)}",
            "version_registrada": version_registrada,
            "promovido_a_champion": promovido,
            "f1_champion_anterior": f1_actual,
            "run_padre": padre.info.run_id,
            "run_final": final.info.run_id,
        }

    salida = RAIZ / "reportes" / "ultimo_entrenamiento.json"
    salida.parent.mkdir(exist_ok=True)
    salida.write_text(json.dumps(resumen, indent=2, ensure_ascii=False), encoding="utf-8")
    return resumen


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    for ruidoso in ("mlflow", "alembic", "urllib3"):
        logging.getLogger(ruidoso).setLevel(logging.WARNING)
    parser = argparse.ArgumentParser(description="Entrena el categorizador de movimientos de Lukas")
    parser.add_argument("--fuente", default="hf", help='"hf", "muestra" o la ruta de un CSV/Parquet')
    parser.add_argument("--sin-registro", action="store_true", help="No registrar ni promover el modelo")
    parser.add_argument("--candidatos", help="Lista separada por comas (por defecto, todos)")
    args = parser.parse_args()
    candidatos = args.candidatos.split(",") if args.candidatos else None
    r = entrenar(args.fuente, registrar=not args.sin_registro, candidatos=candidatos)

    m = r["metricas_final"]
    print("\n=== Resultado ===")
    print(f"Ganador: {r['ganador']} | puerta de calidad: {r['puerta_calidad']}")
    print(
        f"Prueba: F1 macro {m['test_f1_macro']:.4f} · accuracy {m['test_accuracy']:.4f}"
        f" · p95 {m['latencia_p95_ms']:.1f} ms"
    )
    print(
        f"Conjunto colombiano: modelo solo {m['co_modelo_accuracy']:.1%} · híbrido {m['co_hibrido_accuracy']:.1%} "
        f"· cobertura de reglas {m['co_cobertura_reglas']:.1%}"
    )
    if r["version_registrada"]:
        estado = "promovida a @champion" if r["promovido_a_champion"] else "registrada (no supera al champion actual)"
        print(f"Versión {r['version_registrada']} {estado}")


if __name__ == "__main__":
    main()
