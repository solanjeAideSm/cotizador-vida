"""
Manejo de base de datos SQLite para cotizaciones.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ruta de la base de datos (se calcula desde la ubicación de este archivo)
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "cotizador.db"


def _ruta_db() -> Path:
    return DB_PATH


def obtener_conexion() -> sqlite3.Connection:
    ruta = _ruta_db()
    conn = sqlite3.connect(str(ruta))
    conn.row_factory = sqlite3.Row
    return conn


def inicializar_db() -> None:
    """
    Crea la tabla cotizaciones si no existe.
    """
    conn = obtener_conexion()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS cotizaciones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha TEXT NOT NULL,
                edad INTEGER NOT NULL,
                sexo TEXT NOT NULL,
                fumador TEXT NOT NULL,
                plazo INTEGER NOT NULL,
                suma_asegurada REAL NOT NULL,
                edad_ajustada INTEGER NOT NULL,
                prima_neta REAL NOT NULL,
                prima_muerte_accidental REAL NOT NULL,
                prima_invalidez REAL NOT NULL,
                prima_riesgo REAL NOT NULL,
                prima_tarifa_anual REAL NOT NULL,
                prima_mensual REAL NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def guardar_cotizacion(datos_entrada: Dict[str, Any], resultado: Dict[str, Any]) -> int:
    """
    Guarda una cotización y devuelve el id generado.
    """
    conn = obtener_conexion()
    try:
        cur = conn.cursor()
        fecha = datetime.now(timezone.utc).isoformat()
        cur.execute(
            """
            INSERT INTO cotizaciones (
                fecha, edad, sexo, fumador, plazo, suma_asegurada,
                edad_ajustada, prima_neta, prima_muerte_accidental, prima_invalidez,
                prima_riesgo, prima_tarifa_anual, prima_mensual
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                fecha,
                int(datos_entrada["edad"]),
                str(datos_entrada["sexo"]),
                str(datos_entrada["fumador"]),
                int(datos_entrada["plazo"]),
                float(datos_entrada["suma_asegurada"]),
                int(resultado["edad_ajustada"]),
                float(resultado["prima_neta"]),
                float(resultado["prima_muerte_accidental"]),
                float(resultado["prima_invalidez"]),
                float(resultado["prima_riesgo"]),
                float(resultado["prima_tarifa_anual"]),
                float(resultado["prima_mensual"]),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def listar_cotizaciones(limite: int = 50) -> List[Dict[str, Any]]:
    conn = obtener_conexion()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, fecha, edad, sexo, fumador, plazo, suma_asegurada,
                   edad_ajustada, prima_neta, prima_muerte_accidental, prima_invalidez,
                   prima_riesgo, prima_tarifa_anual, prima_mensual
            FROM cotizaciones
            ORDER BY id DESC
            LIMIT ?
            """,
            (limite,),
        )
        rows = cur.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def obtener_cotizacion(cotizacion_id: int) -> Optional[Dict[str, Any]]:
    conn = obtener_conexion()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, fecha, edad, sexo, fumador, plazo, suma_asegurada,
                   edad_ajustada, prima_neta, prima_muerte_accidental, prima_invalidez,
                   prima_riesgo, prima_tarifa_anual, prima_mensual
            FROM cotizaciones
            WHERE id = ?
            """,
            (cotizacion_id,),
        )
        row = cur.fetchone()
        if row is None:
            return None
        return dict(row)
    finally:
        conn.close()


def eliminar_cotizacion(cotizacion_id: int) -> bool:
    conn = obtener_conexion()
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM cotizaciones WHERE id = ?", (cotizacion_id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()