"""Facturación: facturas con ítems, cobro, anulación e integración contable.

- Al emitir una factura con productos vinculados se descuenta el inventario.
- Al marcarla como pagada se crea automáticamente el ingreso correspondiente.
- Al anularla se restaura el stock y se elimina el ingreso vinculado.
"""

from __future__ import annotations

import datetime as dt
import sqlite3
from typing import Any, Optional

from . import db, inventario, models, numeros
from .models import _audit, _now, assert_periodo_abierto, validate_fecha, validate_monto

ESTADOS = ("emitida", "pagada", "anulada")
ESTADO_LABEL = {"emitida": "Emitida", "pagada": "Pagada", "anulada": "Anulada"}
PREFIJO = "F-"


def _parse_cantidad(valor: Any) -> float:
    if isinstance(valor, str):
        texto = valor.strip()
        if not texto:
            raise ValueError("La cantidad es obligatoria")
        numero = numeros.parse_numero(texto)
    else:
        numero = float(valor or 0)
    if numero <= 0:
        raise ValueError("La cantidad debe ser mayor a cero")
    return numero


def _parse_pct(valor: Any) -> float:
    if valor in (None, ""):
        return 0.0
    if isinstance(valor, str):
        texto = valor.strip().replace("%", "")
        if not texto:
            return 0.0
        numero = numeros.parse_numero(texto)
    else:
        numero = float(valor)
    if numero < 0 or numero > 100:
        raise ValueError("El impuesto debe estar entre 0 y 100 %")
    return round(numero, 4)


def siguiente_numero_factura(cursor=None) -> str:
    """Siguiente número F-#### derivado del esquema (atómico si se pasa cursor)."""

    def _next(c):
        fila = c.execute(
            "SELECT numero FROM facturas ORDER BY CAST(SUBSTR(numero, 3) AS INTEGER) DESC LIMIT 1"
        ).fetchone()
        n = int(str(fila["numero"])[2:]) + 1 if fila else 1
        return f"{PREFIJO}{n:04d}"

    if cursor is not None:
        return _next(cursor)
    with db.get_conn() as conn:
        return _next(conn)


def get_factura(factura_id: int) -> Optional[sqlite3.Row]:
    return db.fetchone("SELECT * FROM facturas WHERE id=?", (factura_id,))


def items_factura(factura_id: int) -> list[sqlite3.Row]:
    return db.fetchall("SELECT * FROM factura_items WHERE factura_id=? ORDER BY id", (factura_id,))


def listar_facturas(
    q: str = "",
    estado: Optional[str] = None,
    limite: Optional[int] = None,
    offset: int = 0,
) -> list[sqlite3.Row]:
    sql = "SELECT * FROM facturas WHERE 1=1"
    params: list[Any] = []
    q = (q or "").strip()
    if q:
        sql += " AND (numero LIKE ? OR cliente LIKE ? OR notas LIKE ?)"
        like = f"%{q}%"
        params += [like, like, like]
    if estado:
        sql += " AND estado = ?"
        params.append(estado)
    sql += " ORDER BY fecha DESC, id DESC"
    if limite is not None:
        sql += " LIMIT ? OFFSET ?"
        params += [int(limite), int(offset)]
    return db.fetchall(sql, params)


def contar_facturas(q: str = "", estado: Optional[str] = None) -> int:
    sql = "SELECT COUNT(*) AS n FROM facturas WHERE 1=1"
    params: list[Any] = []
    q = (q or "").strip()
    if q:
        sql += " AND (numero LIKE ? OR cliente LIKE ? OR notas LIKE ?)"
        like = f"%{q}%"
        params += [like, like, like]
    if estado:
        sql += " AND estado = ?"
        params.append(estado)
    return int(db.fetchone(sql, params)["n"])


def _normalizar_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not items:
        raise ValueError("Agregue al menos un ítem a la factura")
    salida: list[dict[str, Any]] = []
    for raw in items:
        descripcion = str(raw.get("descripcion") or "").strip()
        if not descripcion:
            raise ValueError("Cada ítem necesita una descripción")
        cantidad = _parse_cantidad(raw.get("cantidad", 1))
        precio_cents = validate_monto(raw.get("precio_unitario"))
        producto_id = raw.get("producto_id") or None
        if producto_id:
            prod = inventario.get_producto(int(producto_id))
            if not prod:
                raise ValueError(f"Producto no encontrado (id {producto_id})")
            if abs(cantidad - round(cantidad)) > 1e-9:
                raise ValueError(
                    f"El producto «{prod['nombre']}» se mide en unidades enteras; ajuste la cantidad."
                )
            producto_id = int(prod["id"])
        importe = int(round(cantidad * precio_cents))
        salida.append(
            {
                "descripcion": descripcion,
                "cantidad": cantidad,
                "precio_unitario": precio_cents,
                "importe": importe,
                "producto_id": producto_id,
            }
        )
    return salida


def crear_factura(
    fecha: str,
    cliente: str,
    items: list[dict[str, Any]],
    contacto_id: Optional[int] = None,
    fecha_vencimiento: str = "",
    impuesto_pct: Any = 0,
    notas: str = "",
    descontar_stock: bool = True,
) -> dict[str, Any]:
    """Crea una factura emitida. Devuelve ``{"id", "numero", "total", ...}``."""
    fecha = validate_fecha(fecha)
    assert_periodo_abierto(fecha)
    venc = (fecha_vencimiento or "").strip()
    if venc:
        venc = validate_fecha(venc)
        if venc < fecha:
            raise ValueError("La fecha de vencimiento no puede ser anterior a la fecha de la factura")
    cliente = (cliente or "").strip()
    if not cliente and contacto_id:
        contacto = models.get_contacto(int(contacto_id))
        if contacto:
            cliente = contacto["nombre"]
    if not cliente:
        raise ValueError("El cliente es obligatorio")
    pct = _parse_pct(impuesto_pct)
    norm = _normalizar_items(items)
    subtotal = sum(i["importe"] for i in norm)
    impuesto = int(round(subtotal * pct / 100.0))
    total = subtotal + impuesto
    if total <= 0:
        raise ValueError("El total de la factura debe ser mayor a cero")
    tiene_productos = any(i["producto_id"] for i in norm)
    descontar = bool(descontar_stock and tiene_productos)
    now = _now()
    with db.get_conn() as conn:
        numero = siguiente_numero_factura(conn)
        cur = conn.execute(
            """INSERT INTO facturas
               (numero, fecha, fecha_vencimiento, cliente, contacto_id, estado,
                subtotal, impuesto_pct, impuesto, total, notas, stock_descontado,
                ingreso_id, pdf_path, created_at, updated_at)
               VALUES (?,?,?,?,?,'emitida',?,?,?,?,?,?,NULL,NULL,?,?)""",
            (
                numero,
                fecha,
                venc,
                cliente,
                int(contacto_id) if contacto_id else None,
                subtotal,
                pct,
                impuesto,
                total,
                (notas or "").strip(),
                1 if descontar else 0,
                now,
                now,
            ),
        )
        fid = int(cur.lastrowid)
        for item in norm:
            conn.execute(
                """INSERT INTO factura_items
                   (factura_id, descripcion, cantidad, precio_unitario, importe, producto_id)
                   VALUES (?,?,?,?,?,?)""",
                (
                    fid,
                    item["descripcion"],
                    item["cantidad"],
                    item["precio_unitario"],
                    item["importe"],
                    item["producto_id"],
                ),
            )
        if descontar:
            for item in norm:
                if not item["producto_id"]:
                    continue
                inventario._registrar_movimiento_conn(
                    conn,
                    item["producto_id"],
                    "salida",
                    int(round(item["cantidad"])),
                    fecha,
                    motivo=f"Factura {numero}",
                    factura_id=fid,
                )
    _audit("factura", fid, "crear", f"{numero} {cliente} total={total}")
    return {
        "id": fid,
        "numero": numero,
        "cliente": cliente,
        "subtotal": subtotal,
        "impuesto": impuesto,
        "total": total,
        "stock_descontado": descontar,
    }


def _restaurar_stock_conn(conn: sqlite3.Connection, fact: sqlite3.Row, fecha: str) -> None:
    if not int(fact["stock_descontado"] or 0):
        return
    for item in conn.execute(
        "SELECT * FROM factura_items WHERE factura_id=? AND producto_id IS NOT NULL",
        (fact["id"],),
    ).fetchall():
        inventario._registrar_movimiento_conn(
            conn,
            int(item["producto_id"]),
            "entrada",
            int(round(float(item["cantidad"]))),
            fecha,
            motivo=f"Anulación factura {fact['numero']}",
            factura_id=int(fact["id"]),
        )
    conn.execute("UPDATE facturas SET stock_descontado=0, updated_at=? WHERE id=?", (_now(), fact["id"]))


def marcar_factura_pagada(
    factura_id: int,
    fecha: Optional[str] = None,
    categoria: str = "Ventas",
) -> int:
    """Marca la factura como pagada y crea el ingreso vinculado. Devuelve el id del ingreso."""
    fact = get_factura(factura_id)
    if not fact:
        raise ValueError("Factura no encontrada")
    if fact["estado"] == "pagada":
        raise ValueError("La factura ya está pagada")
    if fact["estado"] == "anulada":
        raise ValueError("No se puede cobrar una factura anulada")
    fecha = validate_fecha(fecha or dt.date.today().strftime("%Y-%m-%d"))
    assert_periodo_abierto(fecha)
    total = int(fact["total"] or 0)
    ingreso_id = models.crear_ingreso(
        fecha,
        f"Factura {fact['numero']} — {fact['cliente']}",
        total / 100.0,
        categoria or "Ventas",
        notas=(fact["notas"] or "").strip(),
        contacto_id=fact["contacto_id"],
    )
    db.execute(
        "UPDATE facturas SET estado='pagada', ingreso_id=?, updated_at=? WHERE id=?",
        (ingreso_id, _now(), factura_id),
    )
    _audit("factura", factura_id, "pagar", f"{fact['numero']} ingreso={ingreso_id} total={total}")
    return ingreso_id


def anular_factura(factura_id: int, fecha: Optional[str] = None, motivo: str = "") -> None:
    """Anula una factura: elimina el ingreso vinculado y restaura el inventario."""
    fact = get_factura(factura_id)
    if not fact:
        raise ValueError("Factura no encontrada")
    if fact["estado"] == "anulada":
        raise ValueError("La factura ya está anulada")
    hoy = validate_fecha(fecha or dt.date.today().strftime("%Y-%m-%d"))
    ingreso_id = fact["ingreso_id"]
    if ingreso_id:
        if models.get_ingreso(int(ingreso_id)):
            # valida período del ingreso y lo elimina
            models.eliminar_ingreso(int(ingreso_id))
    with db.get_conn() as conn:
        _restaurar_stock_conn(conn, fact, hoy)
        conn.execute(
            "UPDATE facturas SET estado='anulada', ingreso_id=NULL, updated_at=? WHERE id=?",
            (_now(), factura_id),
        )
    _audit("factura", factura_id, "anular", f"{fact['numero']} {motivo}".strip())


def eliminar_factura(factura_id: int) -> None:
    """Elimina una factura no pagada. Si estaba emitida, restaura el inventario."""
    fact = get_factura(factura_id)
    if not fact:
        return
    if fact["estado"] == "pagada":
        raise ValueError("La factura está pagada. Anúlela primero para eliminarla.")
    hoy = dt.date.today().strftime("%Y-%m-%d")
    with db.get_conn() as conn:
        if int(fact["stock_descontado"] or 0):
            _restaurar_stock_conn(conn, fact, hoy)
        conn.execute("DELETE FROM factura_items WHERE factura_id=?", (factura_id,))
        conn.execute("DELETE FROM facturas WHERE id=?", (factura_id,))
    _audit("factura", factura_id, "eliminar", str(fact["numero"]))


def set_factura_pdf(factura_id: int, path: str) -> None:
    db.execute(
        "UPDATE facturas SET pdf_path=?, updated_at=? WHERE id=?",
        (str(path), _now(), factura_id),
    )


def resumen_facturacion() -> dict[str, Any]:
    mes = dt.date.today().strftime("%Y-%m")
    hoy = dt.date.today().strftime("%Y-%m-%d")
    pend = db.fetchone(
        "SELECT COUNT(*) AS n, COALESCE(SUM(total), 0) AS total FROM facturas WHERE estado='emitida'"
    )
    mes_row = db.fetchone(
        "SELECT COUNT(*) AS n, COALESCE(SUM(total), 0) AS total FROM facturas "
        "WHERE estado IN ('emitida','pagada') AND substr(fecha,1,7)=?",
        (mes,),
    )
    venc = db.fetchone(
        "SELECT COUNT(*) AS n FROM facturas WHERE estado='emitida' "
        "AND fecha_vencimiento IS NOT NULL AND fecha_vencimiento <> '' AND fecha_vencimiento < ?",
        (hoy,),
    )
    return {
        "pendientes": int(pend["n"] or 0),
        "por_cobrar": int(pend["total"] or 0),
        "facturado_mes": int(mes_row["total"] or 0),
        "facturas_mes": int(mes_row["n"] or 0),
        "vencidas": int(venc["n"] or 0),
    }
