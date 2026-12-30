"""Movimientos recurrentes: alquiler, sueldo, internet y otros pagos fijos."""

from __future__ import annotations

import datetime as dt
import tkinter as tk
from tkinter import ttk

from .. import fechas, models
from . import dialogs
from .widgets import (
    FONT,
    RoundedPanel,
    centavos_a_texto,
    make_tree,
    money,
    round_button,
    texto_a_valor,
)

_FREC_LABEL = models.FRECUENCIAS
_FREC_KEY = {v: k for k, v in _FREC_LABEL.items()}


class RecurrentesView:
    def __init__(self, app):
        self.app = app
        self.tree = None

    def render(self) -> None:
        app = self.app
        colors = app.COLORS
        work = app.work_area
        app.search_focus_widget = None
        terms = app.kind.get("terms", {})
        app.set_header(
            terms.get("recurrentes", "Recurrentes"),
            "Pagos e ingresos fijos que la app anota sola cuando vencen",
        )

        info = RoundedPanel(work, colors, radius=16, padding=12)
        info.pack(fill=tk.X, pady=(0, 12))
        ib = info.body
        tk.Label(
            ib,
            text="¿Cómo funciona?",
            font=(FONT, 11, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(anchor=tk.W)
        tk.Label(
            ib,
            text="Cada vez que abre la aplicación, se crean automáticamente los movimientos cuya «Próxima fecha» ya pasó y se avanza la fecha según la frecuencia. "
            "Si pausa una plantilla, deja de generar movimientos hasta que la reactive. También puede forzar el proceso con «Procesar vencidos ahora».",
            font=(FONT, 9),
            bg=colors["bg_card"],
            fg=colors["text_secondary"],
            justify=tk.LEFT,
            wraplength=860,
        ).pack(anchor=tk.W, pady=(4, 0))

        box = RoundedPanel(work, colors, radius=16, padding=8)
        box.pack(fill=tk.BOTH, expand=True)
        body = box.body

        bar = tk.Frame(body, bg=colors["bg_card"])
        bar.pack(fill=tk.X, padx=12, pady=(10, 6))
        round_button(bar, "+ Nuevo recurrente", colors, self._nuevo, kind="primary", height=36, padx=16).pack(side=tk.LEFT)
        round_button(bar, "Editar", colors, self._editar, kind="secondary", height=36, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT, padx=(6, 0)
        )
        round_button(bar, "Activar / Pausar", colors, self._toggle, kind="secondary", height=36, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT, padx=(6, 0)
        )
        round_button(bar, "Eliminar", colors, self._eliminar, kind="secondary", height=36, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT, padx=(6, 0)
        )
        round_button(bar, "Procesar vencidos ahora", colors, self._procesar, kind="success", height=36, font_size=9, padx=14).pack(
            side=tk.RIGHT
        )

        self.info_label = tk.Label(body, text="", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"])
        self.info_label.pack(anchor=tk.W, padx=14, pady=(0, 4))

        cols = ("ID", "Tipo", "Descripción", "Monto", "Categoría", "Frecuencia", "Próxima fecha", "Estado")
        self.tree = make_tree(
            body,
            cols,
            colors,
            col_widths={
                "ID": 42,
                "Tipo": 80,
                "Descripción": 230,
                "Monto": 110,
                "Categoría": 120,
                "Frecuencia": 120,
                "Próxima fecha": 110,
                "Estado": 90,
            },
            height=15,
        )
        self.tree.bind("<Double-1>", lambda _e: self._editar())
        self.tree.bind("<Delete>", lambda _e: self._eliminar())
        self.refresh()

    # ------------------------------------------------------------------
    def refresh(self) -> None:
        if self.tree is None:
            return
        colors = self.app.COLORS
        config = self.app.config
        self.tree.delete(*self.tree.get_children())
        rows = models.listar_recurrentes()
        activos = 0
        for r in rows:
            activo = bool(r["activo"])
            activos += 1 if activo else 0
            cada = int(r["cada"] or 1)
            frec = _FREC_LABEL.get(r["frecuencia"], r["frecuencia"])
            if cada > 1:
                frec = f"Cada {cada} {frec.lower()}"
            self.tree.insert(
                "",
                tk.END,
                iid=str(r["id"]),
                values=(
                    r["id"],
                    "Ingreso" if r["tipo"] == "ingreso" else "Egreso",
                    r["descripcion"],
                    money(config, r["monto"]),
                    r["categoria"] or "",
                    frec,
                    r["proxima_fecha"] or "",
                    "Activo" if activo else "Pausado",
                ),
                tags=("activo" if activo else "pausado",),
            )
        try:
            self.tree.tag_configure("pausado", foreground=colors["text_muted"])
        except tk.TclError:
            pass
        self.info_label.configure(
            text=f"{len(rows)} plantilla(s) · {activos} activa(s) · {len(rows) - activos} pausada(s)"
        )
        pend = getattr(self.app, "pending_search", None)
        if pend and pend.get("nav") == "recurrentes" and pend.get("id") is not None:
            iid = str(pend["id"])
            if self.tree.exists(iid):
                self.tree.selection_set(iid)
                self.tree.focus(iid)
                self.tree.see(iid)
            self.app.pending_search = None

    def _toast(self, msg: str, kind: str = "success") -> None:
        self.app.toast(msg, kind)

    def _selected_id(self):
        sel = self.tree.selection() if self.tree is not None else ()
        if not sel:
            self._toast("Seleccione una plantilla recurrente", "warning")
            return None
        try:
            return int(sel[0])
        except (TypeError, ValueError):
            return None

    # ------------------------------------------------------------------
    def _form(self, initial: dict | None = None, on_save=None) -> None:
        app = self.app
        colors = app.COLORS
        dec = int(app.config.get("decimal_places", 2))
        inicial = initial or {}
        es_edicion = bool(inicial)
        dlg = dialogs.FormDialog(
            app.root,
            colors,
            "Editar recurrente" if es_edicion else "Nuevo movimiento recurrente",
            520,
            640,
            subtitle="La fecha acepta «hoy», «mañana», «dentro de 10 días», «5» o «2026-05-12». Se registrará el movimiento en esa fecha y se repetirá según la frecuencia.",
        )
        tipo_cb = dlg.add_combo(
            "Tipo",
            ["egreso", "ingreso"],
            inicial.get("tipo", "egreso"),
            readonly=True,
        )
        desc = dlg.add_entry("Descripción (ej. Alquiler, Sueldo, Internet)", inicial.get("descripcion", ""))

        monto_inicial = inicial.get("monto")
        monto = dlg.add_entry(
            f"Monto ({str(app.config.get('currency', '$')).strip()})",
            centavos_a_texto(int(monto_inicial), dec) if monto_inicial is not None else "",
        )

        cats_eg = models.nombres_categorias("egreso") or ["Otros"]
        cats_in = models.nombres_categorias("ingreso") or ["Otros"]
        cats_actuales = cats_eg if tipo_cb.get() == "egreso" else cats_in
        cat_inicial = inicial.get("categoria", cats_actuales[0] if cats_actuales else "Otros")
        if cat_inicial and cat_inicial not in cats_actuales:
            cats_actuales = list(cats_actuales) + [cat_inicial]
        cat_cb = dlg.add_combo("Categoría", cats_actuales, cat_inicial)

        def _cambio_tipo(_e=None) -> None:
            cats = list(cats_eg if tipo_cb.get() == "egreso" else cats_in)
            actual = cat_cb.get().strip()
            if actual and actual not in cats:
                cats.append(actual)
            cat_cb.configure(values=cats)
            if not cat_cb.get().strip():
                cat_cb.set(cats[0] if cats else "Otros")

        tipo_cb.bind("<<ComboboxSelected>>", _cambio_tipo)

        freq_labels = list(_FREC_LABEL.values())
        freq_inicial = _FREC_LABEL.get(inicial.get("frecuencia", "mensual"), "Mensual")
        freq_cb = dlg.add_combo("Frecuencia", freq_labels, freq_inicial, readonly=True)
        cada = dlg.add_entry("Repetir cada (1 = normal)", str(inicial.get("cada", 1) or 1))
        prox_inicial = inicial.get("proxima_fecha") or (dt.date.today() + dt.timedelta(days=1)).strftime("%Y-%m-%d")
        prox = dlg.add_entry("Próxima fecha", prox_inicial)
        notas = dlg.add_entry("Notas (opcional)", inicial.get("notas", "") or "")
        activo = dlg.add_check("Activa (genera movimientos al vencer)", bool(inicial.get("activo", 1)))

        def save():
            try:
                prox_iso = fechas.parse_fecha(prox.get())
            except ValueError as exc:
                dialogs.show_error(dlg, exc)
                return False
            try:
                cada_i = int(str(cada.get()).strip() or "1")
            except ValueError:
                dialogs.show_error(dlg, "«Repetir cada» debe ser un número entero (1, 2, 3…)")
                return False
            frecuencia = _FREC_KEY.get(freq_cb.get().strip(), "mensual")
            datos = {
                "tipo": tipo_cb.get().strip(),
                "descripcion": desc.get(),
                "monto": texto_a_valor(monto.get()),
                "categoria": (cat_cb.get() or "Otros").strip() or "Otros",
                "frecuencia": frecuencia,
                "cada": cada_i,
                "proxima_fecha": prox_iso,
                "notas": notas.get(),
                "activo": bool(activo.get()),
            }
            if on_save:
                on_save(datos)
            return True

        dlg.set_save(save)
        desc.focus_set()

    def _nuevo(self) -> None:
        def on_save(datos):
            models.crear_recurrente(**datos)
            self.refresh()
            self._toast("Movimiento recurrente creado")

        self._form(on_save=on_save)

    def _editar(self) -> None:
        rid = self._selected_id()
        if rid is None:
            return
        row = models.get_recurrente(rid)
        if not row:
            self.refresh()
            return

        def on_save(datos):
            models.actualizar_recurrente(rid, **datos)
            self.refresh()
            self._toast("Movimiento recurrente actualizado")

        self._form(dict(row), on_save=on_save)

    def _toggle(self) -> None:
        rid = self._selected_id()
        if rid is None:
            return
        row = models.get_recurrente(rid)
        if not row:
            self.refresh()
            return
        nuevo_estado = not bool(row["activo"])
        try:
            models.actualizar_recurrente(
                rid,
                tipo=row["tipo"],
                descripcion=row["descripcion"],
                monto=int(row["monto"]) / 100.0,
                categoria=row["categoria"] or "Otros",
                frecuencia=row["frecuencia"],
                cada=int(row["cada"] or 1),
                proxima_fecha=row["proxima_fecha"],
                notas=row["notas"] or "",
                activo=nuevo_estado,
            )
            self.refresh()
            self._toast("Plantilla activada" if nuevo_estado else "Plantilla pausada", "success" if nuevo_estado else "info")
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _eliminar(self) -> None:
        rid = self._selected_id()
        if rid is None:
            return
        row = models.get_recurrente(rid)
        if not row:
            self.refresh()
            return
        if not dialogs.confirm_delete(
            self.app.root,
            f"¿Eliminar la plantilla recurrente «{row['descripcion']}»?\nLos movimientos ya generados no se borran.",
        ):
            return
        try:
            models.eliminar_recurrente(rid)
            self.refresh()
            self._toast("Plantilla recurrente eliminada", "info")
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _procesar(self) -> None:
        try:
            resultados = models.procesar_recurrentes()
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)
            return
        creados = [r for r in resultados if r.get("movimiento_id")]
        errores = [r for r in resultados if r.get("error")]
        self.refresh()
        if errores:
            detalle = "\n".join(f"• {e.get('fecha', '')}: {e['error']}" for e in errores[:5])
            titulo = f"Se crearon {len(creados)} movimiento(s), pero {len(errores)} no se pudieron registrar:"
            if creados or errores:
                from tkinter import messagebox

                messagebox.showwarning("Recurrentes", f"{titulo}\n{detalle}", parent=self.app.root)
            self._toast(f"{len(creados)} creado(s) · {len(errores)} con error", "warning" if not creados else "info")
        elif creados:
            self._toast(f"{len(creados)} movimiento(s) recurrente(s) creado(s)")
        else:
            self._toast("No hay movimientos recurrentes vencidos", "info")
