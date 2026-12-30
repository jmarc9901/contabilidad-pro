"""Inventario: productos, stock, entradas, salidas y ajustes."""

from __future__ import annotations

import datetime as dt
import tkinter as tk
from tkinter import ttk

from .. import fechas, inventario, reports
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

_TIPO_MOV_LABEL = inventario.TIPOS_MOVIMIENTO


class InventarioView:
    def __init__(self, app):
        self.app = app
        self.tree = None
        self.tree_movs = None
        self.search = None
        self.filtro = None
        self.resumen_label = None

    # ------------------------------------------------------------------
    def render(self) -> None:
        app = self.app
        colors = app.COLORS
        work = app.work_area
        app.set_header(
            "Inventario",
            "Productos, existencias y movimientos. Las facturas con productos descuentan el stock automáticamente",
        )
        app.search_focus_widget = None

        panel = RoundedPanel(work, colors, radius=16, padding=12)
        panel.pack(fill=tk.BOTH, expand=True)
        box = panel.body

        # --- Barra de búsqueda y filtro ------------------------------------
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
            bar, values=["Todos", "Solo bajo stock"], state="readonly", width=16, font=(FONT, 10)
        )
        self.filtro.set("Todos")
        self.filtro.pack(side=tk.LEFT, padx=(10, 0), ipady=4)
        self.filtro.bind("<<ComboboxSelected>>", lambda _e: self.refresh())
        round_button(
            bar, "Actualizar", colors, self.refresh, kind="secondary", height=32, font_size=8, bold=False, padx=10
        ).pack(side=tk.RIGHT)

        # --- Botonera --------------------------------------------------------
        bar2 = tk.Frame(box, bg=colors["bg_card"])
        bar2.pack(fill=tk.X, pady=(0, 6))
        round_button(
            bar2, "+ Nuevo producto", colors, self._nuevo, kind="primary", height=34, font_size=9, padx=14
        ).pack(side=tk.LEFT, padx=(0, 6))
        round_button(
            bar2, "Editar", colors, self._editar, kind="secondary", height=34, font_size=9, bold=False, padx=12
        ).pack(side=tk.LEFT, padx=(0, 6))
        round_button(
            bar2, "Entrada", colors, lambda: self._movimiento("entrada"), kind="secondary", height=34, font_size=9, bold=False, padx=12
        ).pack(side=tk.LEFT, padx=(0, 6))
        round_button(
            bar2, "Salida", colors, lambda: self._movimiento("salida"), kind="secondary", height=34, font_size=9, bold=False, padx=12
        ).pack(side=tk.LEFT, padx=(0, 6))
        round_button(
            bar2, "Ajuste", colors, lambda: self._movimiento("ajuste"), kind="secondary", height=34, font_size=9, bold=False, padx=12
        ).pack(side=tk.LEFT, padx=(0, 6))
        round_button(
            bar2, "Eliminar", colors, self._eliminar, kind="secondary", height=34, font_size=9, bold=False, padx=12
        ).pack(side=tk.LEFT, padx=(0, 6))
        round_button(
            bar2, "Exportar CSV", colors, self._exportar, kind="secondary", height=34, font_size=9, bold=False, padx=12
        ).pack(side=tk.LEFT, padx=(0, 6))
        self.resumen_label = tk.Label(
            bar2, text="", font=(FONT, 9, "bold"), bg=colors["bg_card"], fg=colors["text_secondary"]
        )
        self.resumen_label.pack(side=tk.RIGHT)

        # --- Tabla de productos ------------------------------------------------
        cols = ("ID", "Producto", "Categoría", "Stock", "Mínimo", "Costo", "Venta", "Valor venta", "Estado", "Notas")
        self.tree = make_tree(
            box,
            cols,
            colors,
            col_widths={
                "ID": 40,
                "Producto": 170,
                "Categoría": 105,
                "Stock": 55,
                "Mínimo": 55,
                "Costo": 90,
                "Venta": 90,
                "Valor venta": 100,
                "Estado": 80,
                "Notas": 150,
            },
            height=10,
        )
        self.tree.bind("<Double-1>", lambda _e: self._editar())

        tk.Label(
            box,
            text="Movimientos recientes",
            font=(FONT, 10, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(anchor=tk.W, padx=12, pady=(4, 2))

        cols_m = ("Fecha", "Producto", "Tipo", "Cantidad", "Motivo", "Notas")
        self.tree_movs = make_tree(
            box,
            cols_m,
            colors,
            col_widths={"Fecha": 90, "Producto": 170, "Tipo": 80, "Cantidad": 70, "Motivo": 210, "Notas": 200},
            height=7,
        )

        pend = app.consumir_busqueda("inventario")
        if pend and pend.get("q"):
            self.search.insert(0, pend["q"])
        self.refresh()

    # ------------------------------------------------------------------
    def _seleccionado(self):
        sel = self.tree.selection() if self.tree is not None else ()
        if not sel:
            self.app.toast("Seleccione un producto de la lista", "info")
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
        solo_bajo = self.filtro is not None and self.filtro.get() == "Solo bajo stock"
        productos = inventario.listar_productos(q=q, solo_bajo_stock=solo_bajo)
        for p in productos:
            estado = "Bajo stock" if p["bajo_stock"] else "OK"
            self.tree.insert(
                "",
                tk.END,
                iid=str(p["id"]),
                values=(
                    p["id"],
                    p["nombre"],
                    p["categoria"] or "",
                    p["stock"],
                    p["stock_minimo"],
                    money(config, p["precio_costo"]),
                    money(config, p["precio_venta"]),
                    money(config, p["valor_venta"]),
                    estado,
                    p["notas"] or "",
                ),
            )
        res = inventario.resumen_inventario()
        if self.resumen_label is not None:
            self.resumen_label.configure(
                text=(
                    f"{res['productos']} producto(s)  ·  {res['unidades']} unidad(es)  ·  "
                    f"Valor a venta: {money(config, res['valor_venta'])}  ·  Bajo stock: {res['bajo_stock']}"
                )
            )

        if self.tree_movs is not None:
            self.tree_movs.delete(*self.tree_movs.get_children())
            for m in inventario.listar_movimientos(limite=200):
                tipo = m["tipo"] or ""
                cant = int(m["cantidad"] or 0)
                if tipo == "ajuste":
                    cant_txt = f"{cant:+d}"
                else:
                    cant_txt = f"{'+' if tipo == 'entrada' else '−'}{abs(cant)}"
                self.tree_movs.insert(
                    "",
                    tk.END,
                    iid=str(m["id"]),
                    values=(
                        m["fecha"],
                        m["producto_nombre"] or "—",
                        _TIPO_MOV_LABEL.get(tipo, tipo),
                        cant_txt,
                        m["motivo"] or "",
                        m["notas"] or "",
                    ),
                )

        pend = getattr(self.app, "pending_search", None)
        if pend and pend.get("nav") == "inventario" and pend.get("id") is not None:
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
            "Editar producto" if editando else "Nuevo producto",
            500,
            480,
            subtitle=(
                "El stock solo cambia con entradas, salidas, ajustes o facturas."
                if editando
                else "Si indica stock inicial se registrará una entrada «Stock inicial»."
            ),
        )
        nombre = dlg.add_entry("Nombre del producto", initial.get("nombre", ""))
        categoria = dlg.add_entry("Categoría", initial.get("categoria", "") or "")
        costo = dlg.add_entry(
            "Precio de costo", centavos_a_texto(int(initial.get("precio_costo", 0) or 0)) if editando else ""
        )
        venta = dlg.add_entry(
            "Precio de venta", centavos_a_texto(int(initial.get("precio_venta", 0) or 0)) if editando else ""
        )
        stock_inicial = None
        if not editando:
            stock_inicial = dlg.add_entry("Stock inicial (unidades)", "0")
        minimo = dlg.add_entry(
            "Stock mínimo (avisa cuando el stock llegue a este nivel)",
            str(int(initial.get("stock_minimo", 0) or 0)) if editando else "0",
        )
        notas = dlg.add_entry("Notas", initial.get("notas", "") or "")

        def save():
            data = {
                "nombre": nombre.get().strip(),
                "categoria": categoria.get().strip(),
                "precio_costo": costo.get().strip() or "0",
                "precio_venta": venta.get().strip() or "0",
                "stock_minimo": minimo.get().strip() or "0",
                "notas": notas.get().strip(),
            }
            if not editando:
                data["stock_inicial"] = (stock_inicial.get().strip() if stock_inicial is not None else "0") or "0"
            if on_save:
                on_save(data)
            self.app.toast("Producto actualizado" if editando else "Producto creado")
            self.refresh()
            return True

        dlg.set_save(save)
        nombre.focus_set()
        dlg.bind("<Return>", lambda _e: dlg._on_save())

    def _nuevo(self) -> None:
        self._form(on_save=lambda data: inventario.crear_producto(**data))

    def _editar(self) -> None:
        pid = self._seleccionado()
        if pid is None:
            return
        row = inventario.get_producto(pid)
        if not row:
            self.app.toast("El producto ya no existe", "warning")
            self.refresh()
            return
        self._form(dict(row), on_save=lambda data: inventario.actualizar_producto(pid, **data))

    def _movimiento(self, tipo: str) -> None:
        pid = self._seleccionado()
        if pid is None:
            return
        row = inventario.get_producto(pid)
        if not row:
            self.app.toast("El producto ya no existe", "warning")
            self.refresh()
            return
        colors = self.app.COLORS
        if tipo == "entrada":
            titulo, ayuda = "Registrar entrada", "Unidades que ingresan al inventario."
        elif tipo == "salida":
            titulo, ayuda = "Registrar salida", "Unidades que salen del inventario (venta, consumo, pérdida…)."
        else:
            titulo, ayuda = (
                "Ajustar stock",
                "Escriba la diferencia: positivo suma unidades y negativo las resta (ej. -2).",
            )
        dlg = dialogs.FormDialog(
            self.app.root,
            colors,
            titulo,
            470,
            420,
            subtitle=f"{row['nombre']} · Stock actual: {row['stock']} unidad(es). {ayuda}",
        )
        cantidad = dlg.add_entry("Cantidad", "")
        fecha = dlg.add_date("Fecha", dt.date.today().strftime("%Y-%m-%d"))
        motivo = dlg.add_entry("Motivo", "")
        notas = dlg.add_entry("Notas", "")

        def save():
            fecha_iso = fechas.parse_fecha(fecha.get())
            inventario.registrar_movimiento(
                pid,
                tipo,
                cantidad.get().strip(),
                fecha_iso,
                motivo=motivo.get().strip(),
                notas=notas.get().strip(),
            )
            self.app.toast("Movimiento registrado y stock actualizado")
            self.refresh()
            return True

        dlg.set_save(save)
        cantidad.focus_set()
        dlg.bind("<Return>", lambda _e: dlg._on_save())

    def _eliminar(self) -> None:
        pid = self._seleccionado()
        if pid is None:
            return
        row = inventario.get_producto(pid)
        if not row:
            self.refresh()
            return
        if not dialogs.confirm_delete(self.app.root, f"¿Eliminar el producto «{row['nombre']}»?"):
            return
        try:
            inventario.eliminar_producto(pid)
        except ValueError as exc:
            if not dialogs.ask_yes_no(
                self.app.root,
                "Eliminar producto",
                f"{exc}\n\n¿Eliminar el producto y todo su historial de inventario?",
            ):
                return
            try:
                inventario.eliminar_producto(pid, forzar=True)
            except Exception as exc2:
                dialogs.show_error(self.app.root, exc2)
                return
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)
            return
        self.refresh()
        self.app.toast("Producto eliminado", "info")

    def _exportar(self) -> None:
        try:
            filas = []
            for p in inventario.listar_productos():
                filas.append(
                    [
                        p["nombre"],
                        p["categoria"] or "",
                        p["stock"],
                        p["stock_minimo"],
                        f"{int(p['precio_costo']) / 100:.2f}",
                        f"{int(p['precio_venta']) / 100:.2f}",
                        f"{int(p['valor_costo']) / 100:.2f}",
                        f"{int(p['valor_venta']) / 100:.2f}",
                        "Sí" if p["bajo_stock"] else "No",
                        p["notas"] or "",
                    ]
                )
            path = reports.exportar_csv_generico(
                "inventario.csv",
                [
                    "Producto",
                    "Categoría",
                    "Stock",
                    "Stock mínimo",
                    "Precio costo",
                    "Precio venta",
                    "Valor costo",
                    "Valor venta",
                    "Bajo stock",
                    "Notas",
                ],
                filas,
            )
            self.app.toast(f"Inventario exportado a {path}", "success", duration=4200)
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)
