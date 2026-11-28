"""Configuración compartida: rutas del proyecto, archivos YAML y variables de entorno."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

RAIZ = Path(__file__).resolve().parent.parent


def ruta(relativa: str | Path) -> Path:
    """Convierte una ruta relativa a la raíz del repositorio en absoluta."""
    p = Path(relativa)
    return p if p.is_absolute() else RAIZ / p


def _leer_yaml(nombre: str) -> dict[str, Any]:
    with open(RAIZ / "configs" / nombre, encoding="utf-8") as f:
        return yaml.safe_load(f)


@lru_cache(maxsize=1)
def entrenamiento() -> dict[str, Any]:
    return _leer_yaml("entrenamiento.yaml")


@lru_cache(maxsize=1)
def categorias() -> dict[str, Any]:
    return _leer_yaml("categorias.yaml")


def nombres_categorias() -> list[str]:
    return [c["nombre"] for c in categorias()["categorias"]]


def mapa_origen() -> dict[str, str]:
    """Categoría del dataset público (inglés) → categoría de Lukas (español)."""
    return {c["origen"]: c["nombre"] for c in categorias()["categorias"]}


def sin_categoria() -> str:
    return categorias()["sin_categoria"]


def tracking_uri() -> str:
    """URI de MLflow. Por defecto, una base SQLite local en la raíz del repo."""
    return os.getenv("MLFLOW_TRACKING_URI", f"sqlite:///{RAIZ / 'mlflow.db'}")


def ruta_db() -> Path:
    return ruta(os.getenv("LUKAS_DB_PATH", "data/lukas.db"))


def url_base_datos() -> str:
    """Base de datos de la app. DATABASE_URL (PostgreSQL) tiene prioridad; si no, SQLite local."""
    return os.getenv("DATABASE_URL") or f"sqlite:///{ruta_db()}"


@lru_cache(maxsize=1)
def finanzas() -> dict[str, Any]:
    return _leer_yaml("finanzas.yaml")
