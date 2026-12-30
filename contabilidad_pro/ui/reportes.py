"""Reportes: estado de resultados, evolución, categorías, antigüedad, impuestos y cierre de mes."""

from __future__ import annotations

import datetime as dt
import tkinter as tk
from tkinter import ttk

from .. import fechas, models, pdf_docs, reports
from ..config import save_config
from . import dialogs
from .widgets import (
    FONT,
    DateEntry,
    ProgressBar,
    RoundedPanel,
    ScrollableFrame,
    draw_bar_chart,
    kpi_card,
    make_tree,
    money,
    round_button,
    texto_a_valor,
)

PRESETS = [
    ("mes", "Mes actual"),
    ("mes_anterior", "Mes anterior"),
    ("anio", "Este año"),
    ("12m", "Últimos 12 meses"),
    ("30d", "Últimos 30 días"),
    ("hoy", "Hoy"),
]


class ReportesView:
    def __init__(self, app):
        self.app = app
        self.fi = None
        self.ff = None
        self.results = None
        self.fi_iso = ""
        self.ff_iso = ""

    # ------------------------------------------------------------------
    def render(self) -> None:
        app = self.app
        colors = app.COLORS
        work = app.work_area
        terms = app.kind.get("terms", {})
        app.set_header(
            terms.get("reportes", "Reportes"),
            "Resultados, evolución, categorías, antigüedad, impuestos y cierre de mes",
        )
        app.search_focus_widget = None

        scroll = ScrollableFrame(work, colors, bg_key="bg_main")
        scroll.pack(fill=tk.BOTH, expand=True)
        inner = scroll.inner

        # --- Filtros --------------------------------------------------------
        panel = RoundedPanel(inner, colors, radius=16, padding=14)
        panel.pack(fill=tk.X, pady=(0, 12))
        body = panel.body

        row0 = tk.Frame(body, bg=colors["bg_card"])
        row0.pack(fill=tk.X, pady=(0, 8))
        tk.Label(
            row0,
            text="Período rápido:",
            font=(FONT, 9, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_secondary"],
        ).pack(side=tk.LEFT, padx=(0, 6))
        for preset, label in PRESETS:
            round_button(
                row0,
                label,
                colors,
                lambda p=preset: self._aplicar_preset(p),
                kind="secondary",
                height=30,
                font_size=8,
                bold=False,
                padx=10,
            ).pack(side=tk.LEFT, padx=3)

        fi_def, ff_def = fechas.rango_periodo("mes")
        row1 = tk.Frame(body, bg=colors["bg_card"])
        row1.pack(fill=tk.X, pady=(2, 6))
        tk.Label(row1, text="Desde", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        self.fi = DateEntry(row1, colors, width=12, value=fi_def)
        self.fi.pack(side=tk.LEFT, padx=(0, 12))
        tk.Label(row1, text="Hasta", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        self.ff = DateEntry(row1, colors, width=12, value=ff_def)
        self.ff.pack(side=tk.LEFT, padx=(0, 12))
        self.ff.entry.bind("<Return>", lambda _e: self._generar())
        self.fi.entry.bind("<Return>", lambda _e: self._generar())

        round_button(row1, "Generar", colors, self._generar, kind="primary", height=36, font_size=9, padx=14).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(
            row1, "Exportar CSV", colors, self._export_csv, kind="secondary", height=36, font_size=9, bold=False, padx=12
        ).pack(side=tk.LEFT, padx=(0, 6))
        round_button(
            row1, "Exportar PDF", colors, self._export_pdf, kind="secondary", height=36, font_size=9, bold=False, padx=12
        ).pack(side=tk.LEFT, padx=(0, 6))

        row2 = tk.Frame(body, bg=colors["bg_card"])
        row2.pack(fill=tk.X, pady=(4, 0))
        round_button(
            row2, "Cerrar mes del período", colors, self._cerrar_mes, kind="secondary", height=32, font_size=8, bold=False, padx=10
        ).pack(side=tk.LEFT, padx=(0, 6))
        round_button(
            row2, "Reabrir mes del período", colors, self._reabrir_mes, kind="secondary", height=32, font_size=8, bold=False, padx=10
        ).pack(side=tk.LEFT, padx=(0, 10))
        tk.Label(
            row2,
            text="Un mes cerrado no permite crear ni editar movimientos con fecha en ese mes.",
            font=(FONT, 8),
            bg=colors["bg_card"],
            fg=colors["text_muted"],
        ).pack(side=tk.LEFT)

        self.results = tk.Frame(inner, bg=colors["bg_main"])
        self.results.pack(fill=tk.X, expand=True)
        self._generar()

    # ------------------------------------------------------------------
    def _aplicar_preset(self, preset: str) -> None:
        try:
            fi, ff = fechas.rango_periodo(preset)
            self.fi.set(fi)
            self.ff.set(ff)
            self._generar()
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _leer_fechas(self) -> tuple[str, str, bool]:
        """Valida las fechas escritas. Devuelve (fi, ff, cambio) o lanza ValueError."""
        fi_raw = (self.fi.get() or "").strip()
        ff_raw = (self.ff.get() or "").strip()
        fi = fechas.parse_fecha(fi_raw) if fi_raw else ""
        ff = fechas.parse_fecha(ff_raw) if ff_raw else ""
        if not fi or not ff:
            raise ValueError("Escriba las fechas «Desde» y «Hasta» (por ejemplo: 01/05/2026 o «hoy»).")
        if fi > ff:
            raise ValueError("La fecha «Desde» debe ser anterior o igual a la fecha «Hasta».")
        cambio = fi != fi_raw or ff != ff_raw
        return fi, ff, cambio

    # ------------------------------------------------------------------
    def _generar(self) -> None:
        app = self.app
        colors = app.COLORS
        try:
            fi, ff, cambio = self._leer_fechas()
        except Exception as exc:
            dialogs.show_error(app.root, exc)
            return
        if cambio:
            self.fi.set(fi)
            self.ff.set(ff)
        self.fi_iso, self.ff_iso = fi, ff

        if self.results is None:
            return
        for w in self.results.winfo_children():
            w.destroy()

        config = app.config
        terms = app.kind.get("terms", {})
        res = reports.resumen_periodo(fi, ff)
        utilidad = res["utilidad"]
        margen = res["margen_pct"]

        # --- Cabecera del período ------------------------------------------
        tk.Label(
            self.results,
            text=f"Período: {fi} — {ff}  ·  {res['dias']} día(s)",
            font=(FONT, 10, "bold"),
            bg=colors["bg_main"],
            fg=colors["text_secondary"],
        ).pack(anchor=tk.W, pady=(0, 6))

        # --- KPIs -----------------------------------------------------------
        cards = tk.Frame(self.results, bg=colors["bg_main"])
        cards.pack(fill=tk.X, pady=(0, 12))
        tarjetas = [
            (
                f"{terms.get('ingresos', 'Ingresos')} ({res['n_ingresos']})",
                money(config, res["total_ingresos"]),
                "Total de ingresos del período",
                "success",
            ),
            (
                f"{terms.get('egresos', 'Egresos')} ({res['n_egresos']})",
                money(config, res["total_egresos"]),
                f"Gasto promedio diario: {money(config, res['promedio_diario_egresos'])}",
                "danger",
            ),
            (
                "Ahorro / Utilidad" if app.profile.get("kind") != "negocio" else "Utilidad",
                money(config, utilidad),
                f"Margen: {margen:.1f}% de los ingresos",
                "primary" if utilidad >= 0 else "danger",
            ),
        ]
        for i, (titulo, valor, ayuda, ck) in enumerate(tarjetas):
            card = kpi_card(cards, colors, titulo, valor, ayuda, ck, wraplength=220)
            card.pack(
                side=tk.LEFT,
                fill=tk.BOTH,
                expand=True,
                padx=(0 if i == 0 else 6, 0 if i == len(tarjetas) - 1 else 6),
            )

        # --- Evolución mensual (gráfico) ------------------------------------
        try:
            y1, m1 = int(fi[:4]), int(fi[5:7])
            y2, m2 = int(ff[:4]), int(ff[5:7])
            n_meses = max(1, min(12, (y2 - y1) * 12 + (m2 - m1) + 1))
        except (ValueError, IndexError):
            n_meses = 6
        evol = reports.evolucion_mensual(n_meses, hasta=ff[:7])

        chart_panel = RoundedPanel(self.results, colors, radius=16, padding=14)
        chart_panel.pack(fill=tk.X, pady=(0, 12))
        cb = chart_panel.body
        tk.Label(
            cb,
            text=f"Evolución mensual (últimos {n_meses} mes(es) hasta {fechas.nombre_mes(ff[:7]).lower()})",
            font=(FONT, 12, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(anchor=tk.W, padx=4, pady=(0, 4))
        canvas = tk.Canvas(cb, bg=colors["bg_card"], highlightthickness=0, height=220)
        canvas.pack(fill=tk.X, padx=4)
        series = [
            ("ingresos", terms.get("ingresos", "Ingresos"), colors["success"]),
            ("egresos", terms.get("egresos", "Egresos"), colors["danger"]),
        ]

        def _redibujar(_e=None, cv=canvas, data=evol) -> None:
            draw_bar_chart(cv, data, series, colors, config=config)

        canvas.bind("<Configure>", _redibujar)
        try:
            canvas.after(60, _redibujar)
        except tk.TclError:
            pass

        # --- Categorías (barras horizontales) --------------------------------
        cats_row = tk.Frame(self.results, bg=colors["bg_main"])
        cats_row.pack(fill=tk.X, pady=(0, 12))
        self._panel_categorias(
            cats_row,
            "Ingresos por categoría",
            reports.por_categoria("ingresos", fi, ff),
            "success",
            first=True,
        )
        self._panel_categorias(
            cats_row,
            "Egresos por categoría",
            reports.por_categoria("egresos", fi, ff),
            "danger",
            first=False,
        )

        # --- Flujo de caja ----------------------------------------------------
        flujo_panel = RoundedPanel(self.results, colors, radius=16, padding=14)
        flujo_panel.pack(fill=tk.X, pady=(0, 12))
        fb = flujo_panel.body
        tk.Label(
            fb,
            text="Flujo de caja mensual",
            font=(FONT, 12, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(anchor=tk.W, pady=(0, 6))
        tree = make_tree(
            fb,
            ("Mes", "Ingresos", "Egresos", "Utilidad", "Acumulado"),
            colors,
            col_widths={"Mes": 120, "Ingresos": 140, "Egresos": 140, "Utilidad": 140, "Acumulado": 140},
            height=min(8, max(3, len(evol))),
        )
        for x in evol:
            signo = "+" if x["utilidad"] >= 0 else "−"
            tree.insert(
                "",
                tk.END,
                values=(
                    fechas.nombre_mes(x["mes"]),
                    money(config, x["ingresos"]),
                    money(config, x["egresos"]),
                    f"{signo}{money(config, abs(x['utilidad']))}",
                    money(config, x["acumulado"]),
                ),
            )

        # --- Antigüedad de saldos (CxC y CxP) --------------------------------
        ant_panel = RoundedPanel(self.results, colors, radius=16, padding=14)
        ant_panel.pack(fill=tk.X, pady=(0, 12))
        ab = ant_panel.body
        tk.Label(
            ab,
            text="Antigüedad de saldos pendientes",
            font=(FONT, 12, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(anchor=tk.W, pady=(0, 6))
        buckets = tk.Frame(ab, bg=colors["bg_card"])
        buckets.pack(fill=tk.X, pady=(0, 8))
        for i, (titulo, tipo, ck) in enumerate(
            [("Por cobrar", "cobrar", "warning"), ("Por pagar", "pagar", "primary")]
        ):
            col = tk.Frame(buckets, bg=colors["bg_card"])
            col.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0 if i == 0 else 12, 0 if i == 1 else 12))
            tk.Label(
                col,
                text=titulo,
                font=(FONT, 10, "bold"),
                bg=colors["bg_card"],
                fg=colors["text_primary"],
            ).pack(anchor=tk.W, pady=(0, 2))
            totales = reports.antiguedad_bucket_totales(tipo)
            max_total = max([int(t) for _b, t in totales] + [1])
            for bucket, monto in totales:
                if bucket == "Sin saldos pendientes":
                    tk.Label(
                        col, text=bucket, font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]
                    ).pack(anchor=tk.W, pady=2)
                    continue
                fila = tk.Frame(col, bg=colors["bg_card"])
                fila.pack(fill=tk.X, pady=2)
                tk.Label(
                    fila, text=bucket, font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"], width=22, anchor=tk.W
                ).pack(side=tk.LEFT)
                tk.Label(
                    fila,
                    text=money(config, int(monto)),
                    font=(FONT, 9, "bold"),
                    bg=colors["bg_card"],
                    fg=colors["text_primary"],
                    width=14,
                    anchor=tk.E,
                ).pack(side=tk.LEFT)
                if int(monto) > 0:
                    pb = ProgressBar(fila, colors, width=140, height=8)
                    pb.pack(side=tk.LEFT, padx=(8, 0))
                    pb.set(int(monto), ck, max_pct=max_total)

        detalle = reports.antiguedad_saldos("cobrar")[:12] + reports.antiguedad_saldos("pagar")[:12]
        if detalle:
            ant_tree = make_tree(
                ab,
                ("Tipo", "Rango", "Contacto", "Descripción", "Monto", "Vencimiento", "Días vencido"),
                colors,
                col_widths={"Tipo": 80, "Rango": 130, "Contacto": 130, "Descripción": 200, "Monto": 100, "Vencimiento": 90, "Días vencido": 80},
                height=min(8, max(3, len(detalle))),
            )
            for it in reports.antiguedad_saldos("cobrar")[:12]:
                ant_tree.insert(
                    "",
                    tk.END,
                    values=("Cobrar", it["bucket"], it["contacto"], it["descripcion"], money(config, int(it["monto"])), it["vencimiento"], it["dias_vencido"]),
                )
            for it in reports.antiguedad_saldos("pagar")[:12]:
                ant_tree.insert(
                    "",
                    tk.END,
                    values=("Pagar", it["bucket"], it["contacto"], it["descripcion"], money(config, int(it["monto"])), it["vencimiento"], it["dias_vencido"]),
                )
        else:
            tk.Label(
                ab,
                text="No hay cuentas pendientes por cobrar ni por pagar.",
                font=(FONT, 9),
                bg=colors["bg_card"],
                fg=colors["text_secondary"],
            ).pack(anchor=tk.W)

        # --- Estimación de impuestos -----------------------------------------
        self._panel_impuestos(fi, ff)

        # --- Períodos cerrados ------------------------------------------------
        per_panel = RoundedPanel(self.results, colors, radius=16, padding=14)
        per_panel.pack(fill=tk.X, pady=(0, 12))
        pb = per_panel.body
        tk.Label(
            pb,
            text="Períodos cerrados",
            font=(FONT, 12, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(anchor=tk.W, pady=(0, 6))
        try:
            cerrados = models.listar_periodos_cerrados()
        except Exception:
            cerrados = []
        if not cerrados:
            tk.Label(
                pb,
                text="Ningún mes está cerrado. Cierre un mes cuando haya terminado de registrar sus movimientos para protegerlo de cambios accidentales.",
                font=(FONT, 9),
                bg=colors["bg_card"],
                fg=colors["text_secondary"],
                justify=tk.LEFT,
                wraplength=820,
            ).pack(anchor=tk.W)
        else:
            for c in cerrados[:12]:
                fila = tk.Frame(pb, bg=colors["bg_card"])
                fila.pack(fill=tk.X, pady=2)
                notas = (c["notas"] or "").strip() if "notas" in c.keys() else ""
                cerrado_en = str(c["cerrado_en"] or "")[:10] if "cerrado_en" in c.keys() else ""
                txt = f"{fechas.nombre_mes(c['anio_mes'])}  ·  cerrado el {cerrado_en}"
                if notas:
                    txt += f"  ·  {notas[:60]}"
                tk.Label(
                    fila, text=txt, font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_primary"], anchor=tk.W
                ).pack(side=tk.LEFT)
                round_button(
                    fila,
                    "Reabrir",
                    colors,
                    lambda am=c["anio_mes"]: self._reabrir_periodo(am),
                    kind="ghost",
                    height=26,
                    font_size=8,
                    bold=False,
                    padx=8,
                ).pack(side=tk.RIGHT)

    # ------------------------------------------------------------------
    def _panel_categorias(self, parent, titulo: str, datos: list, color_key: str, first: bool = True) -> None:
        colors = self.app.COLORS
        config = self.app.config
        panel = RoundedPanel(parent, colors, radius=16, padding=14)
        panel.pack(
            side=tk.LEFT,
            fill=tk.BOTH,
            expand=True,
            padx=(0 if first else 6, 6 if first else 0),
        )
        body = panel.body
        tk.Label(
            body,
            text=titulo,
            font=(FONT, 12, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(anchor=tk.W, pady=(0, 6))
        if not datos:
            tk.Label(
                body,
                text="Sin movimientos en el período.",
                font=(FONT, 9),
                bg=colors["bg_card"],
                fg=colors["text_secondary"],
            ).pack(anchor=tk.W, pady=4)
            return
        total = sum(float(v) for _c, v in datos) or 1.0
        max_v = max(float(v) for _c, v in datos) or 1.0
        for cat, monto in datos[:8]:
            monto_f = float(monto)
            fila = tk.Frame(body, bg=colors["bg_card"])
            fila.pack(fill=tk.X, pady=3)
            top = tk.Frame(fila, bg=colors["bg_card"])
            top.pack(fill=tk.X)
            tk.Label(
                top,
                text=cat,
                font=(FONT, 9, "bold"),
                bg=colors["bg_card"],
                fg=colors["text_primary"],
                anchor=tk.W,
            ).pack(side=tk.LEFT)
            tk.Label(
                top,
                text=f"{money(config, monto_f)}  ·  {monto_f / total * 100:.1f}%",
                font=(FONT, 9),
                bg=colors["bg_card"],
                fg=colors["text_secondary"],
            ).pack(side=tk.RIGHT)
            pb = ProgressBar(fila, colors, width=240, height=8)
            pb.pack(fill=tk.X, pady=(3, 0))
            pb.set(monto_f, color_key, max_pct=max_v)
        if len(datos) > 8:
            resto = sum(float(v) for _c, v in datos[8:])
            tk.Label(
                body,
                text=f"Otras {len(datos) - 8} categoría(s): {money(config, resto)}",
                font=(FONT, 8),
                bg=colors["bg_card"],
                fg=colors["text_muted"],
            ).pack(anchor=tk.W, pady=(4, 0))

    def _panel_impuestos(self, fi: str, ff: str) -> None:
        app = self.app
        colors = app.COLORS
        config = app.config
        panel = RoundedPanel(self.results, colors, radius=16, padding=14)
        panel.pack(fill=tk.X, pady=(0, 12))
        body = panel.body
        tk.Label(
            body,
            text="Estimación orientativa de impuestos",
            font=(FONT, 12, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(anchor=tk.W, pady=(0, 2))
        tk.Label(
            body,
            text="Es solo una ayuda para apartar dinero. No sustituye la asesoría de un contador.",
            font=(FONT, 8),
            bg=colors["bg_card"],
            fg=colors["text_muted"],
        ).pack(anchor=tk.W, pady=(0, 8))

        try:
            tasa_actual = float(config.get("tax_rate", 0.0) or 0.0)
        except (TypeError, ValueError):
            tasa_actual = 0.0
        base_actual = str(config.get("tax_base", "ingresos") or "ingresos")
        est = reports.estimacion_impuestos(fi, ff, tasa_actual, base_actual)

        kpis = tk.Frame(body, bg=colors["bg_card"])
        kpis.pack(fill=tk.X, pady=(0, 8))
        datos = [
            ("Base de cálculo", money(config, est["base_valor"]), f"{'Ingresos' if base_actual != 'utilidad' else 'Utilidad'} del período", "primary"),
            (f"Impuesto estimado ({tasa_actual:g}%)", money(config, est["impuesto"]), "Dinero a apartar según su tasa", "warning"),
            ("Utilidad después de impuestos", money(config, est["neto"]), "Utilidad menos la estimación", "success" if est["neto"] >= 0 else "danger"),
        ]
        for i, (titulo, valor, ayuda, ck) in enumerate(datos):
            card = kpi_card(kpis, colors, titulo, valor, ayuda, ck, wraplength=210, valor_size=17)
            card.pack(
                side=tk.LEFT,
                fill=tk.BOTH,
                expand=True,
                padx=(0 if i == 0 else 6, 0 if i == len(datos) - 1 else 6),
            )

        form = tk.Frame(body, bg=colors["bg_card"])
        form.pack(fill=tk.X, pady=(2, 0))
        tk.Label(form, text="Tasa %", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        tasa_var = tk.StringVar(value=f"{tasa_actual:g}")
        e_tasa = tk.Entry(
            form,
            textvariable=tasa_var,
            width=8,
            font=(FONT, 10),
            bg=colors["input_bg"],
            fg=colors["text_primary"],
            relief=tk.FLAT,
            insertbackground=colors["text_primary"],
            highlightthickness=1,
            highlightbackground=colors["input_bg"],
            highlightcolor=colors["primary"],
        )
        e_tasa.pack(side=tk.LEFT, ipady=5, padx=(0, 12))
        tk.Label(form, text="Calcular sobre", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        base_var = tk.StringVar(value=base_actual)
        cb_base = ttk.Combobox(form, textvariable=base_var, values=["ingresos", "utilidad"], state="readonly", width=10, font=(FONT, 10))
        cb_base.pack(side=tk.LEFT, ipady=4, padx=(0, 10))

        def guardar_tasa() -> None:
            try:
                nueva = texto_a_valor(tasa_var.get())
                if nueva < 0 or nueva > 100:
                    raise ValueError("La tasa debe estar entre 0 y 100")
                app.config["tax_rate"] = round(nueva, 2)
                app.config["tax_base"] = base_var.get() if base_var.get() in ("ingresos", "utilidad") else "ingresos"
                save_config(app.config)
                app.toast("Tasa de impuestos guardada")
                self._generar()
            except Exception as exc:
                dialogs.show_error(app.root, exc)

        round_button(form, "Guardar y recalcular", colors, guardar_tasa, kind="primary", height=32, font_size=9, padx=12).pack(
            side=tk.LEFT
        )
        e_tasa.bind("<Return>", lambda _e: guardar_tasa())

    # ------------------------------------------------------------------
    # Acciones
    # ------------------------------------------------------------------
    def _export_csv(self) -> None:
        if not self.fi_iso:
            return
        try:
            p1 = reports.exportar_csv_tabla(
                "ingresos", nombre_archivo=f"ingresos_{self.fi_iso}_{self.ff_iso}.csv", fecha_ini=self.fi_iso, fecha_fin=self.ff_iso
            )
            reports.exportar_csv_tabla(
                "egresos", nombre_archivo=f"egresos_{self.fi_iso}_{self.ff_iso}.csv", fecha_ini=self.fi_iso, fecha_fin=self.ff_iso
            )
            self.app.toast(f"CSV exportados a {p1.parent}", "success", duration=4200)
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _export_pdf(self) -> None:
        if not self.fi_iso:
            return
        try:
            path = pdf_docs.generar_pdf_reporte(self.fi_iso, self.ff_iso)
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)
            return
        self.app.toast(f"PDF generado: {path.name}", "success", duration=4200)
        try:
            pdf_docs.abrir_pdf(path)
        except Exception:
            pass

    def _cerrar_mes(self) -> None:
        if not self.fi_iso:
            return
        am = self.fi_iso[:7]
        if not dialogs.ask_yes_no(
            self.app.root,
            "Cerrar mes",
            f"¿Cerrar el período {fechas.nombre_mes(am)}?\n\nNo se podrán crear ni editar movimientos con fecha en ese mes hasta que lo reabra.",
        ):
            return
        try:
            models.cerrar_periodo(am)
            self.app.toast(f"Período {fechas.nombre_mes(am)} cerrado")
            self._generar()
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _reabrir_mes(self) -> None:
        if not self.fi_iso:
            return
        self._reabrir_periodo(self.fi_iso[:7])

    def _reabrir_mes_confirm(self, am: str) -> None:
        self._reabrir_periodo(am)

    def _reabrir_periodo(self, am: str) -> None:
        if not dialogs.ask_yes_no(
            self.app.root, "Reabrir mes", f"¿Reabrir el período {fechas.nombre_mes(am)}?\n\nSe podrán volver a crear y editar movimientos en ese mes."
        ):
            return
        try:
            models.reabrir_periodo(am)
            self.app.toast(f"Período {fechas.nombre_mes(am)} reabierto")
            self._generar()
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)
