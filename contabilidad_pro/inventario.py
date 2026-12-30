"""Inventario: productos, stock y movimientos (entradas, salidas y ajustes).

El stock se guarda en ``productos.stock`` (unidades enteras) y cada cambio
queda registrado en ``inventario_movimientos`` para tener trazabilidad.
"""

from __future__ import annotations

import datetime as dt
import sqlite3
from typing import Any, Optional

from . import db
from .models import _audit, _now, validate_fecha
from .numeros import parse_numero

TIPOS_MOVIMIENTO = {
    "entrada": "Entrada",
    "salida": "Salida",
    "ajuste": "Ajuste",
}


def _monto_cents(valor: Any, permitir_cero: bool = True) -> int:
    if isinstance(valor, str):
        texto = valor.strip()
        if not texto:
            return 0
        numero = parse_numero(texto)
    else:
        numero = float(valor or 0)
    if numero < 0:
        raise ValueError("El precio no puede ser negativo")
    if numero == 0 and not permitir_cero:
        raise ValueError("El precio debe ser mayor a cero")
    return int(round(numero * 100))


def _entero(valor: Any, campo: str = "La cantidad") -> int:
    if isinstance(valor, str):
        texto = valor.strip()
        if not texto:
            raise ValueError(f"{campo} es obligatoria")
        numero = parse_numero(texto)
    else:
        numero = float(valor if valor is not None else 0)
    redondeado = int(round(numero))
    if abs(numero - redondeado) > 1e-6:
        raise ValueError(f"{campo} debe ser un número entero (unidades)")
    return redondeado


def _fila_a_dict(row: sqlite3.Row) -> dict[str, Any]:
    d = dict(row)
    stock = int(d.get("stock") or 0)
    costo = int(d.get("precio_costo") or 0)
    venta = int(d.get("precio_venta") or 0)
    minimo = int(d.get("stock_minimo") or 0)
    d["valor_costo"] = stock * costo
    d["valor_venta"] = stock * venta
    d["bajo_stock"] = stock <= minimo
    return d


# ---------- Productos ----------

def listar_productos(
    q: str = "",
    categoria: Optional[str] = None,
    solo_bajo_stock: bool = False,
) -> list[dict[str, Any]]:
    sql = "SELECT * FROM productos WHERE 1=1"
    params: list[Any] = []
    q = (q or "").strip()
    if q:
        sql += " AND (nombre LIKE ? OR categoria LIKE ? OR notas LIKE ?)"
        like = f"%{q}%"
        params += [like, like, like]
    if categoria:
        sql += " AND categoria = ?"
        params.append(categoria)
    sql += " ORDER BY nombre COLLATE NOCASE"
    filas = [_fila_a_dict(r) for r in db.fetchall(sql, params)]
    if solo_bajo_stock:
        filas = [f for f in filas if f["bajo_stock"]]
    return filas


def get_producto(producto_id: int) -> Optional[sqlite3.Row]:
    return db.fetchone("SELECT * FROM productos WHERE id=?", (producto_id,))


def categorias_productos() -> list[str]:
    return [
        r["categoria"]
        for r in db.fetchall(
            "SELECT DISTINCT categoria FROM productos WHERE categoria IS NOT NULL AND TRIM(categoria) <> '' ORDER BY categoria COLLATE NOCASE"
        )
    ]


def _validar_nombre(nombre: str, excluir_id: Optional[int] = None) -> str:
    nombre = (nombre or "").strip()
    if not nombre:
        raise ValueError("El nombre del producto es obligatorio")
    sql = "SELECT id FROM productos WHERE lower(nombre) = lower(?)"
    params: list[Any] = [nombre]
    if excluir_id is not None:
        sql += " AND id <> ?"
        params.append(excluir_id)
    if db.fetchone(sql, params):
        raise ValueError(f"Ya existe un producto llamado «{nombre}»")
    return nombre


def crear_producto(
    nombre: str,
    categoria: str = "",
    precio_costo: Any = 0,
    precio_venta: Any = 0,
    stock_inicial: Any = 0,
    stock_minimo: Any = 0,
    moneda: str = "",
    notas: str = "",
) -> int:
    """Crea un producto. Si ``stock_inicial`` > 0 registra una entrada «Stock inicial»."""
    nombre = _validar_nombre(nombre)
    costo = _monto_cents(precio_costo)
    venta = _monto_cents(precio_venta)
    inicial = _entero(stock_inicial, "El stock inicial") if stock_inicial not in (None, "") else 0
    if inicial < 0:
        raise ValueError("El stock inicial no puede ser negativo")
    minimo = _entero(stock_minimo, "El stock mínimo") if stock_minimo not in (None, "") else 0
    if minimo < 0:
        raise ValueError("El stock mínimo no puede ser negativo")
    now = _now()
    with db.get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO productos
               (nombre, categoria, precio_costo, precio_venta, stock, stock_minimo, moneda, notas, created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (
                nombre,
                (categoria or "").strip(),
                costo,
                venta,
                0,
                minimo,
                (moneda or "").strip().upper(),
                (notas or "").strip(),
                now,
                now,
            ),
        )
        pid = int(cur.lastrowid)
        if inicial > 0:
            hoy = dt.date.today().strftime("%Y-%m-%d")
            _registrar_movimiento_conn(
                conn, pid, "entrada", inicial, hoy, motivo="Stock inicial"
            )
    _audit("producto", pid, "crear", f"{nombre} stock={inicial} costo={costo} venta={venta}")
    return pid


def actualizar_producto(
    producto_id: int,
    nombre: str,
    categoria: str = "",
    precio_costo: Any = 0,
    precio_venta: Any = 0,
    stock_minimo: Any = 0,
    moneda: str = "",
    notas: str = "",
) -> None:
    old = get_producto(producto_id)
    if not old:
        raise ValueError("Producto no encontrado")
    nombre = _validar_nombre(nombre, excluir_id=producto_id)
    costo = _monto_cents(precio_costo)
    venta = _monto_cents(precio_venta)
    minimo = _entero(stock_minimo, "El stock mínimo") if stock_minimo not in (None, "") else 0
    if minimo < 0:
        raise ValueError("El stock mínimo no puede ser negativo")
    db.execute(
        """UPDATE productos SET nombre=?, categoria=?, precio_costo=?, precio_venta=?,
           stock_minimo=?, moneda=?, notas=?, updated_at=? WHERE id=?""",
        (
            nombre,
            (categoria or "").strip(),
            costo,
            venta,
            minimo,
            (moneda or "").strip().upper(),
            (notas or "").strip(),
            _now(),
            producto_id,
        ),
    )
    _audit("producto", producto_id, "actualizar", nombre)


def eliminar_producto(producto_id: int, forzar: bool = False) -> None:
    old = get_producto(producto_id)
    if not old:
        return
    movs = db.fetchone(
        "SELECT COUNT(*) AS n FROM inventario_movimientos WHERE producto_id=?", (producto_id,)
    )["n"]
    if movs and not forzar:
        raise ValueError(
            f"El producto «{old['nombre']}» tiene {movs} movimiento(s) de inventario. "
            "Confirme para eliminar también su historial."
        )
    with db.get_conn() as conn:
        conn.execute("DELETE FROM inventario_movimientos WHERE producto_id=?", (producto_id,))
        conn.execute("DELETE FROM productos WHERE id=?", (producto_id,))
    _audit("producto", producto_id, "eliminar", old["nombre"])


# ---------- Movimientos de inventario ----------

def _registrar_movimiento_conn(
    conn: sqlite3.Connection,
    producto_id: int,
    tipo: str,
    cantidad: Any,
    fecha: str,
    motivo: str = "",
    notas: str = "",
    factura_id: Optional[int] = None,
) -> int:
    tipo = (tipo or "").strip().lower()
    if tipo not in TIPOS_MOVIMIENTO:
        raise ValueError("Tipo de movimiento inválido (entrada, salida o ajuste)")
    cant = _entero(cantidad)
    if tipo in ("entrada", "salida") and cant <= 0:
        raise ValueError("La cantidad debe ser mayor a cero")
    if tipo == "ajuste" and cant == 0:
        raise ValueError("El ajuste no puede ser cero")

    prod = conn.execute("SELECT * FROM productos WHERE id=?", (producto_id,)).fetchone()
    if not prod:
        raise ValueError("Producto no encontrado")
    stock_actual = int(prod["stock"] or 0)
    if tipo == "entrada":
        delta = cant
        guardar = cant
    elif tipo == "salida":
        delta = -cant
        guardar = cant
    else:
        delta = cant
        guardar = cant
    nuevo = stock_actual + delta
    if nuevo < 0:
        if tipo == "salida":
            raise ValueError(
                f"Stock insuficiente para «{prod['nombre']}»: hay {stock_actual} y se requieren {cant}."
            )
        raise ValueError(
            f"El ajuste deja el stock de «{prod['nombre']}» en negativo ({nuevo})."
        )
    now = _now()
    cur = conn.execute(
        """INSERT INTO inventario_movimientos
           (producto_id, tipo, cantidad, fecha, motivo, notas, factura_id, created_at)
           VALUES (?,?,?,?,?,?,?,?)""",
        (producto_id, tipo, guardar, fecha, (motivo or "").strip(), (notas or "").strip(), factura_id, now),
    )
    conn.execute(
        "UPDATE productos SET stock=?, updated_at=? WHERE id=?",
        (nuevo, now, producto_id),
    )
    return int(cur.lastrowid)


def registrar_movimiento(
    producto_id: int,
    tipo: str,
    cantidad: Any,
    fecha: Optional[str] = None,
    motivo: str = "",
    notas: str = "",
) -> int:
    """Registra una entrada, salida o ajuste y actualiza el stock."""
    fecha = validate_fecha(fecha or dt.date.today().strftime("%Y-%m-%d"))
    with db.get_conn() as conn:
        mov_id = _registrar_movimiento_conn(
            conn, producto_id, tipo, cantidad, fecha, motivo=motivo, notas=notas
        )
        prod = conn.execute("SELECT nombre, stock FROM productos WHERE id=?", (producto_id,)).fetchone()
    _audit(
        "inventario",
        mov_id,
        (tipo or "").strip().lower(),
        f"{prod['nombre'] if prod else producto_id} cant={cantidad} stock={prod['stock'] if prod else '?'}",
    )
    return mov_id


def listar_movimientos(
    producto_id: Optional[int] = None,
    q: str = "",
    limite: int = 300,
) -> list[sqlite3.Row]:
    sql = """SELECT m.*, p.nombre AS producto_nombre
             FROM inventario_movimientos m
             LEFT JOIN productos p ON p.id = m.producto_id
             WHERE 1=1"""
    params: list[Any] = []
    if producto_id:
        sql += " AND m.producto_id = ?"
        params.append(producto_id)
    q = (q or "").strip()
    if q:
        sql += " AND (p.nombre LIKE ? OR m.motivo LIKE ? OR m.notas LIKE ?)"
        like = f"%{q}%"
        params += [like, like, like]
    sql += " ORDER BY m.fecha DESC, m.id DESC LIMIT ?"
    params.append(int(limite))
    return db.fetchall(sql, params)


def resumen_inventario() -> dict[str, Any]:
    filas = listar_productos()
    return {
        "productos": len(filas),
        "unidades": sum(int(f["stock"] or 0) for f in filas),
        "valor_costo": sum(int(f["valor_costo"]) for f in filas),
        "valor_venta": sum(int(f["valor_venta"]) for f in filas),
        "bajo_stock": sum(1 for f in filas if f["bajo_stock"]),
    }
