"""Cuentas por cobrar y por pagar: agenda, vencimientos, cobros y pagos."""

from __future__ import annotations

import datetime as dt
import tkinter as tk
from tkinter import ttk

from .. import fechas, models, pdf_docs
from . import dialogs
from .widgets import (
    FONT,
    DateEntry,
    RoundedPanel,
    ScrollableFrame,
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


class CuentasView:
    def __init__(self, app, modo: str = "cobrar"):
        self.app = app
        self.modo = modo  # cobrar | pagar
        self.tree = None
        self.search = None
        self.estado = None
        self.total_label = None
        self.contactos = []
        self.contacto_combo = None
        self.persona = None

    @property
    def es_cobrar(self) -> bool:
        return self.modo == "cobrar"

    @property
    def nav(self) -> str:
        return "cxc" if self.es_cobrar else "cxp"

    # ------------------------------------------------------------------
    def render(self) -> None:
        app = self.app
        colors = app.COLORS
        work = app.work_area
        terms = app.kind.get("terms", {})
        es_cobrar = self.es_cobrar
        title = terms.get("cxc" if es_cobrar else "cxp", "Cuentas por Cobrar" if es_cobrar else "Cuentas por Pagar")
        app.set_header(
            title,
            "Dinero que le deben, vencimientos y cobros" if es_cobrar else "Dinero que debe, vencimientos y pagos",
        )
        app.search_focus_widget = None

        scroll = ScrollableFrame(work, colors, bg_key="bg_main")
        scroll.pack(fill=tk.BOTH, expand=True)
        inner = scroll.inner

        # --- Formulario de nueva cuenta -------------------------------------
        form_panel = RoundedPanel(inner, colors, radius=16, padding=14)
        form_panel.pack(fill=tk.X, pady=(0, 12))
        form = form_panel.body
        tk.Label(
            form,
            text="Nueva cuenta por cobrar" if es_cobrar else "Nueva cuenta por pagar",
            font=(FONT, 12, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(anchor=tk.W, pady=(0, 8))

        row1 = tk.Frame(form, bg=colors["bg_card"])
        row1.pack(fill=tk.X)

        # Fecha
        c_fecha = tk.Frame(row1, bg=colors["bg_card"])
        c_fecha.pack(side=tk.LEFT, padx=(0, 12))
        tk.Label(c_fecha, text="Fecha", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            anchor=tk.W, pady=(0, 4)
        )
        self.fecha = DateEntry(c_fecha, colors, width=11, value=dt.date.today().strftime("%Y-%m-%d"))
        self.fecha.pack()

        # Vencimiento
        c_venc = tk.Frame(row1, bg=colors["bg_card"])
        c_venc.pack(side=tk.LEFT, padx=(0, 12))
        tk.Label(c_venc, text="Vencimiento", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            anchor=tk.W, pady=(0, 4)
        )
        self.venc = DateEntry(
            c_venc, colors, width=11, value=(dt.date.today() + dt.timedelta(days=30)).strftime("%Y-%m-%d")
        )
        self.venc.pack()

        # Monto
        c_monto = tk.Frame(row1, bg=colors["bg_card"])
        c_monto.pack(side=tk.LEFT, padx=(0, 12))
        tk.Label(
            c_monto,
            text=f"Monto ({str(app.config.get('currency', '$')).strip()})",
            font=(FONT, 9),
            bg=colors["bg_card"],
            fg=colors["text_secondary"],
        ).pack(anchor=tk.W, pady=(0, 4))
        self.monto = make_entry(c_monto, colors, width=14, font_size=11)
        self.monto.pack(ipady=7)
        self.monto.bind("<Return>", lambda _e: self._guardar())

        # Cliente / Proveedor
        c_persona = tk.Frame(row1, bg=colors["bg_card"])
        c_persona.pack(side=tk.LEFT, padx=(0, 0), fill=tk.X, expand=True)
        tk.Label(
            c_persona,
            text="Cliente" if es_cobrar else "Proveedor",
            font=(FONT, 9),
            bg=colors["bg_card"],
            fg=colors["text_secondary"],
        ).pack(anchor=tk.W, pady=(0, 4))
        self.persona = make_entry(c_persona, colors, width=22, font_size=11)
        self.persona.pack(fill=tk.X, ipady=7)

        row2 = tk.Frame(form, bg=colors["bg_card"])
        row2.pack(fill=tk.X, pady=(10, 0))
        c_desc = tk.Frame(row2, bg=colors["bg_card"])
        c_desc.pack(side=tk.LEFT, padx=(0, 12), fill=tk.X, expand=True)
        tk.Label(c_desc, text="Descripción", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            anchor=tk.W, pady=(0, 4)
        )
        self.desc = make_entry(c_desc, colors, width=34, font_size=11)
        self.desc.pack(fill=tk.X, ipady=7)
        self.desc.bind("<Return>", lambda _e: self._guardar())

        c_agenda = tk.Frame(row2, bg=colors["bg_card"])
        c_agenda.pack(side=tk.LEFT, padx=(0, 12))
        tk.Label(
            c_agenda, text="Contacto de la agenda", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]
        ).pack(anchor=tk.W, pady=(0, 4))
        try:
            self.contactos = models.listar_contactos(tipo="cliente" if es_cobrar else "proveedor") or models.listar_contactos()
        except Exception:
            self.contactos = []
        valores = ["(Sin contacto)"] + [f"{c['id']} — {c['nombre']}" for c in self.contactos]
        self.contacto_combo = ttk.Combobox(c_agenda, values=valores, state="readonly", width=26, font=(FONT, 10))
        self.contacto_combo.set("(Sin contacto)")
        self.contacto_combo.pack(ipady=5)
        self.contacto_combo.bind("<<ComboboxSelected>>", self._elegir_contacto)

        c_btn = tk.Frame(row2, bg=colors["bg_card"])
        c_btn.pack(side=tk.LEFT, padx=(0, 0))
        tk.Label(c_btn, text=" ", font=(FONT, 9), bg=colors["bg_card"]).pack(anchor=tk.W, pady=(0, 4))
        round_button(
            c_btn,
            "Guardar cuenta",
            colors,
            self._guardar,
            kind="warning" if es_cobrar else "primary",
            height=38,
            font_size=9,
            padx=16,
        ).pack()

        tk.Label(
            form,
            text="Consejo: en las fechas puede escribir «hoy», «ayer», «15/06» o «en 30 días». Si elige un contacto de la agenda, el nombre se completa solo.",
            font=(FONT, 8),
            bg=colors["bg_card"],
            fg=colors["text_muted"],
        ).pack(anchor=tk.W, pady=(8, 0))

        # --- Listado ---------------------------------------------------------
        box_panel = RoundedPanel(inner, colors, radius=16, padding=12)
        box_panel.pack(fill=tk.BOTH, expand=True)
        box = box_panel.body

        bar = tk.Frame(box, bg=colors["bg_card"])
        bar.pack(fill=tk.X, pady=(2, 6))
        tk.Label(bar, text="Buscar", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        self.search = make_entry(bar, colors, width=26, font_size=10)
        self.search.pack(side=tk.LEFT, ipady=6)
        self.search.bind("<KeyRelease>", lambda _e: self.refresh())
        app.search_focus_widget = self.search
        self.estado = ttk.Combobox(
            bar, values=["Todas", "Pendientes", "Vencidas", "Pagadas"], state="readonly", width=12, font=(FONT, 10)
        )
        self.estado.set("Todas")
        self.estado.pack(side=tk.LEFT, padx=(10, 0), ipady=4)
        self.estado.bind("<<ComboboxSelected>>", lambda _e: self.refresh())
        round_button(
            bar, "Actualizar", colors, self.refresh, kind="secondary", height=32, font_size=8, bold=False, padx=10
        ).pack(side=tk.RIGHT)

        bar2 = tk.Frame(box, bg=colors["bg_card"])
        bar2.pack(fill=tk.X, pady=(0, 6))
        round_button(
            bar2,
            "Marcar cobrado" if es_cobrar else "Marcar pagado",
            colors,
            self._marcar,
            kind="success",
            height=34,
            font_size=9,
            padx=14,
        ).pack(side=tk.LEFT, padx=(0, 6))
        round_button(
            bar2, "Editar", colors, self._editar, kind="secondary", height=34, font_size=9, bold=False, padx=12
        ).pack(side=tk.LEFT, padx=(0, 6))
        round_button(
            bar2, "Eliminar", colors, self._eliminar, kind="secondary", height=34, font_size=9, bold=False, padx=12
        ).pack(side=tk.LEFT, padx=(0, 6))
        if es_cobrar:
            round_button(
                bar2,
                "Copiar recordatorio",
                colors,
                self._copiar_recordatorio,
                kind="secondary",
                height=34,
                font_size=9,
                bold=False,
                padx=12,
            ).pack(side=tk.LEFT, padx=(0, 6))

        self.total_label = tk.Label(
            bar2, text="", font=(FONT, 9, "bold"), bg=colors["bg_card"], fg=colors["text_secondary"]
        )
        self.total_label.pack(side=tk.RIGHT)

        cols = ("ID", "Fecha", "Descripción", "Contacto", "Monto", "Vencimiento", "Estado")
        self.tree = make_tree(
            box,
            cols,
            colors,
            col_widths={
                "ID": 45,
                "Fecha": 90,
                "Descripción": 260,
                "Contacto": 150,
                "Monto": 110,
                "Vencimiento": 100,
                "Estado": 95,
            },
            height=12,
        )
        self.tree.tag_configure("vencida", foreground=colors["danger"])
        self.tree.tag_configure("pagada", foreground=colors["text_muted"])
        self.tree.bind("<Double-1>", lambda _e: self._editar())

        self._aplicar_busqueda_pendiente()
        self.refresh()

    # ------------------------------------------------------------------
    def _aplicar_busqueda_pendiente(self) -> None:
        pend = self.app.consumir_busqueda(self.nav)
        if not pend:
            return
        if pend.get("q"):
            self.search.delete(0, tk.END)
            self.search.insert(0, pend["q"])

    def _elegir_contacto(self, _e=None) -> None:
        cid = _contacto_id_de(self.contacto_combo.get())
        if cid is None:
            return
        c = models.get_contacto(cid)
        if c and not self.persona.get().strip():
            self.persona.delete(0, tk.END)
            self.persona.insert(0, c["nombre"])

    def refresh(self) -> None:
        if self.tree is None:
            return
        colors = self.app.COLORS
        config = self.app.config
        self.tree.delete(*self.tree.get_children())
        q = self.search.get().strip() if self.search is not None else ""
        rows = (
            models.listar_cuentas_cobrar(q=q) if self.es_cobrar else models.listar_cuentas_pagar(q=q)
        )
        filtro = self.estado.get() if self.estado is not None else "Todas"
        hoy = dt.date.today().strftime("%Y-%m-%d")
        visibles = []
        for r in rows:
            pagado = bool(r["pagado"])
            vencida = (not pagado) and (r["fecha_vencimiento"] or "") < hoy
            if filtro == "Pendientes" and pagado:
                continue
            if filtro == "Pagadas" and not pagado:
                continue
            if filtro == "Vencidas" and not vencida:
                continue
            visibles.append(r)

        pendientes = 0
        total_pendiente = 0
        for r in visibles:
            pagado = bool(r["pagado"])
            vencida = (not pagado) and (r["fecha_vencimiento"] or "") < hoy
            contacto = r["contacto_nombre"] or (r["cliente"] if self.es_cobrar else r["proveedor"]) or ""
            if pagado:
                estado = "Pagada"
                tag = "pagada"
            elif vencida:
                estado = "Vencida"
                tag = "vencida"
                pendientes += 1
                total_pendiente += int(r["monto"])
            else:
                estado = "Pendiente"
                tag = "pendiente"
                pendientes += 1
                total_pendiente += int(r["monto"])
            self.tree.insert(
                "",
                tk.END,
                iid=str(r["id"]),
                values=(
                    r["id"],
                    r["fecha"],
                    r["descripcion"],
                    contacto,
                    money(config, r["monto"]),
                    r["fecha_vencimiento"],
                    estado,
                ),
                tags=(tag,),
            )
        if self.total_label is not None:
            self.total_label.configure(
                text=f"{len(visibles)} cuenta(s)  ·  Pendientes: {pendientes}  ·  Total pendiente: {money(config, total_pendiente)}"
            )

        pend = getattr(self.app, "pending_search", None)
        if pend and pend.get("nav") == self.nav and pend.get("id") is not None:
            iid = str(pend["id"])
            if self.tree.exists(iid):
                self.tree.selection_set(iid)
                self.tree.focus(iid)
                self.tree.see(iid)
            self.app.pending_search = None

    def _selected_id(self):
        sel = self.tree.selection() if self.tree is not None else ()
        if not sel:
            self.app.toast("Seleccione una cuenta de la lista", "info")
            return None
        try:
            return int(sel[0])
        except ValueError:
            return None

    # ------------------------------------------------------------------
    def _guardar(self) -> None:
        try:
            fecha_iso = fechas.parse_fecha(self.fecha.get())
            venc_iso = fechas.parse_fecha(self.venc.get())
            cid = _contacto_id_de(self.contacto_combo.get())
            persona = self.persona.get().strip()
            if not persona and cid:
                c = models.get_contacto(cid)
                if c:
                    persona = c["nombre"]
            if self.es_cobrar:
                models.crear_cuenta_cobrar(
                    fecha_iso, self.desc.get(), self.monto.get(), venc_iso, cliente=persona, contacto_id=cid
                )
            else:
                models.crear_cuenta_pagar(
                    fecha_iso, self.desc.get(), self.monto.get(), venc_iso, proveedor=persona, contacto_id=cid
                )
            self.desc.delete(0, tk.END)
            self.monto.delete(0, tk.END)
            self.persona.delete(0, tk.END)
            self.contacto_combo.set("(Sin contacto)")
            if self.estado.get() == "Pagadas":
                self.estado.set("Todas")
            self.refresh()
            self.app.toast("Cuenta por cobrar registrada" if self.es_cobrar else "Cuenta por pagar registrada")
            self.desc.focus_set()
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _editar(self) -> None:
        rid = self._selected_id()
        if rid is None:
            return
        try:
            row = models.get_cuenta_cobrar(rid) if self.es_cobrar else models.get_cuenta_pagar(rid)
            if not row:
                return
            contactos = models.listar_contactos(tipo="cliente" if self.es_cobrar else "proveedor") or models.listar_contactos()

            def on_save(data):
                if self.es_cobrar:
                    models.actualizar_cuenta_cobrar(rid, **data)
                else:
                    models.actualizar_cuenta_pagar(rid, **data)
                self.refresh()
                self.app.toast("Cuenta actualizada")

            dialogs.cuenta_dialog(
                self.app.root,
                self.app.COLORS,
                "Editar cuenta por cobrar" if self.es_cobrar else "Editar cuenta por pagar",
                contactos,
                es_cobrar=self.es_cobrar,
                initial=dict(row),
                on_save=on_save,
                config=self.app.config,
            )
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _eliminar(self) -> None:
        rid = self._selected_id()
        if rid is None:
            return
        if not dialogs.confirm_delete(self.app.root, "¿Eliminar esta cuenta seleccionada?"):
            return
        try:
            if self.es_cobrar:
                models.eliminar_cuenta_cobrar(rid)
            else:
                models.eliminar_cuenta_pagar(rid)
            self.refresh()
            self.app.toast("Cuenta eliminada", "info")
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _marcar(self) -> None:
        rid = self._selected_id()
        if rid is None:
            return
        try:
            row = models.get_cuenta_cobrar(rid) if self.es_cobrar else models.get_cuenta_pagar(rid)
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)
            return
        if not row:
            return
        if row["pagado"]:
            self.app.toast("Esta cuenta ya está pagada" if self.es_cobrar else "Esta cuenta ya fue pagada", "info")
            return

        def on_confirm(reg, pdf):
            if self.es_cobrar:
                result = models.marcar_cobrado(rid, registrar_ingreso=reg, generar_recibo=pdf)
            else:
                result = models.marcar_pagado(rid, registrar_egreso=reg, generar_recibo=pdf)
            self.refresh()
            msg = "Cobro registrado" if self.es_cobrar else "Pago registrado"
            if result.get("ingreso_id") or result.get("egreso_id"):
                msg += " y movimiento de caja creado"
            if result.get("pdf_path"):
                msg += " · recibo PDF generado"
            self.app.toast(msg, "success", duration=3600)
            if result.get("pdf_error"):
                self.app.toast(
                    f"El recibo quedó registrado, pero no se generó el PDF: {result['pdf_error']}",
                    "warning",
                    duration=5000,
                )
            if result.get("pdf_path"):
                try:
                    pdf_docs.abrir_pdf(result["pdf_path"])
                except Exception:
                    pass

        dialogs.cobrar_pagar_dialog(
            self.app.root,
            self.app.COLORS,
            "Cobrar cuenta" if self.es_cobrar else "Pagar cuenta",
            on_confirm,
        )

    def _copiar_recordatorio(self) -> None:
        rid = self._selected_id()
        if rid is None:
            return
        try:
            row = models.get_cuenta_cobrar(rid)
            if not row:
                return
            if row["pagado"]:
                self.app.toast("Esta cuenta ya está cobrada", "info")
                return
            cliente = row["cliente"] or ""
            if row["contacto_id"]:
                c = models.get_contacto(row["contacto_id"])
                if c:
                    cliente = c["nombre"]
            saludo = f"Hola {cliente}, " if cliente else "Hola, "
            texto = (
                f"{saludo}le recordamos que tiene pendiente el pago de «{row['descripcion']}» "
                f"por {money(self.app.config, row['monto'])}, con fecha de vencimiento {row['fecha_vencimiento']}. "
                "Le agradecemos su pronto pago."
            )
            self.app.root.clipboard_clear()
            self.app.root.clipboard_append(texto)
            self.app.root.update_idletasks()
            self.app.toast("Recordatorio copiado al portapapeles", "success")
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)
