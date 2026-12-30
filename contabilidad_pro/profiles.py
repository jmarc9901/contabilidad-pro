"""Espacios contables (perfiles) y tipos de contabilidad.

Cada tipo trae categorías, textos y secciones pensadas para que cualquier
persona entienda su contabilidad sin conocimientos previos.
"""

from __future__ import annotations

import datetime as dt
import json
from copy import deepcopy
from typing import Any

from . import db, paths
from .config import DEFAULT_CONFIG


KINDS: dict[str, dict[str, Any]] = {
    "negocio": {
        "label": "Negocio / Empresa",
        "desc": "Ventas, gastos, clientes, cobros y recibos.",
        "currency": "$",
        "decimals": 2,
        "income_cats": ["Ventas", "Servicios", "Otros"],
        "expense_cats": ["Operativos", "Nómina", "Servicios", "Otros"],
        "sections": [
            "dashboard", "ingresos", "egresos", "facturacion", "inventario", "nomina",
            "cxc", "cxp", "presupuestos", "recurrentes", "contactos", "recibos",
            "reportes", "config",
        ],
        "terms": {
            "dashboard": "Dashboard",
            "ingresos": "Ingresos",
            "egresos": "Egresos",
            "facturacion": "Facturación",
            "inventario": "Inventario",
            "nomina": "Nómina",
            "ingreso_singular": "ingreso",
            "egreso_singular": "egreso",
            "cxc": "Por Cobrar",
            "cxp": "Por Pagar",
            "presupuestos": "Presupuestos",
            "recurrentes": "Recurrentes",
            "contactos": "Contactos",
            "recibos": "Recibos",
            "cartera": "Cartera",
            "reportes": "Reportes",
            "config": "Configuración",
        },
        "has_portfolio": False,
    },
    "personal": {
        "label": "Personal",
        "desc": "Tu sueldo, tus gastos y cuánto te queda cada mes.",
        "currency": "$",
        "decimals": 2,
        "income_cats": ["Sueldo", "Bonos", "Otros"],
        "expense_cats": ["Comida", "Transporte", "Vivienda", "Ocio", "Salud", "Otros"],
        "sections": ["dashboard", "ingresos", "egresos", "presupuestos", "recurrentes", "reportes", "config"],
        "terms": {
            "dashboard": "Resumen",
            "ingresos": "Ingresos",
            "egresos": "Gastos",
            "ingreso_singular": "ingreso",
            "egreso_singular": "gasto",
            "cxc": "Me deben",
            "cxp": "Debo",
            "presupuestos": "Presupuestos",
            "recurrentes": "Gastos fijos",
            "contactos": "Contactos",
            "recibos": "Recibos",
            "cartera": "Cartera",
            "reportes": "Reportes",
            "config": "Configuración",
        },
        "has_portfolio": False,
    },
    "hogar": {
        "label": "Hogar / Casa",
        "desc": "Los gastos de la casa y el aporte de cada persona.",
        "currency": "$",
        "decimals": 2,
        "income_cats": ["Aporte", "Sueldo", "Otros"],
        "expense_cats": ["Casa", "Comida", "Servicios", "Educación", "Salud", "Ocio", "Otros"],
        "sections": ["dashboard", "ingresos", "egresos", "presupuestos", "recurrentes", "reportes", "config"],
        "terms": {
            "dashboard": "Resumen",
            "ingresos": "Ingresos",
            "egresos": "Gastos",
            "ingreso_singular": "ingreso",
            "egreso_singular": "gasto",
            "cxc": "Me deben",
            "cxp": "Debo",
            "presupuestos": "Presupuestos",
            "recurrentes": "Pagos fijos",
            "contactos": "Contactos",
            "recibos": "Recibos",
            "cartera": "Cartera",
            "reportes": "Reportes",
            "config": "Configuración",
        },
        "has_portfolio": False,
    },
    "inversiones": {
        "label": "Inversiones",
        "desc": "Acciones, fondos y bienes: cuánto pusiste y cuánto vale hoy.",
        "currency": "$",
        "decimals": 2,
        "income_cats": ["Dividendos", "Intereses", "Ganancias", "Otros"],
        "expense_cats": ["Comisiones", "Impuestos", "Otros"],
        "sections": ["dashboard", "ingresos", "egresos", "presupuestos", "recurrentes", "cartera", "reportes", "config"],
        "terms": {
            "dashboard": "Resumen",
            "ingresos": "Ingresos",
            "egresos": "Gastos",
            "ingreso_singular": "ingreso",
            "egreso_singular": "gasto",
            "cxc": "Me deben",
            "cxp": "Debo",
            "presupuestos": "Presupuestos",
            "recurrentes": "Aportes fijos",
            "contactos": "Contactos",
            "recibos": "Recibos",
            "cartera": "Mis inversiones",
            "reportes": "Reportes",
            "config": "Configuración",
        },
        "has_portfolio": True,
    },
    "cripto": {
        "label": "Cripto",
        "desc": "Bitcoin, Ethereum y más: cantidades, precio y ganancia.",
        "currency": "USDT",
        "decimals": 2,
        "income_cats": ["Ganancias", "Staking", "Recompensas", "Otros"],
        "expense_cats": ["Comisiones", "Compras", "Otros"],
        "sections": ["dashboard", "ingresos", "egresos", "presupuestos", "recurrentes", "cartera", "reportes", "config"],
        "terms": {
            "dashboard": "Resumen",
            "ingresos": "Ingresos",
            "egresos": "Gastos",
            "ingreso_singular": "ingreso",
            "egreso_singular": "gasto",
            "cxc": "Me deben",
            "cxp": "Debo",
            "presupuestos": "Presupuestos",
            "recurrentes": "Operaciones fijas",
            "contactos": "Contactos",
            "recibos": "Recibos",
            "cartera": "Mi cartera cripto",
            "reportes": "Reportes",
            "config": "Configuración",
        },
        "has_portfolio": True,
    },
}

ORDER = ["negocio", "personal", "hogar", "inversiones", "cripto"]


def get_kind(kind_id: str) -> dict[str, Any]:
    return KINDS.get(kind_id, KINDS["negocio"])


def listar_kinds() -> list[tuple[str, dict[str, Any]]]:
    return [(k, KINDS[k]) for k in ORDER if k in KINDS]


def _now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def hay_perfiles() -> bool:
    return paths.hay_perfiles()


def perfil_activo() -> dict[str, Any]:
    return paths.active_profile()


def listar_perfiles() -> list[dict[str, Any]]:
    return list(paths.load_profiles()["profiles"])


def registrar_perfil_default(nombre: str | None = None) -> dict[str, Any]:
    """Registra el espacio principal (conserva la BD/config clásicas)."""
    if not paths.hay_perfiles():
        data: dict[str, Any] = {"active": paths.DEFAULT_PROFILE_ID, "profiles": []}
    else:
        data = paths.load_profiles()
        for p in data["profiles"]:
            if p.get("id") == paths.DEFAULT_PROFILE_ID:
                return p
    nombre = (nombre or "").strip() or "Mi Negocio"
    perfil = {"id": paths.DEFAULT_PROFILE_ID, "name": nombre, "kind": "negocio", "created_at": _now()}
    data["profiles"].append(perfil)
    if not data.get("active"):
        data["active"] = paths.DEFAULT_PROFILE_ID
    paths.save_profiles(data)
    return perfil


def _preparar_perfil(perfil: dict[str, Any], theme: str | None = None) -> None:
    pid = perfil["id"]
    kind = get_kind(perfil.get("kind", "negocio"))
    ruta_db = paths.db_path_for(pid)
    db.init_db(ruta_db)
    colores_ing = ["#10b981", "#3b82f6", "#8b5cf6", "#f59e0b", "#64748b"]
    colores_eg = ["#ef4444", "#f59e0b", "#8b5cf6", "#0ea5e9", "#64748b", "#14b8a6", "#64748b"]
    with db.get_conn(ruta_db) as conn:
        conn.execute("DELETE FROM categorias_ingresos")
        conn.execute("DELETE FROM categorias_egresos")
        for i, nombre in enumerate(kind["income_cats"]):
            conn.execute(
                "INSERT OR IGNORE INTO categorias_ingresos (nombre, color) VALUES (?, ?)",
                (nombre, colores_ing[i % len(colores_ing)]),
            )
        for i, nombre in enumerate(kind["expense_cats"]):
            conn.execute(
                "INSERT OR IGNORE INTO categorias_egresos (nombre, color) VALUES (?, ?)",
                (nombre, colores_eg[i % len(colores_eg)]),
            )
    cfg = deepcopy(DEFAULT_CONFIG)
    cfg.update(
        {
            "company_name": perfil["name"],
            "currency": kind["currency"],
            "decimal_places": kind["decimals"],
        }
    )
    if theme:
        cfg["theme"] = theme
    ruta_cfg = paths.config_path_for(pid)
    ruta_cfg.parent.mkdir(parents=True, exist_ok=True)
    ruta_cfg.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")


def crear_perfil(nombre: str, kind_id: str, activar: bool = True, theme: str | None = None) -> dict[str, Any]:
    if kind_id not in KINDS:
        raise ValueError("Tipo de contabilidad inválido")
    nombre = (nombre or "").strip() or KINDS[kind_id]["label"]
    data = paths.load_profiles()
    pid = paths.nuevo_id_perfil(nombre, data)
    perfil = {"id": pid, "name": nombre, "kind": kind_id, "created_at": _now()}
    data["profiles"].append(perfil)
    if activar or not data.get("active"):
        data["active"] = pid
    paths.save_profiles(data)
    _preparar_perfil(perfil, theme)
    return perfil


def cambiar_perfil(profile_id: str) -> dict[str, Any]:
    for p in listar_perfiles():
        if p.get("id") == profile_id:
            paths.set_active_profile(profile_id)
            return p
    raise ValueError("Espacio contable no encontrado")


def renombrar_perfil(profile_id: str, nombre: str) -> None:
    nombre = (nombre or "").strip()
    if not nombre:
        raise ValueError("El nombre es obligatorio")
    data = paths.load_profiles()
    for p in data["profiles"]:
        if p.get("id") == profile_id:
            p["name"] = nombre
    paths.save_profiles(data)


def eliminar_perfil(profile_id: str) -> None:
    if profile_id == paths.DEFAULT_PROFILE_ID:
        raise ValueError("El espacio principal no se puede eliminar")
    data = paths.load_profiles()
    if not any(p.get("id") == profile_id for p in data["profiles"]):
        raise ValueError("Espacio contable no encontrado")
    if len(data["profiles"]) <= 1:
        raise ValueError("Debe existir al menos un espacio contable")
    data["profiles"] = [p for p in data["profiles"] if p.get("id") != profile_id]
    if data.get("active") == profile_id:
        data["active"] = data["profiles"][0]["id"]
    paths.save_profiles(data)
    for archivo in (paths.db_path_for(profile_id), paths.config_path_for(profile_id)):
        try:
            archivo.unlink(missing_ok=True)
        except OSError:
            pass

def duplicar_perfil(profile_id: str, nuevo_nombre: str | None = None) -> dict[str, Any]:
    """Crea una copia completa de un espacio contable (datos + configuración)."""
    data = paths.load_profiles()
    original = next((p for p in data["profiles"] if p.get("id") == profile_id), None)
    if not original:
        raise ValueError("Espacio contable no encontrado")
    nombre = (nuevo_nombre or "").strip() or f"{original['name']} (copia)"
    pid = paths.nuevo_id_perfil(nombre, data)
    copia = {
        "id": pid,
        "name": nombre,
        "kind": original.get("kind", "negocio"),
        "created_at": _now(),
    }
    data["profiles"].append(copia)
    paths.save_profiles(data)

    src_db = paths.db_path_for(profile_id)
    dest_db = paths.db_path_for(pid)
    if src_db.exists():
        db.backup_to(dest_db, src_db)
    else:
        db.init_db(dest_db)

    src_cfg = paths.config_path_for(profile_id)
    dest_cfg = paths.config_path_for(pid)
    cfg = deepcopy(DEFAULT_CONFIG)
    if src_cfg.exists():
        try:
            cargada = json.loads(src_cfg.read_text(encoding="utf-8"))
            if isinstance(cargada, dict):
                cfg.update(cargada)
        except (OSError, json.JSONDecodeError):
            pass
    cfg["company_name"] = nombre
    dest_cfg.parent.mkdir(parents=True, exist_ok=True)
    dest_cfg.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    return copia


def estadisticas_perfil(profile_id: str) -> dict[str, Any]:
    """Conteos ligeros de un espacio (sin necesidad de activarlo)."""
    import sqlite3

    ruta = paths.db_path_for(profile_id)
    vacio = {"ingresos": 0, "egresos": 0, "movimientos": 0, "ultima_fecha": ""}
    if not ruta.exists():
        return vacio
    try:
        con = sqlite3.connect(str(ruta))
        try:
            n_ing = con.execute("SELECT COUNT(*) FROM ingresos").fetchone()[0]
            n_egr = con.execute("SELECT COUNT(*) FROM egresos").fetchone()[0]
            fila = con.execute(
                "SELECT MAX(f) FROM (SELECT MAX(fecha) AS f FROM ingresos UNION ALL SELECT MAX(fecha) AS f FROM egresos)"
            ).fetchone()
        finally:
            con.close()
    except sqlite3.DatabaseError:
        return vacio
    return {
        "ingresos": int(n_ing or 0),
        "egresos": int(n_egr or 0),
        "movimientos": int(n_ing or 0) + int(n_egr or 0),
        "ultima_fecha": (fila[0] if fila and fila[0] else ""),
    }
