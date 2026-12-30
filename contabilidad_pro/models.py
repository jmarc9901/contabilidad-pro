"""CRUD de negocio: movimientos, contactos, recibos, periodos."""

from __future__ import annotations

import datetime as dt
import sqlite3
from typing import Any, Optional

from . import db, fechas
from .config import load_config, save_config
from .numeros import parse_numero as _parse_numero_num


def _now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def _audit(entidad: str, entidad_id: Optional[int], accion: str, detalle: str = "") -> None:
    """Registra una operación en la bitácora (nunca debe romper la operación)."""
    try:
        db.execute(
            "INSERT INTO auditoria (entidad, entidad_id, accion, detalle, created_at) VALUES (?,?,?,?,?)",
            (entidad, entidad_id, accion, (detalle or "")[:500], _now()),
        )
    except Exception:
        pass


def listar_auditoria(limite: int = 200) -> list[sqlite3.Row]:
    return db.fetchall(
        "SELECT * FROM auditoria ORDER BY id DESC LIMIT ?",
        (int(limite),),
    )


def _parse_date(value: str) -> dt.date:
    return dt.datetime.strptime(value.strip(), "%Y-%m-%d").date()


def validate_fecha(fecha: str) -> str:
    d = _parse_date(fecha)
    return d.strftime("%Y-%m-%d")


def _parse_numero(s: str) -> float:
    """Convierte una entrada numérica hispana a float.

    - '10,50'  -> 10.5   (coma decimal)
    - '10.50'  -> 10.5   (punto decimal)
    - '1.000'  -> 1000   (varios puntos => separador de miles)
    - '1.000,50' -> 1000.5  (último separador = decimal)
    """
    return _parse_numero_num(str(s).strip())


def validate_monto(monto: Any) -> int:
    """Valida un monto y lo devuelve como centavos enteros (ej. 10.5 -> 1050).

    Tolera formato hispano (coma decimal, punto de miles)."""
    if isinstance(monto, str):
        if not monto.strip():
            raise ValueError("El monto es obligatorio")
        value = _parse_numero(monto)
    else:
        value = float(monto)
    if value <= 0:
        raise ValueError("El monto debe ser mayor a cero")
    return int(round(value * 100))


def centavos_de(valor: Any) -> int:
    """Convierte un monto (float) a centavos enteros."""
    valor = float(valor)
    return int(round(valor * 100))


def periodo_de_fecha(fecha: str) -> str:
    d = _parse_date(fecha)
    return f"{d.year:04d}-{d.month:02d}"


def periodo_cerrado(fecha: str) -> bool:
    am = periodo_de_fecha(fecha)
    row = db.fetchone("SELECT 1 FROM periodos_cerrados WHERE anio_mes=?", (am,))
    return row is not None


def assert_periodo_abierto(fecha: str) -> None:
    if periodo_cerrado(fecha):
        raise ValueError(f"El período {periodo_de_fecha(fecha)} está cerrado. Reábralo en Reportes si necesita editar.")


# ---------- Contactos ----------

def listar_contactos(tipo: Optional[str] = None, q: str = "") -> list[sqlite3.Row]:
    sql = "SELECT * FROM contactos WHERE 1=1"
    params: list[Any] = []
    if tipo:
        sql += " AND tipo=?"
        params.append(tipo)
    if q:
        sql += " AND (nombre LIKE ? OR telefono LIKE ? OR IFNULL(email,'') LIKE ? OR notas LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like, like, like])
    sql += " ORDER BY nombre COLLATE NOCASE"
    return db.fetchall(sql, params)


def get_contacto(contacto_id: int) -> Optional[sqlite3.Row]:
    return db.fetchone("SELECT * FROM contactos WHERE id=?", (contacto_id,))


def crear_contacto(
    nombre: str,
    tipo: str = "cliente",
    telefono: str = "",
    notas: str = "",
    email: str = "",
) -> int:
    nombre = nombre.strip()
    if not nombre:
        raise ValueError("El nombre es obligatorio")
    if tipo not in ("cliente", "proveedor", "ambos"):
        raise ValueError("Tipo de contacto inválido")
    now = _now()
    cid = int(
        db.execute(
            "INSERT INTO contactos (nombre, tipo, telefono, email, notas, created_at, updated_at) VALUES (?,?,?,?,?,?,?)",
            (nombre, tipo, telefono.strip(), email.strip(), notas.strip(), now, now),
        )
    )
    _audit("contacto", cid, "crear", nombre)
    return cid


def actualizar_contacto(
    contacto_id: int,
    nombre: str,
    tipo: str,
    telefono: str = "",
    notas: str = "",
    email: str = "",
) -> None:
    nombre = nombre.strip()
    if not nombre:
        raise ValueError("El nombre es obligatorio")
    if tipo not in ("cliente", "proveedor", "ambos"):
        raise ValueError("Tipo de contacto inválido")
    db.execute(
        "UPDATE contactos SET nombre=?, tipo=?, telefono=?, email=?, notas=?, updated_at=? WHERE id=?",
        (nombre, tipo, telefono.strip(), email.strip(), notas.strip(), _now(), contacto_id),
    )
    _audit("contacto", contacto_id, "actualizar", nombre)


def eliminar_contacto(contacto_id: int) -> None:
    row = get_contacto(contacto_id)
    # No romper el historial: los movimientos conservan su texto, solo pierden el enlace.
    for tabla in ("ingresos", "egresos", "cuentas_por_cobrar", "cuentas_por_pagar", "recibos"):
        try:
            db.execute(f"UPDATE {tabla} SET contacto_id=NULL WHERE contacto_id=?", (contacto_id,))
        except sqlite3.DatabaseError:
            pass
    db.execute("DELETE FROM contactos WHERE id=?", (contacto_id,))
    if row:
        _audit("contacto", contacto_id, "eliminar", row["nombre"])


def saldo_contacto(contacto_id: int) -> dict[str, int]:
    """Resumen en centavos: cuánto le deben y cuánto debe al contacto."""
    cc = db.fetchone(
        "SELECT COALESCE(SUM(monto),0) AS s FROM cuentas_por_cobrar WHERE pagado=0 AND contacto_id=?",
        (contacto_id,),
    )
    cp = db.fetchone(
        "SELECT COALESCE(SUM(monto),0) AS s FROM cuentas_por_pagar WHERE pagado=0 AND contacto_id=?",
        (contacto_id,),
    )
    ing = db.fetchone(
        "SELECT COALESCE(SUM(monto),0) AS s, COUNT(*) AS n FROM ingresos WHERE contacto_id=?",
        (contacto_id,),
    )
    egr = db.fetchone(
        "SELECT COALESCE(SUM(monto),0) AS s, COUNT(*) AS n FROM egresos WHERE contacto_id=?",
        (contacto_id,),
    )
    return {
        "por_cobrar": int(cc["s"] or 0),
        "por_pagar": int(cp["s"] or 0),
        "ingresos": int(ing["s"] or 0),
        "egresos": int(egr["s"] or 0),
        "n_ingresos": int(ing["n"] or 0),
        "n_egresos": int(egr["n"] or 0),
    }


def listar_contactos_con_saldo(q: str = "", tipo: Optional[str] = None) -> list[dict[str, Any]]:
    """Contactos enriquecidos con sus saldos pendientes (para la agenda)."""
    resultado: list[dict[str, Any]] = []
    for r in listar_contactos(tipo=tipo, q=q):
        d = dict(r)
        d.update(saldo_contacto(int(r["id"])))
        resultado.append(d)
    return resultado


# ---------- Categorías ----------

def listar_categorias_ingresos() -> list[sqlite3.Row]:
    return db.fetchall("SELECT * FROM categorias_ingresos ORDER BY nombre")


def listar_categorias_egresos() -> list[sqlite3.Row]:
    return db.fetchall("SELECT * FROM categorias_egresos ORDER BY nombre")


def agregar_categoria_ingreso(nombre: str, color: str = "#3b82f6") -> None:
    db.execute("INSERT OR IGNORE INTO categorias_ingresos (nombre, color) VALUES (?, ?)", (nombre.strip(), color))


def agregar_categoria_egreso(nombre: str, color: str = "#ef4444") -> None:
    db.execute("INSERT OR IGNORE INTO categorias_egresos (nombre, color) VALUES (?, ?)", (nombre.strip(), color))


def nombres_categorias(tipo: str) -> list[str]:
    rows = listar_categorias_ingresos() if tipo == "ingreso" else listar_categorias_egresos()
    return [r["nombre"] for r in rows]


def renombrar_categoria(tipo: str, viejo: str, nuevo: str) -> None:
    """Renombra una categoría en todos los lugares donde se usa."""
    viejo = (viejo or "").strip()
    nuevo = (nuevo or "").strip()
    if not viejo or not nuevo:
        raise ValueError("Indique la categoría actual y el nuevo nombre")
    if viejo == nuevo:
        return
    tabla_cat = "categorias_ingresos" if tipo == "ingreso" else "categorias_egresos"
    tabla_mov = "ingresos" if tipo == "ingreso" else "egresos"
    existe = db.fetchone(f"SELECT 1 FROM {tabla_cat} WHERE nombre=?", (nuevo,))
    if existe:
        raise ValueError(f"Ya existe una categoría llamada «{nuevo}»")
    with db.get_conn() as conn:
        cur = conn.execute(f"SELECT 1 FROM {tabla_cat} WHERE nombre=?", (viejo,))
        if not cur.fetchone():
            raise ValueError(f"La categoría «{viejo}» no existe")
        conn.execute(f"UPDATE {tabla_cat} SET nombre=? WHERE nombre=?", (nuevo, viejo))
        conn.execute(f"UPDATE {tabla_mov} SET categoria=? WHERE categoria=?", (nuevo, viejo))
        conn.execute(
            "UPDATE recurrentes SET categoria=? WHERE tipo=? AND categoria=?",
            (nuevo, tipo, viejo),
        )
        conn.execute(
            "UPDATE presupuestos SET categoria=? WHERE tipo=? AND categoria=?",
            (nuevo, tipo, viejo),
        )
    _audit("categoria", None, "renombrar", f"{tipo}: {viejo} -> {nuevo}")


def eliminar_categoria(tipo: str, nombre: str, reemplazo: str = "Otros") -> None:
    """Elimina una categoría y reasigna sus movimientos a otra (por defecto Otros)."""
    nombre = (nombre or "").strip()
    if not nombre:
        raise ValueError("Indique la categoría")
    tabla_cat = "categorias_ingresos" if tipo == "ingreso" else "categorias_egresos"
    tabla_mov = "ingresos" if tipo == "ingreso" else "egresos"
    if nombre == reemplazo:
        raise ValueError("No se puede eliminar la categoría de reemplazo")
    if not db.fetchone(f"SELECT 1 FROM {tabla_cat} WHERE nombre=?", (nombre,)):
        raise ValueError(f"La categoría «{nombre}» no existe")
    if not db.fetchone(f"SELECT 1 FROM {tabla_cat} WHERE nombre=?", (reemplazo,)):
        db.execute(f"INSERT OR IGNORE INTO {tabla_cat} (nombre, color) VALUES (?, ?)", (reemplazo, "#64748b"))
    with db.get_conn() as conn:
        conn.execute(f"UPDATE {tabla_mov} SET categoria=? WHERE categoria=?", (reemplazo, nombre))
        conn.execute(
            "UPDATE recurrentes SET categoria=? WHERE tipo=? AND categoria=?",
            (reemplazo, tipo, nombre),
        )
        conn.execute("DELETE FROM presupuestos WHERE tipo=? AND categoria=?", (tipo, nombre))
        conn.execute(f"DELETE FROM {tabla_cat} WHERE nombre=?", (nombre,))
    _audit("categoria", None, "eliminar", f"{tipo}: {nombre} -> {reemplazo}")


# ---------- Ingresos ----------

def listar_ingresos(
    q: str = "",
    fecha_ini: Optional[str] = None,
    fecha_fin: Optional[str] = None,
    categoria: Optional[str] = None,
    limit: Optional[int] = None,
    offset: int = 0,
) -> list[sqlite3.Row]:
    sql = """
        SELECT i.*, c.nombre AS contacto_nombre
        FROM ingresos i
        LEFT JOIN contactos c ON c.id = i.contacto_id
        WHERE 1=1
    """
    params: list[Any] = []
    if q:
        sql += " AND (i.descripcion LIKE ? OR i.categoria LIKE ? OR i.notas LIKE ? OR IFNULL(c.nombre,'') LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like, like, like])
    if fecha_ini:
        sql += " AND i.fecha >= ?"
        params.append(fecha_ini)
    if fecha_fin:
        sql += " AND i.fecha <= ?"
        params.append(fecha_fin)
    if categoria:
        sql += " AND i.categoria = ?"
        params.append(categoria)
    sql += " ORDER BY i.fecha DESC, i.id DESC"
    if limit is not None:
        sql += f" LIMIT {int(limit)} OFFSET {int(offset)}"
    return db.fetchall(sql, params)


def contar_ingresos(
    q: str = "",
    fecha_ini: Optional[str] = None,
    fecha_fin: Optional[str] = None,
    categoria: Optional[str] = None,
) -> int:
    sql = """
        SELECT COUNT(*) AS n
        FROM ingresos i
        LEFT JOIN contactos c ON c.id = i.contacto_id
        WHERE 1=1
    """
    params: list[Any] = []
    if q:
        sql += " AND (i.descripcion LIKE ? OR i.categoria LIKE ? OR i.notas LIKE ? OR IFNULL(c.nombre,'') LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like, like, like])
    if fecha_ini:
        sql += " AND i.fecha >= ?"
        params.append(fecha_ini)
    if fecha_fin:
        sql += " AND i.fecha <= ?"
        params.append(fecha_fin)
    if categoria:
        sql += " AND i.categoria = ?"
        params.append(categoria)
    return int(db.fetchone(sql, params)["n"])


def normalizar_moneda_movimiento(
    monto: Any,
    moneda: str = "",
    monto_original: Any = None,
    tasa_cambio: Any = None,
) -> tuple[int, str, Optional[int], float]:
    """Normaliza un movimiento con moneda extranjera opcional.

    Devuelve ``(monto_base_cents, moneda, monto_original_cents, tasa)``.
    Sin moneda extranjera se comporta como siempre (``monto`` en la moneda
    del espacio). Con moneda extranjera, ``monto_original`` está en esa
    moneda y ``tasa_cambio`` son unidades de la moneda del espacio por 1
    unidad de la moneda extranjera; el monto base se calcula automáticamente.
    """
    moneda = (moneda or "").strip().upper()
    if not moneda and monto_original in (None, ""):
        return validate_monto(monto), "", None, 1.0
    if not moneda:
        raise ValueError("Indique el código de la moneda (USD, EUR, MLC…)")
    if tasa_cambio in (None, ""):
        raise ValueError(f"Indique la tasa de cambio de {moneda} a la moneda del espacio")
    if isinstance(tasa_cambio, str):
        tasa = _parse_numero(tasa_cambio)
    else:
        tasa = float(tasa_cambio)
    if tasa <= 0:
        raise ValueError("La tasa de cambio debe ser mayor a cero")
    if monto_original in (None, ""):
        monto_original = monto
    orig_cents = validate_monto(monto_original)
    base_cents = int(round(orig_cents * tasa))
    if base_cents <= 0:
        raise ValueError("El monto convertido debe ser mayor a cero")
    return base_cents, moneda, orig_cents, round(tasa, 6)


def get_ingreso(ingreso_id: int) -> Optional[sqlite3.Row]:
    return db.fetchone("SELECT * FROM ingresos WHERE id=?", (ingreso_id,))


def crear_ingreso(
    fecha: str,
    descripcion: str,
    monto: Any,
    categoria: str = "Otros",
    notas: str = "",
    contacto_id: Optional[int] = None,
    moneda: str = "",
    monto_original: Any = None,
    tasa_cambio: Any = None,
) -> int:
    fecha = validate_fecha(fecha)
    assert_periodo_abierto(fecha)
    descripcion = descripcion.strip()
    if not descripcion:
        raise ValueError("La descripción es obligatoria")
    monto_f, moneda_n, orig_c, tasa_n = normalizar_moneda_movimiento(
        monto, moneda, monto_original, tasa_cambio
    )
    now = _now()
    rid = int(
        db.execute(
            """INSERT INTO ingresos (fecha, descripcion, monto, categoria, notas, contacto_id, created_at, updated_at,
                                      moneda, monto_original, tasa_cambio)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (fecha, descripcion, monto_f, categoria, notas.strip(), contacto_id, now, now, moneda_n, orig_c, tasa_n),
        )
    )
    _audit("ingreso", rid, "crear", f"{fecha} {descripcion} {monto_f}")
    return rid


def actualizar_ingreso(
    ingreso_id: int,
    fecha: str,
    descripcion: str,
    monto: Any,
    categoria: str,
    notas: str = "",
    contacto_id: Optional[int] = None,
    moneda: str = "",
    monto_original: Any = None,
    tasa_cambio: Any = None,
) -> None:
    old = get_ingreso(ingreso_id)
    if not old:
        raise ValueError("Ingreso no encontrado")
    fecha = validate_fecha(fecha)
    assert_periodo_abierto(old["fecha"])
    assert_periodo_abierto(fecha)
    descripcion = descripcion.strip()
    if not descripcion:
        raise ValueError("La descripción es obligatoria")
    monto_f, moneda_n, orig_c, tasa_n = normalizar_moneda_movimiento(
        monto, moneda, monto_original, tasa_cambio
    )
    db.execute(
        """UPDATE ingresos SET fecha=?, descripcion=?, monto=?, categoria=?, notas=?, contacto_id=?, updated_at=?,
                  moneda=?, monto_original=?, tasa_cambio=?
           WHERE id=?""",
        (fecha, descripcion, monto_f, categoria, notas.strip(), contacto_id, _now(), moneda_n, orig_c, tasa_n, ingreso_id),
    )
    _audit("ingreso", ingreso_id, "actualizar", f"{fecha} {descripcion} {monto_f}")


def eliminar_ingreso(ingreso_id: int) -> None:
    old = get_ingreso(ingreso_id)
    if not old:
        return
    assert_periodo_abierto(old["fecha"])
    db.execute("DELETE FROM ingresos WHERE id=?", (ingreso_id,))
    _audit("ingreso", ingreso_id, "eliminar", f"{old['fecha']} {old['descripcion']} {old['monto']}")


def sumar_ingresos(
    q: str = "",
    fecha_ini: Optional[str] = None,
    fecha_fin: Optional[str] = None,
    categoria: Optional[str] = None,
) -> int:
    """Suma en centavos de los ingresos que cumplen los filtros."""
    sql = """
        SELECT COALESCE(SUM(i.monto),0) AS s
        FROM ingresos i
        LEFT JOIN contactos c ON c.id = i.contacto_id
        WHERE 1=1
    """
    params: list[Any] = []
    if q:
        sql += " AND (i.descripcion LIKE ? OR i.categoria LIKE ? OR i.notas LIKE ? OR IFNULL(c.nombre,'') LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like, like, like])
    if fecha_ini:
        sql += " AND i.fecha >= ?"
        params.append(fecha_ini)
    if fecha_fin:
        sql += " AND i.fecha <= ?"
        params.append(fecha_fin)
    if categoria:
        sql += " AND i.categoria = ?"
        params.append(categoria)
    row = db.fetchone(sql, params)
    return int(row["s"] or 0) if row else 0


# ---------- Egresos ----------

def listar_egresos(
    q: str = "",
    fecha_ini: Optional[str] = None,
    fecha_fin: Optional[str] = None,
    categoria: Optional[str] = None,
    limit: Optional[int] = None,
    offset: int = 0,
) -> list[sqlite3.Row]:
    sql = """
        SELECT e.*, c.nombre AS contacto_nombre
        FROM egresos e
        LEFT JOIN contactos c ON c.id = e.contacto_id
        WHERE 1=1
    """
    params: list[Any] = []
    if q:
        sql += " AND (e.descripcion LIKE ? OR e.categoria LIKE ? OR e.notas LIKE ? OR IFNULL(c.nombre,'') LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like, like, like])
    if fecha_ini:
        sql += " AND e.fecha >= ?"
        params.append(fecha_ini)
    if fecha_fin:
        sql += " AND e.fecha <= ?"
        params.append(fecha_fin)
    if categoria:
        sql += " AND e.categoria = ?"
        params.append(categoria)
    sql += " ORDER BY e.fecha DESC, e.id DESC"
    if limit is not None:
        sql += f" LIMIT {int(limit)} OFFSET {int(offset)}"
    return db.fetchall(sql, params)


def contar_egresos(
    q: str = "",
    fecha_ini: Optional[str] = None,
    fecha_fin: Optional[str] = None,
    categoria: Optional[str] = None,
) -> int:
    sql = """
        SELECT COUNT(*) AS n
        FROM egresos e
        LEFT JOIN contactos c ON c.id = e.contacto_id
        WHERE 1=1
    """
    params: list[Any] = []
    if q:
        sql += " AND (e.descripcion LIKE ? OR e.categoria LIKE ? OR e.notas LIKE ? OR IFNULL(c.nombre,'') LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like, like, like])
    if fecha_ini:
        sql += " AND e.fecha >= ?"
        params.append(fecha_ini)
    if fecha_fin:
        sql += " AND e.fecha <= ?"
        params.append(fecha_fin)
    if categoria:
        sql += " AND e.categoria = ?"
        params.append(categoria)
    return int(db.fetchone(sql, params)["n"])


def get_egreso(egreso_id: int) -> Optional[sqlite3.Row]:
    return db.fetchone("SELECT * FROM egresos WHERE id=?", (egreso_id,))


def crear_egreso(
    fecha: str,
    descripcion: str,
    monto: Any,
    categoria: str = "Otros",
    notas: str = "",
    contacto_id: Optional[int] = None,
    moneda: str = "",
    monto_original: Any = None,
    tasa_cambio: Any = None,
) -> int:
    fecha = validate_fecha(fecha)
    assert_periodo_abierto(fecha)
    descripcion = descripcion.strip()
    if not descripcion:
        raise ValueError("La descripción es obligatoria")
    monto_f, moneda_n, orig_c, tasa_n = normalizar_moneda_movimiento(
        monto, moneda, monto_original, tasa_cambio
    )
    now = _now()
    eid = int(
        db.execute(
            """INSERT INTO egresos (fecha, descripcion, monto, categoria, notas, contacto_id, created_at, updated_at,
                                     moneda, monto_original, tasa_cambio)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (fecha, descripcion, monto_f, categoria, notas.strip(), contacto_id, now, now, moneda_n, orig_c, tasa_n),
        )
    )
    _audit("egreso", eid, "crear", f"{fecha} {descripcion} {monto_f}")
    return eid


def actualizar_egreso(
    egreso_id: int,
    fecha: str,
    descripcion: str,
    monto: Any,
    categoria: str,
    notas: str = "",
    contacto_id: Optional[int] = None,
    moneda: str = "",
    monto_original: Any = None,
    tasa_cambio: Any = None,
) -> None:
    old = get_egreso(egreso_id)
    if not old:
        raise ValueError("Egreso no encontrado")
    fecha = validate_fecha(fecha)
    assert_periodo_abierto(old["fecha"])
    assert_periodo_abierto(fecha)
    descripcion = descripcion.strip()
    if not descripcion:
        raise ValueError("La descripción es obligatoria")
    monto_f, moneda_n, orig_c, tasa_n = normalizar_moneda_movimiento(
        monto, moneda, monto_original, tasa_cambio
    )
    db.execute(
        """UPDATE egresos SET fecha=?, descripcion=?, monto=?, categoria=?, notas=?, contacto_id=?, updated_at=?,
                  moneda=?, monto_original=?, tasa_cambio=?
           WHERE id=?""",
        (fecha, descripcion, monto_f, categoria, notas.strip(), contacto_id, _now(), moneda_n, orig_c, tasa_n, egreso_id),
    )
    _audit("egreso", egreso_id, "actualizar", f"{fecha} {descripcion} {monto_f}")


def eliminar_egreso(egreso_id: int) -> None:
    old = get_egreso(egreso_id)
    if not old:
        return
    assert_periodo_abierto(old["fecha"])
    db.execute("DELETE FROM egresos WHERE id=?", (egreso_id,))
    _audit("egreso", egreso_id, "eliminar", f"{old['fecha']} {old['descripcion']} {old['monto']}")


def sumar_egresos(
    q: str = "",
    fecha_ini: Optional[str] = None,
    fecha_fin: Optional[str] = None,
    categoria: Optional[str] = None,
) -> int:
    """Suma en centavos de los egresos que cumplen los filtros."""
    sql = """
        SELECT COALESCE(SUM(e.monto),0) AS s
        FROM egresos e
        LEFT JOIN contactos c ON c.id = e.contacto_id
        WHERE 1=1
    """
    params: list[Any] = []
    if q:
        sql += " AND (e.descripcion LIKE ? OR e.categoria LIKE ? OR e.notas LIKE ? OR IFNULL(c.nombre,'') LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like, like, like])
    if fecha_ini:
        sql += " AND e.fecha >= ?"
        params.append(fecha_ini)
    if fecha_fin:
        sql += " AND e.fecha <= ?"
        params.append(fecha_fin)
    if categoria:
        sql += " AND e.categoria = ?"
        params.append(categoria)
    row = db.fetchone(sql, params)
    return int(row["s"] or 0) if row else 0


# ---------- CxC ----------

def listar_cuentas_cobrar(q: str = "", solo_pendientes: bool = False) -> list[sqlite3.Row]:
    sql = """
        SELECT cc.*, c.nombre AS contacto_nombre
        FROM cuentas_por_cobrar cc
        LEFT JOIN contactos c ON c.id = cc.contacto_id
        WHERE 1=1
    """
    params: list[Any] = []
    if solo_pendientes:
        sql += " AND cc.pagado=0"
    if q:
        sql += " AND (cc.descripcion LIKE ? OR IFNULL(cc.cliente,'') LIKE ? OR IFNULL(c.nombre,'') LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like, like])
    sql += " ORDER BY cc.fecha_vencimiento ASC, cc.id DESC"
    return db.fetchall(sql, params)


def get_cuenta_cobrar(cuenta_id: int) -> Optional[sqlite3.Row]:
    return db.fetchone("SELECT * FROM cuentas_por_cobrar WHERE id=?", (cuenta_id,))


def crear_cuenta_cobrar(
    fecha: str,
    descripcion: str,
    monto: Any,
    fecha_vencimiento: str,
    cliente: str = "",
    contacto_id: Optional[int] = None,
) -> int:
    fecha = validate_fecha(fecha)
    fecha_vencimiento = validate_fecha(fecha_vencimiento)
    assert_periodo_abierto(fecha)
    descripcion = descripcion.strip()
    if not descripcion:
        raise ValueError("La descripción es obligatoria")
    monto_f = validate_monto(monto)
    now = _now()
    cid = int(
        db.execute(
            """INSERT INTO cuentas_por_cobrar
               (fecha, descripcion, monto, fecha_vencimiento, pagado, cliente, contacto_id, created_at, updated_at)
               VALUES (?,?,?,?,0,?,?,?,?)""",
            (fecha, descripcion, monto_f, fecha_vencimiento, cliente.strip(), contacto_id, now, now),
        )
    )
    _audit("cxc", cid, "crear", f"{descripcion} {monto_f}")
    return cid


def actualizar_cuenta_cobrar(
    cuenta_id: int,
    fecha: str,
    descripcion: str,
    monto: Any,
    fecha_vencimiento: str,
    cliente: str = "",
    contacto_id: Optional[int] = None,
) -> None:
    old = get_cuenta_cobrar(cuenta_id)
    if not old:
        raise ValueError("Cuenta no encontrada")
    if old["pagado"]:
        raise ValueError("No se puede editar una cuenta ya cobrada")
    fecha = validate_fecha(fecha)
    fecha_vencimiento = validate_fecha(fecha_vencimiento)
    assert_periodo_abierto(old["fecha"])
    assert_periodo_abierto(fecha)
    descripcion = descripcion.strip()
    if not descripcion:
        raise ValueError("La descripción es obligatoria")
    monto_f = validate_monto(monto)
    db.execute(
        """UPDATE cuentas_por_cobrar SET fecha=?, descripcion=?, monto=?, fecha_vencimiento=?,
           cliente=?, contacto_id=?, updated_at=? WHERE id=?""",
        (fecha, descripcion, monto_f, fecha_vencimiento, cliente.strip(), contacto_id, _now(), cuenta_id),
    )


def eliminar_cuenta_cobrar(cuenta_id: int) -> None:
    old = get_cuenta_cobrar(cuenta_id)
    if not old:
        return
    assert_periodo_abierto(old["fecha"])
    db.execute("DELETE FROM cuentas_por_cobrar WHERE id=?", (cuenta_id,))


def marcar_cobrado(
    cuenta_id: int,
    registrar_ingreso: bool = True,
    generar_recibo: bool = False,
) -> dict[str, Any]:
    """Marca CxC como cobrada. Opcionalmente crea ingreso y/o recibo."""
    from . import pdf_docs  # lazy

    old = get_cuenta_cobrar(cuenta_id)
    if not old:
        raise ValueError("Cuenta no encontrada")
    if old["pagado"]:
        raise ValueError("Ya estaba cobrada")
    hoy = dt.date.today().strftime("%Y-%m-%d")
    assert_periodo_abierto(hoy)
    db.execute(
        "UPDATE cuentas_por_cobrar SET pagado=1, updated_at=? WHERE id=?",
        (_now(), cuenta_id),
    )
    _audit("cxc", cuenta_id, "cobrar", str(old["monto"]))
    result: dict[str, Any] = {"ingreso_id": None, "recibo_id": None, "pdf_path": None}
    nombre = old["cliente"] or ""
    if old["contacto_id"]:
        c = get_contacto(old["contacto_id"])
        if c:
            nombre = c["nombre"]
    if registrar_ingreso:
        result["ingreso_id"] = crear_ingreso(
            hoy,
            f"Cobro: {old['descripcion']}",
            old["monto"] / 100,
            "Ventas",
            notas=f"CxC #{cuenta_id}",
            contacto_id=old["contacto_id"],
        )
    if generar_recibo:
        rec = crear_recibo(
            fecha=hoy,
            concepto=old["descripcion"],
            monto=old["monto"] / 100,
            contacto_id=old["contacto_id"],
            contacto_nombre=nombre,
            tipo="cobro",
            ref_tipo="cxc",
            ref_id=cuenta_id,
        )
        result["recibo_id"] = rec["id"]
        result["pdf_path"] = rec.get("pdf_path")
        try:
            pdf_docs.generar_pdf_recibo(rec["id"])
        except Exception as exc:  # p. ej. falta reportlab: el cobro ya quedó registrado
            result["pdf_error"] = str(exc)
        refreshed = get_recibo(rec["id"])
        result["pdf_path"] = refreshed["pdf_path"] if refreshed else None
    return result


# ---------- CxP ----------

def listar_cuentas_pagar(q: str = "", solo_pendientes: bool = False) -> list[sqlite3.Row]:
    sql = """
        SELECT cp.*, c.nombre AS contacto_nombre
        FROM cuentas_por_pagar cp
        LEFT JOIN contactos c ON c.id = cp.contacto_id
        WHERE 1=1
    """
    params: list[Any] = []
    if solo_pendientes:
        sql += " AND cp.pagado=0"
    if q:
        sql += " AND (cp.descripcion LIKE ? OR IFNULL(cp.proveedor,'') LIKE ? OR IFNULL(c.nombre,'') LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like, like])
    sql += " ORDER BY cp.fecha_vencimiento ASC, cp.id DESC"
    return db.fetchall(sql, params)


def get_cuenta_pagar(cuenta_id: int) -> Optional[sqlite3.Row]:
    return db.fetchone("SELECT * FROM cuentas_por_pagar WHERE id=?", (cuenta_id,))


def crear_cuenta_pagar(
    fecha: str,
    descripcion: str,
    monto: Any,
    fecha_vencimiento: str,
    proveedor: str = "",
    contacto_id: Optional[int] = None,
) -> int:
    fecha = validate_fecha(fecha)
    fecha_vencimiento = validate_fecha(fecha_vencimiento)
    assert_periodo_abierto(fecha)
    descripcion = descripcion.strip()
    if not descripcion:
        raise ValueError("La descripción es obligatoria")
    monto_f = validate_monto(monto)
    now = _now()
    cid = int(
        db.execute(
            """INSERT INTO cuentas_por_pagar
               (fecha, descripcion, monto, fecha_vencimiento, pagado, proveedor, contacto_id, created_at, updated_at)
               VALUES (?,?,?,?,0,?,?,?,?)""",
            (fecha, descripcion, monto_f, fecha_vencimiento, proveedor.strip(), contacto_id, now, now),
        )
    )
    _audit("cxp", cid, "crear", f"{descripcion} {monto_f}")
    return cid


def actualizar_cuenta_pagar(
    cuenta_id: int,
    fecha: str,
    descripcion: str,
    monto: Any,
    fecha_vencimiento: str,
    proveedor: str = "",
    contacto_id: Optional[int] = None,
) -> None:
    old = get_cuenta_pagar(cuenta_id)
    if not old:
        raise ValueError("Cuenta no encontrada")
    if old["pagado"]:
        raise ValueError("No se puede editar una cuenta ya pagada")
    fecha = validate_fecha(fecha)
    fecha_vencimiento = validate_fecha(fecha_vencimiento)
    assert_periodo_abierto(old["fecha"])
    assert_periodo_abierto(fecha)
    descripcion = descripcion.strip()
    if not descripcion:
        raise ValueError("La descripción es obligatoria")
    monto_f = validate_monto(monto)
    db.execute(
        """UPDATE cuentas_por_pagar SET fecha=?, descripcion=?, monto=?, fecha_vencimiento=?,
           proveedor=?, contacto_id=?, updated_at=? WHERE id=?""",
        (fecha, descripcion, monto_f, fecha_vencimiento, proveedor.strip(), contacto_id, _now(), cuenta_id),
    )


def eliminar_cuenta_pagar(cuenta_id: int) -> None:
    old = get_cuenta_pagar(cuenta_id)
    if not old:
        return
    assert_periodo_abierto(old["fecha"])
    db.execute("DELETE FROM cuentas_por_pagar WHERE id=?", (cuenta_id,))


def marcar_pagado(
    cuenta_id: int,
    registrar_egreso: bool = True,
    generar_recibo: bool = False,
) -> dict[str, Any]:
    from . import pdf_docs

    old = get_cuenta_pagar(cuenta_id)
    if not old:
        raise ValueError("Cuenta no encontrada")
    if old["pagado"]:
        raise ValueError("Ya estaba pagada")
    hoy = dt.date.today().strftime("%Y-%m-%d")
    assert_periodo_abierto(hoy)
    db.execute(
        "UPDATE cuentas_por_pagar SET pagado=1, updated_at=? WHERE id=?",
        (_now(), cuenta_id),
    )
    _audit("cxp", cuenta_id, "pagar", str(old["monto"]))
    result: dict[str, Any] = {"egreso_id": None, "recibo_id": None, "pdf_path": None}
    nombre = old["proveedor"] or ""
    if old["contacto_id"]:
        c = get_contacto(old["contacto_id"])
        if c:
            nombre = c["nombre"]
    if registrar_egreso:
        result["egreso_id"] = crear_egreso(
            hoy,
            f"Pago: {old['descripcion']}",
            old["monto"] / 100,
            "Operativos",
            notas=f"CxP #{cuenta_id}",
            contacto_id=old["contacto_id"],
        )
    if generar_recibo:
        rec = crear_recibo(
            fecha=hoy,
            concepto=old["descripcion"],
            monto=old["monto"] / 100,
            contacto_id=old["contacto_id"],
            contacto_nombre=nombre,
            tipo="pago",
            ref_tipo="cxp",
            ref_id=cuenta_id,
        )
        result["recibo_id"] = rec["id"]
        try:
            pdf_docs.generar_pdf_recibo(rec["id"])
        except Exception as exc:  # p. ej. falta reportlab: el pago ya quedó registrado
            result["pdf_error"] = str(exc)
        refreshed = get_recibo(rec["id"])
        result["pdf_path"] = refreshed["pdf_path"] if refreshed else None
    return result


# ---------- Recibos ----------

def siguiente_numero_recibo(cursor=None) -> str:
    """Siguiente número REC-#### derivando del esquema (nunca del config).

    Si se pasa `cursor`, el cálculo se hace en la misma transacción (atómico)."""
    def _next(c):
        fila = c.execute(
            "SELECT numero FROM recibos ORDER BY CAST(SUBSTR(numero, 5) AS INTEGER) DESC LIMIT 1"
        ).fetchone()
        n = int(fila["numero"][4:]) + 1 if fila else 1
        return f"REC-{n:04d}"
    if cursor is not None:
        return _next(cursor)
    with db.get_conn() as conn:
        return _next(conn)


def _bump_recibo_next() -> None:
    """Obsoleto: se conserva por compatibilidad (ya no se usa)."""
    return


def crear_recibo(
    fecha: str,
    concepto: str,
    monto: Any,
    contacto_id: Optional[int] = None,
    contacto_nombre: str = "",
    tipo: str = "cobro",
    ref_tipo: Optional[str] = None,
    ref_id: Optional[int] = None,
    metodo_pago: str = "",
    notas: str = "",
) -> dict[str, Any]:
    fecha = validate_fecha(fecha)
    assert_periodo_abierto(fecha)
    concepto = concepto.strip()
    if not concepto:
        raise ValueError("El concepto es obligatorio")
    monto_f = validate_monto(monto)
    if contacto_id and not contacto_nombre:
        c = get_contacto(contacto_id)
        if c:
            contacto_nombre = c["nombre"]
    now = _now()
    with db.get_conn() as conn:
        numero = siguiente_numero_recibo(conn)
        cur = conn.execute(
            """INSERT INTO recibos
               (numero, fecha, concepto, monto, contacto_id, contacto_nombre, tipo, ref_tipo, ref_id,
                metodo_pago, notas, created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (numero, fecha, concepto, monto_f, contacto_id, contacto_nombre, tipo, ref_tipo, ref_id,
             (metodo_pago or "").strip(), (notas or "").strip(), now, now),
        )
        rid = int(cur.lastrowid)
    row = get_recibo(rid)
    _audit("recibo", rid, "crear", f"{numero} {concepto} {monto_f}")
    return dict(row) if row else {"id": rid, "numero": numero}


def listar_recibos(q: str = "", limit: Optional[int] = None, offset: int = 0) -> list[sqlite3.Row]:
    sql = "SELECT * FROM recibos WHERE 1=1"
    params: list[Any] = []
    if q:
        sql += " AND (numero LIKE ? OR concepto LIKE ? OR IFNULL(contacto_nombre,'') LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like, like])
    sql += " ORDER BY fecha DESC, id DESC"
    if limit is not None:
        sql += f" LIMIT {int(limit)} OFFSET {int(offset)}"
    return db.fetchall(sql, params)


def contar_recibos(q: str = "") -> int:
    sql = "SELECT COUNT(*) AS n FROM recibos WHERE 1=1"
    params: list[Any] = []
    if q:
        sql += " AND (numero LIKE ? OR concepto LIKE ? OR IFNULL(contacto_nombre,'') LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like, like])
    return int(db.fetchone(sql, params)["n"])


def get_recibo(recibo_id: int) -> Optional[sqlite3.Row]:
    return db.fetchone("SELECT * FROM recibos WHERE id=?", (recibo_id,))


def eliminar_recibo(recibo_id: int) -> None:
    old = get_recibo(recibo_id)
    if not old:
        return
    assert_periodo_abierto(old["fecha"])
    db.execute("DELETE FROM recibos WHERE id=?", (recibo_id,))


def set_recibo_pdf(recibo_id: int, pdf_path: str) -> None:
    db.execute(
        "UPDATE recibos SET pdf_path=?, updated_at=? WHERE id=?",
        (pdf_path, _now(), recibo_id),
    )


# ---------- Periodos ----------

def listar_periodos_cerrados() -> list[sqlite3.Row]:
    return db.fetchall("SELECT * FROM periodos_cerrados ORDER BY anio_mes DESC")


def cerrar_periodo(anio_mes: str, notas: str = "") -> None:
    if len(anio_mes) != 7 or anio_mes[4] != "-":
        raise ValueError("Use formato YYYY-MM")
    # validar
    dt.datetime.strptime(anio_mes + "-01", "%Y-%m-%d")
    db.execute(
        "INSERT OR IGNORE INTO periodos_cerrados (anio_mes, cerrado_en, notas) VALUES (?,?,?)",
        (anio_mes, _now(), notas.strip()),
    )


def reabrir_periodo(anio_mes: str) -> None:
    db.execute("DELETE FROM periodos_cerrados WHERE anio_mes=?", (anio_mes,))


# ---------- Alertas ----------

def alertas_vencimientos(dias: int = 7) -> dict[str, list[sqlite3.Row]]:
    hoy = dt.date.today()
    limite = (hoy + dt.timedelta(days=dias)).strftime("%Y-%m-%d")
    hoy_s = hoy.strftime("%Y-%m-%d")
    vencidas_cc = db.fetchall(
        "SELECT * FROM cuentas_por_cobrar WHERE pagado=0 AND fecha_vencimiento < ? ORDER BY fecha_vencimiento",
        (hoy_s,),
    )
    por_vencer_cc = db.fetchall(
        """SELECT * FROM cuentas_por_cobrar
           WHERE pagado=0 AND fecha_vencimiento >= ? AND fecha_vencimiento <= ?
           ORDER BY fecha_vencimiento""",
        (hoy_s, limite),
    )
    vencidas_cp = db.fetchall(
        "SELECT * FROM cuentas_por_pagar WHERE pagado=0 AND fecha_vencimiento < ? ORDER BY fecha_vencimiento",
        (hoy_s,),
    )
    por_vencer_cp = db.fetchall(
        """SELECT * FROM cuentas_por_pagar
           WHERE pagado=0 AND fecha_vencimiento >= ? AND fecha_vencimiento <= ?
           ORDER BY fecha_vencimiento""",
        (hoy_s, limite),
    )
    return {
        "cc_vencidas": vencidas_cc,
        "cc_por_vencer": por_vencer_cc,
        "cp_vencidas": vencidas_cp,
        "cp_por_vencer": por_vencer_cp,
    }


# ---------- Cartera (inversiones y cripto) ----------

TIPOS_ACTIVO = ("cripto", "accion", "fondo", "inmueble", "otro")


def _numero_activo(valor: Any, etiqueta: str, permitir_cero: bool = True) -> float:
    try:
        if isinstance(valor, str):
            if not valor.strip():
                raise ValueError(f"{etiqueta} es obligatorio")
            numero = _parse_numero(valor)
        else:
            numero = float(valor or 0)
    except ValueError as exc:
        if "obligatorio" in str(exc):
            raise
        raise ValueError(f"{etiqueta} no es un número válido") from exc
    if numero < 0:
        raise ValueError(f"{etiqueta} no puede ser negativo")
    if not permitir_cero and numero == 0:
        raise ValueError(f"{etiqueta} debe ser mayor a cero")
    return numero


def listar_activos() -> list[sqlite3.Row]:
    return db.fetchall("SELECT * FROM activos ORDER BY nombre COLLATE NOCASE")


def get_activo(activo_id: int) -> Optional[sqlite3.Row]:
    return db.fetchone("SELECT * FROM activos WHERE id=?", (activo_id,))


def _validar_activo(nombre, tipo, cantidad, precio_compra, precio_actual) -> tuple:
    nombre = (nombre or "").strip()
    if not nombre:
        raise ValueError("El nombre es obligatorio")
    if tipo not in TIPOS_ACTIVO:
        raise ValueError("Tipo de activo inválido")
    cant = _numero_activo(cantidad, "La cantidad", permitir_cero=False)
    pc = _numero_activo(precio_compra, "El precio de compra")
    if precio_actual is None or (isinstance(precio_actual, str) and not precio_actual.strip()):
        pa = pc
    else:
        pa = _numero_activo(precio_actual, "El precio actual")
    return nombre, cant, pc, pa


def crear_activo(
    nombre: str,
    tipo: str = "otro",
    simbolo: str = "",
    cantidad: Any = 0,
    precio_compra: Any = 0,
    precio_actual: Any = None,
    notas: str = "",
) -> int:
    nombre, cant, pc, pa = _validar_activo(nombre, tipo, cantidad, precio_compra, precio_actual)
    now = _now()
    aid = int(
        db.execute(
            """INSERT INTO activos (nombre, simbolo, tipo, cantidad, precio_compra, precio_actual, notas, created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (nombre, (simbolo or "").strip(), tipo, cant, pc, pa, (notas or "").strip(), now, now),
        )
    )
    _registrar_precio(aid, pa, fecha=dt.date.today().strftime("%Y-%m-%d"))
    _audit("activo", aid, "crear", f"{nombre} {cant} x {pc}")
    return aid


def actualizar_activo(
    activo_id: int,
    nombre: str,
    tipo: str = "otro",
    simbolo: str = "",
    cantidad: Any = 0,
    precio_compra: Any = 0,
    precio_actual: Any = None,
    notas: str = "",
) -> None:
    old = get_activo(activo_id)
    if not old:
        raise ValueError("Activo no encontrado")
    nombre, cant, pc, pa = _validar_activo(nombre, tipo, cantidad, precio_compra, precio_actual)
    db.execute(
        """UPDATE activos SET nombre=?, simbolo=?, tipo=?, cantidad=?, precio_compra=?, precio_actual=?,
           notas=?, updated_at=? WHERE id=?""",
        (nombre, (simbolo or "").strip(), tipo, cant, pc, pa, (notas or "").strip(), _now(), activo_id),
    )
    if abs(float(old["precio_actual"] or 0) - float(pa)) > 1e-12:
        _registrar_precio(activo_id, pa)
    _audit("activo", activo_id, "actualizar", f"{nombre} {cant} x {pc} -> {pa}")


def eliminar_activo(activo_id: int) -> None:
    old = get_activo(activo_id)
    db.execute("DELETE FROM activos WHERE id=?", (activo_id,))
    db.execute("DELETE FROM activos_historial WHERE activo_id=?", (activo_id,))
    if old:
        _audit("activo", activo_id, "eliminar", old["nombre"])


def _registrar_precio(activo_id: int, precio: float, fecha: Optional[str] = None) -> None:
    try:
        db.execute(
            "INSERT INTO activos_historial (activo_id, fecha, precio, created_at) VALUES (?,?,?,?)",
            (activo_id, fecha or dt.date.today().strftime("%Y-%m-%d"), float(precio), _now()),
        )
    except Exception:
        pass


def actualizar_precio_activo(activo_id: int, precio_actual: Any) -> None:
    """Actualiza solo el precio actual y guarda el histórico."""
    old = get_activo(activo_id)
    if not old:
        raise ValueError("Activo no encontrado")
    pa = _numero_activo(precio_actual, "El precio actual", permitir_cero=False)
    db.execute(
        "UPDATE activos SET precio_actual=?, updated_at=? WHERE id=?",
        (pa, _now(), activo_id),
    )
    _registrar_precio(activo_id, pa)
    _audit("activo", activo_id, "precio", f"{old['precio_actual']} -> {pa}")


def historial_activo(activo_id: int, limite: int = 30) -> list[sqlite3.Row]:
    return db.fetchall(
        "SELECT * FROM activos_historial WHERE activo_id=? ORDER BY fecha DESC, id DESC LIMIT ?",
        (activo_id, int(limite)),
    )


def resumen_cartera(activos: Optional[list] = None) -> dict[str, float]:
    """Valor total, dinero invertido y ganancia (en unidades de la moneda)."""
    rows = activos if activos is not None else listar_activos()
    invertido = 0.0
    valor = 0.0
    for r in rows:
        cant = float(r["cantidad"] or 0)
        invertido += cant * float(r["precio_compra"] or 0)
        valor += cant * float(r["precio_actual"] or 0)
    ganancia = valor - invertido
    pct = (ganancia / invertido * 100) if invertido else 0.0
    return {
        "invertido": round(invertido, 6),
        "valor": round(valor, 6),
        "ganancia": round(ganancia, 6),
        "ganancia_pct": round(pct, 2),
    }


def resumen_por_activo(activos: Optional[list] = None) -> list[dict[str, Any]]:
    """Cada activo con su valor, ganancia y porcentaje (para tablas y gráficos)."""
    rows = activos if activos is not None else listar_activos()
    total = 0.0
    calculados: list[dict[str, Any]] = []
    for r in rows:
        cant = float(r["cantidad"] or 0)
        pc = float(r["precio_compra"] or 0)
        pa = float(r["precio_actual"] or 0)
        inv = cant * pc
        val = cant * pa
        gan = val - inv
        pct = (gan / inv * 100) if inv else 0.0
        total += val
        d = dict(r)
        d.update(
            {
                "valor": val,
                "invertido": inv,
                "ganancia": gan,
                "ganancia_pct": pct,
            }
        )
        calculados.append(d)
    for d in calculados:
        d["peso_pct"] = round((d["valor"] / total * 100), 1) if total else 0.0
    return calculados


# ---------------------------------------------------------------------------
# Presupuestos mensuales
# ---------------------------------------------------------------------------

def listar_presupuestos(anio_mes: Optional[str] = None, tipo: Optional[str] = None) -> list[sqlite3.Row]:
    sql = "SELECT * FROM presupuestos WHERE 1=1"
    params: list[Any] = []
    if anio_mes:
        sql += " AND anio_mes=?"
        params.append(str(anio_mes))
    if tipo:
        sql += " AND tipo=?"
        params.append(tipo)
    sql += " ORDER BY tipo, categoria COLLATE NOCASE"
    return db.fetchall(sql, params)


def get_presupuesto(presupuesto_id: int) -> Optional[sqlite3.Row]:
    return db.fetchone("SELECT * FROM presupuestos WHERE id=?", (presupuesto_id,))


def guardar_presupuesto(anio_mes: str, tipo: str, categoria: str, monto: Any) -> int:
    """Crea o actualiza el presupuesto de una categoría para un mes."""
    anio_mes = str(anio_mes or "").strip()
    if len(anio_mes) != 7 or anio_mes[4] != "-":
        raise ValueError("El mes debe tener formato AAAA-MM")
    dt.datetime.strptime(anio_mes + "-01", "%Y-%m-%d")
    if tipo not in ("ingreso", "egreso"):
        raise ValueError("Tipo de presupuesto inválido")
    categoria = (categoria or "").strip()
    if not categoria:
        raise ValueError("La categoría es obligatoria")
    monto_f = validate_monto(monto)
    now = _now()
    row = db.fetchone(
        "SELECT id FROM presupuestos WHERE anio_mes=? AND tipo=? AND categoria=?",
        (anio_mes, tipo, categoria),
    )
    if row:
        db.execute(
            "UPDATE presupuestos SET monto=?, updated_at=? WHERE id=?",
            (monto_f, now, row["id"]),
        )
        pid = int(row["id"])
        _audit("presupuesto", pid, "actualizar", f"{anio_mes} {categoria} {monto_f}")
    else:
        pid = int(
            db.execute(
                """INSERT INTO presupuestos (anio_mes, tipo, categoria, monto, created_at, updated_at)
                   VALUES (?,?,?,?,?,?)""",
                (anio_mes, tipo, categoria, monto_f, now, now),
            )
        )
        _audit("presupuesto", pid, "crear", f"{anio_mes} {categoria} {monto_f}")
    return pid


def eliminar_presupuesto(presupuesto_id: int) -> None:
    row = get_presupuesto(presupuesto_id)
    db.execute("DELETE FROM presupuestos WHERE id=?", (presupuesto_id,))
    if row:
        _audit("presupuesto", presupuesto_id, "eliminar", f"{row['anio_mes']} {row['categoria']}")


def _gasto_categoria_mes(tipo: str, categoria: str, anio_mes: str) -> int:
    tabla = "ingresos" if tipo == "ingreso" else "egresos"
    fi, ff = fechas.rango_mes(anio_mes)
    if categoria == "*":
        row = db.fetchone(
            f"SELECT COALESCE(SUM(monto),0) AS s FROM {tabla} WHERE fecha BETWEEN ? AND ?",
            (fi, ff),
        )
    else:
        row = db.fetchone(
            f"SELECT COALESCE(SUM(monto),0) AS s FROM {tabla} WHERE fecha BETWEEN ? AND ? AND categoria=?",
            (fi, ff, categoria),
        )
    return int(row["s"] or 0) if row else 0


def estado_presupuestos(anio_mes: Optional[str] = None) -> list[dict[str, Any]]:
    """Presupuestos del mes con lo gastado/recaudado y el porcentaje de avance."""
    anio_mes = anio_mes or fechas.mes_actual()
    resultado: list[dict[str, Any]] = []
    for r in listar_presupuestos(anio_mes):
        monto = int(r["monto"] or 0)
        real = _gasto_categoria_mes(r["tipo"], r["categoria"], anio_mes)
        pct = round(real / monto * 100, 1) if monto else 0.0
        resultado.append(
            {
                "id": int(r["id"]),
                "anio_mes": r["anio_mes"],
                "tipo": r["tipo"],
                "categoria": r["categoria"],
                "presupuesto": monto,
                "real": real,
                "restante": monto - real,
                "pct": pct,
                "excedido": real > monto,
                "cerca": (not real > monto) and pct >= 80,
            }
        )
    # Primero los excedidos, luego los más usados.
    resultado.sort(key=lambda x: (not x["excedido"], -x["pct"]))
    return resultado


def resumen_presupuestos(anio_mes: Optional[str] = None) -> dict[str, int]:
    estados = estado_presupuestos(anio_mes)
    egresos = [e for e in estados if e["tipo"] == "egreso"]
    return {
        "total": sum(e["presupuesto"] for e in egresos),
        "real": sum(e["real"] for e in egresos),
        "restante": sum(e["presupuesto"] - e["real"] for e in egresos),
        "excedidos": sum(1 for e in egresos if e["excedido"]),
        "cantidad": len(estados),
    }


def copiar_presupuestos(desde: str, hasta: str) -> int:
    """Copia los presupuestos de un mes a otro; devuelve cuántos copió."""
    if desde == hasta:
        return 0
    n = 0
    for r in listar_presupuestos(desde):
        existe = db.fetchone(
            "SELECT 1 FROM presupuestos WHERE anio_mes=? AND tipo=? AND categoria=?",
            (hasta, r["tipo"], r["categoria"]),
        )
        if existe:
            continue
        db.execute(
            """INSERT INTO presupuestos (anio_mes, tipo, categoria, monto, created_at, updated_at)
               VALUES (?,?,?,?,?,?)""",
            (hasta, r["tipo"], r["categoria"], r["monto"], _now(), _now()),
        )
        n += 1
    return n


def sugerir_presupuestos(anio_mes: Optional[str] = None, tipo: str = "egreso", meses: int = 3) -> list[dict[str, Any]]:
    """Promedio de gasto por categoría en los últimos meses (para sugerir montos)."""
    anio_mes = anio_mes or fechas.mes_actual()
    tabla = "ingresos" if tipo == "ingreso" else "egresos"
    meses = max(1, int(meses))
    inicio = fechas.rango_mes(fechas.sumar_meses_texto(anio_mes, -meses))[0]
    fin = fechas.rango_mes(fechas.sumar_meses_texto(anio_mes, -1))[1]
    rows = db.fetchall(
        f"""SELECT COALESCE(categoria,'Otros') AS cat, SUM(monto) AS total, COUNT(*) AS n
            FROM {tabla} WHERE fecha BETWEEN ? AND ? GROUP BY cat ORDER BY total DESC""",
        (inicio, fin),
    )
    resultado = []
    for r in rows:
        promedio = int(round((r["total"] or 0) / meses))
        if promedio <= 0:
            continue
        resultado.append(
            {"categoria": r["cat"], "promedio": promedio, "total": int(r["total"] or 0), "movimientos": int(r["n"] or 0)}
        )
    return resultado


# ---------------------------------------------------------------------------
# Movimientos recurrentes
# ---------------------------------------------------------------------------

FRECUENCIAS: dict[str, str] = {
    "diaria": "Diaria",
    "semanal": "Semanal",
    "quincenal": "Quincenal",
    "mensual": "Mensual",
    "anual": "Anual",
}


def siguiente_ocurrencia(fecha: Any, frecuencia: str, cada: int = 1) -> str:
    """Calcula la próxima fecha de un movimiento recurrente."""
    if isinstance(fecha, str):
        d = dt.date.fromisoformat(fecha[:10])
    elif isinstance(fecha, dt.datetime):
        d = fecha.date()
    else:
        d = fecha
    cada = max(1, int(cada or 1))
    if frecuencia == "diaria":
        nxt = d + dt.timedelta(days=cada)
    elif frecuencia == "semanal":
        nxt = d + dt.timedelta(weeks=cada)
    elif frecuencia == "quincenal":
        nxt = d + dt.timedelta(days=15 * cada)
    elif frecuencia == "mensual":
        nxt = _sumar_meses_fecha(d, cada)
    elif frecuencia == "anual":
        nxt = _sumar_meses_fecha(d, 12 * cada)
    else:
        raise ValueError("Frecuencia inválida")
    return nxt.strftime("%Y-%m-%d")


def _sumar_meses_fecha(d: dt.date, meses: int) -> dt.date:
    import calendar

    total = d.year * 12 + (d.month - 1) + int(meses)
    anio, mes = divmod(total, 12)
    mes += 1
    dia = min(d.day, calendar.monthrange(anio, mes)[1])
    return dt.date(anio, mes, dia)


def listar_recurrentes(solo_activos: bool = False) -> list[sqlite3.Row]:
    sql = "SELECT * FROM recurrentes"
    if solo_activos:
        sql += " WHERE activo=1"
    sql += " ORDER BY activo DESC, proxima_fecha ASC, id DESC"
    return db.fetchall(sql)


def get_recurrente(recurrente_id: int) -> Optional[sqlite3.Row]:
    return db.fetchone("SELECT * FROM recurrentes WHERE id=?", (recurrente_id,))


def _validar_recurrente(tipo, descripcion, monto, categoria, frecuencia, cada, proxima_fecha) -> tuple:
    if tipo not in ("ingreso", "egreso"):
        raise ValueError("Tipo inválido")
    descripcion = (descripcion or "").strip()
    if not descripcion:
        raise ValueError("La descripción es obligatoria")
    monto_f = validate_monto(monto)
    categoria = (categoria or "Otros").strip() or "Otros"
    if frecuencia not in FRECUENCIAS:
        raise ValueError("Frecuencia inválida")
    try:
        cada_i = max(1, int(cada or 1))
    except (TypeError, ValueError) as exc:
        raise ValueError("La frecuencia debe ser un número entero") from exc
    prox = validate_fecha(proxima_fecha) if proxima_fecha else dt.date.today().strftime("%Y-%m-%d")
    return tipo, descripcion, monto_f, categoria, frecuencia, cada_i, prox


def crear_recurrente(
    tipo: str,
    descripcion: str,
    monto: Any,
    categoria: str = "Otros",
    frecuencia: str = "mensual",
    cada: int = 1,
    proxima_fecha: Optional[str] = None,
    notas: str = "",
    activo: bool = True,
) -> int:
    datos = _validar_recurrente(tipo, descripcion, monto, categoria, frecuencia, cada, proxima_fecha)
    now = _now()
    rid = int(
        db.execute(
            """INSERT INTO recurrentes
               (tipo, descripcion, monto, categoria, frecuencia, cada, proxima_fecha, activo, notas, created_at, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (*datos, 1 if activo else 0, (notas or "").strip(), now, now),
        )
    )
    _audit("recurrente", rid, "crear", f"{tipo} {descripcion} {datos[2]}")
    return rid


def actualizar_recurrente(
    recurrente_id: int,
    tipo: str,
    descripcion: str,
    monto: Any,
    categoria: str = "Otros",
    frecuencia: str = "mensual",
    cada: int = 1,
    proxima_fecha: Optional[str] = None,
    notas: str = "",
    activo: bool = True,
) -> None:
    if not get_recurrente(recurrente_id):
        raise ValueError("Recurrente no encontrado")
    datos = _validar_recurrente(tipo, descripcion, monto, categoria, frecuencia, cada, proxima_fecha)
    db.execute(
        """UPDATE recurrentes SET tipo=?, descripcion=?, monto=?, categoria=?, frecuencia=?, cada=?,
           proxima_fecha=?, activo=?, notas=?, updated_at=? WHERE id=?""",
        (*datos, 1 if activo else 0, (notas or "").strip(), _now(), recurrente_id),
    )
    _audit("recurrente", recurrente_id, "actualizar", f"{tipo} {descripcion} {datos[2]}")


def eliminar_recurrente(recurrente_id: int) -> None:
    row = get_recurrente(recurrente_id)
    db.execute("DELETE FROM recurrentes WHERE id=?", (recurrente_id,))
    if row:
        _audit("recurrente", recurrente_id, "eliminar", row["descripcion"])


def procesar_recurrentes(hoy: Optional[Any] = None) -> list[dict[str, Any]]:
    """Crea los movimientos vencidos de las plantillas recurrentes activas.

    Devuelve la lista de movimientos creados (y de errores, si un período
    cerrado impide crear alguno). Es seguro llamarla varias veces.
    """
    if hoy is None:
        fecha_hoy = dt.date.today()
    elif isinstance(hoy, str):
        fecha_hoy = dt.date.fromisoformat(hoy[:10])
    elif isinstance(hoy, dt.datetime):
        fecha_hoy = hoy.date()
    else:
        fecha_hoy = hoy

    resultados: list[dict[str, Any]] = []
    for r in listar_recurrentes(solo_activos=True):
        try:
            prox = dt.date.fromisoformat(str(r["proxima_fecha"])[:10])
        except (ValueError, TypeError):
            continue
        frecuencia = r["frecuencia"]
        cada = int(r["cada"] or 1)
        guard = 0
        while prox <= fecha_hoy and guard < 400:
            guard += 1
            try:
                if r["tipo"] == "ingreso":
                    mov_id = crear_ingreso(
                        prox.strftime("%Y-%m-%d"),
                        r["descripcion"],
                        int(r["monto"]) / 100.0,
                        r["categoria"] or "Otros",
                        notas=f"Recurrente #{r['id']} {r['notas'] or ''}".strip(),
                    )
                else:
                    mov_id = crear_egreso(
                        prox.strftime("%Y-%m-%d"),
                        r["descripcion"],
                        int(r["monto"]) / 100.0,
                        r["categoria"] or "Otros",
                        notas=f"Recurrente #{r['id']} {r['notas'] or ''}".strip(),
                    )
            except ValueError as exc:
                # Período cerrado u otra validación: no avanzar para no perderlo.
                resultados.append(
                    {"recurrente_id": int(r["id"]), "error": str(exc), "fecha": prox.strftime("%Y-%m-%d")}
                )
                break
            try:
                nxt = dt.date.fromisoformat(siguiente_ocurrencia(prox, frecuencia, cada))
            except ValueError as exc:
                resultados.append({"recurrente_id": int(r["id"]), "error": str(exc)})
                break
            db.execute(
                "UPDATE recurrentes SET proxima_fecha=?, ultima_ejecucion=?, updated_at=? WHERE id=?",
                (nxt.strftime("%Y-%m-%d"), prox.strftime("%Y-%m-%d"), _now(), r["id"]),
            )
            resultados.append(
                {
                    "recurrente_id": int(r["id"]),
                    "movimiento_id": mov_id,
                    "tipo": r["tipo"],
                    "fecha": prox.strftime("%Y-%m-%d"),
                    "descripcion": r["descripcion"],
                }
            )
            prox = nxt
    return resultados


# ---------------------------------------------------------------------------
# Búsqueda global y actividad reciente
# ---------------------------------------------------------------------------

def buscar_global(q: str, limite_por_grupo: int = 6) -> list[dict[str, Any]]:
    """Busca en movimientos, contactos, cuentas, activos y recibos."""
    q = (q or "").strip()
    if not q:
        return []
    like = f"%{q}%"
    lim = max(1, int(limite_por_grupo))
    out: list[dict[str, Any]] = []

    def add(grupo, nav, r, titulo, subtitulo, monto=None):
        out.append(
            {
                "grupo": grupo,
                "nav": nav,
                "id": int(r["id"]),
                "titulo": titulo,
                "subtitulo": subtitulo,
                "fecha": r["fecha"] if "fecha" in r.keys() else "",
                "monto": monto,
            }
        )

    for r in db.fetchall(
        """SELECT i.*, IFNULL(c.nombre,'') AS contacto_nombre FROM ingresos i
           LEFT JOIN contactos c ON c.id=i.contacto_id
           WHERE i.descripcion LIKE ? OR i.categoria LIKE ? OR i.notas LIKE ? OR IFNULL(c.nombre,'') LIKE ?
           ORDER BY i.fecha DESC, i.id DESC LIMIT ?""",
        (like, like, like, like, lim),
    ):
        add("Ingresos", "ingresos", r, r["descripcion"], f"{r['fecha']} · {r['categoria'] or ''}", int(r["monto"]))

    for r in db.fetchall(
        """SELECT e.*, IFNULL(c.nombre,'') AS contacto_nombre FROM egresos e
           LEFT JOIN contactos c ON c.id=e.contacto_id
           WHERE e.descripcion LIKE ? OR e.categoria LIKE ? OR e.notas LIKE ? OR IFNULL(c.nombre,'') LIKE ?
           ORDER BY e.fecha DESC, e.id DESC LIMIT ?""",
        (like, like, like, like, lim),
    ):
        add("Gastos", "egresos", r, r["descripcion"], f"{r['fecha']} · {r['categoria'] or ''}", int(r["monto"]))

    for r in db.fetchall(
        """SELECT cc.*, IFNULL(c.nombre,'') AS contacto_nombre FROM cuentas_por_cobrar cc
           LEFT JOIN contactos c ON c.id=cc.contacto_id
           WHERE cc.descripcion LIKE ? OR cc.cliente LIKE ? OR IFNULL(c.nombre,'') LIKE ?
           ORDER BY cc.fecha_vencimiento ASC LIMIT ?""",
        (like, like, like, lim),
    ):
        estado = "pagada" if r["pagado"] else "pendiente"
        add("Por cobrar", "cxc", r, r["descripcion"], f"{r['cliente'] or r['contacto_nombre']} · {estado}", int(r["monto"]))

    for r in db.fetchall(
        """SELECT cp.*, IFNULL(c.nombre,'') AS contacto_nombre FROM cuentas_por_pagar cp
           LEFT JOIN contactos c ON c.id=cp.contacto_id
           WHERE cp.descripcion LIKE ? OR cp.proveedor LIKE ? OR IFNULL(c.nombre,'') LIKE ?
           ORDER BY cp.fecha_vencimiento ASC LIMIT ?""",
        (like, like, like, lim),
    ):
        estado = "pagada" if r["pagado"] else "pendiente"
        add("Por pagar", "cxp", r, r["descripcion"], f"{r['proveedor'] or r['contacto_nombre']} · {estado}", int(r["monto"]))

    for r in db.fetchall(
        """SELECT * FROM contactos WHERE nombre LIKE ? OR telefono LIKE ? OR IFNULL(email,'') LIKE ? OR notas LIKE ?
           ORDER BY nombre COLLATE NOCASE LIMIT ?""",
        (like, like, like, like, lim),
    ):
        add("Contactos", "contactos", r, r["nombre"], f"{r['tipo']} · {r['telefono'] or ''}".strip(" ·"))

    for r in db.fetchall(
        "SELECT * FROM activos WHERE nombre LIKE ? OR simbolo LIKE ? OR notas LIKE ? ORDER BY nombre LIMIT ?",
        (like, like, like, lim),
    ):
        add("Cartera", "cartera", r, r["nombre"], f"{r['simbolo'] or r['tipo']} · {r['cantidad']}")

    for r in db.fetchall(
        "SELECT * FROM recibos WHERE numero LIKE ? OR concepto LIKE ? OR IFNULL(contacto_nombre,'') LIKE ? ORDER BY fecha DESC LIMIT ?",
        (like, like, like, lim),
    ):
        add("Recibos", "recibos", r, f"{r['numero']} · {r['concepto']}", f"{r['fecha']} · {r['contacto_nombre'] or ''}".strip(" ·"), int(r["monto"]))

    for r in db.fetchall(
        "SELECT * FROM facturas WHERE numero LIKE ? OR cliente LIKE ? OR notas LIKE ? ORDER BY fecha DESC, id DESC LIMIT ?",
        (like, like, like, lim),
    ):
        add(
            "Facturas",
            "facturacion",
            r,
            f"{r['numero']} · {r['cliente']}",
            f"{r['fecha']} · {r['estado']}",
            int(r["total"] or 0),
        )

    for r in db.fetchall(
        "SELECT * FROM productos WHERE nombre LIKE ? OR categoria LIKE ? OR notas LIKE ? ORDER BY nombre COLLATE NOCASE LIMIT ?",
        (like, like, like, lim),
    ):
        add("Productos", "inventario", r, r["nombre"], f"{r['categoria'] or 'Sin categoría'} · stock {r['stock']}")

    for r in db.fetchall(
        "SELECT * FROM empleados WHERE nombre LIKE ? OR cargo LIKE ? OR notas LIKE ? ORDER BY nombre COLLATE NOCASE LIMIT ?",
        (like, like, like, lim),
    ):
        add("Empleados", "nomina", r, r["nombre"], r["cargo"] or "Sin cargo")

    return out


def ultimos_movimientos(limite: int = 8) -> list[dict[str, Any]]:
    """Ingresos y egresos mezclados, del más reciente al más antiguo."""
    lim = max(1, int(limite))
    rows = db.fetchall(
        """SELECT * FROM (
               SELECT id, 'ingreso' AS tipo, fecha, descripcion, monto, categoria, notas, created_at
               FROM ingresos
               UNION ALL
               SELECT id, 'egreso' AS tipo, fecha, descripcion, monto, categoria, notas, created_at
               FROM egresos
           ) ORDER BY fecha DESC, id DESC LIMIT ?""",
        (lim,),
    )
    return [dict(r) for r in rows]


def listar_meses_con_datos() -> list[str]:
    rows = db.fetchall(
        """SELECT DISTINCT substr(fecha,1,7) AS mes FROM (
               SELECT fecha FROM ingresos UNION ALL SELECT fecha FROM egresos
           ) ORDER BY mes DESC"""
    )
    return [r["mes"] for r in rows if r["mes"]]


def estadisticas_espacio() -> dict[str, Any]:
    """Conteos rápidos para el gestor de espacios."""
    def _count(sql: str) -> int:
        row = db.fetchone(sql)
        return int(row["n"] or 0) if row else 0

    ultimo = db.fetchone(
        """SELECT MAX(f) AS f FROM (
               SELECT MAX(fecha) AS f FROM ingresos UNION ALL SELECT MAX(fecha) AS f FROM egresos
           )"""
    )
    return {
        "ingresos": _count("SELECT COUNT(*) AS n FROM ingresos"),
        "egresos": _count("SELECT COUNT(*) AS n FROM egresos"),
        "contactos": _count("SELECT COUNT(*) AS n FROM contactos"),
        "activos": _count("SELECT COUNT(*) AS n FROM activos"),
        "ultima_fecha": (ultimo["f"] if ultimo and ultimo["f"] else ""),
    }
