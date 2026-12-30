"""SQLite: conexión, schema y migraciones ligeras."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from typing import Any, Generator, Iterable, Optional

from .paths import db_path, migrate_legacy_data

SCHEMA_VERSION = 5


def connect(path: Any = None) -> sqlite3.Connection:
    migrate_legacy_data()
    conn = sqlite3.connect(str(path or db_path()), timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    try:
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")
    except sqlite3.DatabaseError:
        # Algunos sistemas de archivos de red no soportan WAL; seguir en modo clásico.
        pass
    return conn


@contextmanager
def get_conn(path: Any = None) -> Generator[sqlite3.Connection, None, None]:
    conn = connect(path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def execute(query: str, params: Iterable[Any] = (), fetch: bool = False) -> Any:
    with get_conn() as conn:
        cur = conn.execute(query, tuple(params))
        if fetch:
            return cur.fetchall()
        if query.lstrip().upper().startswith("INSERT") and cur.lastrowid is not None:
            return cur.lastrowid
        return cur.rowcount


def execute_script(script: str) -> None:
    with get_conn() as conn:
        conn.executescript(script)


def table_columns(conn: sqlite3.Connection, table: str) -> set[str]:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return {r["name"] for r in rows}


def ensure_column(conn: sqlite3.Connection, table: str, column: str, decl: str) -> None:
    cols = table_columns(conn, table)
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {decl}")


def init_db(path: Any = None) -> None:
    migrate_legacy_data()
    with get_conn(path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS meta (
                key TEXT PRIMARY KEY,
                value TEXT
            );

            CREATE TABLE IF NOT EXISTS ingresos (
                id INTEGER PRIMARY KEY,
                fecha TEXT NOT NULL,
                descripcion TEXT NOT NULL,
                monto REAL NOT NULL,
                categoria TEXT,
                notas TEXT DEFAULT '',
                contacto_id INTEGER,
                created_at TEXT,
                updated_at TEXT,
                moneda TEXT DEFAULT '',
                monto_original REAL,
                tasa_cambio REAL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS egresos (
                id INTEGER PRIMARY KEY,
                fecha TEXT NOT NULL,
                descripcion TEXT NOT NULL,
                monto REAL NOT NULL,
                categoria TEXT,
                notas TEXT DEFAULT '',
                contacto_id INTEGER,
                created_at TEXT,
                updated_at TEXT,
                moneda TEXT DEFAULT '',
                monto_original REAL,
                tasa_cambio REAL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS cuentas_por_cobrar (
                id INTEGER PRIMARY KEY,
                fecha TEXT NOT NULL,
                descripcion TEXT NOT NULL,
                monto REAL NOT NULL,
                fecha_vencimiento TEXT,
                pagado INTEGER DEFAULT 0,
                cliente TEXT DEFAULT '',
                contacto_id INTEGER,
                created_at TEXT,
                updated_at TEXT
            );

            CREATE TABLE IF NOT EXISTS cuentas_por_pagar (
                id INTEGER PRIMARY KEY,
                fecha TEXT NOT NULL,
                descripcion TEXT NOT NULL,
                monto REAL NOT NULL,
                fecha_vencimiento TEXT,
                pagado INTEGER DEFAULT 0,
                proveedor TEXT DEFAULT '',
                contacto_id INTEGER,
                created_at TEXT,
                updated_at TEXT
            );

            CREATE TABLE IF NOT EXISTS categorias_ingresos (
                id INTEGER PRIMARY KEY,
                nombre TEXT NOT NULL UNIQUE,
                color TEXT DEFAULT '#3b82f6'
            );

            CREATE TABLE IF NOT EXISTS categorias_egresos (
                id INTEGER PRIMARY KEY,
                nombre TEXT NOT NULL UNIQUE,
                color TEXT DEFAULT '#ef4444'
            );

            CREATE TABLE IF NOT EXISTS contactos (
                id INTEGER PRIMARY KEY,
                nombre TEXT NOT NULL,
                tipo TEXT NOT NULL DEFAULT 'cliente',
                telefono TEXT DEFAULT '',
                notas TEXT DEFAULT '',
                created_at TEXT,
                updated_at TEXT
            );

            CREATE TABLE IF NOT EXISTS recibos (
                id INTEGER PRIMARY KEY,
                numero TEXT NOT NULL UNIQUE,
                fecha TEXT NOT NULL,
                concepto TEXT NOT NULL,
                monto REAL NOT NULL,
                contacto_id INTEGER,
                contacto_nombre TEXT DEFAULT '',
                tipo TEXT DEFAULT 'cobro',
                ref_tipo TEXT,
                ref_id INTEGER,
                pdf_path TEXT,
                created_at TEXT,
                updated_at TEXT
            );

            CREATE TABLE IF NOT EXISTS periodos_cerrados (
                id INTEGER PRIMARY KEY,
                anio_mes TEXT NOT NULL UNIQUE,
                cerrado_en TEXT NOT NULL,
                notas TEXT DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS productos (
                id INTEGER PRIMARY KEY,
                nombre TEXT NOT NULL,
                categoria TEXT DEFAULT '',
                precio_costo INTEGER DEFAULT 0,
                precio_venta INTEGER DEFAULT 0,
                stock INTEGER DEFAULT 0,
                stock_minimo INTEGER DEFAULT 0,
                moneda TEXT DEFAULT 'CUP',
                notas TEXT DEFAULT '',
                created_at TEXT,
                updated_at TEXT
            );

            CREATE TABLE IF NOT EXISTS inventario_movimientos (
                id INTEGER PRIMARY KEY,
                producto_id INTEGER,
                tipo TEXT NOT NULL,
                cantidad INTEGER NOT NULL,
                fecha TEXT NOT NULL,
                motivo TEXT DEFAULT '',
                notas TEXT DEFAULT '',
                factura_id INTEGER,
                created_at TEXT
            );

            CREATE TABLE IF NOT EXISTS empleados (
                id INTEGER PRIMARY KEY,
                nombre TEXT NOT NULL,
                cargo TEXT DEFAULT '',
                salario INTEGER DEFAULT 0,
                moneda TEXT DEFAULT 'CUP',
                activo INTEGER DEFAULT 1,
                notas TEXT DEFAULT '',
                created_at TEXT,
                updated_at TEXT
            );

            CREATE TABLE IF NOT EXISTS nomina_pagos (
                id INTEGER PRIMARY KEY,
                empleado_id INTEGER,
                fecha TEXT NOT NULL,
                monto INTEGER NOT NULL,
                moneda TEXT DEFAULT 'CUP',
                concepto TEXT DEFAULT '',
                notas TEXT DEFAULT '',
                egreso_id INTEGER,
                created_at TEXT
            );

            CREATE TABLE IF NOT EXISTS facturas (
                id INTEGER PRIMARY KEY,
                numero TEXT NOT NULL UNIQUE,
                fecha TEXT NOT NULL,
                fecha_vencimiento TEXT DEFAULT '',
                cliente TEXT DEFAULT '',
                contacto_id INTEGER,
                estado TEXT NOT NULL DEFAULT 'emitida',
                subtotal INTEGER NOT NULL DEFAULT 0,
                impuesto_pct REAL NOT NULL DEFAULT 0,
                impuesto INTEGER NOT NULL DEFAULT 0,
                total INTEGER NOT NULL DEFAULT 0,
                notas TEXT DEFAULT '',
                stock_descontado INTEGER NOT NULL DEFAULT 0,
                ingreso_id INTEGER,
                pdf_path TEXT,
                created_at TEXT,
                updated_at TEXT
            );

            CREATE TABLE IF NOT EXISTS factura_items (
                id INTEGER PRIMARY KEY,
                factura_id INTEGER NOT NULL REFERENCES facturas(id) ON DELETE CASCADE,
                descripcion TEXT NOT NULL,
                cantidad REAL NOT NULL DEFAULT 1,
                precio_unitario INTEGER NOT NULL DEFAULT 0,
                importe INTEGER NOT NULL DEFAULT 0,
                producto_id INTEGER
            );

            CREATE TABLE IF NOT EXISTS activos (
                id INTEGER PRIMARY KEY,
                nombre TEXT NOT NULL,
                simbolo TEXT DEFAULT '',
                tipo TEXT DEFAULT 'otro',
                cantidad REAL NOT NULL DEFAULT 0,
                precio_compra REAL NOT NULL DEFAULT 0,
                precio_actual REAL NOT NULL DEFAULT 0,
                notas TEXT DEFAULT '',
                created_at TEXT,
                updated_at TEXT
            );

            CREATE TABLE IF NOT EXISTS presupuestos (
                id INTEGER PRIMARY KEY,
                anio_mes TEXT NOT NULL,
                tipo TEXT NOT NULL DEFAULT 'egreso',
                categoria TEXT NOT NULL,
                monto INTEGER NOT NULL DEFAULT 0,
                created_at TEXT,
                updated_at TEXT,
                UNIQUE(anio_mes, tipo, categoria)
            );

            CREATE TABLE IF NOT EXISTS recurrentes (
                id INTEGER PRIMARY KEY,
                tipo TEXT NOT NULL DEFAULT 'egreso',
                descripcion TEXT NOT NULL,
                monto INTEGER NOT NULL DEFAULT 0,
                categoria TEXT DEFAULT 'Otros',
                frecuencia TEXT NOT NULL DEFAULT 'mensual',
                cada INTEGER NOT NULL DEFAULT 1,
                proxima_fecha TEXT NOT NULL,
                ultima_ejecucion TEXT,
                activo INTEGER NOT NULL DEFAULT 1,
                notas TEXT DEFAULT '',
                created_at TEXT,
                updated_at TEXT
            );

            CREATE TABLE IF NOT EXISTS auditoria (
                id INTEGER PRIMARY KEY,
                entidad TEXT NOT NULL,
                entidad_id INTEGER,
                accion TEXT NOT NULL,
                detalle TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS activos_historial (
                id INTEGER PRIMARY KEY,
                activo_id INTEGER NOT NULL,
                fecha TEXT NOT NULL,
                precio REAL NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_ingresos_fecha ON ingresos(fecha);
            CREATE INDEX IF NOT EXISTS idx_egresos_fecha ON egresos(fecha);
            CREATE INDEX IF NOT EXISTS idx_ingresos_cat ON ingresos(categoria);
            CREATE INDEX IF NOT EXISTS idx_egresos_cat ON egresos(categoria);
            CREATE INDEX IF NOT EXISTS idx_cc_venc ON cuentas_por_cobrar(fecha_vencimiento);
            CREATE INDEX IF NOT EXISTS idx_cp_venc ON cuentas_por_pagar(fecha_vencimiento);
            CREATE INDEX IF NOT EXISTS idx_presupuestos_mes ON presupuestos(anio_mes);
            CREATE INDEX IF NOT EXISTS idx_recurrentes_prox ON recurrentes(proxima_fecha);
            CREATE INDEX IF NOT EXISTS idx_auditoria_fecha ON auditoria(created_at);
            CREATE INDEX IF NOT EXISTS idx_activos_hist ON activos_historial(activo_id, fecha);
            CREATE INDEX IF NOT EXISTS idx_facturas_fecha ON facturas(fecha);
            CREATE INDEX IF NOT EXISTS idx_facturas_estado ON facturas(estado);
            CREATE INDEX IF NOT EXISTS idx_factura_items_fact ON factura_items(factura_id);
            CREATE INDEX IF NOT EXISTS idx_inv_mov_prod ON inventario_movimientos(producto_id, fecha);
            CREATE INDEX IF NOT EXISTS idx_nomina_emp ON nomina_pagos(empleado_id, fecha);
            """
        )

        # Migraciones de columnas para BDs legadas
        for table in ("ingresos", "egresos"):
            ensure_column(conn, table, "notas", "TEXT DEFAULT ''")
            ensure_column(conn, table, "contacto_id", "INTEGER")
            ensure_column(conn, table, "created_at", "TEXT")
            ensure_column(conn, table, "updated_at", "TEXT")
            ensure_column(conn, table, "moneda", "TEXT DEFAULT ''")
            ensure_column(conn, table, "monto_original", "REAL")
            ensure_column(conn, table, "tasa_cambio", "REAL DEFAULT 1")

        ensure_column(conn, "productos", "stock_minimo", "INTEGER DEFAULT 0")
        ensure_column(conn, "inventario_movimientos", "factura_id", "INTEGER")
        ensure_column(conn, "nomina_pagos", "egreso_id", "INTEGER")

        ensure_column(conn, "cuentas_por_cobrar", "cliente", "TEXT DEFAULT ''")
        ensure_column(conn, "cuentas_por_cobrar", "contacto_id", "INTEGER")
        ensure_column(conn, "cuentas_por_cobrar", "created_at", "TEXT")
        ensure_column(conn, "cuentas_por_cobrar", "updated_at", "TEXT")

        ensure_column(conn, "cuentas_por_pagar", "proveedor", "TEXT DEFAULT ''")
        ensure_column(conn, "cuentas_por_pagar", "contacto_id", "INTEGER")
        ensure_column(conn, "cuentas_por_pagar", "created_at", "TEXT")
        ensure_column(conn, "cuentas_por_pagar", "updated_at", "TEXT")

        ensure_column(conn, "contactos", "email", "TEXT DEFAULT ''")
        ensure_column(conn, "contactos", "created_at", "TEXT")
        ensure_column(conn, "contactos", "updated_at", "TEXT")
        ensure_column(conn, "recibos", "metodo_pago", "TEXT DEFAULT ''")
        ensure_column(conn, "recibos", "notas", "TEXT DEFAULT ''")
        ensure_column(conn, "recibos", "created_at", "TEXT")
        ensure_column(conn, "recibos", "updated_at", "TEXT")
        ensure_column(conn, "activos", "created_at", "TEXT")
        ensure_column(conn, "activos", "updated_at", "TEXT")

        # Categorías por defecto
        defaults_ing = [("Ventas", "#10b981"), ("Servicios", "#3b82f6"), ("Otros", "#64748b")]
        defaults_eg = [
            ("Operativos", "#ef4444"),
            ("Nómina", "#f59e0b"),
            ("Servicios", "#8b5cf6"),
            ("Otros", "#64748b"),
        ]
        for nombre, color in defaults_ing:
            conn.execute(
                "INSERT OR IGNORE INTO categorias_ingresos (nombre, color) VALUES (?, ?)",
                (nombre, color),
            )
        for nombre, color in defaults_eg:
            conn.execute(
                "INSERT OR IGNORE INTO categorias_egresos (nombre, color) VALUES (?, ?)",
                (nombre, color),
            )

        # Migración: convertir montos (REAL→ centavos enteros) una sola vez.

        fila = conn.execute("SELECT value FROM meta WHERE key=?", ("money_in_cents",)).fetchone()
        if not (fila and fila["value"] == "1"):
            for tabla in ("ingresos", "egresos", "cuentas_por_cobrar", "cuentas_por_pagar", "recibos"):
                conn.execute(
                    f"UPDATE {tabla} SET monto = CAST(ROUND(monto*100) AS INTEGER) WHERE monto < 120000000"
                )
            conn.execute(
                "INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)", ("money_in_cents", "1")
            )

        conn.execute(
            "INSERT OR REPLACE INTO meta (key, value) VALUES ('schema_version', ?)",
            (str(SCHEMA_VERSION),),
        )


def fetchone(query: str, params: Iterable[Any] = ()) -> Optional[sqlite3.Row]:
    with get_conn() as conn:
        return conn.execute(query, tuple(params)).fetchone()


def fetchall(query: str, params: Iterable[Any] = ()) -> list[sqlite3.Row]:
    with get_conn() as conn:
        return list(conn.execute(query, tuple(params)).fetchall())


def backup_to(dest_path: Any, source_path: Any = None) -> Any:
    """Copia consistente de la BD usando la API de backup de SQLite.

    Es segura incluso con WAL activo y con la aplicación abierta.
    """
    from pathlib import Path

    dest = Path(dest_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    src = sqlite3.connect(str(source_path or db_path()))
    try:
        dst = sqlite3.connect(str(dest))
        try:
            with dst:
                src.backup(dst)
        finally:
            dst.close()
    finally:
        src.close()
    return dest


def integrity_check(path: Any = None) -> dict[str, Any]:
    """Ejecuta ``PRAGMA integrity_check`` y devuelve un diagnóstico simple."""
    conn = sqlite3.connect(str(path or db_path()))
    try:
        filas = [r[0] for r in conn.execute("PRAGMA integrity_check").fetchall()]
        ok = filas == ["ok"]
        try:
            fk = conn.execute("PRAGMA foreign_key_check").fetchall()
        except sqlite3.DatabaseError:
            fk = []
        return {"ok": ok and not fk, "resultado": filas, "claves_foraneas": len(fk)}
    finally:
        conn.close()
