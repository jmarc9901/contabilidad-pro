"""Configuración: empresa, preferencias, apariencia, categorías, respaldos y ayuda."""

from __future__ import annotations

import os
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, simpledialog, ttk

from .. import __version__, backup, importers, logging_setup, models, profiles, reports
from ..config import save_config
from ..paths import data_dir, db_path, export_dir, open_data_folder
from . import dialogs
from .widgets import (
    FONT,
    RoundedPanel,
    ScrollableFrame,
    make_entry,
    round_button,
    texto_a_valor,
)

ACCENT_SWATCHES = [
    ("#4F46E5", "Índigo"),
    ("#059669", "Esmeralda"),
    ("#2563EB", "Azul"),
    ("#7C3AED", "Violeta"),
    ("#DB2777", "Rosa"),
    ("#EA580C", "Naranja"),
    ("#0D9488", "Turquesa"),
    ("#475569", "Pizarra"),
]


def _tamano_legible(n: int) -> str:
    try:
        n = float(n or 0)
    except (TypeError, ValueError):
        return "0 KB"
    if n >= 1024 * 1024:
        return f"{n / (1024 * 1024):.1f} MB"
    return f"{n / 1024:.0f} KB"


class ConfigView:
    def __init__(self, app):
        self.app = app
        self.cats_wrap = None
        self.backups_box = None
        self._vars: dict[str, tk.Variable] = {}

    # ------------------------------------------------------------------
    # Render
    # ------------------------------------------------------------------
    def render(self) -> None:
        app = self.app
        colors = app.COLORS
        work = app.work_area
        terms = app.kind.get("terms", {})
        app.set_header(
            terms.get("config", "Configuración"),
            "Empresa, apariencia, categorías, respaldos y herramientas",
        )
        app.search_focus_widget = None

        scroll = ScrollableFrame(work, colors, bg_key="bg_main")
        scroll.pack(fill=tk.BOTH, expand=True)
        inner = scroll.inner
        self.inner = inner

        self._seccion_empresa(inner)
        self._seccion_preferencias(inner)
        self._seccion_apariencia(inner)
        self._seccion_categorias(inner)
        self._seccion_respaldos(inner)
        self._seccion_datos(inner)
        self._seccion_ayuda(inner)

        tk.Label(
            inner,
            text=f"Contabilidad Pro {__version__} · 100% offline · Sus datos nunca salen de este equipo",
            font=(FONT, 8),
            bg=colors["bg_main"],
            fg=colors["text_muted"],
        ).pack(anchor=tk.W, pady=(0, 10))

    # ------------------------------------------------------------------
    # Helpers de construcción
    # ------------------------------------------------------------------
    def _panel(self, parent, titulo: str, subtitulo: str = "") -> tk.Frame:
        colors = self.app.COLORS
        panel = RoundedPanel(parent, colors, radius=16, padding=16)
        panel.pack(fill=tk.X, pady=(0, 12))
        body = panel.body
        tk.Label(
            body,
            text=titulo,
            font=(FONT, 13, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(anchor=tk.W)
        if subtitulo:
            tk.Label(
                body,
                text=subtitulo,
                font=(FONT, 9),
                bg=colors["bg_card"],
                fg=colors["text_secondary"],
                justify=tk.LEFT,
                wraplength=860,
            ).pack(anchor=tk.W, pady=(2, 8))
        else:
            tk.Frame(body, bg=colors["bg_card"], height=8).pack()
        return body

    def _fila_entry(self, parent, label: str, value: str, width: int = 44, hint: str = "") -> tk.Entry:
        colors = self.app.COLORS
        row = tk.Frame(parent, bg=colors["bg_card"])
        row.pack(fill=tk.X, pady=4)
        tk.Label(
            row,
            text=label,
            font=(FONT, 9),
            bg=colors["bg_card"],
            fg=colors["text_secondary"],
            width=28,
            anchor=tk.W,
        ).pack(side=tk.LEFT)
        e = make_entry(row, colors, width=width, font_size=10)
        e.insert(0, value or "")
        e.pack(side=tk.LEFT, ipady=6)
        if hint:
            tk.Label(row, text=hint, font=(FONT, 8), bg=colors["bg_card"], fg=colors["text_muted"]).pack(
                side=tk.LEFT, padx=(8, 0)
            )
        return e

    def _check(self, parent, label: str, key: str, value: bool) -> tk.BooleanVar:
        colors = self.app.COLORS
        var = tk.BooleanVar(value=bool(value))
        self._vars[key] = var
        tk.Checkbutton(
            parent,
            text=label,
            variable=var,
            bg=colors["bg_card"],
            fg=colors["text_primary"],
            selectcolor=colors["input_bg"],
            activebackground=colors["bg_card"],
            activeforeground=colors["text_primary"],
            font=(FONT, 9),
            anchor=tk.W,
        ).pack(anchor=tk.W, pady=3)
        return var

    # ------------------------------------------------------------------
    # 1) Empresa y recibos
    # ------------------------------------------------------------------
    def _seccion_empresa(self, parent) -> None:
        app = self.app
        colors = app.COLORS
        cfg = app.config
        body = self._panel(
            parent,
            "Datos de la empresa y recibos",
            "Aparecen en los recibos y reportes PDF. El nombre también identifica su espacio contable.",
        )
        self.company = self._fila_entry(body, "Nombre", app.profile.get("name", cfg.get("company_name", "")), 44)
        self.address = self._fila_entry(body, "Dirección", cfg.get("company_address", ""), 44)
        self.phone = self._fila_entry(body, "Teléfono", cfg.get("company_phone", ""), 24)
        self.email = self._fila_entry(body, "Correo electrónico", cfg.get("company_email", ""), 30)
        self.tax_id = self._fila_entry(
            body, "NIT / ID fiscal / Registro", cfg.get("company_tax_id", ""), 26, "Opcional"
        )

        # Logo
        row_logo = tk.Frame(body, bg=colors["bg_card"])
        row_logo.pack(fill=tk.X, pady=4)
        tk.Label(
            row_logo,
            text="Logo para PDF (opcional)",
            font=(FONT, 9),
            bg=colors["bg_card"],
            fg=colors["text_secondary"],
            width=28,
            anchor=tk.W,
        ).pack(side=tk.LEFT)
        self.logo = make_entry(row_logo, colors, width=34, font_size=9)
        self.logo.insert(0, cfg.get("company_logo", "") or "")
        self.logo.pack(side=tk.LEFT, ipady=6)
        round_button(
            row_logo, "Elegir…", colors, self._elegir_logo, kind="secondary", height=30, font_size=8, bold=False, padx=10
        ).pack(side=tk.LEFT, padx=(6, 0))
        round_button(
            row_logo, "Quitar", colors, lambda: self._limpiar_entry(self.logo), kind="ghost", height=30, font_size=8, bold=False, padx=8
        ).pack(side=tk.LEFT, padx=(4, 0))

        self.footer = self._fila_entry(
            body, "Texto al pie del recibo", cfg.get("receipt_footer", ""), 44
        )

        btns = tk.Frame(body, bg=colors["bg_card"])
        btns.pack(fill=tk.X, pady=(10, 2))
        round_button(btns, "Guardar cambios", colors, self._save, kind="primary", height=38, padx=18).pack(side=tk.LEFT)
        tk.Label(
            btns,
            text="Los cambios de moneda y decimales se aplican a todos los montos mostrados.",
            font=(FONT, 8),
            bg=colors["bg_card"],
            fg=colors["text_muted"],
        ).pack(side=tk.LEFT, padx=(12, 0))

    @staticmethod
    def _limpiar_entry(entry: tk.Entry) -> None:
        entry.delete(0, tk.END)

    def _elegir_logo(self) -> None:
        try:
            path = filedialog.askopenfilename(
                parent=self.app.root,
                title="Elegir logo",
                filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.bmp *.gif *.ico"), ("Todos", "*.*")],
            )
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)
            return
        if path:
            self.logo.delete(0, tk.END)
            self.logo.insert(0, path)

    # ------------------------------------------------------------------
    # 2) Preferencias
    # ------------------------------------------------------------------
    def _seccion_preferencias(self, parent) -> None:
        app = self.app
        colors = app.COLORS
        cfg = app.config
        body = self._panel(
            parent,
            "Moneda y preferencias",
            "Formato de los montos, alertas de vencimiento, respaldo automático e impuestos.",
        )

        fila = tk.Frame(body, bg=colors["bg_card"])
        fila.pack(fill=tk.X, pady=4)
        tk.Label(
            fila, text="Moneda (símbolo o código)", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"], width=28, anchor=tk.W
        ).pack(side=tk.LEFT)
        self.currency = make_entry(fila, colors, width=8, font_size=10)
        self.currency.insert(0, str(cfg.get("currency", "$") or "$"))
        self.currency.pack(side=tk.LEFT, ipady=6)
        tk.Label(fila, text="Ej.: $, CUP, USD, EUR", font=(FONT, 8), bg=colors["bg_card"], fg=colors["text_muted"]).pack(
            side=tk.LEFT, padx=(8, 18)
        )
        tk.Label(
            fila, text="Decimales", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]
        ).pack(side=tk.LEFT, padx=(0, 6))
        self.decimals = tk.StringVar(value=str(int(cfg.get("decimal_places", 2))))
        cb = ttk.Combobox(fila, textvariable=self.decimals, values=["0", "1", "2"], state="readonly", width=4, font=(FONT, 10))
        cb.pack(side=tk.LEFT, ipady=4)

        fila2 = tk.Frame(body, bg=colors["bg_card"])
        fila2.pack(fill=tk.X, pady=4)
        tk.Label(
            fila2, text="Días de aviso antes de vencer", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"], width=28, anchor=tk.W
        ).pack(side=tk.LEFT)
        self.alert_days = make_entry(fila2, colors, width=6, font_size=10)
        self.alert_days.insert(0, str(cfg.get("alert_days", 7)))
        self.alert_days.pack(side=tk.LEFT, ipady=6)
        tk.Label(fila2, text="Para cobros y pagos próximos a vencer", font=(FONT, 8), bg=colors["bg_card"], fg=colors["text_muted"]).pack(
            side=tk.LEFT, padx=(8, 18)
        )
        tk.Label(fila2, text="Respaldos a conservar", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        self.backup_keep = make_entry(fila2, colors, width=5, font_size=10)
        self.backup_keep.insert(0, str(cfg.get("backup_keep", 10)))
        self.backup_keep.pack(side=tk.LEFT, ipady=6)

        fila3 = tk.Frame(body, bg=colors["bg_card"])
        fila3.pack(fill=tk.X, pady=4)
        tk.Label(
            fila3, text="Tasa de impuestos estimada (%)", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"], width=28, anchor=tk.W
        ).pack(side=tk.LEFT)
        self.tax_rate = make_entry(fila3, colors, width=6, font_size=10)
        self.tax_rate.insert(0, f"{float(cfg.get('tax_rate', 0) or 0):g}")
        self.tax_rate.pack(side=tk.LEFT, ipady=6)
        tk.Label(fila3, text="Calcular sobre", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            side=tk.LEFT, padx=(18, 6)
        )
        self.tax_base = tk.StringVar(value=str(cfg.get("tax_base", "ingresos") or "ingresos"))
        cb_base = ttk.Combobox(
            fila3, textvariable=self.tax_base, values=["ingresos", "utilidad"], state="readonly", width=10, font=(FONT, 10)
        )
        cb_base.pack(side=tk.LEFT, ipady=4)
        tk.Label(fila3, text="Orientativo (0 = desactivado)", font=(FONT, 8), bg=colors["bg_card"], fg=colors["text_muted"]).pack(
            side=tk.LEFT, padx=(8, 0)
        )

        self._check(body, "Crear copia de seguridad automática al cerrar la aplicación", "auto_backup", bool(cfg.get("auto_backup", True)))
        self._check(body, "Mostrar consejos útiles en el resumen", "show_tips", bool(cfg.get("show_tips", True)))

        btns = tk.Frame(body, bg=colors["bg_card"])
        btns.pack(fill=tk.X, pady=(10, 2))
        round_button(btns, "Guardar cambios", colors, self._save, kind="primary", height=38, padx=18).pack(side=tk.LEFT)

    # ------------------------------------------------------------------
    # 3) Apariencia
    # ------------------------------------------------------------------
    def _seccion_apariencia(self, parent) -> None:
        app = self.app
        colors = app.COLORS
        cfg = app.config
        body = self._panel(
            parent,
            "Apariencia",
            "Elija el color de acento y el modo claro u oscuro. La aplicación se reiniciará para aplicar el cambio.",
        )
        actual = str(cfg.get("primary_color", "#4F46E5") or "#4F46E5").lower()
        sw = tk.Frame(body, bg=colors["bg_card"])
        sw.pack(anchor=tk.W, pady=(2, 10))
        for hexc, nombre in ACCENT_SWATCHES:
            col = tk.Frame(sw, bg=colors["bg_card"])
            col.pack(side=tk.LEFT, padx=(0, 12))
            cv = tk.Canvas(col, width=40, height=40, bg=colors["bg_card"], highlightthickness=0, cursor="hand2")
            cv.pack()
            cv.create_oval(3, 3, 37, 37, fill=hexc, outline=colors["text_primary"] if hexc == actual else hexc, width=3 if hexc == actual else 1)
            if hexc == actual:
                cv.create_text(20, 20, text="✓", fill="#FFFFFF", font=(FONT, 12, "bold"))
            cv.bind("<Button-1>", lambda _e, h=hexc, n=nombre: self._cambiar_acento(h, n))
            tk.Label(col, text=nombre, font=(FONT, 8), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(pady=(3, 0))

        fila = tk.Frame(body, bg=colors["bg_card"])
        fila.pack(anchor=tk.W)
        round_button(
            fila,
            "Cambiar a modo oscuro" if not app.is_dark else "Cambiar a modo claro",
            colors,
            app.toggle_theme,
            kind="secondary",
            height=36,
            font_size=9,
            bold=False,
            padx=14,
        ).pack(side=tk.LEFT)
        tk.Label(
            fila,
            text=f"Modo actual: {'oscuro' if app.is_dark else 'claro'}  ·  Color de acento: {actual}",
            font=(FONT, 8),
            bg=colors["bg_card"],
            fg=colors["text_muted"],
        ).pack(side=tk.LEFT, padx=(12, 0))

    def _cambiar_acento(self, hexc: str, nombre: str) -> None:
        app = self.app
        app.config["primary_color"] = hexc
        try:
            save_config(app.config)
        except Exception as exc:
            dialogs.show_error(app.root, exc)
            return
        app.toast(f"Color de acento «{nombre}» aplicado. Reiniciando…", "info", duration=1800)
        app.reiniciar()

    # ------------------------------------------------------------------
    # 4) Categorías
    # ------------------------------------------------------------------
    def _seccion_categorias(self, parent) -> None:
        app = self.app
        colors = app.COLORS
        body = self._panel(
            parent,
            "Categorías",
            "Organice sus ingresos y gastos. Al renombrar o eliminar una categoría, los movimientos existentes se actualizan automáticamente.",
        )
        self.cats_wrap = tk.Frame(body, bg=colors["bg_card"])
        self.cats_wrap.pack(fill=tk.X)
        self._redibujar_categorias()

    def _redibujar_categorias(self) -> None:
        if self.cats_wrap is None:
            return
        colors = self.app.COLORS
        for w in self.cats_wrap.winfo_children():
            w.destroy()
        cols = tk.Frame(self.cats_wrap, bg=colors["bg_card"])
        cols.pack(fill=tk.X)
        for i, (tipo, titulo) in enumerate([("ingreso", "Categorías de ingresos"), ("egreso", "Categorías de gastos")]):
            col = tk.Frame(cols, bg=colors["bg_card"])
            col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0 if i == 0 else 14, 14 if i == 0 else 0))
            tk.Label(col, text=titulo, font=(FONT, 10, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]).pack(
                anchor=tk.W, pady=(0, 6)
            )
            try:
                cats = models.nombres_categorias(tipo)
            except Exception:
                cats = []
            if not cats:
                tk.Label(col, text="Sin categorías", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
                    anchor=tk.W, pady=2
                )
            for nombre in cats:
                fila = tk.Frame(col, bg=colors["bg_card"])
                fila.pack(fill=tk.X, pady=1)
                tk.Label(
                    fila, text=nombre, font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_primary"], anchor=tk.W
                ).pack(side=tk.LEFT, fill=tk.X, expand=True)
                round_button(
                    fila, "Renombrar", colors, lambda t=tipo, n=nombre: self._renombrar_categoria(t, n),
                    kind="ghost", height=26, font_size=8, bold=False, padx=6,
                ).pack(side=tk.RIGHT)
                round_button(
                    fila, "Eliminar", colors, lambda t=tipo, n=nombre: self._eliminar_categoria(t, n),
                    kind="ghost", height=26, font_size=8, bold=False, padx=6,
                ).pack(side=tk.RIGHT)

            # Agregar
            add_row = tk.Frame(col, bg=colors["bg_card"])
            add_row.pack(fill=tk.X, pady=(8, 0))
            e = make_entry(add_row, colors, width=22, font_size=9)
            e.pack(side=tk.LEFT, ipady=5, fill=tk.X, expand=True)
            round_button(
                add_row, "+ Agregar", colors, lambda t=tipo, entry=e: self._agregar_categoria(t, entry),
                kind="primary", height=30, font_size=8, padx=10,
            ).pack(side=tk.LEFT, padx=(6, 0))
            e.bind("<Return>", lambda _e, t=tipo, entry=e: self._agregar_categoria(t, entry))

    def _agregar_categoria(self, tipo: str, entry: tk.Entry) -> None:
        nombre = entry.get().strip()
        if not nombre:
            dialogs.show_error(self.app.root, "Escriba el nombre de la nueva categoría")
            return
        try:
            if tipo == "ingreso":
                models.agregar_categoria_ingreso(nombre)
            else:
                models.agregar_categoria_egreso(nombre)
            self.app.toast(f"Categoría «{nombre}» agregada")
            self._redibujar_categorias()
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _renombrar_categoria(self, tipo: str, nombre: str) -> None:
        try:
            nuevo = dialogs.prompt_text(
                self.app.root, "Renombrar categoría", f"Nuevo nombre para «{nombre}»:", initial=nombre
            )
            if nuevo is None:
                return
            nuevo = nuevo.strip()
            if not nuevo or nuevo == nombre:
                return
            models.renombrar_categoria(tipo, nombre, nuevo)
            self.app.toast(f"Categoría renombrada a «{nuevo}»")
            self._redibujar_categorias()
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _eliminar_categoria(self, tipo: str, nombre: str) -> None:
        colors = self.app.COLORS
        try:
            cats = [c for c in models.nombres_categorias(tipo) if c != nombre]
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)
            return
        if not cats:
            dialogs.show_error(self.app.root, "Debe existir al menos otra categoría para reasignar los movimientos.")
            return
        if "Otros" in cats:
            cats.remove("Otros")
            cats.insert(0, "Otros")
        dlg = dialogs.FormDialog(
            self.app.root,
            colors,
            f"Eliminar categoría «{nombre}»",
            480,
            320,
            subtitle="Los movimientos, presupuestos y recurrentes de esta categoría se moverán a la categoría que elija. No se puede deshacer.",
        )
        combo = dlg.add_combo("Mover a la categoría", cats, cats[0], readonly=True)

        def save():
            reemplazo = (combo.get() or "").strip() or cats[0]
            models.eliminar_categoria(tipo, nombre, reemplazo)
            self.app.toast(f"Categoría «{nombre}» eliminada; movimientos movidos a «{reemplazo}»", duration=3600)
            self._redibujar_categorias()
            return True

        dlg.set_save(save)

    # ------------------------------------------------------------------
    # 5) Respaldos
    # ------------------------------------------------------------------
    def _seccion_respaldos(self, parent) -> None:
        app = self.app
        colors = app.COLORS
        body = self._panel(
            parent,
            "Respaldos y restauración",
            "Las copias se guardan en una carpeta segura dentro de sus datos. Los respaldos portables (.zip) se pueden llevar en USB; puede protegerlos con contraseña (AES-256).",
        )
        info = tk.Frame(body, bg=colors["bg_card"])
        info.pack(fill=tk.X, pady=(0, 8))
        try:
            carpeta = backup.carpeta_backups()
            total = backup.tamano_total_backups()
        except Exception:
            carpeta, total = Path(""), 0
        tk.Label(
            info,
            text=f"Carpeta: {carpeta}  ·  Tamaño total: {_tamano_legible(total)}",
            font=(FONT, 8),
            bg=colors["bg_card"],
            fg=colors["text_muted"],
            anchor=tk.W,
            justify=tk.LEFT,
            wraplength=860,
        ).pack(anchor=tk.W, pady=(0, 6))

        b1 = tk.Frame(body, bg=colors["bg_card"])
        b1.pack(fill=tk.X, pady=(0, 6))
        round_button(b1, "Crear copia ahora", colors, self._do_backup, kind="success", height=36, font_size=9, padx=14).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(b1, "Exportar respaldo portable…", colors, self._do_portable, kind="warning", height=36, font_size=9, padx=14).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(b1, "Importar respaldo portable…", colors, self._do_import_portable, kind="secondary", height=36, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(b1, "Abrir carpeta de respaldos", colors, self._abrir_carpeta_backups, kind="secondary", height=36, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT
        )

        tk.Label(body, text="Copias disponibles", font=(FONT, 10, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]).pack(
            anchor=tk.W, pady=(6, 4)
        )
        self.backups_box = tk.Frame(body, bg=colors["bg_card"])
        self.backups_box.pack(fill=tk.X)
        self._redibujar_backups()

    def _abrir_carpeta_backups(self) -> None:
        try:
            carpeta = backup.carpeta_backups()
            carpeta.mkdir(parents=True, exist_ok=True)
            if os.name == "nt":
                os.startfile(str(carpeta))  # noqa: S606
            else:
                open_data_folder()
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _redibujar_backups(self) -> None:
        if self.backups_box is None:
            return
        colors = self.app.COLORS
        for w in self.backups_box.winfo_children():
            w.destroy()
        try:
            copias = backup.listar_backups()[:20]
        except Exception:
            copias = []
        if not copias:
            tk.Label(
                self.backups_box,
                text="Todavía no hay copias de seguridad. Pulse «Crear copia ahora».",
                font=(FONT, 9),
                bg=colors["bg_card"],
                fg=colors["text_secondary"],
            ).pack(anchor=tk.W, pady=4)
            return
        for p in copias:
            info = backup.info_backup(p)
            fila = tk.Frame(self.backups_box, bg=colors["bg_card"])
            fila.pack(fill=tk.X, pady=2)
            col = tk.Frame(fila, bg=colors["bg_card"])
            col.pack(side=tk.LEFT, fill=tk.X, expand=True)
            tk.Label(col, text=info.get("nombre", p.name), font=(FONT, 9, "bold"), bg=colors["bg_card"], fg=colors["text_primary"], anchor=tk.W).pack(
                anchor=tk.W
            )
            detalle = f"{info.get('fecha', '')}  ·  {_tamano_legible(info.get('tamano', 0))}"
            if info.get("config"):
                detalle += "  ·  incluye configuración"
            tk.Label(col, text=detalle, font=(FONT, 8), bg=colors["bg_card"], fg=colors["text_muted"], anchor=tk.W).pack(anchor=tk.W)
            round_button(
                fila, "Restaurar", colors, lambda ruta=p: self._restaurar(ruta), kind="secondary", height=28, font_size=8, bold=False, padx=10
            ).pack(side=tk.RIGHT, padx=(4, 0))
            round_button(
                fila, "Verificar", colors, lambda ruta=p: self._verificar(ruta), kind="ghost", height=28, font_size=8, bold=False, padx=8
            ).pack(side=tk.RIGHT, padx=(4, 0))
            round_button(
                fila, "Eliminar", colors, lambda ruta=p: self._eliminar_backup(ruta), kind="ghost", height=28, font_size=8, bold=False, padx=8
            ).pack(side=tk.RIGHT, padx=(4, 0))

    def _do_backup(self) -> None:
        try:
            path = backup.crear_backup()
            self.app.toast(f"Copia de seguridad creada: {path.name}", "success", duration=3600)
            self._redibujar_backups()
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _verificar(self, ruta: Path) -> None:
        try:
            diag = backup.verificar_integridad(ruta)
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)
            return
        if diag.get("ok"):
            self.app.toast(f"Copia íntegra: {ruta.name} (claves foráneas: {diag.get('claves_foraneas', 0)})", "success", duration=3600)
        else:
            detalle = "; ".join(str(x) for x in (diag.get("resultado") or [])[:3])
            dialogs.show_error(self.app.root, f"La copia presenta problemas: {detalle}")

    def _eliminar_backup(self, ruta: Path) -> None:
        if not dialogs.confirm_delete(self.app.root, f"¿Eliminar la copia de seguridad «{ruta.name}»?\n\nNo se puede deshacer."):
            return
        try:
            ruta.unlink()
            try:
                nombre = ruta.name
                if nombre.startswith("backup_") and nombre.endswith(".db"):
                    cfg_bak = ruta.parent / ("config_" + nombre[len("backup_"):-3] + ".json")
                    if cfg_bak.exists():
                        cfg_bak.unlink()
            except OSError:
                pass
            self.app.toast("Copia de seguridad eliminada", "info")
            self._redibujar_backups()
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _restaurar(self, ruta: Path) -> None:
        if not dialogs.ask_yes_no(
            self.app.root,
            "Restaurar copia",
            f"¿Restaurar la copia «{ruta.name}»?\n\nSe reemplazarán los datos actuales. Antes se guardará una copia de seguridad automática.",
        ):
            return
        try:
            backup.restaurar_backup(ruta)
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)
            return
        self._ofrecer_reinicio("Copia restaurada correctamente.")

    def _do_portable(self) -> None:
        sugerida = backup.ruta_exportacion_sugerida()
        dest = filedialog.asksaveasfilename(
            parent=self.app.root,
            title="Guardar respaldo portable",
            defaultextension=".zip",
            initialfile=sugerida.name,
            initialdir=str(sugerida.parent),
            filetypes=[("Respaldo portable ZIP", "*.zip"), ("Todos", "*.*")],
        )
        if not dest:
            return
        pwd = simpledialog.askstring(
            "Proteger respaldo",
            "Contraseña opcional (déjela vacía para guardar sin cifrar):\n\nCon contraseña se cifra con AES-256 (requiere el paquete pyzipper).",
            parent=self.app.root,
            show="*",
        )
        if pwd is None:
            return
        try:
            path = backup.exportar_portable(dest, pwd)
            self.app.toast(f"Respaldo portable guardado: {Path(path).name}", "success", duration=4200)
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _do_import_portable(self) -> None:
        path = filedialog.askopenfilename(
            parent=self.app.root,
            title="Seleccionar respaldo portable",
            filetypes=[("Respaldo portable ZIP", "*.zip"), ("Todos", "*.*")],
        )
        if not path:
            return
        pwd = simpledialog.askstring(
            "Contraseña",
            "Contraseña (si el archivo está cifrado; si no, déjela vacía):",
            parent=self.app.root,
            show="*",
        )
        if pwd is None:
            return
        if not dialogs.ask_yes_no(
            self.app.root,
            "Importar respaldo portable",
            "Se reemplazará la base de datos actual (antes se crea una copia «pre_import»).\n\n¿Continuar?",
        ):
            return
        try:
            backup.importar_portable(Path(path), pwd)
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)
            return
        self._ofrecer_reinicio("Respaldo portable importado correctamente.")

    def _ofrecer_reinicio(self, mensaje: str) -> None:
        if dialogs.ask_yes_no(
            self.app.root,
            "Listo",
            f"{mensaje}\n\n¿Desea reiniciar la aplicación ahora para ver los datos restaurados?",
        ):
            try:
                self.app.reiniciar()
            except Exception as exc:
                dialogs.show_error(self.app.root, exc)
        else:
            self.app.toast("Reinicie la aplicación para ver los datos restaurados", "info", duration=4200)

    # ------------------------------------------------------------------
    # 6) Datos e importación/exportación
    # ------------------------------------------------------------------
    def _seccion_datos(self, parent) -> None:
        app = self.app
        colors = app.COLORS
        body = self._panel(
            parent,
            "Datos, importación y exportación",
            "Importe extractos bancarios o de Excel en CSV, exporte sus tablas o pruebe la aplicación con datos de ejemplo.",
        )
        b1 = tk.Frame(body, bg=colors["bg_card"])
        b1.pack(fill=tk.X, pady=(0, 6))
        round_button(b1, "Importar desde CSV…", colors, lambda: app.abrir_importador(), kind="primary", height=36, font_size=9, padx=14).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(b1, "Exportar todas las tablas (CSV)", colors, self._exportar_todo, kind="secondary", height=36, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(b1, "Crear plantillas CSV", colors, self._plantillas_csv, kind="secondary", height=36, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT
        )

        b2 = tk.Frame(body, bg=colors["bg_card"])
        b2.pack(fill=tk.X, pady=(0, 6))
        round_button(b2, "Cargar datos de ejemplo", colors, app.cargar_demo, kind="secondary", height=36, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(b2, "Cambiar o crear espacio contable…", colors, app.abrir_espacios, kind="secondary", height=36, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(b2, "Abrir carpeta de datos", colors, self._abrir_carpeta_datos, kind="secondary", height=36, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT
        )

        try:
            est = models.estadisticas_espacio()
        except Exception:
            est = {}
        detalle = (
            f"Datos en: {data_dir()}\n"
            f"Base de datos: {db_path().name}  ·  Ingresos: {est.get('ingresos', 0)}  ·  Egresos: {est.get('egresos', 0)}  ·  "
            f"Contactos: {est.get('contactos', 0)}  ·  Activos: {est.get('activos', 0)}"
        )
        tk.Label(
            body, text=detalle, font=(FONT, 8), bg=colors["bg_card"], fg=colors["text_muted"], justify=tk.LEFT, anchor=tk.W
        ).pack(anchor=tk.W, pady=(4, 0))

    def _exportar_todo(self) -> None:
        try:
            path = reports.exportar_csv()
            self.app.toast(f"Tablas exportadas a {path}", "success", duration=4200)
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _plantillas_csv(self) -> None:
        try:
            destino = export_dir()
            destino.mkdir(parents=True, exist_ok=True)
            p1 = importers.exportar_plantilla("ingreso", destino)
            p2 = importers.exportar_plantilla("egreso", destino)
            self.app.toast(f"Plantillas creadas en {destino}: {Path(p1).name}, {Path(p2).name}", "success", duration=4600)
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    def _abrir_carpeta_datos(self) -> None:
        try:
            open_data_folder()
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    # ------------------------------------------------------------------
    # 7) Ayuda y diagnóstico
    # ------------------------------------------------------------------
    def _seccion_ayuda(self, parent) -> None:
        app = self.app
        colors = app.COLORS
        body = self._panel(
            parent,
            "Ayuda y diagnóstico",
            "Guía rápida, calculadora de monedas, registro de errores y herramientas de soporte.",
        )
        b1 = tk.Frame(body, bg=colors["bg_card"])
        b1.pack(fill=tk.X)
        round_button(b1, "Guía rápida (F1)", colors, app.abrir_ayuda, kind="primary", height=36, font_size=9, padx=14).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(b1, "Calculadora de monedas", colors, app.abrir_calculadora, kind="secondary", height=36, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(b1, "Ver registro de errores", colors, self._ver_log, kind="secondary", height=36, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        round_button(b1, "Acerca de…", colors, app.abrir_acerca, kind="secondary", height=36, font_size=9, bold=False, padx=12).pack(
            side=tk.LEFT
        )

    def _ver_log(self) -> None:
        colors = self.app.COLORS
        top = tk.Toplevel(self.app.root)
        top.title("Registro de errores y actividad")
        top.configure(bg=colors["bg_card"])
        top.transient(self.app.root)
        tk.Label(
            top,
            text="Últimas líneas del registro",
            font=(FONT, 13, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
        ).pack(anchor=tk.W, padx=18, pady=(14, 2))
        try:
            ruta_log = str(logging_setup.log_path())
        except Exception:
            ruta_log = ""
        tk.Label(
            top, text=ruta_log, font=(FONT, 8), bg=colors["bg_card"], fg=colors["text_muted"]
        ).pack(anchor=tk.W, padx=18)
        # El pie se empaqueta antes que el texto (side=BOTTOM) para que los botones
        # siempre queden visibles.
        pie = tk.Frame(top, bg=colors["bg_card"])
        pie.pack(side=tk.BOTTOM, fill=tk.X, padx=18, pady=(0, 14))
        round_button(pie, "Cerrar", colors, top.destroy, kind="secondary", height=36, font_size=9, bold=False, padx=16).pack(
            side=tk.RIGHT
        )
        round_button(
            pie,
            "Abrir carpeta de registros",
            colors,
            lambda: self._abrir_carpeta_logs(),
            kind="secondary",
            height=36,
            font_size=9,
            bold=False,
            padx=12,
        ).pack(side=tk.RIGHT, padx=(0, 8))
        wrap = tk.Frame(top, bg=colors["border"])
        wrap.pack(fill=tk.BOTH, expand=True, padx=18, pady=10)
        txt = tk.Text(
            wrap,
            font=("Consolas", 9),
            bg=colors["input_bg"],
            fg=colors["text_primary"],
            relief=tk.FLAT,
            wrap=tk.WORD,
            height=18,
            insertbackground=colors["text_primary"],
        )
        sb = ttk.Scrollbar(wrap, orient="vertical", command=txt.yview)
        txt.configure(yscrollcommand=sb.set)
        txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        try:
            contenido = logging_setup.leer_log(300).strip()
        except Exception as exc:
            contenido = f"No se pudo leer el registro: {exc}"
        txt.insert("1.0", contenido or "Sin registros por ahora. Todo marcha bien.")
        txt.configure(state=tk.DISABLED)
        top.update_idletasks()
        alto = max(420, min(top.winfo_reqheight() + 4, top.winfo_screenheight() - 90))
        dialogs.center_on_parent(top, self.app.root, 760, alto)
        top.bind("<Escape>", lambda _e: top.destroy())
        try:
            top.grab_set()
        except tk.TclError:
            pass

    def _abrir_carpeta_logs(self) -> None:
        try:
            carpeta = logging_setup.log_dir()
            if os.name == "nt":
                os.startfile(str(carpeta))  # noqa: S606
            else:
                open_data_folder()
        except Exception as exc:
            dialogs.show_error(self.app.root, exc)

    # ------------------------------------------------------------------
    # Guardar
    # ------------------------------------------------------------------
    def _save(self) -> None:
        app = self.app
        cfg = app.config
        try:
            nombre = self.company.get().strip() or app.profile.get("name", "Mi espacio")
            cfg["company_name"] = nombre
            cfg["company_address"] = self.address.get().strip()
            cfg["company_phone"] = self.phone.get().strip()
            cfg["company_email"] = self.email.get().strip()
            cfg["company_tax_id"] = self.tax_id.get().strip()
            cfg["company_logo"] = self.logo.get().strip()
            cfg["receipt_footer"] = self.footer.get().strip()
            cfg["currency"] = self.currency.get().strip() or "$"
            try:
                dec = int(self.decimals.get() or 2)
            except ValueError:
                dec = 2
            cfg["decimal_places"] = max(0, min(2, dec))
            try:
                cfg["alert_days"] = max(0, int(float(self.alert_days.get().strip() or 7)))
            except ValueError:
                raise ValueError("Los días de aviso deben ser un número entero")
            try:
                cfg["backup_keep"] = max(1, min(100, int(float(self.backup_keep.get().strip() or 10))))
            except ValueError:
                raise ValueError("Los respaldos a conservar deben ser un número entero")
            tasa = texto_a_valor(self.tax_rate.get())
            if tasa < 0 or tasa > 100:
                raise ValueError("La tasa de impuestos debe estar entre 0 y 100")
            cfg["tax_rate"] = round(tasa, 2)
            cfg["tax_base"] = self.tax_base.get() if self.tax_base.get() in ("ingresos", "utilidad") else "ingresos"
            cfg["auto_backup"] = bool(self._vars["auto_backup"].get()) if "auto_backup" in self._vars else bool(cfg.get("auto_backup", True))
            cfg["show_tips"] = bool(self._vars["show_tips"].get()) if "show_tips" in self._vars else bool(cfg.get("show_tips", True))

            save_config(cfg)
            if nombre != app.profile.get("name"):
                profiles.renombrar_perfil(app.profile["id"], nombre)
                app.profile["name"] = nombre
            app.actualizar_identidad()
            app.toast("Configuración guardada", "success")
        except Exception as exc:
            dialogs.show_error(app.root, exc)
