"""Cliente mínimo de la API nativa de Ollama, con trazas de MLflow.

Se usa la API nativa (/api/chat) y no la compatible con OpenAI porque permite
fijar el contexto (num_ctx), la semilla y el esquema JSON de la respuesta.
Cada llamada queda como un span de tipo LLM en MLflow con tokens y latencia.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import mlflow
import requests
import yaml

from lukas.config import RAIZ


@lru_cache(maxsize=1)
def config() -> dict[str, Any]:
    with open(RAIZ / "configs" / "extraccion.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


class ErrorOllama(Exception):
    """Ollama no está disponible o respondió con error."""


@dataclass
class RespuestaLLM:
    contenido: str
    modelo: str
    tokens_entrada: int
    tokens_salida: int
    segundos: float

    @property
    def tokens_por_segundo(self) -> float:
        return self.tokens_salida / self.segundos if self.segundos else 0.0


class ClienteOllama:
    def __init__(self, url: str | None = None, timeout: int | None = None):
        cfg = config()["ollama"]
        self.url = (url or os.getenv("LUKAS_OLLAMA_URL") or cfg["url"]).rstrip("/")
        self.timeout = timeout or cfg["timeout_segundos"]
        self.sesion = requests.Session()

    def _get(self, ruta: str) -> dict:
        try:
            r = self.sesion.get(f"{self.url}{ruta}", timeout=10)
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            raise ErrorOllama(
                f"No pude conectarme con Ollama en {self.url}. Abre la app de Ollama o corre `ollama serve`."
            ) from e

    def version(self) -> str:
        return self._get("/api/version").get("version", "desconocida")

    def modelos_instalados(self) -> set[str]:
        nombres = {m["name"] for m in self._get("/api/tags").get("models", [])}
        # "llama3.2:3b" y "llama3.2:3b-instruct..." cuentan; "modelo" sin etiqueta equivale a ":latest".
        return nombres | {n.removesuffix(":latest") for n in nombres}

    @mlflow.trace(span_type="LLM", name="ollama.chat")
    def chat(
        self,
        modelo: str,
        mensajes: list[dict[str, str]],
        esquema: dict | None = None,
        think: bool | str | None = None,
        opciones: dict | None = None,
    ) -> RespuestaLLM:
        cuerpo: dict[str, Any] = {
            "model": modelo,
            "messages": mensajes,
            "stream": False,
            "options": opciones or config()["opciones"],
            "keep_alive": "10m",
        }
        if esquema is not None:
            cuerpo["format"] = esquema
        if think is not None:
            cuerpo["think"] = think

        inicio = time.perf_counter()
        try:
            r = self.sesion.post(f"{self.url}/api/chat", json=cuerpo, timeout=self.timeout)
            if r.status_code == 400 and "think" in cuerpo and "think" in r.text.lower():
                # El modelo no admite el parámetro think: se repite sin él.
                cuerpo.pop("think")
                r = self.sesion.post(f"{self.url}/api/chat", json=cuerpo, timeout=self.timeout)
            if r.status_code == 404:
                raise ErrorOllama(f"El modelo {modelo} no está instalado. Corre: ollama pull {modelo}")
            r.raise_for_status()
        except requests.RequestException as e:
            raise ErrorOllama(f"Ollama falló con {modelo}: {e}") from e
        segundos = time.perf_counter() - inicio

        datos = r.json()
        respuesta = RespuestaLLM(
            contenido=datos.get("message", {}).get("content", ""),
            modelo=modelo,
            tokens_entrada=int(datos.get("prompt_eval_count") or 0),
            tokens_salida=int(datos.get("eval_count") or 0),
            segundos=segundos,
        )
        _anotar_span(respuesta, think=cuerpo.get("think"))
        return respuesta


def _anotar_span(respuesta: RespuestaLLM, think: Any) -> None:
    """Agrega al span activo los tokens y la velocidad para verlos en MLflow."""
    span = mlflow.get_current_active_span()
    if span is None:
        return
    span.set_attributes(
        {
            "modelo": respuesta.modelo,
            "think": str(think),
            "tokens_entrada": respuesta.tokens_entrada,
            "tokens_salida": respuesta.tokens_salida,
            "tokens_por_segundo": round(respuesta.tokens_por_segundo, 1),
        }
    )
    try:
        from mlflow.tracing.constant import SpanAttributeKey

        span.set_attribute(
            SpanAttributeKey.CHAT_USAGE,
            {
                "input_tokens": respuesta.tokens_entrada,
                "output_tokens": respuesta.tokens_salida,
                "total_tokens": respuesta.tokens_entrada + respuesta.tokens_salida,
            },
        )
    except (ImportError, AttributeError):
        pass
