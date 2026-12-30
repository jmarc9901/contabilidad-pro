"""Cartera de inversiones y cripto: cuánto tengo, cuánto puse y cuánto gané."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .. import models
from . import dialogs
from .widgets import (
    FONT,
    RoundedPanel,
    kpi_card,
    make_tree,
    money,
    round_button,
    texto_a_valor,
)

TIPOS = [("cripto", "Cripto"), ("accion", "Acción"), ("fondo", "Fondo"), ("inmueble", "Inmueble"), ("otro", "Otro")]
TIPO_LABEL = dict(TIPOS)
LABEL_TIPO = {v: k for k, v in TIPOS}


def _fmt_cantidad(valor) -> str:
    if valor is None or valor == "":
        return ""
    texto = f"{float(valor):,.8f}".rstrip("0").rstrip(".")
    return texto or "0"


def _fmt_precio(valor) -> str:
    if valor is None or valor == "":
        return ""
    return f"{float(valor):.8f}".rstrip("0").rstrip(".") or "0"


def _numero(texto: str):
    if not (texto or "").strip():
        return 0.0
    return texto_a_valor(texto)


class CarteraView:
    def __init__(self, app):
        self.app = app
        self.tree = None
        self.cards_frame = None

    def render(self) -> None:
        app = self.app
        colors = app.COLORS
        work = app.work_area
        kind = app.kind
        app.set_header(
            kind["terms"].get("cartera", "Cartera"),
            "Cuánto tiene, cuánto puso y cuánto ganó. Actualice los precios a mano cuando cambien.",
        )
        app.search_focus_widget = None

        self.cards_frame = tk.Frame(work, bg=colors["bg_main"])
        self.cards_frame.pack(fill=tk.X, pady=(0, 12))

        panel = RoundedPanel(work, colors, radius=16, padding=12)
        panel.pack(fill=tk.BOTH, expand=True)
        box = panel.body

        bar = tk.Frame(box, bg=colors["bg_card"])
        bar.pack(fill=tk.X, pady=(2, 6))
        round_button(bar, "+ Nuevo activo", colors, self._nuevo, kind="primary", height=34, font_size=9, padx=14).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(bar, "Actualizar precio", colors, self._actualizar_precio, kind="secondary", height=34, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(bar, "Historial", colors, self._historial, kind="secondary", height=34, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(bar, "Editar", colors, self._editar, kind="secondary", height=34, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(bar, "Eliminar", colors, self._eliminar, kind="secondary", height=34, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(bar, "Actualizar", colors, lambda: app.show_cartera(), kind="ghost", height=34, font_size=9, bold=False, padx=10).pack(
            side=tk.RIGHT
        )

        cols = (
            "ID",
            "Nombre",
            "Símbolo",
            "Tipo",
            "Cantidad",
            "Precio compra",
            "Precio actual",
            "Valor actual",
            "Ganancia",
            "%",
            "Peso",
            "Notas",
        )
        self.tree = make_tree(
            box,
            cols,
            colors,
            col_widths={
                "ID": 40,
                "Nombre": 150,
                "Símbolo": 65,
                "Tipo": 75,
                "Cantidad": 95,
                "Precio compra": 105,
                "Precio actual": 105,
                "Valor actual": 110,
                "Ganancia": 110,
                "%": 70,
                "Peso": 60,
                "Notas": 150,
            },
            height=13,
        )
        self.tree.tag_configure("gana", foreground=colors["success"])
        self.tree.tag_configure("pierde", foreground=colors["danger"])
        self.tree.bind("<Double-1>", lambda _e: self._editar())

        self._vacio_label = tk.Label(
            box,
            text="",
            bg=colors["bg_card"],
            fg=colors["text_secondary"],
            font=(FONT, 10),
        )
        self._vacio_label.pack(pady=(4, 8))

        self.refresh()

    # ------------------------------------------------------------------
    def refresh(self) -> None:
        if self.tree is None:
            return
        app = self.app
        colors = app.COLORS
        config = app.config
        activos = models.listar_activos()
        res = models.resumen_cartera(activos)

        # KPIs
        if self.cards_frame is not None:
            for w in self.cards_frame.winfo_children():
                w.destroy()
            ganancia = res["ganancia"]
            metricas = [
                (
                    "Valor actual",
                    money(config, int(round(res["valor"] * 100))),
                    "Dinero que valen hoy sus activos",
                    "primary",
                    f"{len(activos)} activo(s) en cartera",
                    "text_secondary",
                ),
                (
                    "Invertido",
                    money(config, int(round(res["invertido"] * 100))),
                    "Dinero que puso al comprar",
                    "warning",
                    "Precio de compra × cantidad",
                    "text_secondary",
                ),
                (
                    "Ganancia / Pérdida",
                    money(config, int(round(ganancia * 100))),
                    "Lo que ganó o perdió hasta hoy",
                    "success" if ganancia >= 0 else "danger",
                    f"{res['ganancia_pct']:+.2f}% sobre lo invertido",
                    "success" if ganancia >= 0 else "danger",
                ),
            ]
            for i, (titulo, valor, ayuda, ck, sub, subck) in enumerate(metricas):
                card = kpi_card(
                    self.cards_frame,
                    colors,
                    titulo,
                    valor,
                    ayuda,
                    ck,
                    sub=sub,
                    sub_color_key=subck,
                    wraplength=230,
                    valor_size=18,
                )
                card.pack(
                    side=tk.LEFT,
                    fill=tk.BOTH,
                    expand=True,
                    padx=(0 if i == 0 else 6, 0 if i == len(metricas) - 1 else 6),
                )

        # Tabla
        self.tree.delete(*self.tree.get_children())
        filas = models.resumen_por_activo(activos)
        for r in filas:
            gan = float(r["ganancia"])
            tag = "gana" if gan >= 0 else "pierde"
            self.tree.insert(
                "",
                tk.END,
                iid=str(r["id"]),
                values=(
                    r["id"],
                    r["nombre"],
                    r["simbolo"] or "",
                    TIPO_LABEL.get(r["tipo"], r["tipo"]),
                    _fmt_cantidad(r["cantidad"]),
                    money(config, int(round(float(r["precio_compra"] or 0) * 100))),
                    money(config, int(round(float(r["precio_actual"] or 0) * 100))),
                    money(config, int(round(float(r["valor"]) * 100))),
                    money(config, int(round(gan * 100))),
                    f"{float(r['ganancia_pct']):+.2f}%",
                    f"{float(r['peso_pct']):.1f}%",
                    r.get("notas") or "",
                ),
                tags=(tag,),
            )
        if self._vacio_label is not None:
            self._vacio_label.configure(
                text="" if filas else "Aún no tiene activos. Pulse «+ Nuevo activo» para agregar uno y ver su ganancia aquí."
            )

        pend = getattr(app, "pending_search", None)
        if pend and pend.get("nav") == "cartera" and pend.get("id") is not None:
            iid = str(pend["id"])
            if self.tree.exists(iid):
                self.tree.selection_set(iid)
                self.tree.focus(iid)
                self.tree.see(iid)
            app.pending_search = None

    def _selected_id(self):
        sel = self.tree.selection() if self.tree is not None else ()
        if not sel:
            self.app.toast("Seleccione un activo de la lista", "info")
            return None
        try:
            return int(sel[0])
        except ValueError:
            return None

    # ------------------------------------------------------------------
    def _form(self, initial=None, on_save=None) -> None:
        inicial = initial or {}
        colors = self.app.COLORS
        dlg = dialogs.FormDialog(
            self.app.root,
            colors,
            "Editar activo" if inicial else "Nuevo activo",
            500,
            640,
            subtitle="Los precios se escriben a mano (la aplicación es 100% offline). La cantidad admite decimales, p. ej. 0,005.",
        )
        nombre = dlg.add_entry("Nombre (ej. Bitcoin, Apple, Local)", inicial.get("nombre", ""))
        simbolo = dlg.add_entry("Símbolo (ej. BTC, AAPL)", inicial.get("simbolo", "") or "")
        tipo = dlg.add_combo(
            "Tipo",
            [label for _, label in TIPOS],
            TIPO_LABEL.get(inicial.get("tipo", "cripto"), "Cripto"),
            readonly=True,
        )
        cantidad = dlg.add_entry("Cantidad", _fmt_cantidad(inicial.get("cantidad")))
        precio_c = dlg.add_entry("Precio de compra por unidad", _fmt_precio(inicial.get("precio_compra")))
        precio_a = dlg.add_entry(
            "Precio actual por unidad (vacío = igual al de compra)",
            _fmt_precio(inicial.get("precio_actual")),
        )
        notas = dlg.add_entry("Notas (opcional)", inicial.get("notas", "") or "")

        def save() -> None:
            datos = {
                "nombre": nombre.get().strip(),
                "simbolo": simbolo.get().strip(),
                "tipo": LABEL_TIPO.get(tipo.get().strip(), "otro"),
                "cantidad": _numero(cantidad.get()),
                "precio_compra": _numero(precio_c.get()),
                "precio_actual": _numero(precio_a.get()) if precio_a.get().strip() else _numero(precio_c.get()),
                "notas": notas.get().strip(),
            }
            if on_save:
                on_save(datos)
            self.app.toast("Activo actualizado" if inicial else "Activo agregado a la cartera")
            self.app.show_cartera()
            return True

        dlg.set_save(save)
        nombre.focus_set()

    def _nuevo(self) -> None:
        try:
            self._form(on_save=lambda datos: models.crear_activo(**datos))
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _editar(self) -> None:
        rid = self._selected_id()
        if rid is None:
            return
        try:
            row = models.get_activo(rid)
            if not row:
                self.app.toast("El activo ya no existe", "warning")
                self.refresh()
                return
            self._form(dict(row), on_save=lambda datos: models.actualizar_activo(rid, **datos))
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _eliminar(self) -> None:
        rid = self._selected_id()
        if rid is None:
            return
        if not dialogs.confirm_delete(self.app.root, "¿Eliminar este activo de la cartera?\n\nSe borrará también su historial de precios."):
            return
        try:
            models.eliminar_activo(rid)
            self.app.toast("Activo eliminado", "info")
            self.app.show_cartera()
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _actualizar_precio(self) -> None:
        rid = self._selected_id()
        if rid is None:
            return
        colors = self.app.COLORS
        try:
            row = models.get_activo(rid)
            if not row:
                return
            dlg = dialogs.FormDialog(
                self.app.root,
                colors,
                "Actualizar precio actual",
                460,
                310,
                subtitle=f"Activo: {row['nombre']} {('(' + row['simbolo'] + ')') if row['simbolo'] else ''}. El precio anterior se conserva en el historial.",
            )
            entry = dlg.add_entry("Nuevo precio por unidad", _fmt_precio(row["precio_actual"]))

            def save():
                precio = _numero(entry.get())
                if precio <= 0:
                    raise ValueError("El precio actual debe ser mayor que cero")
                models.actualizar_precio_activo(rid, precio)
                self.app.toast(f"Precio de {row['nombre']} actualizado")
                self.app.show_cartera()
                return True

            dlg.set_save(save)
            entry.focus_set()
            entry.select_range(0, tk.END)
            dlg.bind("<Return>", lambda _e: dlg._on_save())
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _historial(self) -> None:
        rid = self._selected_id()
        if rid is None:
            return
        app = self.app
        colors = app.COLORS
        config = app.config
        try:
            row = models.get_activo(rid)
            if not row:
                return
            registros = models.historial_activo(rid, 60)
        except Exception as exc:
            dialogs.show_error(app.root, exc)
            return

        top = tk.Toplevel(app.root)
        top.title(f"Historial de precios — {row['nombre']}")
        top.configure(bg=colors["bg_card"])
        top.transient(app.root)
        tk.Label(
            top,
            text=f"Historial de precios · {row['nombre']}",
            font=(FONT, 14, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(anchor=tk.W, padx=20, pady=(16, 2))
        tk.Label(
            top,
            text="Cada cambio de precio queda registrado con su fecha para que vea su evolución.",
            font=(FONT, 9),
            bg=colors["bg_card"],
            fg=colors["text_secondary"],
            justify=tk.LEFT,
            wraplength=460,
        ).pack(anchor=tk.W, padx=20, pady=(0, 8))

        # El pie se empaqueta antes que la tabla (side=BOTTOM) para que los
        # botones siempre queden visibles, aunque haya muchos registros.
        pie = tk.Frame(top, bg=colors["bg_card"])
        pie.pack(side=tk.BOTTOM, fill=tk.X, padx=20, pady=(8, 16))
        round_button(pie, "Cerrar", colors, top.destroy, kind="secondary", height=36, font_size=9, bold=False, padx=16).pack(
            side=tk.RIGHT
        )
        round_button(
            pie,
            "Actualizar precio…",
            colors,
            lambda: (top.destroy(), self._actualizar_precio()),
            kind="primary",
            height=36,
            font_size=9,
            padx=14,
        ).pack(side=tk.RIGHT, padx=(0, 8))

        if not registros:
            tk.Label(
                top,
                text="Todavía no hay precios registrados para este activo.",
                font=(FONT, 10),
                bg=colors["bg_card"],
                fg=colors["text_secondary"],
            ).pack(anchor=tk.W, padx=20, pady=12)
        else:
            tree = make_tree(
                top,
                ("Fecha", "Precio registrado", "Registrado en"),
                colors,
                col_widths={"Fecha": 100, "Precio registrado": 140, "Registrado en": 150},
                height=10,
            )
            for r in registros:
                try:
                    precio_txt = money(config, int(round(float(r["precio"]) * 100)))
                except (TypeError, ValueError):
                    precio_txt = str(r["precio"])
                tree.insert("", tk.END, values=(r["fecha"], precio_txt, str(r["created_at"] or "")[:19].replace("T", " ")))

        top.update_idletasks()
        alto = max(420, min(top.winfo_reqheight() + 4, top.winfo_screenheight() - 90))
        dialogs.center_on_parent(top, app.root, 520, alto)
        top.bind("<Escape>", lambda _e: top.destroy())
        try:
            top.grab_set()
        except tk.TclError:
            pass
