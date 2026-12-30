"""Nómina: empleados y pagos de salario integrados con los egresos.

Cada pago de nómina crea automáticamente un egreso en la categoría «Nómina»
y lo vincula (``nomina_pagos.egreso_id``) para que la contabilidad y los
reportes reflejen el gasto sin trabajo extra.
"""

from __future__ import annotations

import datetime as dt
import sqlite3
from typing import Any, Optional

from . import db, models
from .models import _audit, _now, assert_periodo_abierto, validate_fecha, validate_monto
from .numeros import parse_numero

CATEGORIA_NOMINA = "Nómina"


def _salario_cents(valor: Any) -> int:
    if isinstance(valor, str):
        texto = valor.strip()
        if not texto:
            return 0
        numero = parse_numero(texto)
    else:
        numero = float(valor or 0)
    if numero < 0:
        raise ValueError("El salario no puede ser negativo")
    return int(round(numero * 100))


def _validar_nombre(nombre: str, excluir_id: Optional[int] = None) -> str:
    nombre = (nombre or "").strip()
    if not nombre:
        raise ValueError("El nombre del empleado es obligatorio")
    sql = "SELECT id FROM empleados WHERE lower(nombre) = lower(?) AND activo = 1"
    params: list[Any] = [nombre]
    if excluir_id is not None:
        sql += " AND id <> ?"
        params.append(excluir_id)
    if db.fetchone(sql, params):
        raise ValueError(f"Ya existe un empleado activo llamado «{nombre}»")
    return nombre


# ---------- Empleados ----------

def listar_empleados(q: str = "", solo_activos: bool = False) -> list[sqlite3.Row]:
    sql = "SELECT * FROM empleados WHERE 1=1"
    params: list[Any] = []
    q = (q or "").strip()
    if q:
        sql += " AND (nombre LIKE ? OR cargo LIKE ? OR notas LIKE ?)"
        like = f"%{q}%"
        params += [like, like, like]
    if solo_activos:
        sql += " AND activo = 1"
    sql += " ORDER BY activo DESC, nombre COLLATE NOCASE"
    return db.fetchall(sql, params)


def get_empleado(empleado_id: int) -> Optional[sqlite3.Row]:
    return db.fetchone("SELECT * FROM empleados WHERE id=?", (empleado_id,))


def crear_empleado(
    nombre: str,
    cargo: str = "",
    salario: Any = 0,
    moneda: str = "",
    notas: str = "",
) -> int:
    nombre = _validar_nombre(nombre)
    salario_c = _salario_cents(salario)
    now = _now()
    eid = int(
        db.execute(
            """INSERT INTO empleados (nombre, cargo, salario, moneda, activo, notas, created_at, updated_at)
               VALUES (?,?,?,?,1,?,?,?)""",
            (
                nombre,
                (cargo or "").strip(),
                salario_c,
                (moneda or "").strip().upper(),
                (notas or "").strip(),
                now,
                now,
            ),
        )
    )
    _audit("empleado", eid, "crear", f"{nombre} salario={salario_c}")
    return eid


def actualizar_empleado(
    empleado_id: int,
    nombre: str,
    cargo: str = "",
    salario: Any = 0,
    moneda: str = "",
    activo: bool = True,
    notas: str = "",
) -> None:
    old = get_empleado(empleado_id)
    if not old:
        raise ValueError("Empleado no encontrado")
    nombre = _validar_nombre(nombre, excluir_id=empleado_id)
    salario_c = _salario_cents(salario)
    db.execute(
        """UPDATE empleados SET nombre=?, cargo=?, salario=?, moneda=?, activo=?, notas=?, updated_at=?
           WHERE id=?""",
        (
            nombre,
            (cargo or "").strip(),
            salario_c,
            (moneda or "").strip().upper(),
            1 if activo else 0,
            (notas or "").strip(),
            _now(),
            empleado_id,
        ),
    )
    _audit("empleado", empleado_id, "actualizar", nombre)


def eliminar_empleado(empleado_id: int) -> None:
    old = get_empleado(empleado_id)
    if not old:
        return
    pagos = db.fetchone("SELECT COUNT(*) AS n FROM nomina_pagos WHERE empleado_id=?", (empleado_id,))["n"]
    if pagos:
        raise ValueError(
            f"«{old['nombre']}» tiene {pagos} pago(s) de nómina registrados. "
            "Edítelo y márquelo como inactivo en lugar de eliminarlo."
        )
    db.execute("DELETE FROM empleados WHERE id=?", (empleado_id,))
    _audit("empleado", empleado_id, "eliminar", old["nombre"])


# ---------- Pagos de nómina ----------

def _nombre_empleado(empleado_id: int) -> str:
    emp = get_empleado(empleado_id)
    return emp["nombre"] if emp else f"Empleado #{empleado_id}"


def registrar_pago_nomina(
    empleado_id: int,
    fecha: Optional[str] = None,
    monto: Any = None,
    concepto: str = "",
    notas: str = "",
    crear_egreso: bool = True,
) -> dict[str, Any]:
    """Registra un pago de nómina y (por defecto) crea el egreso correspondiente."""
    emp = get_empleado(empleado_id)
    if not emp:
        raise ValueError("Empleado no encontrado")
    fecha = validate_fecha(fecha or dt.date.today().strftime("%Y-%m-%d"))
    assert_periodo_abierto(fecha)
    if monto in (None, ""):
        if int(emp["salario"] or 0) <= 0:
            raise ValueError("Indique el monto del pago (el empleado no tiene salario definido)")
        monto_cents = int(emp["salario"])
    else:
        monto_cents = validate_monto(monto)
    concepto = (concepto or "").strip()
    ahora = _now()
    egreso_id: Optional[int] = None
    if crear_egreso:
        descripcion = f"Nómina: {emp['nombre']}"
        if concepto:
            descripcion += f" — {concepto}"
        egreso_id = models.crear_egreso(
            fecha,
            descripcion,
            monto_cents / 100.0,
            CATEGORIA_NOMINA,
            notas=(notas or "").strip(),
        )
    try:
        pago_id = int(
            db.execute(
                """INSERT INTO nomina_pagos
                   (empleado_id, fecha, monto, moneda, concepto, notas, egreso_id, created_at)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (
                    empleado_id,
                    fecha,
                    monto_cents,
                    (emp["moneda"] or "").strip().upper(),
                    concepto,
                    (notas or "").strip(),
                    egreso_id,
                    ahora,
                ),
            )
        )
    except Exception:
        if egreso_id is not None:
            try:
                models.eliminar_egreso(egreso_id)
            except Exception:
                pass
        raise
    _audit("nomina", pago_id, "pagar", f"{emp['nombre']} {monto_cents} egreso={egreso_id}")
    return {"pago_id": pago_id, "egreso_id": egreso_id, "monto": monto_cents}


def listar_pagos_nomina(
    empleado_id: Optional[int] = None,
    q: str = "",
    limite: Optional[int] = None,
    offset: int = 0,
) -> list[sqlite3.Row]:
    sql = """SELECT p.*, e.nombre AS empleado_nombre, e.cargo AS empleado_cargo
             FROM nomina_pagos p
             LEFT JOIN empleados e ON e.id = p.empleado_id
             WHERE 1=1"""
    params: list[Any] = []
    if empleado_id:
        sql += " AND p.empleado_id = ?"
        params.append(empleado_id)
    q = (q or "").strip()
    if q:
        sql += " AND (e.nombre LIKE ? OR p.concepto LIKE ? OR p.notas LIKE ?)"
        like = f"%{q}%"
        params += [like, like, like]
    sql += " ORDER BY p.fecha DESC, p.id DESC"
    if limite is not None:
        sql += " LIMIT ? OFFSET ?"
        params += [int(limite), int(offset)]
    return db.fetchall(sql, params)


def contar_pagos_nomina(empleado_id: Optional[int] = None, q: str = "") -> int:
    sql = """SELECT COUNT(*) AS n FROM nomina_pagos p
             LEFT JOIN empleados e ON e.id = p.empleado_id
             WHERE 1=1"""
    params: list[Any] = []
    if empleado_id:
        sql += " AND p.empleado_id = ?"
        params.append(empleado_id)
    q = (q or "").strip()
    if q:
        sql += " AND (e.nombre LIKE ? OR p.concepto LIKE ? OR p.notas LIKE ?)"
        like = f"%{q}%"
        params += [like, like, like]
    return int(db.fetchone(sql, params)["n"])


def eliminar_pago_nomina(pago_id: int) -> bool:
    """Elimina el pago y su egreso vinculado (si existe). Devuelve si borró el egreso."""
    row = db.fetchone("SELECT * FROM nomina_pagos WHERE id=?", (pago_id,))
    if not row:
        return False
    egreso_id = row["egreso_id"] if "egreso_id" in row.keys() else None
    borro_egreso = False
    if egreso_id:
        if models.get_egreso(egreso_id):
            models.eliminar_egreso(egreso_id)
            borro_egreso = True
    db.execute("DELETE FROM nomina_pagos WHERE id=?", (pago_id,))
    _audit("nomina", pago_id, "eliminar", f"empleado={row['empleado_id']} egreso={egreso_id}")
    return borro_egreso


def resumen_nomina() -> dict[str, Any]:
    mes = dt.date.today().strftime("%Y-%m")
    activos = db.fetchone("SELECT COUNT(*) AS n, COALESCE(SUM(salario), 0) AS total FROM empleados WHERE activo=1")
    pagos_mes = db.fetchone(
        "SELECT COUNT(*) AS n, COALESCE(SUM(monto), 0) AS total FROM nomina_pagos WHERE substr(fecha,1,7)=?",
        (mes,),
    )
    return {
        "empleados_activos": int(activos["n"] or 0),
        "nomina_mensual": int(activos["total"] or 0),
        "pagos_mes": int(pagos_mes["n"] or 0),
        "pagado_mes": int(pagos_mes["total"] or 0),
    }
