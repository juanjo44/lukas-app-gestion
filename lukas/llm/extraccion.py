"""Extracción de movimientos de un extracto en PDF con un modelo de lenguaje.

Flujo: PDF → texto por página (pdfplumber) → el modelo devuelve JSON con un esquema
fijo → se valida con Pydantic → filas con fecha, descripción y valor en pesos.
Si la respuesta no es un JSON válido se pide una corrección (un reintento).
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from datetime import date

import mlflow
from pydantic import BaseModel, Field, ValidationError, field_validator

from lukas.finanzas.extractos import FilaExtracto, parsear_fecha, parsear_monto
from lukas.llm.ollama import ClienteOllama, RespuestaLLM, config
from lukas.llm.pdf import leer_pdf

VERSION_PROMPT = "v1"

INSTRUCCIONES = """Eres un asistente que extrae movimientos de extractos bancarios colombianos.
Devuelve SOLO un JSON con esta forma:
{"movimientos": [{"fecha": "AAAA-MM-DD", "descripcion": "texto", "valor": numero}]}

Reglas:
1. Extrae TODOS los movimientos de la tabla de esta página, uno por fila, en el mismo orden.
2. NO incluyas saldos (saldo anterior, saldo final, nuevo saldo), totales, pago mínimo, fecha límite
   ni encabezados. La columna "Saldo" NO es el valor del movimiento.
3. "valor" es un número en pesos, sin puntos de miles ni símbolo $. Los montos colombianos usan
   punto para miles y coma para decimales: "1.234.567,00" es 1234567.
4. Signo del valor (convención de Lukas): negativo si sale plata o aumenta la deuda
   (compras, débitos, retiros, pagos a terceros, intereses, cuotas de manejo); positivo si entra plata
   (créditos, abonos, nómina, consignaciones) o si es un pago a la tarjeta de crédito.
   - Si hay columnas "Débitos" y "Créditos": débito negativo, crédito positivo.
   - En extractos de TARJETA DE CRÉDITO el banco imprime las compras en positivo: inviértelas
     (compras, intereses y cuota de manejo negativos; pagos recibidos positivos).
5. "fecha" en formato AAAA-MM-DD. Si la fecha no trae año, tómalo del periodo del encabezado.
6. "descripcion" tal como aparece, sin la referencia numérica ni las cuotas.
7. Si la página no tiene movimientos, devuelve {"movimientos": []}."""


class MovimientoLLM(BaseModel):
    fecha: date
    descripcion: str = Field(min_length=1)
    valor: float

    @field_validator("fecha", mode="before")
    @classmethod
    def _fecha_flexible(cls, v):
        if isinstance(v, str):
            try:
                return date.fromisoformat(v.strip())
            except ValueError:
                return parsear_fecha(v)
        return v

    @field_validator("valor", mode="before")
    @classmethod
    def _valor_flexible(cls, v):
        return parsear_monto(v) if isinstance(v, str) else v


class RespuestaMovimientos(BaseModel):
    movimientos: list[MovimientoLLM]


# Esquema sin referencias ($ref) para que Ollama lo convierta sin problemas en gramática.
ESQUEMA = {
    "type": "object",
    "properties": {
        "movimientos": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "fecha": {"type": "string"},
                    "descripcion": {"type": "string"},
                    "valor": {"type": "number"},
                },
                "required": ["fecha", "descripcion", "valor"],
            },
        }
    },
    "required": ["movimientos"],
}


@dataclass
class ResultadoExtraccion:
    modelo: str
    filas: list[FilaExtracto] = field(default_factory=list)
    errores: list[str] = field(default_factory=list)
    paginas: int = 0
    json_valido_primer_intento: int = 0  # páginas cuyo primer intento ya fue válido
    reintentos: int = 0
    tokens_entrada: int = 0
    tokens_salida: int = 0
    segundos: float = 0.0

    @property
    def tasa_json_valido(self) -> float:
        return self.json_valido_primer_intento / self.paginas if self.paginas else 0.0


def _json_de(texto: str) -> dict:
    """Saca el objeto JSON de la respuesta aunque venga con ```json, texto antes o después."""
    texto = texto.strip()
    texto = re.sub(r"^```(?:json)?\s*|\s*```$", "", texto)
    inicio, fin = texto.find("{"), texto.rfind("}")
    if inicio == -1 or fin == -1:
        raise ValueError("la respuesta no contiene un objeto JSON")
    return json.loads(texto[inicio : fin + 1])


def interpretar(texto: str) -> RespuestaMovimientos:
    return RespuestaMovimientos.model_validate(_json_de(texto))


def _mensajes(encabezado: str, pagina: str, numero: int, total: int) -> list[dict[str, str]]:
    usuario = (
        f"Encabezado del extracto:\n{encabezado}\n\n"
        f"Página {numero} de {total}:\n{pagina}\n\n"
        "Devuelve el JSON con los movimientos de esta página."
    )
    return [{"role": "system", "content": INSTRUCCIONES}, {"role": "user", "content": usuario}]


def _acumular(resultado: ResultadoExtraccion, r: RespuestaLLM) -> None:
    resultado.tokens_entrada += r.tokens_entrada
    resultado.tokens_salida += r.tokens_salida


@mlflow.trace(span_type="CHAIN", name="extraer_movimientos_pdf")
def extraer_pdf(
    contenido: bytes,
    modelo: str,
    cliente: ClienteOllama | None = None,
    think: bool | str | None = None,
) -> ResultadoExtraccion:
    cliente = cliente or ClienteOllama()
    documento = leer_pdf(contenido)
    resultado = ResultadoExtraccion(modelo=modelo, paginas=len(documento.paginas))
    reintentos_max = config()["reintentos_json"]
    inicio = time.perf_counter()
    linea = 0

    for n, pagina in enumerate(documento.paginas, start=1):
        mensajes = _mensajes(documento.encabezado, pagina, n, len(documento.paginas))
        respuesta = cliente.chat(modelo, mensajes, esquema=ESQUEMA, think=think)
        _acumular(resultado, respuesta)
        intento, interpretado = 0, None
        while True:
            try:
                interpretado = interpretar(respuesta.contenido)
                if intento == 0:
                    resultado.json_valido_primer_intento += 1
                break
            except (ValueError, ValidationError) as e:
                if intento >= reintentos_max:
                    resultado.errores.append(f"Página {n}: respuesta inválida del modelo ({str(e)[:120]})")
                    break
                intento += 1
                resultado.reintentos += 1
                mensajes = mensajes + [
                    {"role": "assistant", "content": respuesta.contenido[:4000]},
                    {
                        "role": "user",
                        "content": f"Tu respuesta no es válida ({str(e)[:200]}). Responde SOLO con el JSON pedido.",
                    },
                ]
                respuesta = cliente.chat(modelo, mensajes, esquema=ESQUEMA, think=think)
                _acumular(resultado, respuesta)

        if interpretado is None:
            continue
        for m in interpretado.movimientos:
            linea += 1
            resultado.filas.append(FilaExtracto(linea, m.fecha, m.descripcion.strip(), round(m.valor)))

    resultado.segundos = time.perf_counter() - inicio
    return resultado
