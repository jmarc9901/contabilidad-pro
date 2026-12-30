"""Resumen (dashboard): métricas del mes, consejos útiles, gráficos y actividad reciente."""

from __future__ import annotations

import tkinter as tk

from .. import fechas, insights, models, reports
from .widgets import (
    FONT,
    ProgressBar,
    RoundedPanel,
    ScrollableFrame,
    draw_bar_chart,
    kpi_card,
    money,
    round_button,
)


def _texto_variacion(pct, mes_anterior: str, subir_es_bueno: bool = True) -> tuple[str, str]:
    """Devuelve (texto, color_key) para la variación frente al mes anterior."""
    if pct is None:
        return "Sin datos del mes anterior", "text_secondary"
    try:
        pct = float(pct)
    except (TypeError, ValueError):
        return "Sin datos del mes anterior", "text_secondary"
    if pct > 0.05:
        icono = "▲"
        bueno = subir_es_bueno
    elif pct < -0.05:
        icono = "▼"
        bueno = not subir_es_bueno
    else:
        icono = "="
        bueno = True
    texto = f"{icono} {abs(pct):.1f}% vs {fechas.nombre_mes(mes_anterior)}"
    if abs(pct) <= 0.05:
        return texto, "text_secondary"
    return texto, ("success" if bueno else "danger")


class DashboardView:
    def __init__(self, app):
        self.app = app

    # ------------------------------------------------------------------
    def render(self) -> None:
        app = self.app
        colors = app.COLORS
        config = app.config
        work = app.work_area
        terms = app.kind.get("terms", {})
        kind_id = app.profile.get("kind", "negocio")
        es_negocio = kind_id == "negocio"
        has_portfolio = bool(app.kind.get("has_portfolio"))
        app.search_focus_widget = None
        app.set_header(
            terms.get("dashboard", "Dashboard"),
            "Tu dinero del mes, en palabras simples",
        )

        mes = getattr(app, "dashboard_mes", None) or fechas.mes_actual()
        if not isinstance(mes, str) or len(mes) != 7 or mes[4] != "-":
            mes = fechas.mes_actual()
        app.dashboard_mes = mes

        scroll = ScrollableFrame(work, colors, bg_key="bg_main")
        scroll.pack(fill=tk.BOTH, expand=True)
        self.inner = scroll.inner

        total_mov = models.contar_ingresos() + models.contar_egresos()
        activos = models.listar_activos() if has_portfolio else []
        if total_mov == 0 and not activos:
            self._render_vacio(colors, terms)
            return

        # --- Barra de mes y acciones rápidas ------------------------------
        bar = RoundedPanel(self.inner, colors, radius=16, padding=12)
        bar.pack(fill=tk.X, pady=(0, 12))
        b = bar.body
        round_button(
            b, "‹", colors, lambda: self._cambiar_mes(-1), kind="secondary", height=34, font_size=12, padx=14
        ).pack(side=tk.LEFT)
        self.lbl_mes = tk.Label(
            b,
            text=fechas.nombre_mes(mes),
            font=(FONT, 13, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
            width=15,
        )
        self.lbl_mes.pack(side=tk.LEFT, padx=8)
        round_button(
            b, "›", colors, lambda: self._cambiar_mes(1), kind="secondary", height=34, font_size=12, padx=14
        ).pack(side=tk.LEFT)
        if mes != fechas.mes_actual():
            round_button(
                b, "Mes actual", colors, self._mes_actual, kind="ghost", height=34, font_size=9, bold=False, padx=10
            ).pack(side=tk.LEFT, padx=(6, 0))

        round_button(
            b,
            f"+ {terms.get('ingreso_singular', 'ingreso').capitalize()}",
            colors,
            app.abrir_nuevo_ingreso,
            kind="success",
            height=36,
            font_size=9,
            padx=14,
        ).pack(side=tk.RIGHT, padx=(6, 0))
        round_button(
            b,
            f"+ {terms.get('egreso_singular', 'egreso').capitalize()}",
            colors,
            app.abrir_nuevo_gasto,
            kind="danger",
            height=36,
            font_size=9,
            padx=14,
        ).pack(side=tk.RIGHT, padx=(6, 0))
        round_button(
            b,
            "Ver reportes",
            colors,
            app.show_reportes,
            kind="secondary",
            height=36,
            font_size=9,
            bold=False,
            padx=12,
        ).pack(side=tk.RIGHT, padx=(6, 0))

        # --- KPIs del mes --------------------------------------------------
        comp = reports.comparativo_mensual(mes)
        res = comp["actual"]
        previo = comp["previo"]
        pct = comp["pct"]
        utilidad = res["utilidad"]

        txt_ing, col_ing = _texto_variacion(pct.get("total_ingresos"), comp["mes_anterior"], True)
        txt_egr, col_egr = _texto_variacion(pct.get("total_egresos"), comp["mes_anterior"], False)
        txt_uti, col_uti = _texto_variacion(pct.get("utilidad"), comp["mes_anterior"], True)

        if not previo["total_ingresos"] and not previo["total_egresos"]:
            txt_ing = txt_egr = txt_uti = "Sin movimientos el mes anterior"
            col_ing = col_egr = col_uti = "text_secondary"

        tarjetas: list[dict] = [
            {
                "titulo": f"{terms.get('ingresos', 'Ingresos')} del mes",
                "valor": money(config, res["total_ingresos"]),
                "ayuda": "Todo el dinero que entró este mes.",
                "color": "success",
                "sub": txt_ing,
                "sub_color": col_ing,
            },
            {
                "titulo": f"{terms.get('egresos', 'Egresos')} del mes",
                "valor": money(config, res["total_egresos"]),
                "ayuda": "Todo el dinero que salió este mes.",
                "color": "danger",
                "sub": txt_egr,
                "sub_color": col_egr,
            },
            {
                "titulo": "Ahorro del mes" if not es_negocio else "Utilidad neta",
                "valor": money(config, utilidad),
                "ayuda": "Lo que te quedó: lo que entró menos lo que salió.",
                "color": "success" if utilidad >= 0 else "danger",
                "sub": txt_uti,
                "sub_color": col_uti,
            },
        ]

        if has_portfolio:
            cartera = models.resumen_cartera(activos)
            tarjetas.append(
                {
                    "titulo": "Valor de tu cartera",
                    "valor": money(config, int(round(cartera["valor"] * 100))),
                    "ayuda": "Lo que valen hoy todos tus activos.",
                    "color": "primary",
                    "sub": f"Ganancia {cartera['ganancia_pct']:+.1f}% sobre lo invertido",
                    "sub_color": "success" if cartera["ganancia"] >= 0 else "danger",
                }
            )
        elif es_negocio:
            pendientes = models.listar_cuentas_cobrar(solo_pendientes=True)
            total_cc = sum(int(c["monto"]) for c in pendientes)
            tarjetas.append(
                {
                    "titulo": "Por cobrar",
                    "valor": money(config, total_cc),
                    "ayuda": "Dinero que todavía te deben.",
                    "color": "warning",
                    "sub": f"{len(pendientes)} cuenta(s) pendiente(s)" if pendientes else "Todo cobrado",
                    "sub_color": "warning" if pendientes else "success",
                }
            )
        else:
            margen = (utilidad / res["total_ingresos"] * 100) if res["total_ingresos"] else 0.0
            tarjetas.append(
                {
                    "titulo": "Margen de ahorro",
                    "valor": f"{margen:.0f}%",
                    "ayuda": "Porcentaje de tus ingresos que te quedó este mes.",
                    "color": "primary" if margen >= 0 else "danger",
                    "sub": "De cada 100 que ingresaron" if res["total_ingresos"] else "Anota ingresos para calcularlo",
                    "sub_color": "text_secondary",
                }
            )

        cards = tk.Frame(self.inner, bg=colors["bg_main"])
        cards.pack(fill=tk.X, pady=(0, 12))
        for i, t in enumerate(tarjetas):
            card = kpi_card(
                cards,
                colors,
                t["titulo"],
                t["valor"],
                t["ayuda"],
                t["color"],
                sub=t["sub"],
                sub_color_key=t["sub_color"],
                wraplength=200,
                valor_size=19,
            )
            card.pack(
                side=tk.LEFT,
                fill=tk.BOTH,
                expand=True,
                padx=(0 if i == 0 else 6, 0 if i == len(tarjetas) - 1 else 6),
            )

        # --- Consejos útiles (insights) -----------------------------------
        self._render_insights()

        # --- Gráfico de 6 meses + presupuestos -----------------------------
        mid = tk.Frame(self.inner, bg=colors["bg_main"])
        mid.pack(fill=tk.X, pady=(0, 12))

        chart_panel = RoundedPanel(mid, colors, radius=16, padding=14)
        chart_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))
        chart_body = chart_panel.body
        chart_hdr = tk.Frame(chart_body, bg=colors["bg_card"])
        chart_hdr.pack(fill=tk.X, padx=4, pady=(2, 6))
        tk.Label(
            chart_hdr,
            text=f"{terms.get('ingresos', 'Ingresos')} vs {terms.get('egresos', 'Egresos')} · últimos 6 meses",
            font=(FONT, 12, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(side=tk.LEFT)
        tk.Label(
            chart_hdr,
            text="Hasta " + fechas.nombre_mes(mes).lower(),
            font=(FONT, 8),
            bg=colors["bg_card"],
            fg=colors["text_muted"],
        ).pack(side=tk.RIGHT)

        evolucion = reports.evolucion_mensual(6, hasta=mes)
        canvas = tk.Canvas(chart_body, bg=colors["bg_card"], highlightthickness=0, height=220)
        canvas.pack(fill=tk.X, expand=True, padx=4, pady=(0, 4))
        series = [
            ("ingresos", terms.get("ingresos", "Ingresos"), colors["success"]),
            ("egresos", terms.get("egresos", "Egresos"), colors["danger"]),
        ]

        def _redibujar_grafico(_e=None) -> None:
            draw_bar_chart(canvas, evolucion, series, colors, config=config)

        canvas.bind("<Configure>", _redibujar_grafico)
        try:
            canvas.after(60, _redibujar_grafico)
        except tk.TclError:
            pass

        total_u = sum(int(x["utilidad"]) for x in evolucion)
        tk.Label(
            chart_body,
            text=f"Resultado acumulado de los 6 meses: {money(config, total_u)}  ·  "
            f"Promedio mensual de gastos: {money(config, int(sum(int(x['egresos']) for x in evolucion) / max(len(evolucion), 1)))}",
            font=(FONT, 8),
            bg=colors["bg_card"],
            fg=colors["text_secondary"],
        ).pack(anchor=tk.W, padx=4)

        self._render_presupuestos(mid, mes)

        # --- Alertas de vencimiento (solo negocio) -------------------------
        if es_negocio:
            self._render_alertas()

        # --- Actividad reciente --------------------------------------------
        self._render_recientes()

        if config.get("show_tips", True):
            tk.Label(
                self.inner,
                text="Consejo: anota cada movimiento el mismo día. Con Ctrl+K buscas cualquier cosa y con Ctrl+N anotas en segundos.",
                font=(FONT, 8),
                bg=colors["bg_main"],
                fg=colors["text_muted"],
            ).pack(anchor=tk.W, pady=(2, 8))

    # ------------------------------------------------------------------
    # Navegación de mes
    # ------------------------------------------------------------------
    def _cambiar_mes(self, delta: int) -> None:
        self.app.dashboard_mes = fechas.sumar_meses_texto(self.app.dashboard_mes or fechas.mes_actual(), delta)
        self.app.show_dashboard()

    def _mes_actual(self) -> None:
        self.app.dashboard_mes = fechas.mes_actual()
        self.app.show_dashboard()

    # ------------------------------------------------------------------
    # Secciones
    # ------------------------------------------------------------------
    def _render_insights(self) -> None:
        app = self.app
        colors = app.COLORS
        try:
            lista = insights.generar_insights(
                app.config,
                app.profile.get("kind", "negocio"),
                app.profile.get("name", ""),
            )
        except Exception:
            lista = []
        if not lista:
            return
        panel = RoundedPanel(self.inner, colors, radius=16, padding=14)
        panel.pack(fill=tk.X, pady=(0, 12))
        body = panel.body
        tk.Label(
            body,
            text="Lo que conviene saber hoy",
            font=(FONT, 12, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(anchor=tk.W, pady=(0, 4))
        colores = {
            "danger": colors["danger"],
            "warning": colors["warning"],
            "success": colors["success"],
            "info": colors["primary"],
        }
        for i, item in enumerate(lista):
            nivel = item.get("nivel", "info")
            color = colores.get(nivel, colors["primary"])
            if i > 0:
                tk.Frame(body, bg=colors["border"], height=1).pack(fill=tk.X, pady=6)
            fila = tk.Frame(body, bg=colors["bg_card"])
            fila.pack(fill=tk.X, pady=2)
            dot = tk.Canvas(fila, width=12, height=12, bg=colors["bg_card"], highlightthickness=0, bd=0)
            dot.create_oval(2, 2, 10, 10, fill=color, outline="")
            dot.pack(side=tk.LEFT, anchor=tk.N, pady=(5, 0))
            texto_col = tk.Frame(fila, bg=colors["bg_card"])
            texto_col.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(10, 8))
            tk.Label(
                texto_col,
                text=item.get("titulo", ""),
                font=(FONT, 10, "bold"),
                bg=colors["bg_card"],
                fg=colors["text_primary"],
                anchor=tk.W,
                justify=tk.LEFT,
                wraplength=680,
            ).pack(anchor=tk.W)
            tk.Label(
                texto_col,
                text=item.get("texto", ""),
                font=(FONT, 9),
                bg=colors["bg_card"],
                fg=colors["text_secondary"],
                anchor=tk.W,
                justify=tk.LEFT,
                wraplength=680,
            ).pack(anchor=tk.W, pady=(1, 0))

            nav = item.get("nav")
            accion = (item.get("accion") or "").strip()
            if accion and nav:
                round_button(
                    fila,
                    accion,
                    colors,
                    lambda n=nav, a=accion: self._accion_insight(n, a),
                    kind="secondary",
                    height=32,
                    font_size=8,
                    bold=False,
                    padx=12,
                ).pack(side=tk.RIGHT, anchor=tk.N, pady=(2, 0))

    def _accion_insight(self, nav: str, accion: str) -> None:
        app = self.app
        low = accion.lower()
        if nav == "dashboard" and ("anotar" in low or "movimiento" in low):
            app.mostrar_dialogo_nuevo(None)
            return
        if nav == "ingresos" and "ingreso" in low:
            app.abrir_nuevo_ingreso()
            return
        if nav == "presupuestos" and "crear" in low:
            app.show_presupuestos(fechas.mes_actual())
            return
        app.navegar_a(nav)

    def _render_presupuestos(self, parent, mes: str) -> None:
        app = self.app
        colors = app.COLORS
        config = app.config
        terms = app.kind.get("terms", {})
        panel = RoundedPanel(parent, colors, radius=16, padding=14)
        panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(6, 0))
        body = panel.body
        hdr = tk.Frame(body, bg=colors["bg_card"])
        hdr.pack(fill=tk.X, pady=(2, 6))
        tk.Label(
            hdr,
            text=terms.get("presupuestos", "Presupuestos"),
            font=(FONT, 12, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(side=tk.LEFT)
        round_button(
            hdr,
            "Ver todos",
            colors,
            lambda: app.show_presupuestos(mes),
            kind="ghost",
            height=28,
            font_size=8,
            bold=False,
            padx=6,
        ).pack(side=tk.RIGHT)

        try:
            estados = [e for e in models.estado_presupuestos(mes) if e["tipo"] == "egreso"]
        except Exception:
            estados = []

        if not estados:
            tk.Label(
                body,
                text="Aún no ha definido límites de gasto para este mes.\nCree un presupuesto para saber cuánto puede gastar en cada categoría.",
                font=(FONT, 9),
                bg=colors["bg_card"],
                fg=colors["text_secondary"],
                justify=tk.LEFT,
                wraplength=320,
            ).pack(anchor=tk.W, pady=(4, 8))
            round_button(
                body,
                "Crear presupuesto",
                colors,
                lambda: app.show_presupuestos(mes),
                kind="primary",
                height=34,
                font_size=9,
                padx=14,
            ).pack(anchor=tk.W)
            return

        resumen = models.resumen_presupuestos(mes)
        pct_global = (resumen["real"] / resumen["total"] * 100) if resumen["total"] else 0.0
        tk.Label(
            body,
            text=f"Gastado {money(config, resumen['real'])} de {money(config, resumen['total'])}  ·  {pct_global:.0f}%",
            font=(FONT, 9),
            bg=colors["bg_card"],
            fg=colors["text_secondary"],
        ).pack(anchor=tk.W, pady=(0, 6))

        for est in estados[:4]:
            fila = tk.Frame(body, bg=colors["bg_card"])
            fila.pack(fill=tk.X, pady=(0, 8))
            top = tk.Frame(fila, bg=colors["bg_card"])
            top.pack(fill=tk.X)
            tk.Label(
                top,
                text=est["categoria"],
                font=(FONT, 9, "bold"),
                bg=colors["bg_card"],
                fg=colors["text_primary"],
            ).pack(side=tk.LEFT)
            if est["excedido"]:
                ck, txt, fg = "danger", f"Excedido {money(config, -est['restante'])}", colors["danger"]
            elif est["cerca"]:
                ck, txt, fg = "warning", f"Quedan {money(config, max(est['restante'], 0))}", colors["warning"]
            else:
                ck, txt, fg = "success", f"Quedan {money(config, max(est['restante'], 0))}", colors["text_secondary"]
            tk.Label(top, text=txt, font=(FONT, 8, "bold"), bg=colors["bg_card"], fg=fg).pack(side=tk.RIGHT)
            pb = ProgressBar(fila, colors, width=260, height=8)
            pb.pack(fill=tk.X, pady=(4, 0))
            try:
                pb.set(est["pct"], ck)
            except Exception:
                pass

        if len(estados) > 4:
            tk.Label(
                body,
                text=f"y {len(estados) - 4} presupuesto(s) más…",
                font=(FONT, 8),
                bg=colors["bg_card"],
                fg=colors["text_muted"],
            ).pack(anchor=tk.W)

    def _render_alertas(self) -> None:
        app = self.app
        colors = app.COLORS
        config = app.config
        terms = app.kind.get("terms", {})
        try:
            alertas = models.alertas_vencimientos(int(config.get("alert_days", 7) or 7))
        except Exception:
            return
        secciones = [
            ("Cobros vencidos", alertas.get("cc_vencidas", []), "cxc", "danger", terms.get("cxc", "Por Cobrar")),
            ("Cobros por vencer", alertas.get("cc_por_vencer", []), "cxc", "warning", terms.get("cxc", "Por Cobrar")),
            ("Pagos vencidos", alertas.get("cp_vencidas", []), "cxp", "danger", terms.get("cxp", "Por Pagar")),
            ("Pagos por vencer", alertas.get("cp_por_vencer", []), "cxp", "warning", terms.get("cxp", "Por Pagar")),
        ]
        activas = [s for s in secciones if s[1]]
        if not activas:
            return
        panel = RoundedPanel(self.inner, colors, radius=16, padding=14)
        panel.pack(fill=tk.X, pady=(0, 12))
        body = panel.body
        tk.Label(
            body,
            text=f"Vencimientos próximos ({int(config.get('alert_days', 7) or 7)} días)",
            font=(FONT, 12, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(anchor=tk.W, pady=(0, 6))

        grid = tk.Frame(body, bg=colors["bg_card"])
        grid.pack(fill=tk.X)
        for idx, (titulo, rows, nav, ck, etiqueta_nav) in enumerate(activas):
            col = tk.Frame(grid, bg=colors["bg_card"])
            col.grid(row=idx // 2, column=idx % 2, sticky="nsew", padx=(0, 14), pady=(0, 8))
            grid.grid_columnconfigure(idx % 2, weight=1, uniform="alertas")
            head = tk.Frame(col, bg=colors["bg_card"])
            head.pack(fill=tk.X)
            tk.Label(
                head,
                text=f"{titulo} ({len(rows)})",
                font=(FONT, 9, "bold"),
                bg=colors["bg_card"],
                fg=colors[ck],
            ).pack(side=tk.LEFT)
            round_button(
                head,
                f"Ir a {etiqueta_nav}",
                colors,
                lambda n=nav: app.navegar_a(n),
                kind="ghost",
                height=24,
                font_size=8,
                bold=False,
                padx=6,
            ).pack(side=tk.RIGHT)
            for r in rows[:3]:
                txt = f"{r['fecha_vencimiento']} · {(r['descripcion'] or '')[:38]} · {money(config, r['monto'])}"
                tk.Label(
                    col,
                    text=txt,
                    font=(FONT, 8),
                    bg=colors["bg_card"],
                    fg=colors["text_secondary"],
                    anchor=tk.W,
                    justify=tk.LEFT,
                    wraplength=430,
                ).pack(anchor=tk.W, pady=(2, 0))
            if len(rows) > 3:
                tk.Label(
                    col,
                    text=f"y {len(rows) - 3} más…",
                    font=(FONT, 8),
                    bg=colors["bg_card"],
                    fg=colors["text_muted"],
                ).pack(anchor=tk.W)

    def _render_recientes(self) -> None:
        app = self.app
        colors = app.COLORS
        config = app.config
        try:
            movs = models.ultimos_movimientos(8)
        except Exception:
            movs = []
        panel = RoundedPanel(self.inner, colors, radius=16, padding=14)
        panel.pack(fill=tk.X, pady=(0, 12))
        body = panel.body
        hdr = tk.Frame(body, bg=colors["bg_card"])
        hdr.pack(fill=tk.X, pady=(0, 4))
        tk.Label(
            hdr,
            text="Actividad reciente",
            font=(FONT, 12, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(side=tk.LEFT)
        round_button(
            hdr,
            "Ver todos los movimientos",
            colors,
            app.show_ingresos,
            kind="ghost",
            height=26,
            font_size=8,
            bold=False,
            padx=6,
        ).pack(side=tk.RIGHT)

        if not movs:
            tk.Label(
                body,
                text="Todavía no hay movimientos registrados.",
                font=(FONT, 9),
                bg=colors["bg_card"],
                fg=colors["text_secondary"],
            ).pack(anchor=tk.W, pady=6)
            return

        for m in movs:
            es_ing = m.get("tipo") == "ingreso"
            fila = tk.Frame(body, bg=colors["bg_card"])
            fila.pack(fill=tk.X, pady=3)
            color = colors["success"] if es_ing else colors["danger"]
            dot = tk.Canvas(fila, width=10, height=10, bg=colors["bg_card"], highlightthickness=0, bd=0)
            dot.create_oval(1, 1, 9, 9, fill=color, outline="")
            dot.pack(side=tk.LEFT, padx=(0, 8))
            tk.Label(
                fila,
                text=str(m.get("fecha", "")),
                font=(FONT, 9),
                bg=colors["bg_card"],
                fg=colors["text_muted"],
                width=10,
                anchor=tk.W,
            ).pack(side=tk.LEFT)
            tk.Label(
                fila,
                text=(m.get("descripcion") or "")[:46],
                font=(FONT, 10),
                bg=colors["bg_card"],
                fg=colors["text_primary"],
                anchor=tk.W,
            ).pack(side=tk.LEFT, padx=(4, 6))
            tk.Label(
                fila,
                text=m.get("categoria") or "",
                font=(FONT, 8),
                bg=colors["bg_hover"],
                fg=colors["text_secondary"],
                padx=8,
                pady=2,
            ).pack(side=tk.LEFT)
            signo = "+" if es_ing else "−"
            tk.Label(
                fila,
                text=f"{signo}{money(config, m.get('monto', 0))}",
                font=(FONT, 10, "bold"),
                bg=colors["bg_card"],
                fg=color,
            ).pack(side=tk.RIGHT)
            round_button(
                fila,
                "Editar",
                colors,
                lambda t=m.get("tipo"), row=m: app.editar_movimiento(t, row),
                kind="ghost",
                height=26,
                font_size=8,
                bold=False,
                padx=8,
            ).pack(side=tk.RIGHT, padx=(0, 8))

    # ------------------------------------------------------------------
    # Estado vacío
    # ------------------------------------------------------------------
    def _render_vacio(self, colors: dict, terms: dict) -> None:
        """Primer uso: guía de 3 pasos en lugar de gráficos vacíos."""
        app = self.app
        inner = self.inner
        ing_s = terms.get("ingreso_singular", "ingreso")
        eg_s = terms.get("egreso_singular", "egreso")
        panel = RoundedPanel(inner, colors, radius=20, padding=28)
        panel.pack(fill=tk.X, pady=(0, 12))
        card = panel.body
        tk.Label(
            card,
            text="Empecemos por lo fácil",
            font=(FONT, 22, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(anchor=tk.W, pady=(2, 6))
        tk.Label(
            card,
            text="No necesitas saber contabilidad. Solo anota lo que entra y lo que sale.",
            font=(FONT, 10),
            bg=colors["bg_card"],
            fg=colors["text_secondary"],
        ).pack(anchor=tk.W)

        pasos = [
            (
                "1",
                f"Anota tu primer {ing_s}",
                "Pulse el botón, escriba qué fue y cuánto. Toma 10 segundos.",
                f"+ Anotar {ing_s}",
                "success",
                app.abrir_nuevo_ingreso,
            ),
            (
                "2",
                f"Anota tus {terms.get('egresos', 'egresos').lower()}",
                f"Cada {eg_s} que anote hace su resumen más exacto.",
                f"+ Anotar {eg_s}",
                "danger",
                app.abrir_nuevo_gasto,
            ),
            (
                "3",
                "Mira tu resumen cuando quieras",
                "Aquí verá cuánto entró, cuánto salió y cuánto le quedó.",
                "Ver reportes",
                "primary",
                app.show_reportes,
            ),
        ]
        for num, titulo, texto, label_btn, color_key, cmd in pasos:
            row = tk.Frame(card, bg=colors["bg_card"])
            row.pack(fill=tk.X, pady=12)
            badge = tk.Canvas(row, width=36, height=36, bg=colors["bg_card"], highlightthickness=0, bd=0)
            badge.create_oval(0, 0, 36, 36, fill=colors[color_key], outline="")
            badge.create_text(18, 18, text=num, fill="white", font=(FONT, 12, "bold"))
            badge.pack(side=tk.LEFT, anchor=tk.N, pady=(2, 0))
            col = tk.Frame(row, bg=colors["bg_card"])
            col.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=16)
            tk.Label(col, text=titulo, font=(FONT, 12, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]).pack(
                anchor=tk.W
            )
            tk.Label(
                col, text=texto, font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"], justify=tk.LEFT
            ).pack(anchor=tk.W, pady=(2, 0))
            b = round_button(row, label_btn, colors, cmd, kind=color_key, height=38, font_size=9, padx=14)
            b.pack(side=tk.RIGHT, anchor=tk.N)

        tk.Label(
            card,
            text="Consejo: también puede escribir «gasté 500 en comida» o «me pagaron 2000 del cliente» con Ctrl+N.",
            font=(FONT, 9),
            bg=colors["bg_card"],
            fg=colors["text_muted"],
        ).pack(anchor=tk.W, pady=(10, 0))

        # Panel de ayuda con datos de prueba
        help_panel = RoundedPanel(inner, colors, radius=20, padding=22)
        help_panel.pack(fill=tk.X, pady=(0, 12))
        hb = help_panel.body
        tk.Label(
            hb,
            text="¿Prefiere ver cómo funciona primero?",
            font=(FONT, 14, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(anchor=tk.W)
        tk.Label(
            hb,
            text="Cargue datos de ejemplo (puede borrarlos después), importe un extracto CSV o abra la guía rápida.",
            font=(FONT, 9),
            bg=colors["bg_card"],
            fg=colors["text_secondary"],
            justify=tk.LEFT,
            wraplength=760,
        ).pack(anchor=tk.W, pady=(3, 10))
        btns = tk.Frame(hb, bg=colors["bg_card"])
        btns.pack(anchor=tk.W)
        round_button(btns, "Cargar datos de ejemplo", colors, app.cargar_demo, kind="primary", height=38, font_size=9, padx=14).pack(
            side=tk.LEFT, padx=(0, 8)
        )
        round_button(
            btns, "Importar desde CSV", colors, lambda: app.abrir_importador(), kind="secondary", height=38, font_size=9, bold=False, padx=14
        ).pack(side=tk.LEFT, padx=(0, 8))
        round_button(
            btns, "Guía rápida (F1)", colors, app.abrir_ayuda, kind="secondary", height=38, font_size=9, bold=False, padx=14
        ).pack(side=tk.LEFT)
