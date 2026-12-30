"""Mensajes útiles en lenguaje sencillo ("insights").

No es un modelo de inteligencia artificial pesado: son reglas contables
claras que responden a lo que una persona necesita saber hoy. Todo funciona
sin internet y en milisegundos.
"""

from __future__ import annotations

import datetime as dt
from typing import Any, Optional

from . import fechas, models, reports
from .numeros import formatear_moneda

_NIVEL_PRIORIDAD = {"danger": 100, "warning": 80, "success": 45, "info": 30}


def _dinero(config: dict[str, Any], cents: float) -> str:
    return formatear_moneda(
        int(round(float(cents))),
        str(config.get("currency", "$")),
        int(config.get("decimal_places", 2)),
        centavos_entrada=True,
    )


def _pct(valor: float) -> str:
    return f"{abs(valor):.0f}%"


def generar_insights(
    config: dict[str, Any],
    kind_id: str = "negocio",
    profile_name: str = "",
    hoy: Optional[dt.date] = None,
) -> list[dict[str, Any]]:
    """Devuelve hasta 5 mensajes priorizados sobre la situación actual."""
    hoy = hoy or fechas.hoy()
    mes = fechas.mes_actual(hoy)
    fi, ff = fechas.rango_mes(mes)
    from . import profiles

    kind_data = profiles.get_kind(kind_id)
    es_negocio = kind_id == "negocio"
    has_portfolio = bool(kind_data.get("has_portfolio"))

    salida: list[dict[str, Any]] = []

    def add(nivel: str, titulo: str, texto: str, nav: Optional[str] = None, accion: str = "") -> None:
        salida.append(
            {
                "nivel": nivel,
                "titulo": titulo,
                "texto": texto,
                "nav": nav,
                "accion": accion,
                "prioridad": _NIVEL_PRIORIDAD.get(nivel, 10),
            }
        )

    total_mov = models.contar_ingresos() + models.contar_egresos()
    comp = reports.comparativo_mensual(mes)
    actual = comp["actual"]
    previo = comp["previo"]

    if total_mov == 0:
        add(
            "info",
            "Empieza por lo más fácil",
            "Anota tu primer ingreso o gasto con el botón «+ Nuevo movimiento». "
            "En 10 segundos tendrás tu primer número.",
            "dashboard",
            "Primer movimiento",
        )
        return salida

    # --- Saldos vencidos -------------------------------------------------
    if es_negocio:
        alertas = models.alertas_vencimientos(int(config.get("alert_days", 7)))
        if alertas["cc_vencidas"]:
            total = sum(int(r["monto"]) for r in alertas["cc_vencidas"])
            n = len(alertas["cc_vencidas"])
            add(
                "danger",
                f"Tienes {n} cobro{'s' if n != 1 else ''} vencido{'s' if n != 1 else ''}",
                f"Te deben {_dinero(config, total)} con fecha vencida. "
                "Entra a «Por Cobrar» y envía un recordatorio.",
                "cxc",
                "Ver cobros vencidos",
            )
        if alertas["cp_vencidas"]:
            total = sum(int(r["monto"]) for r in alertas["cp_vencidas"])
            n = len(alertas["cp_vencidas"])
            add(
                "warning",
                f"Tienes {n} pago{'s' if n != 1 else ''} vencido{'s' if n != 1 else ''}",
                f"Debes {_dinero(config, total)} con fecha vencida. Revísalo en «Por Pagar».",
                "cxp",
                "Ver pagos vencidos",
            )

    # --- Presupuestos ----------------------------------------------------
    estados_pres = models.estado_presupuestos(mes)
    excedidos = [e for e in estados_pres if e["tipo"] == "egreso" and e["excedido"]]
    cerca = [e for e in estados_pres if e["tipo"] == "egreso" and e["cerca"]]
    if excedidos:
        nombres = ", ".join(e["categoria"] for e in excedidos[:3])
        add(
            "danger",
            "Te pasaste del presupuesto",
            f"En {nombres} ya gastaste más de lo previsto este mes.",
            "presupuestos",
            "Ver presupuestos",
        )
    elif cerca:
        e = cerca[0]
        add(
            "warning",
            f"Presupuesto de {e['categoria']} al {e['pct']:.0f}%",
            f"Llevas {_dinero(config, e['real'])} de {_dinero(config, e['presupuesto'])}. "
            f"Te quedan {_dinero(config, max(e['restante'], 0))}.",
            "presupuestos",
            "Ver presupuestos",
        )

    # --- Comparación con el mes anterior ---------------------------------
    eg_act = actual["total_egresos"]
    eg_prev = previo["total_egresos"]
    if eg_prev > 0 and eg_act > 0:
        cambio = (eg_act - eg_prev) / eg_prev * 100
        if cambio >= 25:
            add(
                "warning",
                f"Este mes gastaste {_pct(cambio)} más",
                f"Llevas {_dinero(config, eg_act)} en gastos, contra {_dinero(config, eg_prev)} el mes pasado. "
                f"Son {_dinero(config, eg_act - eg_prev)} más.",
                "reportes",
                "Ver reportes",
            )
        elif cambio <= -15:
            add(
                "success",
                f"Este mes gastaste {_pct(cambio)} menos",
                f"Llevas {_dinero(config, eg_act)} en gastos, contra {_dinero(config, eg_prev)} el mes pasado. "
                "Buen control.",
                "reportes",
                "Ver reportes",
            )

    # --- Ahorro / utilidad ------------------------------------------------
    ing_act = actual["total_ingresos"]
    utilidad = actual["utilidad"]
    if ing_act > 0:
        tasa = utilidad / ing_act * 100
        if utilidad < 0:
            add(
                "danger",
                "Este mes gastaste más de lo que ingresó",
                f"Ingresos: {_dinero(config, ing_act)} · Gastos: {_dinero(config, eg_act)}. "
                f"Faltan {_dinero(config, abs(utilidad))}.",
                "reportes",
                "Ver reportes",
            )
        elif tasa < 10:
            add(
                "warning",
                "Te queda poco de lo que ingresó",
                f"Te queda {_dinero(config, utilidad)}, un {tasa:.0f}% de tus ingresos. "
                "Revisa tus gastos variables.",
                "reportes",
                "Ver reportes",
            )
        elif tasa >= 20:
            add(
                "success",
                "Buen ritmo de ahorro",
                f"Te queda {_dinero(config, utilidad)}, un {tasa:.0f}% de lo que ingresó este mes.",
                "presupuestos",
                "Crear presupuesto",
            )
    elif eg_act > 0:
        add(
            "info",
            "Aún no anotas ingresos este mes",
            f"Has anotado {_dinero(config, eg_act)} en gastos. "
            "Si tuviste ingresos, anótalos para ver tu utilidad real.",
            "ingresos",
            "Anotar ingreso",
        )

    # --- Mayor categoría de gasto ----------------------------------------
    top = reports.top_categorias("egresos", fi, ff, limite=1)
    if top and eg_act > 0:
        t = top[0]
        if t["pct"] >= 30:
            add(
                "info",
                f"Tu mayor gasto es {t['categoria']}",
                f"Representa el {t['pct']:.0f}% de tus gastos del mes ({_dinero(config, t['total'])}).",
                "reportes",
                "Ver desglose",
            )

    # --- Gasto inusual ----------------------------------------------------
    if eg_act > 0:
        filas = models.listar_egresos(fecha_ini=fi, fecha_fin=ff)
        if len(filas) >= 4:
            montos = [int(r["monto"]) for r in filas]
            promedio = sum(montos) / len(montos)
            mayor = max(filas, key=lambda r: int(r["monto"]))
            if promedio > 0 and int(mayor["monto"]) >= promedio * 4 and int(mayor["monto"]) >= eg_act * 0.35:
                add(
                    "info",
                    "Un gasto grande este mes",
                    f"«{mayor['descripcion']}» por {_dinero(config, mayor['monto'])} "
                    f"equivale a {int(mayor['monto']) / eg_act * 100:.0f}% de tus gastos del mes.",
                    "egresos",
                    "Revisar gasto",
                )

    # --- Cartera -----------------------------------------------------------
    if has_portfolio:
        activos = models.listar_activos()
        if activos:
            resumen = models.resumen_cartera(activos)
            gan = resumen["ganancia"]
            pct = resumen["ganancia_pct"]
            if gan >= 0:
                add(
                    "success",
                    f"Tu cartera gana {_dinero(config, gan * 100)}",
                    f"Valor actual {_dinero(config, resumen['valor'] * 100)} "
                    f"({pct:+.1f}% sobre lo invertido).",
                    "cartera",
                    "Ver cartera",
                )
            else:
                add(
                    "warning",
                    f"Tu cartera pierde {_dinero(config, abs(gan) * 100)}",
                    f"Valor actual {_dinero(config, resumen['valor'] * 100)} "
                    f"({pct:+.1f}% sobre lo invertido).",
                    "cartera",
                    "Ver cartera",
                )

    # --- Recurrentes próximos --------------------------------------------
    try:
        prox = [
            r
            for r in models.listar_recurrentes(solo_activos=True)
            if r["proxima_fecha"]
            and r["proxima_fecha"] <= (hoy + dt.timedelta(days=3)).strftime("%Y-%m-%d")
        ]
        if prox:
            total = sum(int(r["monto"]) for r in prox if r["tipo"] == "egreso")
            add(
                "info",
                f"Tienes {len(prox)} movimiento{'s' if len(prox) != 1 else ''} recurrente próximo",
                f"Se registrarán automáticamente. "
                + (f"Salidas previstas: {_dinero(config, total)}." if total else ""),
                "recurrentes",
                "Ver recurrentes",
            )
    except Exception:
        pass

    # --- Impuestos estimados ------------------------------------------------
    tasa_imp = float(config.get("tax_rate", 0) or 0)
    if tasa_imp > 0 and ing_act > 0:
        imp = reports.estimacion_impuestos(fi, ff, tasa_imp, str(config.get("tax_base", "ingresos")))
        add(
            "info",
            f"Aparta {_dinero(config, imp['impuesto'])} para impuestos",
            f"Estimación orientativa ({tasa_imp:g}% sobre {imp['base']}). "
            "Ajusta la tasa en Configuración o consúltalo con tu contador.",
            "reportes",
            "Ver reportes",
        )

    # --- Sin actividad este mes -------------------------------------------
    if eg_act == 0 and ing_act == 0:
        add(
            "info",
            "Este mes todavía no tiene movimientos",
            "Anota lo que entra y lo que sale para mantener tu resumen al día.",
            "dashboard",
            "Anotar ahora",
        )

    # Ordenar por prioridad y limitar
    salida.sort(key=lambda x: x["prioridad"], reverse=True)
    return salida[:5]
