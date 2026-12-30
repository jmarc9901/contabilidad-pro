"""Presupuestos mensuales por categoría con barras de avance."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .. import fechas, models
from . import dialogs
from .widgets import (
    FONT,
    ProgressBar,
    RoundedPanel,
    ScrollableFrame,
    centavos_a_texto,
    field,
    kpi_card,
    make_entry,
    money,
    round_button,
    texto_a_valor,
)


class PresupuestosView:
    def __init__(self, app):
        self.app = app
        self.mes = fechas.mes_actual()
        self.dinamico = None
        self.tipo_var = None
        self.cat_combo = None
        self.monto_entry = None
        self.lbl_mes = None

    # ------------------------------------------------------------------
    def render(self) -> None:
        app = self.app
        colors = app.COLORS
        work = app.work_area
        app.search_focus_widget = None
        terms = app.kind.get("terms", {})
        app.set_header(
            terms.get("presupuestos", "Presupuestos"),
            "Fije un límite mensual por categoría y vea qué tan cerca está de cumplirlo",
        )
        self.mes = getattr(app, "presupuestos_mes", None) or fechas.mes_actual()
        app.presupuestos_mes = self.mes

        scroll = ScrollableFrame(work, colors, bg_key="bg_main")
        scroll.pack(fill=tk.BOTH, expand=True)
        inner = scroll.inner

        # --- Selector de mes y acciones ---------------------------------
        bar = RoundedPanel(inner, colors, radius=16, padding=12)
        bar.pack(fill=tk.X, pady=(0, 12))
        b = bar.body
        round_button(b, "‹ Anterior", colors, lambda: self._cambiar_mes(-1), kind="secondary", height=36, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT
        )
        self.lbl_mes = tk.Label(
            b, text=fechas.nombre_mes(self.mes), font=(FONT, 14, "bold"), bg=colors["bg_card"], fg=colors["text_primary"], width=16
        )
        self.lbl_mes.pack(side=tk.LEFT, padx=10)
        round_button(b, "Siguiente ›", colors, lambda: self._cambiar_mes(1), kind="secondary", height=36, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT
        )
        round_button(b, "Hoy", colors, self._mes_actual, kind="ghost", height=36, font_size=9, bold=False, padx=10).pack(
            side=tk.LEFT, padx=(6, 0)
        )

        round_button(b, "Copiar del mes anterior", colors, self._copiar_anterior, kind="secondary", height=36, font_size=9, bold=False, padx=12).pack(
            side=tk.RIGHT, padx=(6, 0)
        )
        round_button(b, "Sugerir según últimos 3 meses", colors, self._sugerir, kind="primary", height=36, font_size=9, padx=14).pack(
            side=tk.RIGHT, padx=(6, 0)
        )

        # --- Formulario --------------------------------------------------
        form_panel = RoundedPanel(inner, colors, radius=16, padding=14)
        form_panel.pack(fill=tk.X, pady=(0, 12))
        f = form_panel.body
        tk.Label(
            f, text="Crear o actualizar un presupuesto", font=(FONT, 12, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]
        ).pack(anchor=tk.W, pady=(0, 8))
        row = tk.Frame(f, bg=colors["bg_card"])
        row.pack(fill=tk.X)

        col_tipo = tk.Frame(row, bg=colors["bg_card"])
        col_tipo.pack(side=tk.LEFT, padx=(0, 12))
        tk.Label(col_tipo, text="Tipo", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            anchor=tk.W, pady=(0, 4)
        )
        self.tipo_var = tk.StringVar(value="egreso")
        cb_tipo = ttk.Combobox(
            col_tipo, textvariable=self.tipo_var, values=["egreso", "ingreso"], state="readonly", width=11, font=(FONT, 10)
        )
        cb_tipo.pack(ipady=5)
        cb_tipo.bind("<<ComboboxSelected>>", lambda _e: self._cargar_categorias())

        col_cat = tk.Frame(row, bg=colors["bg_card"])
        col_cat.pack(side=tk.LEFT, padx=(0, 12))
        tk.Label(col_cat, text="Categoría", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            anchor=tk.W, pady=(0, 4)
        )
        self.cat_combo = ttk.Combobox(col_cat, width=20, font=(FONT, 10))
        self.cat_combo.pack(ipady=5)

        self.monto_entry = field(
            row, colors, f"Límite mensual ({str(app.config.get('currency', '$')).strip()})", 13
        )
        self.monto_entry.bind("<Return>", lambda _e: self._guardar())

        btn_wrap = tk.Frame(row, bg=colors["bg_card"])
        btn_wrap.pack(side=tk.LEFT, padx=(2, 0), pady=(22, 0))
        round_button(btn_wrap, "Guardar presupuesto", colors, self._guardar, kind="primary", height=38, padx=16).pack()

        tk.Label(
            f,
            text="Consejo: si repite una categoría en el mismo mes, se actualiza su monto. Para límites de gasto use tipo «egreso»; para metas de cobro use «ingreso».",
            font=(FONT, 8),
            bg=colors["bg_card"],
            fg=colors["text_muted"],
            justify=tk.LEFT,
            wraplength=820,
        ).pack(anchor=tk.W, pady=(8, 0))

        # --- Contenido dinámico (KPIs + lista) ---------------------------
        self.dinamico = tk.Frame(inner, bg=colors["bg_main"])
        self.dinamico.pack(fill=tk.X, expand=True)
        self._cargar_categorias()
        self._redibujar()

    # ------------------------------------------------------------------
    def _cargar_categorias(self) -> None:
        if self.cat_combo is None:
            return
        tipo = self.tipo_var.get() if self.tipo_var else "egreso"
        cats = models.nombres_categorias(tipo) or ["Otros"]
        self.cat_combo.configure(values=cats)
        if self.cat_combo.get().strip() not in cats:
            self.cat_combo.set(cats[0])

    def _toast(self, msg: str, kind: str = "success") -> None:
        self.app.toast(msg, kind)

    def _cambiar_mes(self, delta: int) -> None:
        self.mes = fechas.sumar_meses_texto(self.mes, delta)
        self.app.presupuestos_mes = self.mes
        if self.lbl_mes is not None:
            self.lbl_mes.configure(text=fechas.nombre_mes(self.mes))
        self._redibujar()

    def _mes_actual(self) -> None:
        self.mes = fechas.mes_actual()
        self.app.presupuestos_mes = self.mes
        if self.lbl_mes is not None:
            self.lbl_mes.configure(text=fechas.nombre_mes(self.mes))
        self._redibujar()

    def _redibujar(self) -> None:
        if self.dinamico is None:
            return
        colors = self.app.COLORS
        config = self.app.config
        for w in self.dinamico.winfo_children():
            w.destroy()

        resumen = models.resumen_presupuestos(self.mes)
        estados = models.estado_presupuestos(self.mes)

        # KPIs
        cards = tk.Frame(self.dinamico, bg=colors["bg_main"])
        cards.pack(fill=tk.X, pady=(0, 12))
        pct_global = (resumen["real"] / resumen["total"] * 100) if resumen["total"] else 0.0
        tarjetas = [
            ("Presupuestado", money(config, resumen["total"]), "Límite total de gastos del mes", "primary"),
            ("Gastado real", money(config, resumen["real"]), f"{pct_global:.0f}% del presupuesto", "warning" if pct_global >= 80 else "success"),
            (
                "Disponible",
                money(config, max(resumen["restante"], 0)),
                "Lo que aún puede gastar" if resumen["restante"] >= 0 else f"Excedido en {money(config, -resumen['restante'])}",
                "success" if resumen["restante"] >= 0 else "danger",
            ),
            (
                "Excedidos",
                str(resumen["excedidos"]),
                f"de {resumen['cantidad']} presupuesto(s) definidos",
                "danger" if resumen["excedidos"] else "success",
            ),
        ]
        for i, (titulo, valor, ayuda, color_key) in enumerate(tarjetas):
            card = kpi_card(cards, colors, titulo, valor, ayuda, color_key, wraplength=200)
            card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0 if i == 0 else 6, 0 if i == len(tarjetas) - 1 else 6))

        # Lista
        panel = RoundedPanel(self.dinamico, colors, radius=16, padding=14)
        panel.pack(fill=tk.X)
        body = panel.body
        tk.Label(
            body,
            text=f"Presupuestos de {fechas.nombre_mes(self.mes)}",
            font=(FONT, 12, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(anchor=tk.W, pady=(0, 6))

        if not estados:
            tk.Label(
                body,
                text="Aún no hay presupuestos para este mes. Cree uno arriba, cópielo del mes anterior o use «Sugerir según últimos 3 meses».",
                font=(FONT, 10),
                bg=colors["bg_card"],
                fg=colors["text_secondary"],
                justify=tk.LEFT,
                wraplength=780,
            ).pack(anchor=tk.W, pady=(6, 8))
            return

        for est in estados:
            self._fila_presupuesto(body, est)

    def _fila_presupuesto(self, parent, est: dict) -> None:
        colors = self.app.COLORS
        config = self.app.config
        es_ingreso = est["tipo"] == "ingreso"
        fila = tk.Frame(parent, bg=colors["bg_card"])
        fila.pack(fill=tk.X, pady=6)

        # Cabecera: categoría + tipo
        top = tk.Frame(fila, bg=colors["bg_card"])
        top.pack(fill=tk.X)
        tk.Label(
            top,
            text=est["categoria"],
            font=(FONT, 11, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(side=tk.LEFT)
        badge_bg = colors["primary_soft"] if es_ingreso else colors["bg_hover"]
        badge_fg = colors["primary"] if es_ingreso else colors["text_secondary"]
        tk.Label(
            top,
            text=" Meta" if es_ingreso else " Límite",
            font=(FONT, 8, "bold"),
            bg=badge_bg,
            fg=badge_fg,
            padx=6,
            pady=1,
        ).pack(side=tk.LEFT, padx=(8, 0))

        round_button(fila, "Eliminar", colors, lambda e=est: self._eliminar(e), kind="ghost", height=28, font_size=8, bold=False, padx=8).pack(
            side=tk.RIGHT
        )
        round_button(fila, "Editar", colors, lambda e=est: self._editar(e), kind="secondary", height=28, font_size=8, bold=False, padx=10).pack(
            side=tk.RIGHT, padx=(0, 4)
        )

        # Barra de progreso
        if est["excedido"]:
            color_key = "danger"
            texto_estado = f"Excedido por {money(config, -est['restante'])}"
            fg = colors["danger"]
        elif est["cerca"]:
            color_key = "warning"
            texto_estado = f"Quedan {money(config, est['restante'])}"
            fg = colors["warning"]
        else:
            color_key = "success" if not es_ingreso else "primary"
            texto_estado = f"Quedan {money(config, est['restante'])}" if est["restante"] >= 0 else f"Superó la meta por {money(config, -est['restante'])}"
            fg = colors["text_secondary"]

        pb = ProgressBar(fila, colors, width=420, height=10)
        pb.pack(fill=tk.X, pady=(8, 4))

        def _set_bar(_e=None, bar=pb, pct=est["pct"], ck=color_key):
            bar.set(pct, ck)

        pb.bind("<Configure>", _set_bar)
        _set_bar()

        detalle = tk.Frame(fila, bg=colors["bg_card"])
        detalle.pack(fill=tk.X)
        etiqueta = "Recaudado" if es_ingreso else "Gastado"
        tk.Label(
            detalle,
            text=f"{etiqueta} {money(config, est['real'])} de {money(config, est['presupuesto'])}  ·  {est['pct']:.0f}%",
            font=(FONT, 9),
            bg=colors["bg_card"],
            fg=colors["text_secondary"],
        ).pack(side=tk.LEFT)
        tk.Label(
            detalle, text=texto_estado, font=(FONT, 9, "bold"), bg=colors["bg_card"], fg=fg
        ).pack(side=tk.RIGHT)

    # ------------------------------------------------------------------
    def _guardar(self) -> None:
        try:
            tipo = self.tipo_var.get()
            categoria = (self.cat_combo.get() or "").strip() or "Otros"
            monto_txt = self.monto_entry.get().strip()
            if not monto_txt:
                raise ValueError("Escriba el monto del presupuesto")
            monto = texto_a_valor(monto_txt)
            models.guardar_presupuesto(self.mes, tipo, categoria, monto)
            self.monto_entry.delete(0, tk.END)
            self._redibujar()
            self._toast(f"Presupuesto de {categoria} guardado para {fechas.nombre_mes(self.mes)}")
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _editar(self, est: dict) -> None:
        colors = self.app.COLORS
        dlg = dialogs.FormDialog(
            self.app.root,
            colors,
            "Editar presupuesto",
            480,
            430,
            subtitle=f"Mes: {fechas.nombre_mes(self.mes)} · Deje el monto en cero o vacío no se permite.",
        )
        tipo_cb = dlg.add_combo("Tipo", ["egreso", "ingreso"], est["tipo"], readonly=True)
        cats_eg = models.nombres_categorias("egreso") or ["Otros"]
        cats_in = models.nombres_categorias("ingreso") or ["Otros"]
        cat_cb = dlg.add_combo("Categoría", cats_eg if est["tipo"] == "egreso" else cats_in, est["categoria"])
        monto_e = dlg.add_entry("Monto", centavos_a_texto(int(est["presupuesto"]), int(self.app.config.get("decimal_places", 2))))

        def _cambio_tipo(_e=None):
            cats = cats_eg if tipo_cb.get() == "egreso" else cats_in
            cat_cb.configure(values=cats)
            if cat_cb.get() not in cats:
                cat_cb.set(cats[0])

        tipo_cb.bind("<<ComboboxSelected>>", _cambio_tipo)

        def save():
            nuevo_tipo = tipo_cb.get().strip()
            nueva_cat = (cat_cb.get() or "").strip() or "Otros"
            monto = texto_a_valor(monto_e.get())
            if (nuevo_tipo, nueva_cat) != (est["tipo"], est["categoria"]):
                models.eliminar_presupuesto(int(est["id"]))
            models.guardar_presupuesto(self.mes, nuevo_tipo, nueva_cat, monto)
            self._redibujar()
            self._toast("Presupuesto actualizado")
            return True

        dlg.set_save(save)
        monto_e.focus_set()

    def _eliminar(self, est: dict) -> None:
        if not dialogs.confirm_delete(
            self.app.root,
            f"¿Eliminar el presupuesto de «{est['categoria']}» para {fechas.nombre_mes(self.mes)}?",
        ):
            return
        try:
            models.eliminar_presupuesto(int(est["id"]))
            self._redibujar()
            self._toast("Presupuesto eliminado", "info")
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _sugerir(self) -> None:
        try:
            sugerencias = models.sugerir_presupuestos(self.mes, "egreso", 3)
            if not sugerencias:
                self._toast("No hay gastos de los últimos 3 meses para calcular sugerencias", "warning")
                return
            total = sum(s["promedio"] for s in sugerencias)
            if not dialogs.ask_yes_no(
                self.app.root,
                "Sugerir presupuestos",
                f"Se crearán o actualizarán {len(sugerencias)} presupuesto(s) de gasto para {fechas.nombre_mes(self.mes)} "
                f"con el promedio mensual de los últimos 3 meses (total: {money(self.app.config, total)}).\n\n"
                "Los presupuestos existentes de esas categorías se actualizarán. ¿Continuar?",
            ):
                return
            n = 0
            for s in sugerencias:
                models.guardar_presupuesto(self.mes, "egreso", s["categoria"], s["promedio"] / 100.0)
                n += 1
            self._redibujar()
            self._toast(f"{n} presupuesto(s) sugerido(s) aplicado(s)")
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _copiar_anterior(self) -> None:
        desde = fechas.sumar_meses_texto(self.mes, -1)
        try:
            n = models.copiar_presupuestos(desde, self.mes)
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)
            return
        self._redibujar()
        if n:
            self._toast(f"{n} presupuesto(s) copiado(s) de {fechas.nombre_mes(desde)}")
        else:
            self._toast(f"No hay presupuestos nuevos que copiar de {fechas.nombre_mes(desde)}", "info")
