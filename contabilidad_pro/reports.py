"""Reportes financieros, evolución mensual y exportación CSV."""

from __future__ import annotations

import csv
import datetime as dt
from pathlib import Path
from typing import Any, Optional

from . import db, fechas
from .paths import data_dir


# ---------------------------------------------------------------------------
# Estado de resultados y categorías
# ---------------------------------------------------------------------------

def estado_resultados(fecha_inicio: Optional[str] = None, fecha_fin: Optional[str] = None) -> dict[str, float]:
    params_i: list[Any] = []
    params_e: list[Any] = []
    where_i = ""
    where_e = ""
    if fecha_inicio and fecha_fin:
        where_i = " WHERE fecha BETWEEN ? AND ?"
        where_e = where_i
        params_i = [fecha_inicio, fecha_fin]
        params_e = [fecha_inicio, fecha_fin]
    with db.get_conn() as conn:
        total_ingresos = conn.execute(f"SELECT COALESCE(SUM(monto),0) FROM ingresos{where_i}", params_i).fetchone()[0]
        total_egresos = conn.execute(f"SELECT COALESCE(SUM(monto),0) FROM egresos{where_e}", params_e).fetchone()[0]
    utilidad = float(total_ingresos) - float(total_egresos)
    return {
        "total_ingresos": float(total_ingresos),
        "total_egresos": float(total_egresos),
        "utilidad": utilidad,
    }


def por_categoria(tabla: str, fecha_inicio: Optional[str] = None, fecha_fin: Optional[str] = None) -> list[tuple]:
    if tabla not in ("ingresos", "egresos"):
        raise ValueError("tabla inválida")
    sql = f"SELECT COALESCE(categoria,'Otros') AS cat, SUM(monto) AS total FROM {tabla}"
    params: list[Any] = []
    if fecha_inicio and fecha_fin:
        sql += " WHERE fecha BETWEEN ? AND ?"
        params = [fecha_inicio, fecha_fin]
    sql += " GROUP BY cat ORDER BY total DESC"
    rows = db.fetchall(sql, params)
    return [(r["cat"], float(r["total"])) for r in rows]


def top_categorias(
    tabla: str,
    fecha_inicio: Optional[str] = None,
    fecha_fin: Optional[str] = None,
    limite: int = 5,
) -> list[dict[str, Any]]:
    """Categorías con mayor peso, con porcentaje y total (en centavos)."""
    if tabla not in ("ingresos", "egresos"):
        raise ValueError("tabla inválida")
    filas = por_categoria(tabla, fecha_inicio, fecha_fin)
    total = sum(float(m) for _c, m in filas) or 1.0
    out = []
    for i, (cat, monto) in enumerate(filas[: max(1, int(limite))]):
        out.append(
            {
                "categoria": cat,
                "total": float(monto),
                "pct": round(float(monto) / total * 100, 1),
                "resto": i == max(1, int(limite)) - 1 and len(filas) > limite,
            }
        )
    return out


# ---------------------------------------------------------------------------
# Evolución mensual y comparativos
# ---------------------------------------------------------------------------

def _meses_hasta(meses: int, hasta: Optional[Any] = None) -> list[str]:
    if hasta is None:
        base = fechas.hoy()
    elif isinstance(hasta, str):
        if len(hasta) == 7:
            anio, mes = (int(x) for x in hasta.split("-"))
            base = dt.date(anio, mes, 1)
        else:
            base = dt.date.fromisoformat(hasta[:10]).replace(day=1)
    elif isinstance(hasta, dt.datetime):
        base = hasta.date().replace(day=1)
    else:
        base = hasta.replace(day=1)
    actual = fechas.mes_actual(base)
    return [fechas.sumar_meses_texto(actual, -i) for i in range(int(meses) - 1, -1, -1)]


def evolucion_mensual(meses: int = 6, hasta: Optional[Any] = None) -> list[dict[str, Any]]:
    """Ingresos, egresos y utilidad de los últimos ``meses`` meses."""
    meses = max(1, int(meses))
    lista = _meses_hasta(meses, hasta)
    inicio = fechas.rango_mes(lista[0])[0]
    fin = fechas.rango_mes(lista[-1])[1]

    def _sumas(tabla: str) -> dict[str, int]:
        rows = db.fetchall(
            f"SELECT substr(fecha,1,7) AS mes, COALESCE(SUM(monto),0) AS total "
            f"FROM {tabla} WHERE fecha BETWEEN ? AND ? GROUP BY mes",
            (inicio, fin),
        )
        return {r["mes"]: int(r["total"] or 0) for r in rows}

    ing = _sumas("ingresos")
    egr = _sumas("egresos")
    resultado: list[dict[str, Any]] = []
    acumulado = 0
    for mes in lista:
        i = ing.get(mes, 0)
        e = egr.get(mes, 0)
        u = i - e
        acumulado += u
        resultado.append(
            {
                "mes": mes,
                "etiqueta": fechas.etiqueta_mes(mes),
                "ingresos": i,
                "egresos": e,
                "utilidad": u,
                "acumulado": acumulado,
            }
        )
    return resultado


def flujo_caja(meses: int = 6, hasta: Optional[Any] = None) -> list[dict[str, Any]]:
    """Flujo de caja mensual con saldo acumulado."""
    return evolucion_mensual(meses, hasta)


def comparativo_mensual(anio_mes: Optional[str] = None) -> dict[str, Any]:
    """Compara el mes indicado con el anterior (variaciones absolutas y %)."""
    actual = anio_mes or fechas.mes_actual()
    anterior = fechas.sumar_meses_texto(actual, -1)
    fi_a, ff_a = fechas.rango_mes(actual)
    fi_b, ff_b = fechas.rango_mes(anterior)
    res_a = estado_resultados(fi_a, ff_a)
    res_b = estado_resultados(fi_b, ff_b)

    def _pct(actual_v: float, prev_v: float) -> Optional[float]:
        if not prev_v:
            return None
        return round((actual_v - prev_v) / abs(prev_v) * 100, 1)

    return {
        "mes": actual,
        "mes_anterior": anterior,
        "actual": res_a,
        "previo": res_b,
        "dif": {k: res_a[k] - res_b[k] for k in ("total_ingresos", "total_egresos", "utilidad")},
        "pct": {
            "total_ingresos": _pct(res_a["total_ingresos"], res_b["total_ingresos"]),
            "total_egresos": _pct(res_a["total_egresos"], res_b["total_egresos"]),
            "utilidad": _pct(res_a["utilidad"], res_b["utilidad"]),
        },
    }


def resumen_periodo(fecha_inicio: str, fecha_fin: str) -> dict[str, Any]:
    """Datos agregados de un período para tarjetas y reportes."""
    res = estado_resultados(fecha_inicio, fecha_fin)
    with db.get_conn() as conn:
        n_ing = conn.execute(
            "SELECT COUNT(*) FROM ingresos WHERE fecha BETWEEN ? AND ?", (fecha_inicio, fecha_fin)
        ).fetchone()[0]
        n_egr = conn.execute(
            "SELECT COUNT(*) FROM egresos WHERE fecha BETWEEN ? AND ?", (fecha_inicio, fecha_fin)
        ).fetchone()[0]
    dias = max(1, fechas.dias_entre(fecha_inicio, fecha_fin) + 1)
    return {
        **res,
        "n_ingresos": int(n_ing),
        "n_egresos": int(n_egr),
        "dias": dias,
        "promedio_diario_egresos": res["total_egresos"] / dias,
        "margen_pct": round(res["utilidad"] / res["total_ingresos"] * 100, 1) if res["total_ingresos"] else 0.0,
    }


def estimacion_impuestos(fecha_inicio: str, fecha_fin: str, tasa: float = 10.0, base: str = "ingresos") -> dict[str, Any]:
    """Estimación orientativa de impuestos (no sustituye asesoría fiscal).

    ``base`` puede ser ``ingresos`` (porcentaje de los ingresos brutos) o
    ``utilidad`` (porcentaje de la utilidad del período).
    """
    res = estado_resultados(fecha_inicio, fecha_fin)
    base_valor = res["total_ingresos"] if base != "utilidad" else max(res["utilidad"], 0)
    tasa = max(0.0, float(tasa or 0))
    impuesto = base_valor * tasa / 100.0
    return {
        "base": base,
        "tasa": tasa,
        "base_valor": base_valor,
        "impuesto": impuesto,
        "neto": res["utilidad"] - impuesto if base != "utilidad" else res["utilidad"] - impuesto,
        "utilidad": res["utilidad"],
    }


# ---------------------------------------------------------------------------
# Antigüedad de saldos
# ---------------------------------------------------------------------------

def antiguedad_saldos(tipo: str = "cobrar") -> list[dict[str, Any]]:
    """Buckets: corriente (0-30), 31-60, 61-90, +90."""
    import datetime as dt_local

    table = "cuentas_por_cobrar" if tipo == "cobrar" else "cuentas_por_pagar"
    nombre_col = "cliente" if tipo == "cobrar" else "proveedor"
    hoy = dt_local.date.today()
    rows = db.fetchall(f"SELECT * FROM {table} WHERE pagado=0")
    result = []
    for r in rows:
        try:
            venc = dt_local.datetime.strptime(r["fecha_vencimiento"], "%Y-%m-%d").date()
        except (TypeError, ValueError):
            dias = 0
        else:
            dias = (hoy - venc).days
        if dias <= 0:
            bucket = "Al día / por vencer"
        elif dias <= 30:
            bucket = "1-30 días"
        elif dias <= 60:
            bucket = "31-60 días"
        elif dias <= 90:
            bucket = "61-90 días"
        else:
            bucket = "+90 días"
        result.append(
            {
                "id": r["id"],
                "descripcion": r["descripcion"],
                "contacto": r[nombre_col] or "",
                "monto": float(r["monto"]),
                "vencimiento": r["fecha_vencimiento"],
                "dias": max(dias, 0),
                "dias_vencido": max(dias, 0),
                "bucket": bucket,
            }
        )
    return result


def antiguedad_bucket_totales(tipo: str = "cobrar") -> list[tuple[str, int]]:
    """Totales por rango de antigüedad (útil para el reporte y el dashboard)."""
    orden = ["Al día / por vencer", "1-30 días", "31-60 días", "61-90 días", "+90 días"]
    totales: dict[str, int] = {}
    for item in antiguedad_saldos(tipo):
        totales[item["bucket"]] = totales.get(item["bucket"], 0) + int(item["monto"])
    items = [(b, totales.get(b, 0)) for b in orden]
    return [(b, t) for b, t in items if t or b == "Al día / por vencer"] or [("Sin saldos pendientes", 0)]


# ---------------------------------------------------------------------------
# Exportación CSV
# ---------------------------------------------------------------------------

def _csv_path(destino: Optional[Path], nombre: str) -> Path:
    out = Path(destino) if destino else data_dir() / "exportaciones"
    out.mkdir(parents=True, exist_ok=True)
    return out / nombre


def _monto_a_texto(cents: Any) -> str:
    try:
        return f"{float(cents) / 100:.2f}"
    except (TypeError, ValueError):
        return ""


def exportar_csv_generico(
    nombre_archivo: str,
    encabezados: list[str],
    filas: list[list[Any]],
    destino: Optional[Path] = None,
) -> Path:
    """Exporta cualquier tabla a CSV (UTF-8 con BOM para Excel)."""
    import csv

    out = _csv_path(destino, nombre_archivo)
    with out.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(encabezados)
        for fila in filas:
            writer.writerow(fila)
    return out


def exportar_csv_tabla(
    tabla: str,
    destino: Optional[Path] = None,
    *,
    nombre_archivo: Optional[str] = None,
    q: str = "",
    fecha_ini: Optional[str] = None,
    fecha_fin: Optional[str] = None,
    categoria: Optional[str] = None,
) -> Path:
    """Exporta una tabla a CSV legible (UTF-8 con BOM para Excel).

    Los montos guardados en centavos se exportan como decimales (p. ej. 12.50).
    """
    tablas_validas = {
        "ingresos": ("ingresos", "ingresos.csv"),
        "egresos": ("egresos", "egresos.csv"),
        "cuentas_por_cobrar": ("cuentas_por_cobrar", "cuentas_cobrar.csv"),
        "cuentas_por_pagar": ("cuentas_por_pagar", "cuentas_pagar.csv"),
        "contactos": ("contactos", "contactos.csv"),
        "recibos": ("recibos", "recibos.csv"),
        "activos": ("activos", "activos.csv"),
        "presupuestos": ("presupuestos", "presupuestos.csv"),
        "recurrentes": ("recurrentes", "recurrentes.csv"),
        "auditoria": ("auditoria", "auditoria.csv"),
    }
    if tabla not in tablas_validas:
        raise ValueError("tabla inválida")
    nombre = nombre_archivo or tablas_validas[tabla][1]
    path = _csv_path(destino, nombre)

    params: list[Any] = []
    where = ""
    if tabla in ("ingresos", "egresos"):
        alias = "i" if tabla == "ingresos" else "e"
        sql = (
            f"SELECT {alias}.fecha, {alias}.descripcion, {alias}.monto, {alias}.categoria, "
            f"{alias}.notas, IFNULL(c.nombre,'') AS contacto "
            f"FROM {tabla} {alias} LEFT JOIN contactos c ON c.id={alias}.contacto_id WHERE 1=1"
        )
        if q:
            like = f"%{q}%"
            sql += f" AND ({alias}.descripcion LIKE ? OR {alias}.categoria LIKE ? OR {alias}.notas LIKE ? OR IFNULL(c.nombre,'') LIKE ?)"
            params.extend([like, like, like, like])
        if fecha_ini:
            sql += f" AND {alias}.fecha >= ?"
            params.append(fecha_ini)
        if fecha_fin:
            sql += f" AND {alias}.fecha <= ?"
            params.append(fecha_fin)
        if categoria:
            sql += f" AND {alias}.categoria = ?"
            params.append(categoria)
        sql += f" ORDER BY {alias}.fecha DESC, {alias}.id DESC"
        rows = db.fetchall(sql, params)
        headers = ["fecha", "descripcion", "monto", "categoria", "notas", "contacto"]
        data = [
            [
                r["fecha"], r["descripcion"], _monto_a_texto(r["monto"]), r["categoria"] or "",
                r["notas"] or "", r["contacto"] or "",
            ]
            for r in rows
        ]
    elif tabla == "contactos":
        sql = "SELECT id, nombre, tipo, telefono, IFNULL(email,'') AS email, notas FROM contactos"
        if q:
            like = f"%{q}%"
            sql += " WHERE nombre LIKE ? OR telefono LIKE ? OR IFNULL(email,'') LIKE ? OR notas LIKE ?"
            params.extend([like, like, like, like])
        sql += " ORDER BY nombre COLLATE NOCASE"
        rows = db.fetchall(sql, params)
        headers = ["nombre", "tipo", "telefono", "email", "notas", "por_cobrar", "por_pagar"]
        data = []
        from . import models

        for r in rows:
            saldo = models.saldo_contacto(int(r["id"]))
            data.append([
                r["nombre"], r["tipo"], r["telefono"] or "", r["email"] or "", r["notas"] or "",
                _monto_a_texto(saldo.get("por_cobrar", 0)), _monto_a_texto(saldo.get("por_pagar", 0)),
            ])
    else:
        rows = db.fetchall(f"SELECT * FROM {tabla} ORDER BY id")
        if not rows:
            headers = []
            data = []
        else:
            headers = list(rows[0].keys())
            data = []
            monetarias = {"monto"} if tabla in ("cuentas_por_cobrar", "cuentas_por_pagar", "recibos", "presupuestos", "recurrentes") else set()
            for r in rows:
                fila = []
                for h in headers:
                    v = r[h]
                    if h in monetarias:
                        fila.append(_monto_a_texto(v))
                    elif h in ("precio_compra", "precio_actual", "cantidad"):
                        fila.append(v)
                    else:
                        fila.append("" if v is None else v)
                data.append(fila)

    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        if headers:
            writer.writerow(headers)
        writer.writerows(data)
    return path


def exportar_csv(destino: Optional[Path] = None) -> Path:
    """Exporta todas las tablas principales en una carpeta (UTF-8 con BOM)."""
    out = Path(destino) if destino else data_dir() / "exportaciones"
    out.mkdir(parents=True, exist_ok=True)
    for tabla, archivo in [
        ("ingresos", "ingresos.csv"),
        ("egresos", "egresos.csv"),
        ("cuentas_por_cobrar", "cuentas_cobrar.csv"),
        ("cuentas_por_pagar", "cuentas_pagar.csv"),
        ("contactos", "contactos.csv"),
        ("recibos", "recibos.csv"),
        ("activos", "activos.csv"),
        ("presupuestos", "presupuestos.csv"),
        ("recurrentes", "recurrentes.csv"),
    ]:
        exportar_csv_tabla(tabla, out, nombre_archivo=archivo)
    return out
