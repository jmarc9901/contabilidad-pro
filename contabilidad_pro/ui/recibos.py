"""Recibos: comprobantes numerados, generación de PDF y listado paginado."""

from __future__ import annotations

import datetime as dt
import tkinter as tk
from pathlib import Path
from tkinter import ttk

from .. import fechas, models, pdf_docs, reports
from . import dialogs
from .widgets import (
    FONT,
    DateEntry,
    RoundedPanel,
    make_entry,
    make_tree,
    money,
    round_button,
)


def _contacto_id_de(valor: str):
    if valor and valor != "(Sin contacto)" and "—" in valor:
        try:
            return int(valor.split("—", 1)[0].strip())
        except ValueError:
            return None
    return None


class RecibosView:
    def __init__(self, app):
        self.app = app
        self.tree = None
        self.search = None
        self.pager_label = None
        self.page = 0
        self.PAGE = 100

    # ------------------------------------------------------------------
    def render(self) -> None:
        app = self.app
        colors = app.COLORS
        work = app.work_area
        app.set_header("Recibos", "Comprobantes internos numerados (REC-####) con PDF opcional")
        app.search_focus_widget = None

        # --- Formulario de nuevo recibo --------------------------------------
        form_panel = RoundedPanel(work, colors, radius=16, padding=14)
        form_panel.pack(fill=tk.X, pady=(0, 12))
        form = form_panel.body
        tk.Label(
            form, text="Nuevo recibo", font=(FONT, 12, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]
        ).pack(anchor=tk.W, pady=(0, 8))

        row1 = tk.Frame(form, bg=colors["bg_card"])
        row1.pack(fill=tk.X)

        c_fecha = tk.Frame(row1, bg=colors["bg_card"])
        c_fecha.pack(side=tk.LEFT, padx=(0, 12))
        tk.Label(c_fecha, text="Fecha", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            anchor=tk.W, pady=(0, 4)
        )
        self.fecha = DateEntry(c_fecha, colors, width=11, value=dt.date.today().strftime("%Y-%m-%d"))
        self.fecha.pack()

        c_tipo = tk.Frame(row1, bg=colors["bg_card"])
        c_tipo.pack(side=tk.LEFT, padx=(0, 12))
        tk.Label(c_tipo, text="Tipo", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            anchor=tk.W, pady=(0, 4)
        )
        self.tipo = ttk.Combobox(c_tipo, values=["cobro", "pago"], state="readonly", width=9, font=(FONT, 10))
        self.tipo.set("cobro")
        self.tipo.pack(ipady=5)

        c_monto = tk.Frame(row1, bg=colors["bg_card"])
        c_monto.pack(side=tk.LEFT, padx=(0, 12))
        tk.Label(
            c_monto,
            text=f"Monto ({str(app.config.get('currency', '$')).strip()})",
            font=(FONT, 9),
            bg=colors["bg_card"],
            fg=colors["text_secondary"],
        ).pack(anchor=tk.W, pady=(0, 4))
        self.monto = make_entry(c_monto, colors, width=12, font_size=11)
        self.monto.pack(ipady=7)

        c_contacto = tk.Frame(row1, bg=colors["bg_card"])
        c_contacto.pack(side=tk.LEFT, padx=(0, 12))
        tk.Label(c_contacto, text="Contacto de la agenda", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            anchor=tk.W, pady=(0, 4)
        )
        try:
            contactos = models.listar_contactos()
        except Exception:
            contactos = []
        self._contactos = contactos
        valores = ["(Sin contacto)"] + [f"{c['id']} — {c['nombre']}" for c in contactos]
        self.contacto_combo = ttk.Combobox(c_contacto, values=valores, state="readonly", width=24, font=(FONT, 10))
        self.contacto_combo.set("(Sin contacto)")
        self.contacto_combo.pack(ipady=5)

        c_nombre = tk.Frame(row1, bg=colors["bg_card"])
        c_nombre.pack(side=tk.LEFT, padx=(0, 0), fill=tk.X, expand=True)
        tk.Label(
            c_nombre, text="Nombre (si no está en agenda)", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]
        ).pack(anchor=tk.W, pady=(0, 4))
        self.nombre_libre = make_entry(c_nombre, colors, width=18, font_size=11)
        self.nombre_libre.pack(fill=tk.X, ipady=7)

        row2 = tk.Frame(form, bg=colors["bg_card"])
        row2.pack(fill=tk.X, pady=(10, 0))
        c_concepto = tk.Frame(row2, bg=colors["bg_card"])
        c_concepto.pack(side=tk.LEFT, padx=(0, 12), fill=tk.X, expand=True)
        tk.Label(c_concepto, text="Concepto", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            anchor=tk.W, pady=(0, 4)
        )
        self.concepto = make_entry(c_concepto, colors, width=28, font_size=11)
        self.concepto.pack(fill=tk.X, ipady=7)

        c_metodo = tk.Frame(row2, bg=colors["bg_card"])
        c_metodo.pack(side=tk.LEFT, padx=(0, 12))
        tk.Label(c_metodo, text="Método de pago", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            anchor=tk.W, pady=(0, 4)
        )
        self.metodo = ttk.Combobox(
            c_metodo,
            values=["Efectivo", "Transferencia", "Tarjeta", "Zelle", "USD efectivo", "Otro"],
            width=15,
            font=(FONT, 10),
        )
        self.metodo.pack(ipady=5)

        c_notas = tk.Frame(row2, bg=colors["bg_card"])
        c_notas.pack(side=tk.LEFT, padx=(0, 12))
        tk.Label(c_notas, text="Notas", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            anchor=tk.W, pady=(0, 4)
        )
        self.notas = make_entry(c_notas, colors, width=18, font_size=11)
        self.notas.pack(ipady=7)

        c_btn = tk.Frame(row2, bg=colors["bg_card"])
        c_btn.pack(side=tk.LEFT)
        tk.Label(c_btn, text=" ", font=(FONT, 9), bg=colors["bg_card"]).pack(anchor=tk.W, pady=(0, 4))
        round_button(
            c_btn, "Guardar y generar PDF", colors, self._guardar, kind="primary", height=38, font_size=9, padx=14
        ).pack()

        tk.Label(
            form,
            text="El recibo se numera solo (REC-0001, REC-0002…). Si falta «reportlab» el recibo queda guardado y podrá generar el PDF después de instalarlo.",
            font=(FONT, 8),
            bg=colors["bg_card"],
            fg=colors["text_muted"],
        ).pack(anchor=tk.W, pady=(8, 0))

        # --- Listado -----------------------------------------------------------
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
        self.search.bind("<KeyRelease>", lambda _e: self._filtrar())
        app.search_focus_widget = self.search
        round_button(bar, "Actualizar", colors, self.refresh, kind="secondary", height=32, font_size=8, bold=False, padx=10).pack(
            side=tk.RIGHT
        )

        bar2 = tk.Frame(box, bg=colors["bg_card"])
        bar2.pack(fill=tk.X, pady=(0, 6))
        round_button(bar2, "Abrir PDF", colors, self._abrir, kind="primary", height=34, font_size=9, padx=14).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(bar2, "Regenerar PDF", colors, self._regen, kind="secondary", height=34, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(bar2, "Eliminar", colors, self._eliminar, kind="secondary", height=34, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(bar2, "Exportar CSV", colors, self._exportar, kind="secondary", height=34, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT, padx=(0, 6)
        )

        cols = ("ID", "Número", "Fecha", "Tipo", "Contacto", "Concepto", "Monto", "Método de pago", "PDF")
        self.tree = make_tree(
            box,
            cols,
            colors,
            col_widths={
                "ID": 45,
                "Número": 95,
                "Fecha": 90,
                "Tipo": 65,
                "Contacto": 150,
                "Concepto": 220,
                "Monto": 105,
                "Método de pago": 110,
                "PDF": 55,
            },
            height=11,
        )

        pager = tk.Frame(box, bg=colors["bg_card"])
        pager.pack(fill=tk.X, padx=12, pady=(0, 6))
        round_button(pager, "‹ Anterior", colors, self._prev_page, kind="secondary", height=30, font_size=8, bold=False, padx=10).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(pager, "Siguiente ›", colors, self._next_page, kind="secondary", height=30, font_size=8, bold=False, padx=10).pack(
            side=tk.LEFT
        )
        self.pager_label = tk.Label(pager, text="", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"])
        self.pager_label.pack(side=tk.RIGHT)

        pend = app.consumir_busqueda("recibos")
        if pend and pend.get("q"):
            self.search.insert(0, pend["q"])
        self.refresh()

    # ------------------------------------------------------------------
    def _filtrar(self) -> None:
        self.page = 0
        self.refresh()

    def refresh(self) -> None:
        if self.tree is None:
            return
        config = self.app.config
        self.tree.delete(*self.tree.get_children())
        q = self.search.get().strip() if self.search is not None else ""
        total = models.contar_recibos(q=q)
        pag = max(1, -(-total // self.PAGE))
        self.page = max(0, min(self.page, pag - 1))
        for r in models.listar_recibos(q=q, limit=self.PAGE, offset=self.page * self.PAGE):
            self.tree.insert(
                "",
                tk.END,
                iid=str(r["id"]),
                values=(
                    r["id"],
                    r["numero"],
                    r["fecha"],
                    r["tipo"],
                    r["contacto_nombre"] or "",
                    r["concepto"],
                    money(config, r["monto"]),
                    (r["metodo_pago"] if "metodo_pago" in r.keys() else "") or "",
                    "Sí" if ("pdf_path" in r.keys() and r["pdf_path"]) else "No",
                ),
            )
        if self.pager_label is not None:
            self.pager_label.configure(text=f"Página {self.page + 1} de {pag} — {total} recibo(s)")

        pend = getattr(self.app, "pending_search", None)
        if pend and pend.get("nav") == "recibos" and pend.get("id") is not None:
            iid = str(pend["id"])
            if not self.tree.exists(iid):
                # Puede estar en otra página: localizarlo y saltar a ella.
                try:
                    todos = models.listar_recibos(q="", limit=None, offset=0)
                    idx = next((i for i, r in enumerate(todos) if int(r["id"]) == int(pend["id"])), None)
                except Exception:
                    idx = None
                if idx is not None:
                    nueva = idx // self.PAGE
                    if nueva != self.page:
                        self.page = nueva
                        self.refresh()
                        return
            if self.tree.exists(iid):
                self.tree.selection_set(iid)
                self.tree.focus(iid)
                self.tree.see(iid)
            self.app.pending_search = None

    def _prev_page(self) -> None:
        if self.page > 0:
            self.page -= 1
            self.refresh()

    def _next_page(self) -> None:
        total = models.contar_recibos(q=self.search.get().strip())
        if self.page + 1 < max(1, -(-total // self.PAGE)):
            self.page += 1
            self.refresh()

    def _selected_id(self):
        sel = self.tree.selection() if self.tree is not None else ()
        if not sel:
            self.app.toast("Seleccione un recibo de la lista", "info")
            return None
        try:
            return int(sel[0])
        except ValueError:
            return None

    # ------------------------------------------------------------------
    def _guardar(self) -> None:
        app = self.app
        try:
            fecha_iso = fechas.parse_fecha(self.fecha.get())
            cid = _contacto_id_de(self.contacto_combo.get())
            cname = self.nombre_libre.get().strip()
            if cid and not cname:
                c = models.get_contacto(cid)
                if c:
                    cname = c["nombre"]
            rec = models.crear_recibo(
                fecha_iso,
                self.concepto.get(),
                self.monto.get(),
                contacto_id=cid,
                contacto_nombre=cname,
                tipo=self.tipo.get() if self.tipo.get() in ("cobro", "pago") else "cobro",
                metodo_pago=self.metodo.get().strip(),
                notas=self.notas.get().strip(),
            )
        except Exception as exc:
            dialogs.show_error(app.root, exc)
            return

        # El recibo ya quedó guardado; el PDF es opcional y puede fallar si falta reportlab.
        pdf_ok = False
        try:
            path = pdf_docs.generar_pdf_recibo(rec["id"])
            pdf_ok = True
            app.toast(f"Recibo {rec['numero']} creado · PDF generado", "success", duration=3600)
            try:
                pdf_docs.abrir_pdf(path)
            except Exception:
                pass
        except Exception as exc:
            app.toast(
                f"Recibo {rec['numero']} guardado. No se pudo generar el PDF: {exc}",
                "warning",
                duration=5200,
            )

        self.concepto.delete(0, tk.END)
        self.monto.delete(0, tk.END)
        self.notas.delete(0, tk.END)
        self.nombre_libre.delete(0, tk.END)
        self.contacto_combo.set("(Sin contacto)")
        self.page = 0
        self.refresh()
        self.concepto.focus_set()
        _ = pdf_ok

    def _abrir(self) -> None:
        rid = self._selected_id()
        if rid is None:
            return
        app = self.app
        try:
            rec = models.get_recibo(rid)
            if not rec:
                return
            path = (rec["pdf_path"] if "pdf_path" in rec.keys() else "") or ""
            if not path or not Path(path).exists():
                path = str(pdf_docs.generar_pdf_recibo(rid))
                self.refresh()
            pdf_docs.abrir_pdf(path)
        except Exception as exc:
            dialogs.show_error(app.root, exc)

    def _regen(self) -> None:
        rid = self._selected_id()
        if rid is None:
            return
        app = self.app
        try:
            path = pdf_docs.generar_pdf_recibo(rid)
        except Exception as exc:
            dialogs.show_error(app.root, exc)
            return
        app.toast(f"PDF regenerado: {Path(path).name}", "success", duration=3600)
        self.refresh()
        try:
            pdf_docs.abrir_pdf(path)
        except Exception:
            pass

    def _eliminar(self) -> None:
        rid = self._selected_id()
        if rid is None:
            return
        if not dialogs.confirm_delete(self.app.root, "¿Eliminar el recibo seleccionado?\n\nEl PDF que ya se haya generado no se borra."):
            return
        try:
            models.eliminar_recibo(rid)
            self.refresh()
            self.app.toast("Recibo eliminado", "info")
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _exportar(self) -> None:
        try:
            path = reports.exportar_csv_tabla("recibos")
            self.app.toast(f"Recibos exportados a {path}", "success", duration=4200)
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)
