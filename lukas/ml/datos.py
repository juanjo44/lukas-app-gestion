"""Ingesta, validación y preparación de los datos de entrenamiento."""

from __future__ import annotations

import hashlib
import io
import logging
import os
from pathlib import Path

import pandas as pd
import requests
from sklearn.model_selection import train_test_split

from lukas.config import entrenamiento, mapa_origen, nombres_categorias, ruta

log = logging.getLogger(__name__)

HF_API = "https://huggingface.co/api/datasets/{id}/parquet/default/train"
HF_VISOR = "https://datasets-server.huggingface.co/parquet?dataset={id}"


class ErrorDatos(Exception):
    """Los datos no cumplen el contrato esperado."""


def _encabezados_hf() -> dict[str, str]:
    token = os.getenv("HF_TOKEN")
    return {"Authorization": f"Bearer {token}"} if token else {}


def _urls_parquet(dataset_id: str) -> list[str]:
    """Lista los archivos Parquet que Hugging Face genera para el split de entrenamiento."""
    r = requests.get(HF_API.format(id=dataset_id), headers=_encabezados_hf(), timeout=30)
    if r.ok and isinstance(r.json(), list) and r.json():
        return r.json()
    # Respaldo: API del visor de datasets.
    r = requests.get(HF_VISOR.format(id=dataset_id), headers=_encabezados_hf(), timeout=30)
    r.raise_for_status()
    archivos = [a for a in r.json().get("parquet_files", []) if a.get("split") == "train"]
    if not archivos:
        raise ErrorDatos(f"Hugging Face no devolvió archivos para {dataset_id}")
    return [a["url"] for a in archivos]


def descargar_hf(dataset_id: str, destino: Path) -> pd.DataFrame:
    """Descarga el dataset público y guarda una copia local en Parquet."""
    log.info("Descargando %s desde Hugging Face…", dataset_id)
    partes = []
    for url in _urls_parquet(dataset_id):
        r = requests.get(url, headers=_encabezados_hf(), timeout=120)
        r.raise_for_status()
        partes.append(pd.read_parquet(io.BytesIO(r.content)))
    df = pd.concat(partes, ignore_index=True)
    destino.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(destino, index=False)
    log.info("Guardado en %s (%d filas)", destino, len(df))
    return df


def _leer_archivo(ruta_archivo: Path) -> pd.DataFrame:
    if ruta_archivo.suffix == ".parquet":
        return pd.read_parquet(ruta_archivo)
    return pd.read_csv(ruta_archivo)


def cargar(fuente: str = "hf") -> tuple[pd.DataFrame, str]:
    """Carga los datos crudos.

    fuente:
      - "hf": dataset de Hugging Face (usa la copia local si ya existe).
      - "muestra": muestra versionada en el repo (pruebas y CI).
      - una ruta a un CSV o Parquet con columnas description y category.

    Devuelve el DataFrame y una etiqueta legible de la fuente.
    """
    cfg = entrenamiento()["datos"]
    if fuente == "hf":
        cache = ruta(cfg["ruta_cache"])
        if cache.exists():
            return pd.read_parquet(cache), f"hf:{cfg['hf_dataset']} (copia local)"
        try:
            return descargar_hf(cfg["hf_dataset"], cache), f"hf:{cfg['hf_dataset']}"
        except (requests.RequestException, ErrorDatos) as e:
            raise ErrorDatos(
                f"No se pudo descargar {cfg['hf_dataset']} ({e}). Descárgalo a mano desde "
                f"https://huggingface.co/datasets/{cfg['hf_dataset']} y entrena con "
                "--fuente <ruta del archivo>, o usa --fuente muestra."
            ) from e
    if fuente == "muestra":
        return _leer_archivo(ruta(cfg["ruta_muestra"])), "muestra del repositorio"
    p = ruta(fuente)
    if not p.exists():
        raise ErrorDatos(f"No existe el archivo {p}")
    return _leer_archivo(p), f"archivo:{p.name}"


def validar(df: pd.DataFrame, min_por_categoria: int | None = None) -> None:
    """Verifica el contrato de datos antes de entrenar."""
    faltantes = {"description", "category"} - set(df.columns)
    if faltantes:
        raise ErrorDatos(f"Faltan columnas: {sorted(faltantes)}")
    if df.empty:
        raise ErrorDatos("El dataset está vacío")
    nulos = df[["description", "category"]].isna().sum()
    if nulos.any():
        raise ErrorDatos(f"Hay valores nulos: {nulos[nulos > 0].to_dict()}")
    conocidas = set(mapa_origen()) | set(nombres_categorias())
    desconocidas = set(df["category"]) - conocidas
    if desconocidas:
        raise ErrorDatos(f"Categorías desconocidas: {sorted(desconocidas)}")
    minimo = min_por_categoria or entrenamiento()["datos"]["min_filas_por_categoria"]
    conteo = df["category"].value_counts()
    pocas = conteo[conteo < minimo]
    if not pocas.empty:
        raise ErrorDatos(f"Categorías con menos de {minimo} filas: {pocas.to_dict()}")


def preparar(df: pd.DataFrame) -> pd.DataFrame:
    """Limpia, traduce las categorías al español y quita duplicados exactos."""
    mapa = mapa_origen()
    salida = pd.DataFrame(
        {
            "texto": df["description"].astype(str).str.strip().str.replace(r"\s+", " ", regex=True),
            "categoria": df["category"].map(lambda c: mapa.get(c, c)),
        }
    )
    salida = salida[salida["texto"].str.len() > 0]
    antes = len(salida)
    salida = salida.drop_duplicates().reset_index(drop=True)
    log.info("Duplicados exactos eliminados: %d de %d", antes - len(salida), antes)
    return salida


def huella(df: pd.DataFrame) -> str:
    """Hash del contenido: identifica la versión exacta de los datos usados."""
    ordenado = df.sort_values(list(df.columns)).to_csv(index=False).encode()
    return hashlib.sha256(ordenado).hexdigest()[:16]


def dividir(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Entrenamiento, validación y prueba, estratificados por categoría."""
    cfg = entrenamiento()["division"]
    resto, prueba = train_test_split(df, test_size=cfg["prueba"], stratify=df["categoria"], random_state=cfg["semilla"])
    proporcion_val = cfg["validacion"] / (1 - cfg["prueba"])
    entreno, validacion = train_test_split(
        resto, test_size=proporcion_val, stratify=resto["categoria"], random_state=cfg["semilla"]
    )
    return (
        entreno.reset_index(drop=True),
        validacion.reset_index(drop=True),
        prueba.reset_index(drop=True),
    )


def cargar_evaluacion_co() -> pd.DataFrame:
    """Conjunto pequeño con descripciones al estilo de los extractos colombianos."""
    df = pd.read_csv(ruta(entrenamiento()["datos"]["ruta_evaluacion_co"]))
    desconocidas = set(df["categoria"]) - set(nombres_categorias())
    if desconocidas:
        raise ErrorDatos(f"Categorías desconocidas en el conjunto CO: {sorted(desconocidas)}")
    return df
