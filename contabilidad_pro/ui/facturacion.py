"""Facturación: facturas con ítems, PDF, cobro, anulación e inventario."""

from __future__ import annotations

import datetime as dt
import tkinter as tk
from pathlib import Path
from tkinter import ttk

from .. import facturacion, fechas, inventario, models, numeros, pdf_docs, reports
from . import dialogs
from .widgets import (
    FONT,
    DateEntry,
    RoundedPanel,
    apply_tree_style,
    centavos_a_texto,
    make_entry,
    make_tree,
    money,
    round_button,
)

_ESTADOS_FILTRO = {"Todas": None, "Emitidas": "emitida", "Pagadas": "pagada", "Anuladas": "anulada"}


def _celda(parent, colors: dict, label: str, expand: bool = False) -> tk.Frame:
    col = tk.Frame(parent, bg=colors["bg_card"])
    col.pack(side=tk.LEFT, padx=(0, 12), fill=tk.X, expand=expand)
    tk.Label(
        col, text=label, font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]
    ).pack(anchor=tk.W, pady=(0, 4))
    return col


# ---------------------------------------------------------------------------
# Diálogo de nueva factura (ítems dinámicos)
# ---------------------------------------------------------------------------

class FacturaDialog(tk.Toplevel):
    def __init__(self, parent, app, on_created=None):
        super().__init__(parent)
        self.app = app
        self.colors = app.COLORS
        self._parent = parent
        self.on_created = on_created
        self.items: list[dict] = []
        self._contactos = []
        self._productos: dict[int, object] = {}
        self.title("Nueva factura")
        self.configure(bg=self.colors["bg_card"])
        self.transient(parent)
        apply_tree_style(self.colors)
        colors = self.colors

        body = tk.Frame(self, bg=colors["bg_card"])
        body.pack(fill=tk.BOTH, expand=True, padx=24, pady=18)

        # La botonera se empaqueta antes que el contenido para que nunca se recorte.
        btns = tk.Frame(body, bg=colors["bg_card"])
        btns.pack(side=tk.BOTTOM, fill=tk.X, pady=(12, 0))
        round_button(
            btns, "Cancelar", colors, self.destroy, kind="secondary", height=42, bold=False, padx=20
        ).pack(side=tk.LEFT)
        round_button(
            btns, "Emitir factura", colors, self._emitir, kind="primary", height=42, padx=22
        ).pack(side=tk.RIGHT)

        tk.Label(
            body, text="Nueva factura", font=(FONT, 16, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]
        ).pack(anchor=tk.W)
        tk.Label(
            body,
            text="Agregue los ítems; los productos del inventario descuentan stock al emitir la factura.",
            font=(FONT, 9),
            bg=colors["bg_card"],
            fg=colors["text_secondary"],
        ).pack(anchor=tk.W, pady=(0, 10))

        content = tk.Frame(body, bg=colors["bg_card"])
        content.pack(fill=tk.BOTH, expand=True)

        # --- Cabecera ------------------------------------------------------
        row1 = tk.Frame(content, bg=colors["bg_card"])
        row1.pack(fill=tk.X)
        c_fecha = _celda(row1, colors, "Fecha")
        self.fecha = DateEntry(c_fecha, colors, width=11, value=dt.date.today().strftime("%Y-%m-%d"))
        self.fecha.pack(anchor=tk.W)
        c_venc = _celda(row1, colors, "Vencimiento (opcional)")
        self.vencimiento = DateEntry(
            c_venc, colors, width=11, value=(dt.date.today() + dt.timedelta(days=30)).strftime("%Y-%m-%d")
        )
        self.vencimiento.pack(anchor=tk.W)
        c_imp = _celda(row1, colors, "Impuesto %")
        self.impuesto = make_entry(c_imp, colors, width=7, font_size=10)
        self.impuesto.insert(0, "0")
        self.impuesto.pack(anchor=tk.W, ipady=6)

        row2 = tk.Frame(content, bg=colors["bg_card"])
        row2.pack(fill=tk.X, pady=(10, 0))
        c_cont = _celda(row2, colors, "Cliente de la agenda (opcional)")
        self._contactos = models.listar_contactos()
        valores = ["(Sin contacto)"] + [f"{c['id']} — {c['nombre']}" for c in self._contactos]
        self.contacto_combo = ttk.Combobox(c_cont, values=valores, state="readonly", width=24, font=(FONT, 10))
        self.contacto_combo.set("(Sin contacto)")
        self.contacto_combo.pack(anchor=tk.W, ipady=5)
        self.contacto_combo.bind("<<ComboboxSelected>>", self._contacto_elegido)
        c_cli = _celda(row2, colors, "Cliente", expand=True)
        self.cliente = make_entry(c_cli, colors, width=28, font_size=11)
        self.cliente.pack(fill=tk.X, ipady=7)

        row3 = tk.Frame(content, bg=colors["bg_card"])
        row3.pack(fill=tk.X, pady=(10, 0))
        c_notas = _celda(row3, colors, "Notas", expand=True)
        self.notas = make_entry(c_notas, colors, width=40, font_size=10)
        self.notas.pack(fill=tk.X, ipady=6)

        # --- Ítems ---------------------------------------------------------
        tk.Label(
            content, text="Ítems", font=(FONT, 11, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]
        ).pack(anchor=tk.W, pady=(12, 6))
        add_row = tk.Frame(content, bg=colors["bg_card"])
        add_row.pack(fill=tk.X)

        c_prod = _celda(add_row, colors, "Producto (opcional)")
        self._productos = {}
        prod_vals = ["(Sin producto)"]
        for p in inventario.listar_productos():
            self._productos[int(p["id"])] = p
            prod_vals.append(f"{p['id']} — {p['nombre']} (stock {p['stock']})")
        self.producto_combo = ttk.Combobox(c_prod, values=prod_vals, state="readonly", width=24, font=(FONT, 9))
        self.producto_combo.set("(Sin producto)")
        self.producto_combo.pack(anchor=tk.W, ipady=5)
        self.producto_combo.bind("<<ComboboxSelected>>", self._producto_elegido)

        c_desc = _celda(add_row, colors, "Descripción", expand=True)
        self.item_desc = make_entry(c_desc, colors, width=18, font_size=10)
        self.item_desc.pack(fill=tk.X, ipady=6)
        c_cant = _celda(add_row, colors, "Cantidad")
        self.item_cant = make_entry(c_cant, colors, width=5, font_size=10)
        self.item_cant.insert(0, "1")
        self.item_cant.pack(anchor=tk.W, ipady=6)
        c_precio = _celda(add_row, colors, "Precio unit.")
        self.item_precio = make_entry(c_precio, colors, width=9, font_size=10)
        self.item_precio.pack(anchor=tk.W, ipady=6)

        c_add = tk.Frame(add_row, bg=colors["bg_card"])
        c_add.pack(side=tk.LEFT)
        tk.Label(c_add, text=" ", font=(FONT, 9), bg=colors["bg_card"]).pack(anchor=tk.W, pady=(0, 4))
        round_button(
            c_add, "+ Agregar ítem", colors, self._agregar_item, kind="primary", height=32, font_size=9, padx=12
        ).pack()
        for w in (self.item_desc, self.item_cant, self.item_precio):
            w.bind("<Return>", lambda _e: self._agregar_item())

        items_wrap = tk.Frame(content, bg=colors["bg_card"])
        items_wrap.pack(fill=tk.BOTH, expand=True, pady=(8, 0))
        self.tree = ttk.Treeview(
            items_wrap, columns=("Descripción", "Cantidad", "Precio unit.", "Importe"), show="headings", height=6
        )
        for col, w in (("Descripción", 330), ("Cantidad", 80), ("Precio unit.", 110), ("Importe", 110)):
            self.tree.heading(col, text=col, anchor=tk.W)
            self.tree.column(col, width=w, anchor=tk.W, minwidth=40)
        sb = ttk.Scrollbar(items_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=sb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        row_after = tk.Frame(content, bg=colors["bg_card"])
        row_after.pack(fill=tk.X, pady=(8, 0))
        round_button(
            row_after, "Quitar ítem seleccionado", colors, self._quitar_item, kind="secondary", height=32, font_size=8, bold=False, padx=10
        ).pack(side=tk.LEFT)
        self.descontar_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            row_after,
            text="Descontar del inventario los productos facturados",
            variable=self.descontar_var,
            bg=colors["bg_card"],
            fg=colors["text_primary"],
            selectcolor=colors["input_bg"],
            activebackground=colors["bg_card"],
            activeforeground=colors["text_primary"],
            font=(FONT, 9),
        ).pack(side=tk.RIGHT)

        self.totales_label = tk.Label(
            content, text="", font=(FONT, 11, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]
        )
        self.totales_label.pack(anchor=tk.E, pady=(8, 0))
        self._recalcular()

        self.bind("<Escape>", lambda _e: self.destroy())
        self.update_idletasks()
        dialogs.center_on_parent(self, parent, 840, 680)
        try:
            self.grab_set()
        except tk.TclError:
            pass
        self.cliente.focus_set()

    # ------------------------------------------------------------------
    def _contacto_elegido(self, _e=None) -> None:
        valor = self.contacto_combo.get()
        if valor and valor != "(Sin contacto)" and "—" in valor:
            nombre = valor.split("—", 1)[1].strip()
            self.cliente.delete(0, tk.END)
            self.cliente.insert(0, nombre)

    def _contacto_id(self):
        valor = self.contacto_combo.get()
        if valor and valor != "(Sin contacto)" and "—" in valor:
            try:
                return int(valor.split("—", 1)[0].strip())
            except ValueError:
                return None
        return None

    def _producto_id(self):
        valor = self.producto_combo.get()
        if valor and valor != "(Sin producto)" and "—" in valor:
            try:
                return int(valor.split("—", 1)[0].strip())
            except ValueError:
                return None
        return None

    def _producto_elegido(self, _e=None) -> None:
        pid = self._producto_id()
        if not pid or pid not in self._productos:
            return
        p = self._productos[pid]
        self.item_desc.delete(0, tk.END)
        self.item_desc.insert(0, p["nombre"])
        precio = int(p["precio_venta"] or 0) or int(p["precio_costo"] or 0)
        self.item_precio.delete(0, tk.END)
        if precio > 0:
            self.item_precio.insert(0, centavos_a_texto(precio))
        self.item_cant.focus_set()
        self.item_cant.select_range(0, tk.END)

    def _agregar_item(self) -> None:
        try:
            desc = self.item_desc.get().strip()
            if not desc:
                raise ValueError("Escriba la descripción del ítem o elija un producto")
            cant = numeros.parse_numero(self.item_cant.get().strip() or "1")
            if cant <= 0:
                raise ValueError("La cantidad debe ser mayor a cero")
            precio_cents = models.validate_monto(self.item_precio.get().strip())
            pid = self._producto_id()
            if pid is not None:
                p = self._productos.get(pid)
                if p is None:
                    raise ValueError("El producto elegido ya no existe")
                if abs(cant - round(cant)) > 1e-9:
                    raise ValueError(f"«{p['nombre']}» se mide en unidades enteras; use una cantidad entera.")
                ya = sum(int(round(i["cantidad"])) for i in self.items if i.get("producto_id") == pid)
                if self.descontar_var.get() and ya + int(round(cant)) > int(p["stock"]):
                    raise ValueError(
                        f"Stock insuficiente para «{p['nombre']}»: hay {p['stock']} y ya agregó {ya}."
                    )
            importe = int(round(cant * precio_cents))
            self.items.append(
                {
                    "descripcion": desc,
                    "cantidad": cant,
                    "precio": precio_cents,
                    "importe": importe,
                    "producto_id": pid,
                }
            )
        except Exception as exc:
            dialogs.show_error(self, exc)
            return
        self.producto_combo.set("(Sin producto)")
        self.item_desc.delete(0, tk.END)
        self.item_cant.delete(0, tk.END)
        self.item_cant.insert(0, "1")
        self.item_precio.delete(0, tk.END)
        self._refrescar_items()
        self.item_desc.focus_set()

    def _quitar_item(self) -> None:
        sel = self.tree.selection()
        if not sel:
            dialogs.show_error(self, "Seleccione el ítem que desea quitar de la tabla")
            return
        try:
            idx = int(sel[0])
        except ValueError:
            return
        if 0 <= idx < len(self.items):
            self.items.pop(idx)
        self._refrescar_items()

    def _refrescar_items(self) -> None:
        self.tree.delete(*self.tree.get_children())
        config = self.app.config
        for i, it in enumerate(self.items):
            self.tree.insert(
                "",
                tk.END,
                iid=str(i),
                values=(
                    it["descripcion"],
                    f"{it['cantidad']:g}",
                    money(config, it["precio"]),
                    money(config, it["importe"]),
                ),
            )
        self._recalcular()

    def _recalcular(self) -> None:
        config = self.app.config
        subtotal = sum(i["importe"] for i in self.items)
        try:
            pct = numeros.parse_numero((self.impuesto.get() or "0").replace("%", "").strip() or "0")
        except Exception:
            pct = 0.0
        pct = max(0.0, min(100.0, pct))
        impuesto = int(round(subtotal * pct / 100.0))
        total = subtotal + impuesto
        self.totales_label.configure(
            text=(
                f"Subtotal: {money(config, subtotal)}   ·   Impuesto ({pct:g} %): {money(config, impuesto)}"
                f"   ·   TOTAL: {money(config, total)}"
            )
        )

    def _emitir(self) -> None:
        try:
            if not self.items:
                raise ValueError("Agregue al menos un ítem a la factura")
            fecha_iso = fechas.parse_fecha(self.fecha.get())
            venc_txt = self.vencimiento.get().strip()
            venc_iso = fechas.parse_fecha(venc_txt) if venc_txt else ""
            items = [
                {
                    "descripcion": it["descripcion"],
                    "cantidad": it["cantidad"],
                    "precio_unitario": centavos_a_texto(it["precio"]),
                    "producto_id": it["producto_id"],
                }
                for it in self.items
            ]
            res = facturacion.crear_factura(
                fecha_iso,
                self.cliente.get().strip(),
                items,
                contacto_id=self._contacto_id(),
                fecha_vencimiento=venc_iso,
                impuesto_pct=self.impuesto.get().strip() or "0",
                notas=self.notas.get().strip(),
                descontar_stock=bool(self.descontar_var.get()),
            )
        except Exception as exc:
            dialogs.show_error(self, exc)
            return
        if self.on_created:
            self.on_created(res)
        self.destroy()


# ---------------------------------------------------------------------------
# Vista principal de facturación
# ---------------------------------------------------------------------------

class FacturacionView:
    def __init__(self, app):
        self.app = app
        self.tree = None
        self.search = None
        self.filtro = None
        self.resumen_label = None
        self._seleccionar = None

    def render(self) -> None:
        app = self.app
        colors = app.COLORS
        work = app.work_area
        app.set_header(
            "Facturación",
            "Facturas numeradas (F-####) con ítems, PDF, cobro e inventario integrado",
        )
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
            bar, values=list(_ESTADOS_FILTRO.keys()), state="readonly", width=12, font=(FONT, 10)
        )
        self.filtro.set("Todas")
        self.filtro.pack(side=tk.LEFT, padx=(10, 0), ipady=4)
        self.filtro.bind("<<ComboboxSelected>>", lambda _e: self.refresh())
        round_button(
            bar, "Actualizar", colors, self.refresh, kind="secondary", height=32, font_size=8, bold=False, padx=10
        ).pack(side=tk.RIGHT)

        bar2 = tk.Frame(box, bg=colors["bg_card"])
        bar2.pack(fill=tk.X, pady=(0, 6))
        round_button(
            bar2, "+ Nueva factura", colors, self._nueva, kind="primary", height=34, font_size=9, padx=14
        ).pack(side=tk.LEFT, padx=(0, 6))
        round_button(
            bar2, "Abrir PDF", colors, self._abrir_pdf, kind="secondary", height=34, font_size=9, bold=False, padx=12
        ).pack(side=tk.LEFT, padx=(0, 6))
        round_button(
            bar2, "Marcar pagada", colors, self._pagar, kind="secondary", height=34, font_size=9, bold=False, padx=12
        ).pack(side=tk.LEFT, padx=(0, 6))
        round_button(
            bar2, "Anular", colors, self._anular, kind="secondary", height=34, font_size=9, bold=False, padx=12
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

        cols = ("ID", "Número", "Fecha", "Cliente", "Vencimiento", "Estado", "Total", "PDF")
        self.tree = make_tree(
            box,
            cols,
            colors,
            col_widths={
                "ID": 40,
                "Número": 85,
                "Fecha": 90,
                "Cliente": 200,
                "Vencimiento": 95,
                "Estado": 80,
                "Total": 110,
                "PDF": 50,
            },
            height=16,
        )
        self.tree.bind("<Double-1>", lambda _e: self._abrir_pdf())

        tk.Label(
            box,
            text=(
                "Al marcar una factura como pagada se crea el ingreso en «Ventas». "
                "Al anularla se elimina ese ingreso y se restaura el inventario."
            ),
            font=(FONT, 8),
            bg=colors["bg_card"],
            fg=colors["text_muted"],
        ).pack(anchor=tk.W, padx=12, pady=(0, 6))

        pend = app.consumir_busqueda("facturacion")
        if pend and pend.get("q"):
            self.search.insert(0, pend["q"])
        self.refresh()

    # ------------------------------------------------------------------
    def refresh(self) -> None:
        if self.tree is None:
            return
        config = self.app.config
        self.tree.delete(*self.tree.get_children())
        q = self.search.get().strip() if self.search is not None else ""
        estado = _ESTADOS_FILTRO.get(self.filtro.get() if self.filtro is not None else "Todas")
        for f in facturacion.listar_facturas(q=q, estado=estado, limite=500):
            pdf_ok = bool(f["pdf_path"]) and Path(str(f["pdf_path"])).exists()
            self.tree.insert(
                "",
                tk.END,
                iid=str(f["id"]),
                values=(
                    f["id"],
                    f["numero"],
                    f["fecha"],
                    f["cliente"],
                    f["fecha_vencimiento"] or "—",
                    facturacion.ESTADO_LABEL.get(f["estado"], f["estado"]),
                    money(config, int(f["total"] or 0)),
                    "Sí" if pdf_ok else "—",
                ),
            )
        res = facturacion.resumen_facturacion()
        if self.resumen_label is not None:
            self.resumen_label.configure(
                text=(
                    f"Por cobrar: {money(config, res['por_cobrar'])} ({res['pendientes']})  ·  "
                    f"Facturado este mes: {money(config, res['facturado_mes'])}  ·  Vencidas: {res['vencidas']}"
                )
            )

        if self._seleccionar is not None:
            iid = str(self._seleccionar)
            if self.tree.exists(iid):
                self.tree.selection_set(iid)
                self.tree.focus(iid)
                self.tree.see(iid)
            self._seleccionar = None

        pend = getattr(self.app, "pending_search", None)
        if pend and pend.get("nav") == "facturacion" and pend.get("id") is not None:
            iid = str(pend["id"])
            if self.tree.exists(iid):
                self.tree.selection_set(iid)
                self.tree.focus(iid)
                self.tree.see(iid)
            self.app.pending_search = None

    def _seleccionada(self):
        sel = self.tree.selection() if self.tree is not None else ()
        if not sel:
            self.app.toast("Seleccione una factura de la lista", "info")
            return None
        try:
            fid = int(sel[0])
        except ValueError:
            return None
        row = facturacion.get_factura(fid)
        if not row:
            self.app.toast("La factura ya no existe", "warning")
            self.refresh()
            return None
        return row

    def _creada(self, res: dict) -> None:
        self._seleccionar = res["id"]
        if self.filtro is not None:
            self.filtro.set("Todas")
        if self.search is not None:
            self.search.delete(0, tk.END)
        self.app.toast(
            f"Factura {res['numero']} emitida por {money(self.app.config, res['total'])}"
            + (" · inventario actualizado" if res.get("stock_descontado") else "")
        )
        self.refresh()

    def _nueva(self) -> None:
        try:
            FacturaDialog(self.app.root, self.app, on_created=self._creada)
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _abrir_pdf(self) -> None:
        row = self._seleccionada()
        if row is None:
            return
        try:
            path = row["pdf_path"] if row["pdf_path"] and Path(str(row["pdf_path"])).exists() else None
            if not path:
                path = str(pdf_docs.generar_pdf_factura(int(row["id"])))
                self.refresh()
            pdf_docs.abrir_pdf(path)
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _pagar(self) -> None:
        row = self._seleccionada()
        if row is None:
            return
        if row["estado"] == "pagada":
            self.app.toast("La factura ya está pagada", "info")
            return
        if row["estado"] == "anulada":
            self.app.toast("No se puede cobrar una factura anulada", "warning")
            return
        total = money(self.app.config, int(row["total"] or 0))
        if not dialogs.confirm_delete(
            self.app.root,
            f"¿Marcar la factura {row['numero']} como pagada?\n\n"
            f"Se creará un ingreso por {total} en la categoría «Ventas» con fecha de hoy.",
        ):
            return
        try:
            facturacion.marcar_factura_pagada(int(row["id"]))
            self.app.toast("Factura pagada. Ingreso registrado en «Ventas».")
            self.refresh()
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _anular(self) -> None:
        row = self._seleccionada()
        if row is None:
            return
        if row["estado"] == "anulada":
            self.app.toast("La factura ya está anulada", "info")
            return
        extra = ""
        if row["estado"] == "pagada":
            extra = "\nSe eliminará el ingreso vinculado. "
        if int(row["stock_descontado"] or 0):
            extra += "\nSe restaurará el stock de los productos facturados."
        if not dialogs.confirm_delete(
            self.app.root, f"¿Anular la factura {row['numero']}?{extra}"
        ):
            return
        try:
            facturacion.anular_factura(int(row["id"]))
            self.app.toast("Factura anulada")
            self.refresh()
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _eliminar(self) -> None:
        row = self._seleccionada()
        if row is None:
            return
        if row["estado"] == "pagada":
            dialogs.show_error(self.app.root, "La factura está pagada. Anúlela primero para eliminarla.")
            return
        if not dialogs.confirm_delete(
            self.app.root, f"¿Eliminar definitivamente la factura {row['numero']}?"
        ):
            return
        try:
            facturacion.eliminar_factura(int(row["id"]))
            self.app.toast("Factura eliminada", "info")
            self.refresh()
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _exportar(self) -> None:
        try:
            filas = []
            for f in facturacion.listar_facturas():
                filas.append(
                    [
                        f["numero"],
                        f["fecha"],
                        f["fecha_vencimiento"] or "",
                        f["cliente"],
                        facturacion.ESTADO_LABEL.get(f["estado"], f["estado"]),
                        f"{int(f['subtotal'] or 0) / 100:.2f}",
                        f"{float(f['impuesto_pct'] or 0):g}",
                        f"{int(f['impuesto'] or 0) / 100:.2f}",
                        f"{int(f['total'] or 0) / 100:.2f}",
                        f["notas"] or "",
                    ]
                )
            path = reports.exportar_csv_generico(
                "facturas.csv",
                [
                    "Número",
                    "Fecha",
                    "Vencimiento",
                    "Cliente",
                    "Estado",
                    "Subtotal",
                    "Impuesto %",
                    "Impuesto",
                    "Total",
                    "Notas",
                ],
                filas,
            )
            self.app.toast(f"Facturas exportadas a {path}", "success", duration=4200)
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)
