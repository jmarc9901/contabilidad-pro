"""Agenda de clientes y proveedores con saldos pendientes."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .. import models, reports
from . import dialogs
from .widgets import (
    FONT,
    RoundedPanel,
    make_entry,
    make_tree,
    money,
    round_button,
)


class ContactosView:
    def __init__(self, app):
        self.app = app
        self.tree = None
        self.search = None
        self.filtro = None
        self.resumen_label = None

    def render(self) -> None:
        app = self.app
        colors = app.COLORS
        work = app.work_area
        app.set_header("Contactos", "Clientes y proveedores, con lo que le deben y lo que usted debe")
        app.search_focus_widget = None

        panel = RoundedPanel(work, colors, radius=16, padding=12)
        panel.pack(fill=tk.BOTH, expand=True)
        box = panel.body

        bar = tk.Frame(box, bg=colors["bg_card"])
        bar.pack(fill=tk.X, pady=(2, 6))
        tk.Label(bar, text="Buscar", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        self.search = make_entry(bar, colors, width=26, font_size=10)
        self.search.pack(side=tk.LEFT, ipady=6)
        self.search.bind("<KeyRelease>", lambda _e: self.refresh())
        app.search_focus_widget = self.search
        self.filtro = ttk.Combobox(
            bar, values=["Todos", "cliente", "proveedor", "ambos"], state="readonly", width=12, font=(FONT, 10)
        )
        self.filtro.set("Todos")
        self.filtro.pack(side=tk.LEFT, padx=(10, 0), ipady=4)
        self.filtro.bind("<<ComboboxSelected>>", lambda _e: self.refresh())
        round_button(bar, "Actualizar", colors, self.refresh, kind="secondary", height=32, font_size=8, bold=False, padx=10).pack(
            side=tk.RIGHT
        )

        bar2 = tk.Frame(box, bg=colors["bg_card"])
        bar2.pack(fill=tk.X, pady=(0, 6))
        round_button(bar2, "+ Nuevo contacto", colors, self._nuevo, kind="primary", height=34, font_size=9, padx=14).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(bar2, "Editar", colors, self._editar, kind="secondary", height=34, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(bar2, "Eliminar", colors, self._eliminar, kind="secondary", height=34, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(bar2, "Exportar CSV", colors, self._exportar, kind="secondary", height=34, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        self.resumen_label = tk.Label(
            bar2, text="", font=(FONT, 9, "bold"), bg=colors["bg_card"], fg=colors["text_secondary"]
        )
        self.resumen_label.pack(side=tk.RIGHT)

        cols = ("ID", "Nombre", "Tipo", "Teléfono", "Correo", "Por cobrar", "Por pagar", "Notas")
        self.tree = make_tree(
            box,
            cols,
            colors,
            col_widths={
                "ID": 45,
                "Nombre": 180,
                "Tipo": 80,
                "Teléfono": 105,
                "Correo": 170,
                "Por cobrar": 105,
                "Por pagar": 105,
                "Notas": 170,
            },
            height=14,
        )
        self.tree.bind("<Double-1>", lambda _e: self._editar())

        pend = app.consumir_busqueda("contactos")
        if pend and pend.get("q"):
            self.search.insert(0, pend["q"])
        self.refresh()

    # ------------------------------------------------------------------
    def refresh(self) -> None:
        if self.tree is None:
            return
        config = self.app.config
        colors = self.app.COLORS
        self.tree.delete(*self.tree.get_children())
        tipo = self.filtro.get() if self.filtro is not None else "Todos"
        tipo_arg = None if tipo == "Todos" else tipo
        q = self.search.get().strip() if self.search is not None else ""
        rows = models.listar_contactos_con_saldo(q=q, tipo=tipo_arg)
        tot_cxc = 0
        tot_cxp = 0
        for r in rows:
            cxc = int(r.get("por_cobrar", 0) or 0)
            cxp = int(r.get("por_pagar", 0) or 0)
            tot_cxc += cxc
            tot_cxp += cxp
            self.tree.insert(
                "",
                tk.END,
                iid=str(r["id"]),
                values=(
                    r["id"],
                    r["nombre"],
                    r["tipo"],
                    r.get("telefono") or "",
                    r.get("email") or "",
                    money(config, cxc) if cxc else "—",
                    money(config, cxp) if cxp else "—",
                    r.get("notas") or "",
                ),
            )
        if self.resumen_label is not None:
            self.resumen_label.configure(
                text=f"{len(rows)} contacto(s)  ·  Le deben: {money(config, tot_cxc)}  ·  Usted debe: {money(config, tot_cxp)}"
            )

        pend = getattr(self.app, "pending_search", None)
        if pend and pend.get("nav") == "contactos" and pend.get("id") is not None:
            iid = str(pend["id"])
            if self.tree.exists(iid):
                self.tree.selection_set(iid)
                self.tree.focus(iid)
                self.tree.see(iid)
            self.app.pending_search = None

    def _selected_id(self):
        sel = self.tree.selection() if self.tree is not None else ()
        if not sel:
            self.app.toast("Seleccione un contacto de la lista", "info")
            return None
        try:
            return int(sel[0])
        except ValueError:
            return None

    def _form(self, initial=None, on_save=None) -> None:
        initial = initial or {}
        colors = self.app.COLORS
        titulo = "Editar contacto" if initial else "Nuevo contacto"
        dlg = dialogs.FormDialog(
            self.app.root,
            colors,
            titulo,
            480,
            500,
            subtitle="El contacto quedará disponible al registrar movimientos, cuentas por cobrar/pagar y recibos.",
        )
        nombre = dlg.add_entry("Nombre", initial.get("nombre", ""))
        tipo = dlg.add_combo("Tipo", ["cliente", "proveedor", "ambos"], initial.get("tipo", "cliente"), readonly=True)
        tel = dlg.add_entry("Teléfono", initial.get("telefono", "") or "")
        email = dlg.add_entry("Correo electrónico", initial.get("email", "") or "")
        notas = dlg.add_entry("Notas", initial.get("notas", "") or "")

        def save():
            data = {
                "nombre": nombre.get().strip(),
                "tipo": tipo.get().strip() or "cliente",
                "telefono": tel.get().strip(),
                "email": email.get().strip(),
                "notas": notas.get().strip(),
            }
            if not data["nombre"]:
                raise ValueError("El nombre es obligatorio")
            if on_save:
                on_save(data)
            self.app.toast("Contacto actualizado" if initial else "Contacto creado")
            self.refresh()
            return True

        dlg.set_save(save)
        nombre.focus_set()
        dlg.bind("<Return>", lambda _e: dlg._on_save())

    def _nuevo(self) -> None:
        self._form(on_save=lambda data: models.crear_contacto(**data))

    def _editar(self) -> None:
        rid = self._selected_id()
        if rid is None:
            return
        try:
            row = models.get_contacto(rid)
            if not row:
                self.app.toast("El contacto ya no existe", "warning")
                self.refresh()
                return

            def on_save(data):
                models.actualizar_contacto(rid, **data)

            self._form(dict(row), on_save)
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _eliminar(self) -> None:
        rid = self._selected_id()
        if rid is None:
            return
        if not dialogs.confirm_delete(
            self.app.root,
            "¿Eliminar este contacto?\n\nSus movimientos y cuentas se conservarán, pero quedarán sin contacto asociado.",
        ):
            return
        try:
            models.eliminar_contacto(rid)
            self.refresh()
            self.app.toast("Contacto eliminado", "info")
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _exportar(self) -> None:
        try:
            q = self.search.get().strip() if self.search is not None else ""
            path = reports.exportar_csv_tabla("contactos", q=q)
            self.app.toast(f"Contactos exportados a {path}", "success", duration=4200)
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)
