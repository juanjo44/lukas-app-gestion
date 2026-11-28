"""Persistencia de cuentas, movimientos y deudas.

Funciona con SQLite (por defecto, sin instalar nada) o con PostgreSQL (Docker o un
servidor), según la variable DATABASE_URL. Se usa SQLAlchemy Core con SQL portable.
"""

from __future__ import annotations

import hashlib
from collections import Counter
from datetime import date, datetime
from pathlib import Path

from sqlalchemy import (
    BigInteger,
    Column,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    event,
    insert,
    text,
)
from sqlalchemy.engine import Engine

from lukas.config import url_base_datos

TIPOS_CUENTA = {
    "ahorros": "Cuenta de ahorros",
    "corriente": "Cuenta corriente",
    "tarjeta_credito": "Tarjeta de crédito",
    "billetera": "Billetera digital",
    "efectivo": "Efectivo",
    "inversion": "Inversión (CDT, fondo, acciones)",
}
TIPOS_DEUDA_CUENTA = {"tarjeta_credito"}
TIPOS_INVERSION = {"inversion"}

TIPOS_DEUDA = {
    "tarjeta_credito": "Tarjeta de crédito",
    "libre_inversion": "Crédito de libre inversión",
    "vehiculo": "Crédito de vehículo",
    "vivienda": "Crédito de vivienda",
    "libranza": "Libranza",
    "educativo": "Crédito educativo",
    "otro": "Otra deuda",
}

metadata = MetaData()

cuentas = Table(
    "cuentas",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("nombre", String(80), nullable=False),
    Column("tipo", String(30), nullable=False),
    Column("entidad", String(80)),
    Column("saldo_inicial", BigInteger, nullable=False, default=0),
    Column("creada_en", String(19), nullable=False),
)

importaciones = Table(
    "importaciones",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("cuenta_id", Integer, ForeignKey("cuentas.id"), nullable=False),
    Column("archivo", String(255)),
    Column("filas_leidas", Integer, nullable=False),
    Column("filas_nuevas", Integer, nullable=False),
    Column("duplicadas", Integer, nullable=False),
    Column("errores", Integer, nullable=False),
    Column("creada_en", String(19), nullable=False),
)

movimientos = Table(
    "movimientos",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("cuenta_id", Integer, ForeignKey("cuentas.id"), nullable=False, index=True),
    Column("fecha", String(10), nullable=False, index=True),
    Column("descripcion", Text, nullable=False),
    Column("valor", BigInteger, nullable=False),
    Column("categoria", String(40), nullable=False),
    Column("confianza", Float, nullable=False),
    Column("fuente", String(10), nullable=False),
    Column("requiere_revision", Integer, nullable=False, default=0),
    Column("huella", String(64), nullable=False, unique=True),
    Column("importacion_id", Integer, ForeignKey("importaciones.id")),
    Column("creado_en", String(19), nullable=False),
)

correcciones = Table(
    "correcciones",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("movimiento_id", Integer, ForeignKey("movimientos.id"), nullable=False),
    Column("descripcion", Text, nullable=False),
    Column("valor", BigInteger, nullable=False),
    Column("categoria_anterior", String(40), nullable=False),
    Column("categoria_nueva", String(40), nullable=False),
    Column("fuente_anterior", String(10), nullable=False),
    Column("creada_en", String(19), nullable=False),
)

predicciones = Table(
    "predicciones",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("creada_en", String(19), nullable=False),
    Column("descripcion", Text, nullable=False),
    Column("valor", BigInteger),
    Column("categoria", String(40), nullable=False),
    Column("confianza", Float, nullable=False),
    Column("fuente", String(10), nullable=False),
    Column("modelo_version", String(20)),
)

deudas = Table(
    "deudas",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("cuenta_id", Integer, ForeignKey("cuentas.id")),  # tarjeta vinculada: el saldo sale de la cuenta
    Column("nombre", String(80), nullable=False),
    Column("tipo", String(30), nullable=False),
    Column("entidad", String(80)),
    Column("saldo", BigInteger, nullable=False, default=0),  # pesos que se deben (positivo)
    Column("tasa_ea", Float, nullable=False),  # porcentaje efectivo anual, p. ej. 26.5
    Column("cuota_minima", BigInteger, nullable=False),
    Column("plazo_meses", Integer),
    Column("dia_corte", Integer),
    Column("dia_pago", Integer),
    Column("creada_en", String(19), nullable=False),
)


def _ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _url(destino: Path | str | None) -> str:
    """Acepta una URL de SQLAlchemy o la ruta de un archivo SQLite."""
    if destino is None:
        return url_base_datos()
    destino = str(destino)
    if "://" in destino:
        return destino
    return f"sqlite:///{destino}"


def _crear_motor(url: str) -> Engine:
    if url.startswith("sqlite"):
        ruta = url.removeprefix("sqlite:///")
        if ruta and ruta != ":memory:":
            Path(ruta).parent.mkdir(parents=True, exist_ok=True)
        motor = create_engine(url, connect_args={"check_same_thread": False})

        @event.listens_for(motor, "connect")
        def _llaves_foraneas(conexion, _):
            conexion.execute("PRAGMA foreign_keys = ON")

        return motor
    return create_engine(url, pool_pre_ping=True)


def _filas(resultado) -> list[dict]:
    return [dict(f) for f in resultado.mappings().all()]


class Repositorio:
    def __init__(self, destino: Path | str | None = None):
        self.url = _url(destino)
        self.motor = _crear_motor(self.url)
        metadata.create_all(self.motor)

    @property
    def dialecto(self) -> str:
        return self.motor.dialect.name

    # Cuentas -----------------------------------------------------------------

    def crear_cuenta(self, nombre: str, tipo: str, entidad: str | None, saldo_inicial: int) -> dict:
        if tipo not in TIPOS_CUENTA:
            raise ValueError(f"Tipo de cuenta inválido: {tipo}")
        with self.motor.begin() as c:
            nuevo_id = c.execute(
                insert(cuentas)
                .values(
                    nombre=nombre.strip(),
                    tipo=tipo,
                    entidad=(entidad or "").strip() or None,
                    saldo_inicial=int(saldo_inicial),
                    creada_en=_ahora(),
                )
                .returning(cuentas.c.id)
            ).scalar_one()
        return self.obtener_cuenta(nuevo_id)

    def listar_cuentas(self) -> list[dict]:
        with self.motor.connect() as c:
            filas = _filas(
                c.execute(
                    text(
                        """
                        SELECT cu.id, cu.nombre, cu.tipo, cu.entidad, cu.saldo_inicial, cu.creada_en,
                               CAST(cu.saldo_inicial + COALESCE(SUM(m.valor), 0) AS BIGINT) AS saldo_actual,
                               COUNT(m.id) AS movimientos
                        FROM cuentas cu LEFT JOIN movimientos m ON m.cuenta_id = cu.id
                        GROUP BY cu.id, cu.nombre, cu.tipo, cu.entidad, cu.saldo_inicial, cu.creada_en
                        ORDER BY cu.id
                        """
                    )
                )
            )
        return [f | {"saldo_actual": int(f["saldo_actual"]), "movimientos": int(f["movimientos"])} for f in filas]

    def obtener_cuenta(self, cuenta_id: int) -> dict | None:
        return next((c for c in self.listar_cuentas() if c["id"] == cuenta_id), None)

    def cuadre(self) -> dict:
        """Lo que tienes, tus inversiones, lo que debes y tu patrimonio."""
        lista = self.listar_cuentas()
        tienes = sum(c["saldo_actual"] for c in lista if c["tipo"] not in TIPOS_DEUDA_CUENTA | TIPOS_INVERSION)
        inversiones = sum(c["saldo_actual"] for c in lista if c["tipo"] in TIPOS_INVERSION)
        debes_tarjetas = sum(c["saldo_actual"] for c in lista if c["tipo"] in TIPOS_DEUDA_CUENTA)
        debes_creditos = -sum(d["saldo"] for d in self.listar_deudas() if d["cuenta_id"] is None)
        debes = debes_tarjetas + debes_creditos
        return {
            "tienes": tienes,
            "inversiones": inversiones,
            "debes_tarjetas": debes_tarjetas,
            "debes_creditos": debes_creditos,
            "debes": debes,
            "neto": tienes + inversiones + debes,
        }

    # Movimientos -------------------------------------------------------------

    @staticmethod
    def huella(cuenta_id: int, fecha: date, descripcion: str, valor: int, ocurrencia: int) -> str:
        base = f"{cuenta_id}|{fecha.isoformat()}|{descripcion.strip().upper()}|{valor}|{ocurrencia}"
        return hashlib.sha256(base.encode()).hexdigest()

    def importar(self, cuenta_id: int, archivo: str, filas: list[dict], errores: int = 0) -> dict:
        """Guarda movimientos ya categorizados. Omite los que ya existían (misma huella)."""
        if not self.obtener_cuenta(cuenta_id):
            raise LookupError(f"No existe la cuenta {cuenta_id}")
        ocurrencias: Counter = Counter()
        nuevas = duplicadas = 0
        sql = text(
            """
            INSERT INTO movimientos (cuenta_id, fecha, descripcion, valor, categoria, confianza, fuente,
                                     requiere_revision, huella, importacion_id, creado_en)
            VALUES (:cuenta_id, :fecha, :descripcion, :valor, :categoria, :confianza, :fuente,
                    :requiere_revision, :huella, :importacion_id, :creado_en)
            ON CONFLICT (huella) DO NOTHING
            """
        )
        with self.motor.begin() as c:
            importacion_id = c.execute(
                insert(importaciones)
                .values(
                    cuenta_id=cuenta_id,
                    archivo=archivo,
                    filas_leidas=len(filas),
                    filas_nuevas=0,
                    duplicadas=0,
                    errores=errores,
                    creada_en=_ahora(),
                )
                .returning(importaciones.c.id)
            ).scalar_one()
            for f in filas:
                clave = (f["fecha"], f["descripcion"].strip().upper(), f["valor"])
                ocurrencias[clave] += 1
                resultado = c.execute(
                    sql,
                    {
                        "cuenta_id": cuenta_id,
                        "fecha": f["fecha"].isoformat(),
                        "descripcion": f["descripcion"].strip(),
                        "valor": int(f["valor"]),
                        "categoria": f["categoria"],
                        "confianza": float(f["confianza"]),
                        "fuente": f["fuente"],
                        "requiere_revision": int(f["requiere_revision"]),
                        "huella": self.huella(cuenta_id, f["fecha"], f["descripcion"], f["valor"], ocurrencias[clave]),
                        "importacion_id": importacion_id,
                        "creado_en": _ahora(),
                    },
                )
                if resultado.rowcount == 1:
                    nuevas += 1
                else:
                    duplicadas += 1
            c.execute(
                importaciones.update()
                .where(importaciones.c.id == importacion_id)
                .values(filas_nuevas=nuevas, duplicadas=duplicadas)
            )
        return {"importacion_id": importacion_id, "filas_nuevas": nuevas, "duplicadas": duplicadas}

    def listar_movimientos(
        self,
        cuenta_id: int | None = None,
        categoria: str | None = None,
        desde: date | None = None,
        hasta: date | None = None,
        solo_revision: bool = False,
        limite: int = 500,
    ) -> list[dict]:
        condiciones, parametros = [], {"limite": limite}
        if cuenta_id is not None:
            condiciones.append("m.cuenta_id = :cuenta_id")
            parametros["cuenta_id"] = cuenta_id
        if categoria:
            condiciones.append("m.categoria = :categoria")
            parametros["categoria"] = categoria
        if desde:
            condiciones.append("m.fecha >= :desde")
            parametros["desde"] = desde.isoformat()
        if hasta:
            condiciones.append("m.fecha <= :hasta")
            parametros["hasta"] = hasta.isoformat()
        if solo_revision:
            condiciones.append("m.requiere_revision = 1")
        donde = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
        with self.motor.connect() as c:
            filas = _filas(
                c.execute(
                    text(
                        f"""
                        SELECT m.id, m.cuenta_id, cu.nombre AS cuenta, m.fecha, m.descripcion, m.valor, m.categoria,
                               m.confianza, m.fuente, m.requiere_revision
                        FROM movimientos m JOIN cuentas cu ON cu.id = m.cuenta_id
                        {donde} ORDER BY m.fecha DESC, m.id DESC LIMIT :limite
                        """  # noqa: S608 - las condiciones son fijas y los valores van como parámetros
                    ),
                    parametros,
                )
            )
        return [f | {"requiere_revision": bool(f["requiere_revision"])} for f in filas]

    def corregir_categoria(self, movimiento_id: int, categoria: str) -> dict:
        """Cambia la categoría y guarda la corrección: es una etiqueta para reentrenar."""
        with self.motor.begin() as c:
            fila = c.execute(movimientos.select().where(movimientos.c.id == movimiento_id)).mappings().first()
            if not fila:
                raise LookupError(f"No existe el movimiento {movimiento_id}")
            if fila["categoria"] != categoria:
                c.execute(
                    insert(correcciones).values(
                        movimiento_id=movimiento_id,
                        descripcion=fila["descripcion"],
                        valor=fila["valor"],
                        categoria_anterior=fila["categoria"],
                        categoria_nueva=categoria,
                        fuente_anterior=fila["fuente"],
                        creada_en=_ahora(),
                    )
                )
            c.execute(
                movimientos.update()
                .where(movimientos.c.id == movimiento_id)
                .values(categoria=categoria, fuente="usuario", confianza=1.0, requiere_revision=0)
            )
        return next(m for m in self.listar_movimientos(limite=100000) if m["id"] == movimiento_id)

    def resumen_por_categoria(self, cuenta_id: int | None = None, mes: str | None = None) -> list[dict]:
        condiciones, parametros = [], {}
        if cuenta_id is not None:
            condiciones.append("cuenta_id = :cuenta_id")
            parametros["cuenta_id"] = cuenta_id
        if mes:
            condiciones.append("substr(fecha, 1, 7) = :mes")
            parametros["mes"] = mes
        donde = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
        with self.motor.connect() as c:
            filas = _filas(
                c.execute(
                    text(
                        f"""
                        SELECT categoria, COUNT(*) AS movimientos,
                               CAST(SUM(CASE WHEN valor < 0 THEN -valor ELSE 0 END) AS BIGINT) AS salidas,
                               CAST(SUM(CASE WHEN valor > 0 THEN valor ELSE 0 END) AS BIGINT) AS entradas
                        FROM movimientos {donde} GROUP BY categoria ORDER BY salidas DESC
                        """  # noqa: S608
                    ),
                    parametros,
                )
            )
        return [{k: (int(v) if k != "categoria" else v) for k, v in f.items()} for f in filas]

    # Deudas ------------------------------------------------------------------

    def crear_deuda(self, datos: dict) -> dict:
        if datos["tipo"] not in TIPOS_DEUDA:
            raise ValueError(f"Tipo de deuda inválido: {datos['tipo']}")
        if datos.get("cuenta_id") is not None:
            cuenta = self.obtener_cuenta(datos["cuenta_id"])
            if not cuenta:
                raise LookupError(f"No existe la cuenta {datos['cuenta_id']}")
            if cuenta["tipo"] not in TIPOS_DEUDA_CUENTA:
                raise ValueError("Solo se puede vincular una cuenta de tipo tarjeta de crédito")
        valores = {
            "cuenta_id": datos.get("cuenta_id"),
            "nombre": datos["nombre"].strip(),
            "tipo": datos["tipo"],
            "entidad": (datos.get("entidad") or "").strip() or None,
            "saldo": int(datos.get("saldo") or 0),
            "tasa_ea": float(datos["tasa_ea"]),
            "cuota_minima": int(datos["cuota_minima"]),
            "plazo_meses": datos.get("plazo_meses"),
            "dia_corte": datos.get("dia_corte"),
            "dia_pago": datos.get("dia_pago"),
            "creada_en": _ahora(),
        }
        with self.motor.begin() as c:
            nuevo_id = c.execute(insert(deudas).values(**valores).returning(deudas.c.id)).scalar_one()
        return self.obtener_deuda(nuevo_id)

    def listar_deudas(self) -> list[dict]:
        """Deudas con su saldo efectivo: si están vinculadas a una tarjeta, el saldo sale de sus movimientos."""
        saldos_cuentas = {c["id"]: c["saldo_actual"] for c in self.listar_cuentas()}
        with self.motor.connect() as c:
            filas = _filas(c.execute(deudas.select().order_by(deudas.c.id)))
        for f in filas:
            if f["cuenta_id"] is not None:
                f["saldo"] = max(0, -saldos_cuentas.get(f["cuenta_id"], 0))
            f["saldo"] = int(f["saldo"])
            f["cuota_minima"] = int(f["cuota_minima"])
        return filas

    def obtener_deuda(self, deuda_id: int) -> dict | None:
        return next((d for d in self.listar_deudas() if d["id"] == deuda_id), None)

    def eliminar_deuda(self, deuda_id: int) -> None:
        with self.motor.begin() as c:
            if c.execute(deudas.delete().where(deudas.c.id == deuda_id)).rowcount == 0:
                raise LookupError(f"No existe la deuda {deuda_id}")

    # Monitoreo y reentrenamiento ---------------------------------------------

    def registrar_predicciones(
        self, items: list[tuple[str, int | None]], resultados: list, version: str | None
    ) -> None:
        if not items:
            return
        ahora = _ahora()
        with self.motor.begin() as c:
            c.execute(
                insert(predicciones),
                [
                    {
                        "creada_en": ahora,
                        "descripcion": d,
                        "valor": v,
                        "categoria": r.categoria,
                        "confianza": r.confianza,
                        "fuente": r.fuente,
                        "modelo_version": version,
                    }
                    for (d, v), r in zip(items, resultados, strict=True)
                ],
            )

    def listar_correcciones(self) -> list[dict]:
        with self.motor.connect() as c:
            return _filas(c.execute(correcciones.select().order_by(correcciones.c.id)))

    def estadisticas_predicciones(self) -> dict:
        with self.motor.connect() as c:
            fila = (
                c.execute(
                    text(
                        """
                        SELECT COUNT(*) AS total,
                               AVG(CASE WHEN fuente = 'regla' THEN 1.0 ELSE 0 END) AS cobertura_reglas,
                               AVG(CASE WHEN fuente = 'modelo' THEN confianza END) AS confianza_media_modelo
                        FROM predicciones
                        """
                    )
                )
                .mappings()
                .one()
            )
            total_correcciones = c.execute(text("SELECT COUNT(*) FROM correcciones")).scalar_one()
        convertir = lambda v: float(v) if v is not None else None  # noqa: E731 - PostgreSQL devuelve Decimal
        return {
            "total": int(fila["total"]),
            "cobertura_reglas": convertir(fila["cobertura_reglas"]),
            "confianza_media_modelo": convertir(fila["confianza_media_modelo"]),
            "correcciones": int(total_correcciones),
        }
