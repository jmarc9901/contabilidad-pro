"""Vista compartida de movimientos (ingresos y egresos) con filtros, totales y acciones."""

from __future__ import annotations

import datetime as dt
import tkinter as tk
from tkinter import messagebox, ttk

from .. import fechas, models, numeros, reports
from . import dialogs
from .widgets import (
    FONT,
    DateEntry,
    RoundedPanel,
    field,
    make_tree,
    money,
    round_button,
    show_toast,
)


class MovimientosView:
    tipo = "ingreso"  # "ingreso" | "egreso"

    def __init__(self, app):
        self.app = app
        self.PAGE = 100
        self.page = 0
        self.tree = None
        self.search = None

    # ---- configuración según el tipo ------------------------------------
    @property
    def _tabla(self) -> str:
        return "ingresos" if self.tipo == "ingreso" else "egresos"

    @property
    def _es_ingreso(self) -> bool:
        return self.tipo == "ingreso"

    def _terms(self) -> dict:
        return self.app.kind.get("terms", {})

    def _titulo_lista(self) -> str:
        t = self._terms()
        return t.get("ingresos" if self._es_ingreso else "egresos", "Ingresos" if self._es_ingreso else "Egresos")

    def _singular(self) -> str:
        t = self._terms()
        return t.get("ingreso_singular" if self._es_ingreso else "egreso_singular", "ingreso" if self._es_ingreso else "egreso")

    def _cats(self) -> list[str]:
        rows = models.listar_categorias_ingresos() if self._es_ingreso else models.listar_categorias_egresos()
        return [r["nombre"] for r in rows] or (["Otros"])

    def _crear(self, fecha, desc, monto, cat, notas="", contacto_id=None):
        fn = models.crear_ingreso if self._es_ingreso else models.crear_egreso
        return fn(fecha, desc, monto, cat, notas=notas, contacto_id=contacto_id)

    def _listar(self, **kw):
        return (models.listar_ingresos if self._es_ingreso else models.listar_egresos)(**kw)

    def _contar(self, **kw):
        return (models.contar_ingresos if self._es_ingreso else models.contar_egresos)(**kw)

    def _sumar(self, **kw):
        return (models.sumar_ingresos if self._es_ingreso else models.sumar_egresos)(**kw)

    def _get(self, rid):
        return (models.get_ingreso if self._es_ingreso else models.get_egreso)(rid)

    def _actualizar(self, rid, **data):
        return (models.actualizar_ingreso if self._es_ingreso else models.actualizar_egreso)(rid, **data)

    def _eliminar_reg(self, rid):
        return (models.eliminar_ingreso if self._es_ingreso else models.eliminar_egreso)(rid)

    def _toast(self, msg, kind="success"):
        show_toast(self.app.root, self.app.COLORS, msg, kind)

    # ---- render ----------------------------------------------------------
    def render(self) -> None:
        colors = self.app.COLORS
        config = self.app.config
        work = self.app.work_area
        self.app.search_focus_widget = None
        if self._es_ingreso:
            self.app.set_header(self._titulo_lista(), "Anota el dinero que entra y encuéntralo cuando quieras")
        else:
            self.app.set_header(self._titulo_lista(), "Anota el dinero que sale y controla en qué se va")

        cats = self._cats()

        # --- Registro rápido ------------------------------------------------
        form_panel = RoundedPanel(work, colors, radius=18, padding=16)
        form_panel.pack(fill=tk.X, pady=(0, 12))
        form = form_panel.body
        head = tk.Frame(form, bg=colors["bg_card"])
        head.pack(fill=tk.X)
        tk.Label(
            head,
            text=f"Nuevo {self._singular()}",
            font=(FONT, 13, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(side=tk.LEFT)
        tk.Label(
            head,
            text="  Escriba la fecha como hoy, ayer o 12/05 · Enter para guardar",
            font=(FONT, 8),
            bg=colors["bg_card"],
            fg=colors["text_muted"],
        ).pack(side=tk.LEFT, pady=(4, 0))
        row = tk.Frame(form, bg=colors["bg_card"])
        row.pack(fill=tk.X, pady=(10, 0))

        col_fecha = tk.Frame(row, bg=colors["bg_card"])
        col_fecha.pack(side=tk.LEFT, padx=(0, 10))
        tk.Label(col_fecha, text="Fecha", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            anchor=tk.W, pady=(0, 4)
        )
        self.fecha = DateEntry(col_fecha, colors, width=10, value=dt.date.today().strftime("%Y-%m-%d"))
        self.fecha.pack()

        self.desc = field(row, colors, "¿Qué fue?" if self._es_ingreso else "¿En qué?", 26)
        self.monto = field(row, colors, "¿Cuánto?", 10)

        col_cat = tk.Frame(row, bg=colors["bg_card"])
        col_cat.pack(side=tk.LEFT, padx=(0, 12))
        tk.Label(col_cat, text="Categoría", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            anchor=tk.W, pady=(0, 4)
        )
        self.cat = ttk.Combobox(col_cat, values=cats, width=14, font=(FONT, 10))
        self.cat.set(cats[0])
        self.cat.pack(ipady=5)

        btn_wrap = tk.Frame(row, bg=colors["bg_card"])
        btn_wrap.pack(side=tk.LEFT, padx=(2, 0), pady=(22, 0))
        round_button(
            btn_wrap,
            "Guardar",
            colors,
            self._guardar_rapido,
            kind="success" if self._es_ingreso else "danger",
            height=38,
            padx=18,
        ).pack()

        for w in (self.desc, self.monto):
            w.bind("<Return>", lambda _e: self._guardar_rapido())

        # --- Listado y filtros ----------------------------------------------
        list_panel = RoundedPanel(work, colors, radius=18, padding=8)
        list_panel.pack(fill=tk.BOTH, expand=True)
        body = list_panel.body

        bar = tk.Frame(body, bg=colors["bg_card"])
        bar.pack(fill=tk.X, padx=10, pady=(8, 4))
        tk.Label(bar, text="Buscar", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(side=tk.LEFT)
        self.search = tk.Entry(
            bar,
            font=(FONT, 10),
            bg=colors["input_bg"],
            fg=colors["text_primary"],
            relief=tk.FLAT,
            width=24,
            insertbackground=colors["text_primary"],
            highlightthickness=1,
            highlightbackground=colors["input_bg"],
            highlightcolor=colors["primary"],
        )
        self.search.pack(side=tk.LEFT, padx=8, ipady=5)
        self.search.bind("<KeyRelease>", lambda _e: self._filtrar())
        self.app.search_focus_widget = self.search

        tk.Label(bar, text="Período", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            side=tk.LEFT, padx=(6, 4)
        )
        self.periodo = ttk.Combobox(
            bar, values=["Todo", "Este mes", "Mes anterior", "Últimos 30 días", "Este año"], width=13, state="readonly", font=(FONT, 10)
        )
        self.periodo.set("Todo")
        self.periodo.pack(side=tk.LEFT)
        self.periodo.bind("<<ComboboxSelected>>", lambda _e: self._filtrar())

        tk.Label(bar, text="Categoría", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            side=tk.LEFT, padx=(10, 4)
        )
        self.filtro_cat = ttk.Combobox(bar, values=["Todas"] + cats, width=14, state="readonly", font=(FONT, 10))
        self.filtro_cat.set("Todas")
        self.filtro_cat.pack(side=tk.LEFT)
        self.filtro_cat.bind("<<ComboboxSelected>>", lambda _e: self._filtrar())

        round_button(bar, "Actualizar", colors, self.refresh, kind="secondary", height=32, font_size=9, bold=False, padx=10).pack(
            side=tk.RIGHT, padx=(6, 0)
        )

        bar2 = tk.Frame(body, bg=colors["bg_card"])
        bar2.pack(fill=tk.X, padx=10, pady=(4, 4))
        for texto, cmd in (
            ("Editar", self._editar),
            ("Eliminar", self._eliminar),
            ("Exportar CSV", self._exportar_csv),
            ("Importar CSV…", self._importar_csv),
        ):
            round_button(bar2, texto, colors, cmd, kind="secondary", height=34, font_size=9, bold=False, padx=12).pack(
                side=tk.LEFT, padx=(0, 6)
            )
        self.total_label = tk.Label(bar2, text="", font=(FONT, 9, "bold"), bg=colors["bg_card"], fg=colors["text_secondary"])
        self.total_label.pack(side=tk.RIGHT, padx=(8, 2))

        cols = ("ID", "Fecha", "Descripción", "Monto", "Categoría", "Contacto", "Notas")
        self.tree = make_tree(
            body,
            cols,
            colors,
            col_widths={
                "ID": 46,
                "Fecha": 90,
                "Descripción": 230,
                "Monto": 110,
                "Categoría": 120,
                "Contacto": 130,
                "Notas": 140,
            },
        )
        self.tree.bind("<Double-1>", lambda _e: self._editar())
        self.tree.bind("<Delete>", lambda _e: self._eliminar())

        pager = tk.Frame(body, bg=colors["bg_card"])
        pager.pack(fill=tk.X, padx=14, pady=(2, 8))
        self.pager_label = tk.Label(pager, text="", bg=colors["bg_card"], fg=colors["text_secondary"], font=(FONT, 9))
        self.pager_label.pack(side=tk.RIGHT)
        round_button(pager, "‹ Anterior", colors, self._prev_page, kind="secondary", height=32, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(pager, "Siguiente ›", colors, self._next_page, kind="secondary", height=32, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT
        )

        self._aplicar_busqueda_pendiente()
        self.refresh()

    def _aplicar_busqueda_pendiente(self) -> None:
        pend = self.app.consumir_busqueda(self.tipo)
        if not pend:
            return
        if pend.get("q"):
            self.search.delete(0, tk.END)
            self.search.insert(0, pend["q"])
        self.page = 0

    def _filtrar(self) -> None:
        self.page = 0
        self.refresh()

    def _filtros(self) -> dict:
        q = self.search.get().strip() if self.search is not None else ""
        preset = {
            "Todo": None,
            "Este mes": "mes",
            "Mes anterior": "mes_anterior",
            "Últimos 30 días": "30d",
            "Este año": "anio",
        }.get(self.periodo.get() if hasattr(self, "periodo") else "Todo")
        fi, ff = (None, None)
        if preset:
            try:
                fi, ff = fechas.rango_periodo(preset)
            except ValueError:
                fi, ff = None, None
        cat = self.filtro_cat.get() if hasattr(self, "filtro_cat") else "Todas"
        categoria = None if not cat or cat == "Todas" else cat
        return {"q": q, "fecha_ini": fi, "fecha_fin": ff, "categoria": categoria}

    def _recargar_categorias(self) -> None:
        cats = self._cats()
        if hasattr(self, "cat"):
            self.cat.configure(values=cats)
        if hasattr(self, "filtro_cat"):
            actual = self.filtro_cat.get()
            self.filtro_cat.configure(values=["Todas"] + cats)
            self.filtro_cat.set(actual if actual in (["Todas"] + cats) else "Todas")

    def _monto_cell(self, r) -> str:
        """Monto en la moneda del espacio; si fue en divisa, muestra también el original."""
        config = self.app.config
        txt = money(config, r["monto"])
        try:
            claves = r.keys()
        except AttributeError:
            claves = []
        if "moneda" in claves and r["moneda"] and r["monto_original"] is not None:
            dec = int(config.get("decimal_places", 2))
            orig = numeros.formatear_moneda(
                int(r["monto_original"]), str(r["moneda"]), dec, centavos_entrada=True
            )
            txt = f"{txt} ({orig})"
        return txt

    def refresh(self) -> None:
        if self.tree is None:
            return
        self.tree.delete(*self.tree.get_children())
        f = self._filtros()
        total = self._contar(**f)
        pag = max(1, -(-total // self.PAGE))
        self.page = max(0, min(self.page, pag - 1))
        for r in self._listar(limit=self.PAGE, offset=self.page * self.PAGE, **f):
            self.tree.insert(
                "",
                tk.END,
                iid=str(r["id"]),
                values=(
                    r["id"],
                    r["fecha"],
                    r["descripcion"],
                    self._monto_cell(r),
                    r["categoria"] or "",
                    r["contacto_nombre"] or "",
                    r["notas"] or "",
                ),
            )
        suma = self._sumar(**f)
        self.pager_label.config(text=f"Página {self.page + 1} de {pag} — {total} registros")
        if hasattr(self, "total_label"):
            self.total_label.config(text=f"Total filtrado: {money(self.app.config, suma)}  ·  {total} registros")

        pend = getattr(self.app, "pending_search", None)
        if pend and pend.get("nav") == self.tipo and pend.get("id") is not None:
            iid = str(pend["id"])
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
        total = self._contar(**self._filtros())
        if self.page + 1 < max(1, -(-total // self.PAGE)):
            self.page += 1
            self.refresh()

    def _guardar_rapido(self) -> None:
        try:
            fecha_iso = fechas.parse_fecha(self.fecha.get())
            desc = self.desc.get().strip()
            monto_txt = self.monto.get().strip()
            if not desc:
                raise ValueError("Escriba una descripción breve")
            if not monto_txt:
                raise ValueError("Escriba el monto")
            cat = (self.cat.get() or "Otros").strip() or "Otros"
            rid = self._crear(fecha_iso, desc, monto_txt, cat)
            self._registrar_categoria_si_nueva(cat)
            self.desc.delete(0, tk.END)
            self.monto.delete(0, tk.END)
            self.fecha.set(dt.date.today().strftime("%Y-%m-%d"))
            self.refresh()
            self._recargar_categorias()
            row = self._get(rid)
            monto_fmt = money(self.app.config, row["monto"]) if row else ""
            self._toast(f"{self._singular().capitalize()} guardado: {monto_fmt} · {cat}")
            self.desc.focus_set()
        except Exception as e:
            dialogs.show_error(self.app.root, e)

    def _registrar_categoria_si_nueva(self, cat: str) -> None:
        if cat in self._cats():
            return
        try:
            if self._es_ingreso:
                models.agregar_categoria_ingreso(cat)
            else:
                models.agregar_categoria_egreso(cat)
        except Exception:
            pass

    def _selected_id(self):
        sel = self.tree.selection() if self.tree is not None else ()
        if not sel:
            self._toast("Seleccione un registro de la tabla", "warning")
            return None
        try:
            return int(sel[0])
        except (TypeError, ValueError):
            try:
                return int(self.tree.item(sel[0])["values"][0])
            except Exception:
                return None

    def _editar(self) -> None:
        rid = self._selected_id()
        if rid is None:
            return
        row = self._get(rid)
        if not row:
            self._toast("El registro ya no existe", "warning")
            self.refresh()
            return
        cats = self._cats()
        if row["categoria"] and row["categoria"] not in cats:
            cats.append(row["categoria"])
        contactos = models.listar_contactos()

        def on_save(data):
            self._actualizar(rid, **data)
            self.refresh()
            self._recargar_categorias()
            self._toast("Movimiento actualizado")

        dialogs.movimiento_dialog(
            self.app.root,
            self.app.COLORS,
            self.app.config,
            f"Editar {self._singular()}",
            cats,
            contactos,
            dict(row),
            on_save,
            tipo=self.tipo,
        )

    def _eliminar(self) -> None:
        rid = self._selected_id()
        if rid is None:
            return
        row = self._get(rid)
        if not row:
            self.refresh()
            return
        msg = f"¿Eliminar «{row['descripcion']}» por {money(self.app.config, row['monto'])}?"
        if not dialogs.confirm_delete(self.app.root, msg):
            return
        try:
            self._eliminar_reg(rid)
            self.refresh()
            self._toast("Registro eliminado", "info")
        except Exception as e:
            dialogs.show_error(self.app.root, e)

    def _exportar_csv(self) -> None:
        try:
            f = self._filtros()
            path = reports.exportar_csv_tabla(
                self._tabla,
                None,
                q=f["q"],
                fecha_ini=f["fecha_ini"],
                fecha_fin=f["fecha_fin"],
                categoria=f["categoria"],
            )
            self._toast(f"CSV exportado: {path.name} en {path.parent}", "success", )
        except Exception as e:
            dialogs.show_error(self.app.root, e)

    def _importar_csv(self) -> None:
        self.app.abrir_importador(tipo_inicial=self.tipo)
