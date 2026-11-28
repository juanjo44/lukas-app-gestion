"""Persistencia de cuentas y movimientos en SQLite.

Sprint 1 usa SQLite para correr sin instalar nada. La migración a PostgreSQL
está en el backlog (Sprint 4).
"""

from __future__ import annotations

import hashlib
import sqlite3
from collections import Counter
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

from lukas.config import ruta_db

TIPOS_CUENTA = {
    "ahorros": "Cuenta de ahorros",
    "corriente": "Cuenta corriente",
    "tarjeta_credito": "Tarjeta de crédito",
    "billetera": "Billetera digital",
    "efectivo": "Efectivo",
}
TIPOS_DEUDA = {"tarjeta_credito"}

ESQUEMA = """
CREATE TABLE IF NOT EXISTS cuentas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    tipo TEXT NOT NULL,
    entidad TEXT,
    saldo_inicial INTEGER NOT NULL DEFAULT 0,
    creada_en TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS importaciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cuenta_id INTEGER NOT NULL REFERENCES cuentas(id),
    archivo TEXT,
    filas_leidas INTEGER NOT NULL,
    filas_nuevas INTEGER NOT NULL,
    duplicadas INTEGER NOT NULL,
    errores INTEGER NOT NULL,
    creada_en TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS movimientos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cuenta_id INTEGER NOT NULL REFERENCES cuentas(id),
    fecha TEXT NOT NULL,
    descripcion TEXT NOT NULL,
    valor INTEGER NOT NULL,
    categoria TEXT NOT NULL,
    confianza REAL NOT NULL,
    fuente TEXT NOT NULL,
    requiere_revision INTEGER NOT NULL DEFAULT 0,
    huella TEXT NOT NULL UNIQUE,
    importacion_id INTEGER REFERENCES importaciones(id),
    creado_en TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_mov_cuenta_fecha ON movimientos(cuenta_id, fecha);
CREATE TABLE IF NOT EXISTS correcciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    movimiento_id INTEGER NOT NULL REFERENCES movimientos(id),
    descripcion TEXT NOT NULL,
    valor INTEGER NOT NULL,
    categoria_anterior TEXT NOT NULL,
    categoria_nueva TEXT NOT NULL,
    fuente_anterior TEXT NOT NULL,
    creada_en TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS predicciones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    creada_en TEXT NOT NULL,
    descripcion TEXT NOT NULL,
    valor INTEGER,
    categoria TEXT NOT NULL,
    confianza REAL NOT NULL,
    fuente TEXT NOT NULL,
    modelo_version TEXT
);
"""


def _ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


class Repositorio:
    def __init__(self, ruta: Path | str | None = None):
        self.ruta = Path(ruta) if ruta else ruta_db()
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        with self._conexion() as c:
            c.executescript(ESQUEMA)

    @contextmanager
    def _conexion(self):
        conexion = sqlite3.connect(self.ruta)
        conexion.row_factory = sqlite3.Row
        conexion.execute("PRAGMA foreign_keys = ON")
        try:
            yield conexion
            conexion.commit()
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()

    # Cuentas -----------------------------------------------------------------

    def crear_cuenta(self, nombre: str, tipo: str, entidad: str | None, saldo_inicial: int) -> dict:
        if tipo not in TIPOS_CUENTA:
            raise ValueError(f"Tipo de cuenta inválido: {tipo}")
        with self._conexion() as c:
            cur = c.execute(
                "INSERT INTO cuentas (nombre, tipo, entidad, saldo_inicial, creada_en) VALUES (?, ?, ?, ?, ?)",
                (nombre.strip(), tipo, (entidad or "").strip() or None, int(saldo_inicial), _ahora()),
            )
            nuevo_id = cur.lastrowid
        return self.obtener_cuenta(nuevo_id)

    def listar_cuentas(self) -> list[dict]:
        with self._conexion() as c:
            filas = c.execute(
                """
                SELECT cu.*, cu.saldo_inicial + COALESCE(SUM(m.valor), 0) AS saldo_actual,
                       COUNT(m.id) AS movimientos
                FROM cuentas cu LEFT JOIN movimientos m ON m.cuenta_id = cu.id
                GROUP BY cu.id ORDER BY cu.id
                """
            ).fetchall()
        return [dict(f) for f in filas]

    def obtener_cuenta(self, cuenta_id: int) -> dict | None:
        return next((c for c in self.listar_cuentas() if c["id"] == cuenta_id), None)

    def cuadre(self) -> dict:
        """Totales para el encabezado: lo que tienes, lo que debes y la diferencia."""
        cuentas = self.listar_cuentas()
        tienes = sum(c["saldo_actual"] for c in cuentas if c["tipo"] not in TIPOS_DEUDA)
        debes = sum(c["saldo_actual"] for c in cuentas if c["tipo"] in TIPOS_DEUDA)
        return {"tienes": tienes, "debes": debes, "neto": tienes + debes}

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
        with self._conexion() as c:
            cur = c.execute(
                "INSERT INTO importaciones (cuenta_id, archivo, filas_leidas, filas_nuevas, duplicadas, errores,"
                " creada_en) VALUES (?, ?, ?, 0, 0, ?, ?)",
                (cuenta_id, archivo, len(filas), errores, _ahora()),
            )
            importacion_id = cur.lastrowid
            for f in filas:
                clave = (f["fecha"], f["descripcion"].strip().upper(), f["valor"])
                ocurrencias[clave] += 1
                huella = self.huella(cuenta_id, f["fecha"], f["descripcion"], f["valor"], ocurrencias[clave])
                try:
                    c.execute(
                        """
                        INSERT INTO movimientos (cuenta_id, fecha, descripcion, valor, categoria, confianza, fuente,
                                                 requiere_revision, huella, importacion_id, creado_en)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            cuenta_id,
                            f["fecha"].isoformat(),
                            f["descripcion"].strip(),
                            f["valor"],
                            f["categoria"],
                            f["confianza"],
                            f["fuente"],
                            int(f["requiere_revision"]),
                            huella,
                            importacion_id,
                            _ahora(),
                        ),
                    )
                    nuevas += 1
                except sqlite3.IntegrityError:
                    duplicadas += 1
            c.execute(
                "UPDATE importaciones SET filas_nuevas = ?, duplicadas = ? WHERE id = ?",
                (nuevas, duplicadas, importacion_id),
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
        condiciones, parametros = [], []
        if cuenta_id is not None:
            condiciones.append("m.cuenta_id = ?")
            parametros.append(cuenta_id)
        if categoria:
            condiciones.append("m.categoria = ?")
            parametros.append(categoria)
        if desde:
            condiciones.append("m.fecha >= ?")
            parametros.append(desde.isoformat())
        if hasta:
            condiciones.append("m.fecha <= ?")
            parametros.append(hasta.isoformat())
        if solo_revision:
            condiciones.append("m.requiere_revision = 1")
        donde = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
        with self._conexion() as c:
            filas = c.execute(
                f"""
                SELECT m.id, m.cuenta_id, cu.nombre AS cuenta, m.fecha, m.descripcion, m.valor, m.categoria,
                       m.confianza, m.fuente, m.requiere_revision
                FROM movimientos m JOIN cuentas cu ON cu.id = m.cuenta_id
                {donde} ORDER BY m.fecha DESC, m.id DESC LIMIT ?
                """,  # noqa: S608 - las condiciones son fijas y los valores van como parámetros
                (*parametros, limite),
            ).fetchall()
        return [dict(f) | {"requiere_revision": bool(f["requiere_revision"])} for f in filas]

    def corregir_categoria(self, movimiento_id: int, categoria: str) -> dict:
        """Cambia la categoría y guarda la corrección: es una etiqueta para reentrenar."""
        with self._conexion() as c:
            fila = c.execute("SELECT * FROM movimientos WHERE id = ?", (movimiento_id,)).fetchone()
            if not fila:
                raise LookupError(f"No existe el movimiento {movimiento_id}")
            if fila["categoria"] != categoria:
                c.execute(
                    "INSERT INTO correcciones (movimiento_id, descripcion, valor, categoria_anterior, categoria_nueva,"
                    " fuente_anterior, creada_en) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        movimiento_id,
                        fila["descripcion"],
                        fila["valor"],
                        fila["categoria"],
                        categoria,
                        fila["fuente"],
                        _ahora(),
                    ),
                )
            c.execute(
                "UPDATE movimientos SET categoria = ?, fuente = 'usuario', confianza = 1.0, requiere_revision = 0"
                " WHERE id = ?",
                (categoria, movimiento_id),
            )
        return next(m for m in self.listar_movimientos(limite=100000) if m["id"] == movimiento_id)

    def resumen_por_categoria(self, cuenta_id: int | None = None, mes: str | None = None) -> list[dict]:
        condiciones, parametros = [], []
        if cuenta_id is not None:
            condiciones.append("cuenta_id = ?")
            parametros.append(cuenta_id)
        if mes:
            condiciones.append("substr(fecha, 1, 7) = ?")
            parametros.append(mes)
        donde = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""
        with self._conexion() as c:
            filas = c.execute(
                f"""
                SELECT categoria, COUNT(*) AS movimientos,
                       SUM(CASE WHEN valor < 0 THEN -valor ELSE 0 END) AS salidas,
                       SUM(CASE WHEN valor > 0 THEN valor ELSE 0 END) AS entradas
                FROM movimientos {donde} GROUP BY categoria ORDER BY salidas DESC
                """,  # noqa: S608
                parametros,
            ).fetchall()
        return [dict(f) for f in filas]

    # Monitoreo y reentrenamiento ---------------------------------------------

    def registrar_predicciones(
        self, items: list[tuple[str, int | None]], resultados: list, version: str | None
    ) -> None:
        ahora = _ahora()
        with self._conexion() as c:
            c.executemany(
                "INSERT INTO predicciones (creada_en, descripcion, valor, categoria, confianza, fuente, modelo_version)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    (ahora, d, v, r.categoria, r.confianza, r.fuente, version)
                    for (d, v), r in zip(items, resultados, strict=True)
                ],
            )

    def listar_correcciones(self) -> list[dict]:
        with self._conexion() as c:
            return [dict(f) for f in c.execute("SELECT * FROM correcciones ORDER BY id").fetchall()]

    def estadisticas_predicciones(self) -> dict:
        with self._conexion() as c:
            fila = c.execute(
                """
                SELECT COUNT(*) AS total,
                       AVG(CASE WHEN fuente = 'regla' THEN 1.0 ELSE 0 END) AS cobertura_reglas,
                       AVG(CASE WHEN fuente = 'modelo' THEN confianza END) AS confianza_media_modelo
                FROM predicciones
                """
            ).fetchone()
            correcciones = c.execute("SELECT COUNT(*) FROM correcciones").fetchone()[0]
        return dict(fila) | {"correcciones": correcciones}
