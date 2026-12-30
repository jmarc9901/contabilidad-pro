"""Nómina: empleados y pagos de salario vinculados a los egresos."""

from __future__ import annotations

import datetime as dt
import tkinter as tk
from tkinter import ttk

from .. import fechas, nomina, reports
from . import dialogs
from .widgets import (
    FONT,
    RoundedPanel,
    centavos_a_texto,
    make_entry,
    make_tree,
    money,
    round_button,
)


class NominaView:
    def __init__(self, app):
        self.app = app
        self.tree = None
        self.tree_pagos = None
        self.search = None
        self.filtro = None
        self.resumen_label = None

    # ------------------------------------------------------------------
    def render(self) -> None:
        app = self.app
        colors = app.COLORS
        work = app.work_area
        app.set_header(
            "Nómina",
            "Empleados y pagos de salario. Cada pago crea automáticamente un egreso en la categoría «Nómina»",
        )
        app.search_focus_widget = None

        panel = RoundedPanel(work, colors, radius=16, padding=12)
        panel.pack(fill=tk.BOTH, expand=True)
        box = panel.body

        # --- Búsqueda y filtro ---------------------------------------------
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
            bar, values=["Todos", "Solo activos"], state="readonly", width=14, font=(FONT, 10)
        )
        self.filtro.set("Todos")
        self.filtro.pack(side=tk.LEFT, padx=(10, 0), ipady=4)
        self.filtro.bind("<<ComboboxSelected>>", lambda _e: self.refresh())
        round_button(
            bar, "Actualizar", colors, self.refresh, kind="secondary", height=32, font_size=8, bold=False, padx=10
        ).pack(side=tk.RIGHT)

        # --- Botonera ---------------------------------------------------------
        bar2 = tk.Frame(box, bg=colors["bg_card"])
        bar2.pack(fill=tk.X, pady=(0, 6))
        round_button(
            bar2, "+ Nuevo empleado", colors, self._nuevo, kind="primary", height=34, font_size=9, padx=14
        ).pack(side=tk.LEFT, padx=(0, 6))
        round_button(
            bar2, "Editar", colors, self._editar, kind="secondary", height=34, font_size=9, bold=False, padx=12
        ).pack(side=tk.LEFT, padx=(0, 6))
        round_button(
            bar2, "Registrar pago", colors, self._pagar, kind="secondary", height=34, font_size=9, bold=False, padx=12
        ).pack(side=tk.LEFT, padx=(0, 6))
        round_button(
            bar2, "Eliminar empleado", colors, self._eliminar, kind="secondary", height=34, font_size=9, bold=False, padx=12
        ).pack(side=tk.LEFT, padx=(0, 6))
        round_button(
            bar2, "Exportar CSV", colors, self._exportar, kind="secondary", height=34, font_size=9, bold=False, padx=12
        ).pack(side=tk.LEFT, padx=(0, 6))
        self.resumen_label = tk.Label(
            bar2, text="", font=(FONT, 9, "bold"), bg=colors["bg_card"], fg=colors["text_secondary"]
        )
        self.resumen_label.pack(side=tk.RIGHT)

        # --- Empleados ---------------------------------------------------------
        tk.Label(
            box, text="Empleados", font=(FONT, 10, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]
        ).pack(anchor=tk.W, padx=12, pady=(2, 0))
        cols = ("ID", "Nombre", "Cargo", "Salario", "Estado", "Notas")
        self.tree = make_tree(
            box,
            cols,
            colors,
            col_widths={"ID": 45, "Nombre": 190, "Cargo": 150, "Salario": 110, "Estado": 85, "Notas": 260},
            height=8,
        )
        self.tree.bind("<Double-1>", lambda _e: self._editar())

        # --- Pagos -------------------------------------------------------------
        bar_p = tk.Frame(box, bg=colors["bg_card"])
        bar_p.pack(fill=tk.X, padx=12, pady=(6, 0))
        tk.Label(
            bar_p, text="Pagos de nómina", font=(FONT, 10, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]
        ).pack(side=tk.LEFT)
        round_button(
            bar_p, "Eliminar pago seleccionado", colors, self._eliminar_pago, kind="secondary", height=30, font_size=8, bold=False, padx=10
        ).pack(side=tk.RIGHT)

        cols_p = ("ID", "Fecha", "Empleado", "Concepto", "Monto", "Egreso", "Notas")
        self.tree_pagos = make_tree(
            box,
            cols_p,
            colors,
            col_widths={"ID": 45, "Fecha": 90, "Empleado": 170, "Concepto": 160, "Monto": 105, "Egreso": 75, "Notas": 200},
            height=8,
        )

        pend = app.consumir_busqueda("nomina")
        if pend and pend.get("q"):
            self.search.insert(0, pend["q"])
        self.refresh()

    # ------------------------------------------------------------------
    def _empleado_sel(self):
        sel = self.tree.selection() if self.tree is not None else ()
        if not sel:
            self.app.toast("Seleccione un empleado de la lista", "info")
            return None
        try:
            return int(sel[0])
        except ValueError:
            return None

    def _pago_sel(self):
        sel = self.tree_pagos.selection() if self.tree_pagos is not None else ()
        if not sel:
            self.app.toast("Seleccione un pago en la tabla «Pagos de nómina»", "info")
            return None
        try:
            return int(sel[0])
        except ValueError:
            return None

    def refresh(self) -> None:
        if self.tree is None:
            return
        config = self.app.config
        self.tree.delete(*self.tree.get_children())
        q = self.search.get().strip() if self.search is not None else ""
        solo_activos = self.filtro is not None and self.filtro.get() == "Solo activos"
        empleados = nomina.listar_empleados(q=q, solo_activos=solo_activos)
        for e in empleados:
            self.tree.insert(
                "",
                tk.END,
                iid=str(e["id"]),
                values=(
                    e["id"],
                    e["nombre"],
                    e["cargo"] or "",
                    money(config, int(e["salario"] or 0)),
                    "Activo" if int(e["activo"] or 0) else "Inactivo",
                    e["notas"] or "",
                ),
            )

        if self.tree_pagos is not None:
            self.tree_pagos.delete(*self.tree_pagos.get_children())
            for p in nomina.listar_pagos_nomina(q=q, limite=200):
                self.tree_pagos.insert(
                    "",
                    tk.END,
                    iid=str(p["id"]),
                    values=(
                        p["id"],
                        p["fecha"],
                        p["empleado_nombre"] or "—",
                        p["concepto"] or "",
                        money(config, int(p["monto"] or 0)),
                        "Sí" if p["egreso_id"] else "No",
                        p["notas"] or "",
                    ),
                )

        res = nomina.resumen_nomina()
        if self.resumen_label is not None:
            self.resumen_label.configure(
                text=(
                    f"Activos: {res['empleados_activos']}  ·  Nómina mensual: {money(config, res['nomina_mensual'])}  ·  "
                    f"Pagado este mes: {money(config, res['pagado_mes'])} ({res['pagos_mes']} pago(s))"
                )
            )

        pend = getattr(self.app, "pending_search", None)
        if pend and pend.get("nav") == "nomina" and pend.get("id") is not None:
            iid = str(pend["id"])
            if self.tree.exists(iid):
                self.tree.selection_set(iid)
                self.tree.focus(iid)
                self.tree.see(iid)
            self.app.pending_search = None

    # ------------------------------------------------------------------
    def _form(self, initial: dict | None = None, on_save=None) -> None:
        initial = initial or {}
        colors = self.app.COLORS
        editando = bool(initial)
        dlg = dialogs.FormDialog(
            self.app.root,
            colors,
            "Editar empleado" if editando else "Nuevo empleado",
            470,
            440,
            subtitle="El salario mensual se usa como monto sugerido al registrar un pago.",
        )
        nombre = dlg.add_entry("Nombre completo", initial.get("nombre", ""))
        cargo = dlg.add_entry("Cargo", initial.get("cargo", "") or "")
        salario = dlg.add_entry(
            "Salario mensual", centavos_a_texto(int(initial.get("salario", 0) or 0)) if editando else ""
        )
        notas = dlg.add_entry("Notas", initial.get("notas", "") or "")
        activo_var = dlg.add_check("Empleado activo", bool(initial.get("activo", 1))) if editando else None

        def save():
            data = {
                "nombre": nombre.get().strip(),
                "cargo": cargo.get().strip(),
                "salario": salario.get().strip() or "0",
                "notas": notas.get().strip(),
            }
            if editando and activo_var is not None:
                data["activo"] = bool(activo_var.get())
            if on_save:
                on_save(data)
            self.app.toast("Empleado actualizado" if editando else "Empleado creado")
            self.refresh()
            return True

        dlg.set_save(save)
        nombre.focus_set()
        dlg.bind("<Return>", lambda _e: dlg._on_save())

    def _nuevo(self) -> None:
        self._form(on_save=lambda data: nomina.crear_empleado(**data))

    def _editar(self) -> None:
        eid = self._empleado_sel()
        if eid is None:
            return
        row = nomina.get_empleado(eid)
        if not row:
            self.app.toast("El empleado ya no existe", "warning")
            self.refresh()
            return
        self._form(dict(row), on_save=lambda data: nomina.actualizar_empleado(eid, **data))

    def _pagar(self) -> None:
        eid = self._empleado_sel()
        if eid is None:
            return
        emp = nomina.get_empleado(eid)
        if not emp:
            self.app.toast("El empleado ya no existe", "warning")
            self.refresh()
            return
        colors = self.app.COLORS
        dlg = dialogs.FormDialog(
            self.app.root,
            colors,
            "Registrar pago de nómina",
            480,
            500,
            subtitle=f"{emp['nombre']} · {emp['cargo'] or 'Sin cargo'}. Se creará un egreso en la categoría «Nómina».",
        )
        fecha = dlg.add_date("Fecha del pago", dt.date.today().strftime("%Y-%m-%d"))
        monto = dlg.add_entry("Monto", centavos_a_texto(int(emp["salario"] or 0)) if int(emp["salario"] or 0) > 0 else "")
        concepto = dlg.add_entry("Concepto", "Salario")
        notas = dlg.add_entry("Notas", "")
        crear_var = dlg.add_check("Crear egreso en la categoría Nómina", True)

        def save():
            fecha_iso = fechas.parse_fecha(fecha.get())
            res = nomina.registrar_pago_nomina(
                eid,
                fecha_iso,
                monto.get().strip(),
                concepto.get().strip(),
                notas.get().strip(),
                crear_egreso=bool(crear_var.get()),
            )
            if res.get("egreso_id"):
                self.app.toast("Pago registrado y egreso creado en «Nómina»")
            else:
                self.app.toast("Pago registrado")
            self.refresh()
            return True

        dlg.set_save(save)
        monto.focus_set()
        dlg.bind("<Return>", lambda _e: dlg._on_save())

    def _eliminar(self) -> None:
        eid = self._empleado_sel()
        if eid is None:
            return
        row = nomina.get_empleado(eid)
        if not row:
            self.refresh()
            return
        if not dialogs.confirm_delete(self.app.root, f"¿Eliminar al empleado «{row['nombre']}»?"):
            return
        try:
            nomina.eliminar_empleado(eid)
            self.refresh()
            self.app.toast("Empleado eliminado", "info")
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _eliminar_pago(self) -> None:
        pid = self._pago_sel()
        if pid is None:
            return
        if not dialogs.confirm_delete(
            self.app.root,
            "¿Eliminar este pago de nómina?\n\nSi tiene un egreso vinculado también se eliminará (los reportes se actualizarán).",
        ):
            return
        try:
            borro = nomina.eliminar_pago_nomina(pid)
            self.refresh()
            self.app.toast("Pago y egreso eliminados" if borro else "Pago eliminado", "info")
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _exportar(self) -> None:
        try:
            emp_path = reports.exportar_csv_generico(
                "empleados.csv",
                ["ID", "Nombre", "Cargo", "Salario", "Activo", "Notas"],
                [
                    [
                        e["id"],
                        e["nombre"],
                        e["cargo"] or "",
                        f"{int(e['salario'] or 0) / 100:.2f}",
                        "Sí" if int(e["activo"] or 0) else "No",
                        e["notas"] or "",
                    ]
                    for e in nomina.listar_empleados()
                ],
            )
            pagos_path = reports.exportar_csv_generico(
                "nomina.csv",
                ["Fecha", "Empleado", "Concepto", "Monto", "Notas", "Egreso vinculado"],
                [
                    [
                        p["fecha"],
                        p["empleado_nombre"] or "",
                        p["concepto"] or "",
                        f"{int(p['monto'] or 0) / 100:.2f}",
                        p["notas"] or "",
                        p["egreso_id"] or "",
                    ]
                    for p in nomina.listar_pagos_nomina()
                ],
            )
            self.app.toast(f"Nómina exportada: {pagos_path.name} y {emp_path.name}", "success", duration=4200)
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)
