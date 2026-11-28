"""Servidor HTTP que imita la API de Ollama para probar sin GPU ni modelos.

Conoce la respuesta correcta de los extractos de prueba y simula tres "modelos":
- perfecto:1b  devuelve exactamente los movimientos de la página.
- ruidoso:1b   no invierte el signo en tarjetas, omite un movimiento y envuelve el JSON en ```.
- roto:1b      la primera respuesta no es JSON; al reintentar responde bien.
"""

from __future__ import annotations

import json
import re
import threading
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from lukas.config import RAIZ

CARPETA = RAIZ / "data" / "evaluacion" / "extractos_pdf"
MODELOS = ["perfecto:1b", "ruidoso:1b", "roto:1b"]


def _verdad(codigo: str) -> dict:
    return json.loads((CARPETA / f"extracto_{codigo}.json").read_text(encoding="utf-8"))


def _formatos(iso: str) -> tuple[str, ...]:
    d = date.fromisoformat(iso)
    return (iso, d.strftime("%d/%m/%Y"), d.strftime("%d/%m"))


def movimientos_de_pagina(texto_usuario: str) -> tuple[dict, list[dict]]:
    codigo = re.search(r"Extracto N\.º ([A-Z]-\d{2})", texto_usuario).group(1)
    verdad = _verdad(codigo)
    pagina = texto_usuario.split("Página", 1)[1]
    pendientes = list(verdad["movimientos"])
    encontrados = []
    for linea in pagina.splitlines():
        for i, m in enumerate(pendientes):
            if m["descripcion"] in linea and any(f in linea for f in _formatos(m["fecha"])):
                encontrados.append(pendientes.pop(i))
                break
    return verdad, encontrados


def responder(modelo: str, mensajes: list[dict]) -> str:
    usuario = next(m["content"] for m in mensajes if m["role"] == "user")
    verdad, movs = movimientos_de_pagina(usuario)
    if modelo == "roto:1b" and len(mensajes) == 2:
        return "Claro, aquí están los movimientos: fecha, descripción y valor."
    if modelo == "ruidoso:1b":
        if verdad["plantilla"].startswith("C"):
            movs = [m | {"valor": -m["valor"]} for m in movs]
        movs = movs[1:]
        return "```json\n" + json.dumps({"movimientos": movs}, ensure_ascii=False) + "\n```"
    return json.dumps({"movimientos": movs}, ensure_ascii=False)


class _Manejador(BaseHTTPRequestHandler):
    def log_message(self, *args):  # silencio
        pass

    def _json(self, codigo: int, datos: dict) -> None:
        cuerpo = json.dumps(datos).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        if self.path == "/api/version":
            return self._json(200, {"version": "falso-1.0"})
        if self.path == "/api/tags":
            return self._json(200, {"models": [{"name": m} for m in MODELOS]})
        return self._json(404, {"error": "no existe"})

    def do_POST(self):
        cuerpo = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path != "/api/chat":
            return self._json(404, {"error": "no existe"})
        if cuerpo["model"] not in MODELOS:
            return self._json(404, {"error": f"model '{cuerpo['model']}' not found"})
        if "think" in cuerpo:
            return self._json(400, {"error": f'"{cuerpo["model"]}" does not support thinking'})
        contenido = responder(cuerpo["model"], cuerpo["messages"])
        self._json(
            200,
            {
                "model": cuerpo["model"],
                "message": {"role": "assistant", "content": contenido},
                "prompt_eval_count": sum(len(m["content"]) // 4 for m in cuerpo["messages"]),
                "eval_count": len(contenido) // 4,
                "done": True,
            },
        )


class OllamaFalso:
    """Uso: with OllamaFalso() as url: ..."""

    def __enter__(self) -> str:
        self.servidor = ThreadingHTTPServer(("127.0.0.1", 0), _Manejador)
        self.hilo = threading.Thread(target=self.servidor.serve_forever, daemon=True)
        self.hilo.start()
        return f"http://127.0.0.1:{self.servidor.server_port}"

    def __exit__(self, *exc):
        self.servidor.shutdown()
        self.servidor.server_close()
