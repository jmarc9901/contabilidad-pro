"""Shell principal de la aplicación (v2.0)."""

from __future__ import annotations

import re
import tkinter as tk

from .. import __version__, backup, db, demo, logging_setup, models, profiles, reports
from ..config import load_config, save_config
from ..logging_setup import registrar_evento
from ..paths import config_path_for, data_dir, db_path_for, logo_path, open_data_folder
from . import dialogs
from .cartera import CarteraView
from .command_palette import CommandPalette
from .config_view import ConfigView
from .contactos import ContactosView
from .cuentas import CuentasView
from .dashboard import DashboardView
from .egresos import EgresosView
from .facturacion import FacturacionView
from .ingresos import IngresosView
from .inventario import InventarioView
from .nomina import NominaView
from .onboarding import mostrar_bienvenida
from .presupuestos import PresupuestosView
from .recibos import RecibosView
from .recurrentes import RecurrentesView
from .reportes import ReportesView
from .widgets import (
    RoundedPanel,
    apply_tree_style,
    draw_icon,
    round_button,
    round_rect,
    show_toast,
    theme_colors,
)

_GEOM_RE = re.compile(r"^\d{3,4}x\d{3,4}(?:[+-]\d+[+-]\d+)?$")


class ContabilidadApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        try:
            logging_setup.configurar_logging()
            logging_setup.instalar_excepthook(root)
        except Exception:
            pass
        registrar_evento(f"Inicio de Contabilidad Pro {__version__}")

        self.config = load_config()
        self._bootstrap_perfil()
        db.init_db()
        self.profile = profiles.perfil_activo()
        self.kind = profiles.get_kind(self.profile.get("kind", "negocio"))
        self.config = load_config()
        self.is_dark = self.config.get("theme", "light") == "dark"
        self.COLORS = theme_colors(self.config, self.is_dark)
        self.search_focus_widget = None
        self.nav_buttons: dict = {}
        self.dialog = None
        self.active_nav = "dashboard"
        self.pending_search: dict | None = None
        self.presupuestos_mes: str | None = None
        self.dashboard_mes: str | None = None
        self._palette = None
        self._toast_after = None

        # --- Recurrentes vencidos (se crean al iniciar) ---------------------
        self._recurrentes_inicio: list = []
        try:
            self._recurrentes_inicio = models.procesar_recurrentes()
        except Exception as exc:  # nunca impedir el arranque
            registrar_evento(f"No se pudieron procesar recurrentes al iniciar: {exc}")

        self.root.title(f"Contabilidad Pro — {self.profile.get('name', 'Mi Negocio')}")
        geom = str(self.config.get("window_geometry", "") or "").strip()
        if not _GEOM_RE.match(geom):
            geom = "1440x900"
        try:
            self.root.geometry(geom)
        except tk.TclError:
            self.root.geometry("1440x900")
        self.root.minsize(1140, 720)
        self.root.configure(bg=self.COLORS["bg_main"])

        try:
            from PIL import Image, ImageTk

            lp = logo_path()
            if lp:
                icon_img = Image.open(lp).resize((32, 32), Image.Resampling.LANCZOS)
                self.icon_photo = ImageTk.PhotoImage(icon_img)
                self.root.iconphoto(True, self.icon_photo)
        except Exception:
            pass

        self._build_shell()
        self.bind_shortcuts()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.show_dashboard()
        self._avisar_recurrentes_inicio()

    # ------------------------------------------------------------------
    # Arranque / perfiles
    # ------------------------------------------------------------------
    def _bootstrap_perfil(self) -> None:
        """Asegura que exista un espacio contable; en primer uso muestra el asistente."""
        if profiles.hay_perfiles():
            return
        legacy_db = db_path_for("default")
        legacy_cfg = config_path_for("default")
        nombre = "Mi Negocio"
        if legacy_cfg.exists():
            try:
                import json

                nombre = json.loads(legacy_cfg.read_text(encoding="utf-8")).get("company_name") or nombre
            except Exception:
                pass
        if legacy_db.exists():
            # Usuario con datos de versiones anteriores: se conserva como espacio principal.
            profiles.registrar_perfil_default(nombre)
            return
        cfg = load_config()
        self.root.withdraw()
        datos = mostrar_bienvenida(self.root, cfg)
        self.root.deiconify()
        if datos:
            perfil = profiles.crear_perfil(
                datos.get("nombre", ""),
                datos.get("kind", "negocio"),
                activar=True,
                theme=cfg.get("theme", "light"),
            )
            try:
                cfg2 = load_config()
                if datos.get("currency"):
                    cfg2["currency"] = str(datos["currency"]).strip() or cfg2.get("currency", "$")
                if "decimals" in datos:
                    cfg2["decimal_places"] = max(0, min(2, int(datos["decimals"])))
                save_config(cfg2)
                if datos.get("demo"):
                    demo.cargar_datos_ejemplo(datos.get("kind", perfil.get("kind", "negocio")), forzar=True)
            except Exception as exc:
                registrar_evento(f"No se completó la configuración inicial: {exc}")
        else:
            profiles.registrar_perfil_default()

    def _avisar_recurrentes_inicio(self) -> None:
        creados = [r for r in self._recurrentes_inicio if r.get("movimiento_id")]
        errores = [r for r in self._recurrentes_inicio if r.get("error")]
        if not creados and not errores:
            return

        def _mostrar() -> None:
            try:
                if not self.root.winfo_exists():
                    return
            except tk.TclError:
                return
            if creados:
                registrar_evento(f"Recurrentes automáticos creados al iniciar: {len(creados)}")
                self.toast(
                    f"Se registraron {len(creados)} movimiento(s) recurrente(s) automáticamente",
                    "info",
                    duration=4200,
                )
            elif errores:
                self.toast(
                    f"{len(errores)} recurrente(s) no se pudieron registrar; revíselo en Recurrentes",
                    "warning",
                    duration=4200,
                )

        try:
            self._toast_after = self.root.after(900, _mostrar)
        except tk.TclError:
            pass

    # ------------------------------------------------------------------
    # Construcción de la interfaz
    # ------------------------------------------------------------------
    def _build_shell(self) -> None:
        colors = self.COLORS
        self._crear_menu()

        # Barra de estado inferior
        sb = tk.Frame(self.root, bg=colors["bg_sidebar"])
        sb.pack(side=tk.BOTTOM, fill=tk.X)
        tk.Frame(sb, bg=colors["border"], height=1).pack(fill=tk.X)
        auto = "Sí" if self.config.get("auto_backup", True) else "No"
        self.status_label = tk.Label(
            sb,
            text=f"Sin internet · Tus datos están en {data_dir()} · Copia de seguridad automática: {auto}",
            font=("Segoe UI", 8),
            bg=colors["bg_sidebar"],
            fg=colors["text_muted"],
            cursor="hand2",
        )
        self.status_label.pack(side=tk.LEFT, padx=14, pady=5)
        self.status_label.bind("<Button-1>", lambda _e: self._abrir_carpeta_datos())

        self.main_container = tk.Frame(self.root, bg=colors["bg_main"])
        self.main_container.pack(fill=tk.BOTH, expand=True)
        self._crear_sidebar()
        self.content_area = tk.Frame(self.main_container, bg=colors["bg_main"])
        self.content_area.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self._crear_header()
        self.work_area = tk.Frame(self.content_area, bg=colors["bg_main"])
        self.work_area.pack(fill=tk.BOTH, expand=True, padx=28, pady=16)

    def _crear_menu(self) -> None:
        colors = self.COLORS
        terms = self.kind.get("terms", {})
        secciones = set(self.kind.get("sections", []))

        def estilo(menu: tk.Menu) -> None:
            try:
                menu.configure(
                    tearoff=0,
                    bg=colors["bg_card"],
                    fg=colors["text_primary"],
                    activebackground=colors["primary"],
                    activeforeground=colors["white"],
                    bd=0,
                )
            except tk.TclError:
                pass

        barra = tk.Menu(self.root)
        try:
            barra.configure(
                bg=colors["bg_card"],
                fg=colors["text_primary"],
                activebackground=colors["primary"],
                activeforeground=colors["white"],
                bd=0,
            )
        except tk.TclError:
            pass

        # Archivo -----------------------------------------------------------
        m_arch = tk.Menu(barra)
        estilo(m_arch)
        m_arch.add_command(label="Nuevo movimiento…", accelerator="Ctrl+N", command=lambda: self.mostrar_dialogo_nuevo(None))
        m_arch.add_command(label="Importar desde CSV…", command=lambda: self.abrir_importador())
        m_arch.add_command(label="Exportar todas las tablas (CSV)", command=self._exportar_todo)
        m_arch.add_separator()
        m_arch.add_command(label="Crear copia de seguridad", accelerator="Ctrl+B", command=self.do_backup)
        m_arch.add_command(label="Abrir carpeta de datos", command=self._abrir_carpeta_datos)
        m_arch.add_separator()
        m_arch.add_command(label="Cambiar o crear espacio contable…", command=self.abrir_espacios)
        m_arch.add_separator()
        m_arch.add_command(label="Salir", command=self.on_close)
        barra.add_cascade(label="Archivo", menu=m_arch)

        # Ver ---------------------------------------------------------------
        m_ver = tk.Menu(barra)
        estilo(m_ver)
        vistas = [
            ("dashboard", terms.get("dashboard", "Dashboard"), "Ctrl+D", self.show_dashboard),
            ("ingresos", terms.get("ingresos", "Ingresos"), "Ctrl+I", self.show_ingresos),
            ("egresos", terms.get("egresos", "Egresos"), "Ctrl+E", self.show_egresos),
            ("facturacion", terms.get("facturacion", "Facturación"), "", self.show_facturacion),
            ("inventario", terms.get("inventario", "Inventario"), "", self.show_inventario),
            ("nomina", terms.get("nomina", "Nómina"), "", self.show_nomina),
            ("cxc", terms.get("cxc", "Por Cobrar"), "", lambda: self.show_cuentas("cobrar")),
            ("cxp", terms.get("cxp", "Por Pagar"), "", lambda: self.show_cuentas("pagar")),
            ("presupuestos", terms.get("presupuestos", "Presupuestos"), "Ctrl+P", self.show_presupuestos),
            ("recurrentes", terms.get("recurrentes", "Recurrentes"), "Ctrl+R", self.show_recurrentes),
            ("contactos", "Contactos", "", self.show_contactos),
            ("cartera", terms.get("cartera", "Cartera"), "", self.show_cartera),
            ("recibos", "Recibos", "", self.show_recibos),
            ("reportes", terms.get("reportes", "Reportes"), "Ctrl+T", self.show_reportes),
            ("config", terms.get("config", "Configuración"), "", self.show_config),
        ]
        for key, label, atajo, cmd in vistas:
            if key in secciones or key in ("dashboard", "config"):
                m_ver.add_command(label=label, accelerator=atajo or None, command=cmd)
        m_ver.add_separator()
        m_ver.add_command(label="Actualizar vista", accelerator="F5", command=self.refrescar_vista_actual)
        m_ver.add_command(
            label="Cambiar modo claro / oscuro",
            command=self.toggle_theme,
        )
        barra.add_cascade(label="Ver", menu=m_ver)

        # Herramientas --------------------------------------------------------
        m_herr = tk.Menu(barra)
        estilo(m_herr)
        m_herr.add_command(label="Buscar o ejecutar comando…", accelerator="Ctrl+K", command=self.abrir_paleta)
        m_herr.add_command(label="Registro rápido (lenguaje natural)", accelerator="Ctrl+N", command=lambda: self.mostrar_dialogo_nuevo(None))
        m_herr.add_command(label="Calculadora de monedas", command=self.abrir_calculadora)
        m_herr.add_separator()
        m_herr.add_command(label="Importar desde CSV…", command=lambda: self.abrir_importador())
        m_herr.add_command(label="Cargar datos de ejemplo", command=self.cargar_demo)
        m_herr.add_separator()
        if "presupuestos" in secciones:
            m_herr.add_command(label=terms.get("presupuestos", "Presupuestos"), command=self.show_presupuestos)
        if "recurrentes" in secciones:
            m_herr.add_command(label=terms.get("recurrentes", "Recurrentes"), command=self.show_recurrentes)
        barra.add_cascade(label="Herramientas", menu=m_herr)

        # Ayuda ---------------------------------------------------------------
        m_ayuda = tk.Menu(barra)
        estilo(m_ayuda)
        m_ayuda.add_command(label="Guía rápida", accelerator="F1", command=self.abrir_ayuda)
        m_ayuda.add_command(label="Acerca de Contabilidad Pro", command=self.abrir_acerca)
        barra.add_cascade(label="Ayuda", menu=m_ayuda)

        self.menubar = barra
        try:
            self.root.configure(menu=barra)
        except tk.TclError:
            pass

    def _crear_sidebar(self) -> None:
        colors = self.COLORS
        self.sidebar = tk.Frame(self.main_container, bg=colors["bg_sidebar"], width=252)
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y)
        self.sidebar.pack_propagate(False)
        tk.Frame(self.sidebar, bg=colors["border"], width=1).pack(side=tk.RIGHT, fill=tk.Y)

        # Pie (se empaqueta antes para reservar su espacio)
        foot = tk.Frame(self.sidebar, bg=colors["bg_sidebar"])
        foot.pack(side=tk.BOTTOM, fill=tk.X, padx=18, pady=10)
        tk.Label(
            foot,
            text=f"v{__version__} · 100% offline · Hecho para simplificar",
            font=("Segoe UI", 7),
            bg=colors["bg_sidebar"],
            fg=colors["text_muted"],
        ).pack(anchor=tk.W)
        pie_link = tk.Label(
            foot,
            text="Guía rápida (F1)  ·  Calculadora",
            font=("Segoe UI", 8, "bold"),
            bg=colors["bg_sidebar"],
            fg=colors["primary"],
            cursor="hand2",
        )
        pie_link.pack(anchor=tk.W, pady=(3, 0))
        pie_link.bind("<Button-1>", lambda _e: self.abrir_ayuda())

        logo_frame = tk.Frame(self.sidebar, bg=colors["bg_sidebar"])
        logo_frame.pack(fill=tk.X, pady=(16, 8), padx=18)
        try:
            from PIL import Image, ImageTk

            lp = logo_path()
            if lp:
                img = Image.open(lp).resize((40, 40), Image.Resampling.LANCZOS)
                self.logo_photo = ImageTk.PhotoImage(img)
                tk.Label(logo_frame, image=self.logo_photo, bg=colors["bg_sidebar"]).pack(side=tk.LEFT)
            else:
                raise FileNotFoundError
        except Exception:
            tk.Label(
                logo_frame,
                text="CP",
                font=("Segoe UI", 13, "bold"),
                bg=colors["primary_soft"],
                fg=colors["primary"],
                padx=12,
                pady=8,
            ).pack(side=tk.LEFT)
        brand = tk.Frame(logo_frame, bg=colors["bg_sidebar"])
        brand.pack(side=tk.LEFT, padx=10)
        tk.Label(
            brand, text="Contabilidad", font=("Segoe UI", 14, "bold"), bg=colors["bg_sidebar"], fg=colors["text_primary"]
        ).pack(anchor=tk.W)
        tk.Label(
            brand, text="Pro · simple y clara", font=("Segoe UI", 8), bg=colors["bg_sidebar"], fg=colors["text_secondary"]
        ).pack(anchor=tk.W)

        # Espacio contable activo
        prof_panel = RoundedPanel(
            self.sidebar, colors, radius=14, padding=10, bg_key="bg_hover", border_key="bg_hover"
        )
        prof_panel.pack(fill=tk.X, padx=14, pady=(2, 8))
        inner = prof_panel.body
        tk.Label(
            inner,
            text="ESPACIO ACTUAL",
            font=("Segoe UI", 7, "bold"),
            bg=colors["bg_hover"],
            fg=colors["text_muted"],
        ).pack(anchor=tk.W)
        self.lbl_profile_name = tk.Label(
            inner,
            text=self.profile.get("name", ""),
            font=("Segoe UI", 10, "bold"),
            bg=colors["bg_hover"],
            fg=colors["text_primary"],
            wraplength=190,
            justify=tk.LEFT,
        )
        self.lbl_profile_name.pack(anchor=tk.W, pady=(2, 0))
        self.lbl_profile_kind = tk.Label(
            inner,
            text=self.kind.get("label", ""),
            font=("Segoe UI", 8),
            bg=colors["bg_hover"],
            fg=colors["text_secondary"],
        )
        self.lbl_profile_kind.pack(anchor=tk.W)
        link = tk.Label(
            inner,
            text="Cambiar o crear espacio",
            font=("Segoe UI", 8, "bold"),
            bg=colors["bg_hover"],
            fg=colors["primary"],
            cursor="hand2",
        )
        link.pack(anchor=tk.W, pady=(4, 0))
        link.bind("<Button-1>", lambda _e: self.abrir_espacios())

        # Zona de navegación desplazable (los espacios de negocio tienen muchas secciones)
        nav_wrap = tk.Frame(self.sidebar, bg=colors["bg_sidebar"])
        nav_wrap.pack(fill=tk.BOTH, expand=True)
        self.nav_canvas = tk.Canvas(
            nav_wrap, bg=colors["bg_sidebar"], highlightthickness=0, bd=0, yscrollincrement=40
        )
        self.nav_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.nav_inner = tk.Frame(self.nav_canvas, bg=colors["bg_sidebar"])
        self._nav_window = self.nav_canvas.create_window((0, 0), window=self.nav_inner, anchor=tk.NW, width=252)
        self.nav_inner.bind(
            "<Configure>", lambda _e: self.nav_canvas.configure(scrollregion=self.nav_canvas.bbox("all"))
        )
        self.nav_canvas.bind("<Configure>", lambda e: self.nav_canvas.itemconfigure(self._nav_window, width=e.width))
        self.nav_canvas.bind("<MouseWheel>", self._nav_scroll)

        for key, label, cmd in self._nav_items():
            self._nav_item(key, label, cmd)

    def _nav_scroll(self, event) -> None:
        """Desplaza la navegación con la rueda del ratón si no cabe completa."""
        try:
            first, last = self.nav_canvas.yview()
            if first <= 0.0 and last >= 1.0:
                return
            delta = -1 if getattr(event, "delta", 0) > 0 else 1
            self.nav_canvas.yview_scroll(delta * 2, "units")
        except tk.TclError:
            pass

    def _nav_items(self) -> list[tuple[str, str, object]]:
        terms = self.kind.get("terms", {})
        builders = {
            "dashboard": (terms.get("dashboard", "Dashboard"), self.show_dashboard),
            "ingresos": (terms.get("ingresos", "Ingresos"), self.show_ingresos),
            "egresos": (terms.get("egresos", "Egresos"), self.show_egresos),
            "facturacion": (terms.get("facturacion", "Facturación"), self.show_facturacion),
            "inventario": (terms.get("inventario", "Inventario"), self.show_inventario),
            "nomina": (terms.get("nomina", "Nómina"), self.show_nomina),
            "cxc": (terms.get("cxc", "Por Cobrar"), lambda: self.show_cuentas("cobrar")),
            "cxp": (terms.get("cxp", "Por Pagar"), lambda: self.show_cuentas("pagar")),
            "presupuestos": (terms.get("presupuestos", "Presupuestos"), self.show_presupuestos),
            "recurrentes": (terms.get("recurrentes", "Recurrentes"), self.show_recurrentes),
            "contactos": ("Contactos", self.show_contactos),
            "cartera": (terms.get("cartera", "Cartera"), self.show_cartera),
            "recibos": ("Recibos", self.show_recibos),
            "reportes": (terms.get("reportes", "Reportes"), self.show_reportes),
            "config": (terms.get("config", "Configuración"), self.show_config),
        }
        items: list[tuple[str, str, object]] = []
        for key in self.kind.get("sections", []):
            if key in builders:
                label, cmd = builders[key]
                items.append((key, label, cmd))
        if not any(k == "config" for k, _, _ in items):
            items.append(("config", terms.get("config", "Configuración"), self.show_config))
        return items

    def _nav_item(self, key: str, text: str, command) -> None:
        colors = self.COLORS
        cv = tk.Canvas(
            self.nav_inner, width=220, height=38, bg=colors["bg_sidebar"], highlightthickness=0, bd=0, cursor="hand2"
        )
        cv.pack(padx=14, pady=1)
        cv.bind("<MouseWheel>", self._nav_scroll)
        state = {"active": False, "hover": False}

        def draw() -> None:
            cv.delete("all")
            fill = ""
            fg = colors["text_secondary"]
            if state["active"]:
                fill = colors["primary"]
                fg = colors["white"]
            elif state["hover"]:
                fill = colors["bg_hover"]
                fg = colors["text_primary"]
            if fill:
                round_rect(cv, 2, 2, 218, 36, 12, fill=fill, outline="")
            draw_icon(cv, key, 25, 19, fg)
            cv.create_text(
                46,
                19,
                text=text,
                anchor=tk.W,
                fill=fg,
                font=("Segoe UI", 10, "bold" if state["active"] else "normal"),
            )

        def on_enter(_e):
            state["hover"] = True
            draw()

        def on_leave(_e):
            state["hover"] = False
            draw()

        def on_click(_e=None):
            self.set_active_nav(key)
            command()

        cv.bind("<Enter>", on_enter)
        cv.bind("<Leave>", on_leave)
        cv.bind("<Button-1>", on_click)
        self.nav_buttons[key] = {"canvas": cv, "draw": draw, "active": False, "state": state}
        draw()

    def set_active_nav(self, active_key: str) -> None:
        self.active_nav = active_key
        for key, widgets in self.nav_buttons.items():
            widgets["active"] = key == active_key
            widgets["state"]["active"] = key == active_key
            widgets["state"]["hover"] = False
            try:
                widgets["draw"]()
            except tk.TclError:
                pass
        # Mantener visible la sección activa dentro de la navegación desplazable.
        w = self.nav_buttons.get(active_key)
        if w is not None and getattr(self, "nav_canvas", None) is not None:
            try:
                self.nav_inner.update_idletasks()
                cv = w["canvas"]
                top = cv.winfo_y()
                bottom = top + cv.winfo_height()
                total = max(1, self.nav_inner.winfo_height())
                view_top = self.nav_canvas.canvasy(0)
                view_h = self.nav_canvas.winfo_height()
                if view_h > 1 and top < view_top:
                    self.nav_canvas.yview_moveto(max(0.0, top / total))
                elif view_h > 1 and bottom > view_top + view_h:
                    self.nav_canvas.yview_moveto(max(0.0, (bottom - view_h) / total))
            except tk.TclError:
                pass

    def _crear_header(self) -> None:
        colors = self.COLORS
        header = tk.Frame(self.content_area, bg=colors["bg_main"], height=76)
        header.pack(fill=tk.X, padx=28, pady=(20, 0))
        header.pack_propagate(False)
        left = tk.Frame(header, bg=colors["bg_main"])
        left.pack(side=tk.LEFT)
        self.header_title = tk.Label(
            left, text="Resumen", font=("Segoe UI", 26, "bold"), bg=colors["bg_main"], fg=colors["text_primary"]
        )
        self.header_title.pack(anchor=tk.W)
        self.header_subtitle = tk.Label(
            left, text="", font=("Segoe UI", 10), bg=colors["bg_main"], fg=colors["text_secondary"]
        )
        self.header_subtitle.pack(anchor=tk.W, pady=(2, 0))

        right = tk.Frame(header, bg=colors["bg_main"])
        right.pack(side=tk.RIGHT)
        round_button(
            right,
            "+ Nuevo movimiento",
            colors,
            lambda: self.mostrar_dialogo_nuevo(None),
            kind="primary",
            height=42,
            padx=20,
        ).pack(side=tk.RIGHT)
        round_button(
            right,
            "Comandos  Ctrl+K",
            colors,
            self.abrir_paleta,
            kind="secondary",
            height=42,
            bold=False,
            padx=16,
        ).pack(side=tk.RIGHT, padx=10)
        round_button(
            right,
            "Modo claro" if self.is_dark else "Modo oscuro",
            colors,
            self.toggle_theme,
            kind="secondary",
            height=42,
            bold=False,
            padx=16,
        ).pack(side=tk.RIGHT)

    def set_header(self, title: str, subtitle: str = "") -> None:
        self.header_title.configure(text=title)
        self.header_subtitle.configure(text=subtitle)

    def limpiar_work_area(self) -> None:
        for w in self.work_area.winfo_children():
            w.destroy()

    def actualizar_identidad(self) -> None:
        """Refresca el nombre del espacio en la barra lateral y el título de la ventana."""
        nombre = self.profile.get("name", "")
        try:
            self.lbl_profile_name.configure(text=nombre)
            self.lbl_profile_kind.configure(text=self.kind.get("label", ""))
            self.root.title(f"Contabilidad Pro — {nombre}")
        except tk.TclError:
            pass

    # ------------------------------------------------------------------
    # Atajos y servicios de la app
    # ------------------------------------------------------------------
    def bind_shortcuts(self) -> None:
        def atajo(secuencia: str, fn) -> None:
            def _handler(_e=None):
                try:
                    fn()
                except Exception as exc:
                    dialogs.show_error(self.root, exc)
                return "break"

            self.root.bind(secuencia, _handler)

        atajo("<Control-n>", lambda: self.mostrar_dialogo_nuevo(None))
        atajo("<Control-k>", self.abrir_paleta)
        atajo("<Control-f>", self.focus_search)
        atajo("<Control-d>", self.show_dashboard)
        atajo("<Control-i>", self.show_ingresos)
        atajo("<Control-e>", self.show_egresos)
        atajo("<Control-p>", self.show_presupuestos)
        atajo("<Control-r>", self.show_recurrentes)
        atajo("<Control-t>", self.show_reportes)
        atajo("<Control-b>", self.do_backup)
        atajo("<F1>", self.abrir_ayuda)
        atajo("<F5>", self.refrescar_vista_actual)

    def focus_search(self) -> None:
        w = self.search_focus_widget
        if w is not None:
            try:
                if w.winfo_exists():
                    w.focus_set()
            except tk.TclError:
                pass

    def toast(self, message: str, kind: str = "success", duration: int = 2800) -> None:
        show_toast(self.root, self.COLORS, message, kind, duration=duration)

    def abrir_paleta(self) -> None:
        try:
            self._palette = CommandPalette(self)
        except Exception as exc:
            dialogs.show_error(self.root, exc)

    def acciones_comandos(self) -> list[dict]:
        terms = self.kind.get("terms", {})
        secciones = set(self.kind.get("sections", []))
        items: list[dict] = [
            {"titulo": "Nuevo movimiento", "detalle": "Registro rápido con lenguaje natural", "atajo": "Ctrl+N", "run": lambda: self.mostrar_dialogo_nuevo(None)},
            {"titulo": f"Ir a {terms.get('dashboard', 'Dashboard')}", "detalle": "Resumen del mes y gráficos", "atajo": "Ctrl+D", "run": self.show_dashboard},
            {"titulo": f"Ir a {terms.get('ingresos', 'Ingresos')}", "detalle": "Listado y registro de ingresos", "atajo": "Ctrl+I", "run": self.show_ingresos},
            {"titulo": f"Ir a {terms.get('egresos', 'Egresos')}", "detalle": "Listado y registro de gastos", "atajo": "Ctrl+E", "run": self.show_egresos},
        ]
        if "facturacion" in secciones:
            items.append({"titulo": f"Ir a {terms.get('facturacion', 'Facturación')}", "detalle": "Facturas con ítems, PDF y cobro", "atajo": "", "run": self.show_facturacion})
        if "inventario" in secciones:
            items.append({"titulo": f"Ir a {terms.get('inventario', 'Inventario')}", "detalle": "Productos, stock y movimientos", "atajo": "", "run": self.show_inventario})
        if "nomina" in secciones:
            items.append({"titulo": f"Ir a {terms.get('nomina', 'Nómina')}", "detalle": "Empleados y pagos de salario", "atajo": "", "run": self.show_nomina})
        if "presupuestos" in secciones:
            items.append({"titulo": f"Ir a {terms.get('presupuestos', 'Presupuestos')}", "detalle": "Límites mensuales por categoría", "atajo": "Ctrl+P", "run": self.show_presupuestos})
        if "recurrentes" in secciones:
            items.append({"titulo": f"Ir a {terms.get('recurrentes', 'Recurrentes')}", "detalle": "Pagos e ingresos fijos automáticos", "atajo": "Ctrl+R", "run": self.show_recurrentes})
        if "cxc" in secciones:
            items.append({"titulo": f"Ir a {terms.get('cxc', 'Por Cobrar')}", "detalle": "Cuentas pendientes de cobro", "atajo": "", "run": lambda: self.show_cuentas("cobrar")})
        if "cxp" in secciones:
            items.append({"titulo": f"Ir a {terms.get('cxp', 'Por Pagar')}", "detalle": "Cuentas pendientes de pago", "atajo": "", "run": lambda: self.show_cuentas("pagar")})
        if "contactos" in secciones:
            items.append({"titulo": "Ir a Contactos", "detalle": "Agenda de clientes y proveedores", "atajo": "", "run": self.show_contactos})
        if "cartera" in secciones:
            items.append({"titulo": f"Ir a {terms.get('cartera', 'Cartera')}", "detalle": "Inversiones y su valor actual", "atajo": "", "run": self.show_cartera})
        if "recibos" in secciones:
            items.append({"titulo": "Ir a Recibos", "detalle": "Comprobantes numerados y PDF", "atajo": "", "run": self.show_recibos})
        items.extend(
            [
                {"titulo": f"Ir a {terms.get('reportes', 'Reportes')}", "detalle": "Evolución, categorías, impuestos y PDF", "atajo": "Ctrl+T", "run": self.show_reportes},
                {"titulo": f"Ir a {terms.get('config', 'Configuración')}", "detalle": "Empresa, apariencia, categorías y respaldos", "atajo": "", "run": self.show_config},
                {"titulo": "Importar desde CSV", "detalle": "Extractos bancarios o Excel", "atajo": "", "run": lambda: self.abrir_importador()},
                {"titulo": "Calculadora de monedas", "detalle": "Convierta CUP, USD, MLC, EUR, USDT y BTC", "atajo": "", "run": self.abrir_calculadora},
                {"titulo": "Crear copia de seguridad", "detalle": "Respaldo de la base de datos", "atajo": "Ctrl+B", "run": self.do_backup},
                {"titulo": "Cargar datos de ejemplo", "detalle": "Para probar la app sin riesgo", "atajo": "", "run": self.cargar_demo},
                {"titulo": "Cambiar o crear espacio contable", "detalle": "Perfiles separados de contabilidad", "atajo": "", "run": self.abrir_espacios},
                {"titulo": "Guía rápida", "detalle": "Ayuda y atajos", "atajo": "F1", "run": self.abrir_ayuda},
                {"titulo": "Acerca de Contabilidad Pro", "detalle": f"Versión {__version__}", "atajo": "", "run": self.abrir_acerca},
            ]
        )
        return items

    # ------------------------------------------------------------------
    # Navegación
    # ------------------------------------------------------------------
    def show_dashboard(self) -> None:
        self.set_active_nav("dashboard")
        self.limpiar_work_area()
        DashboardView(self).render()

    def show_ingresos(self) -> None:
        self.set_active_nav("ingresos")
        self.limpiar_work_area()
        IngresosView(self).render()

    def show_egresos(self) -> None:
        self.set_active_nav("egresos")
        self.limpiar_work_area()
        EgresosView(self).render()

    def show_facturacion(self) -> None:
        self.set_active_nav("facturacion")
        self.limpiar_work_area()
        FacturacionView(self).render()

    def show_inventario(self) -> None:
        self.set_active_nav("inventario")
        self.limpiar_work_area()
        InventarioView(self).render()

    def show_nomina(self) -> None:
        self.set_active_nav("nomina")
        self.limpiar_work_area()
        NominaView(self).render()

    def show_cuentas(self, modo: str) -> None:
        self.set_active_nav("cxc" if modo == "cobrar" else "cxp")
        self.limpiar_work_area()
        CuentasView(self, modo).render()

    def show_presupuestos(self, anio_mes: str | None = None) -> None:
        self.set_active_nav("presupuestos")
        if anio_mes:
            self.presupuestos_mes = anio_mes
        self.limpiar_work_area()
        PresupuestosView(self).render()

    def show_recurrentes(self) -> None:
        self.set_active_nav("recurrentes")
        self.limpiar_work_area()
        RecurrentesView(self).render()

    def show_contactos(self) -> None:
        self.set_active_nav("contactos")
        self.limpiar_work_area()
        ContactosView(self).render()

    def show_cartera(self) -> None:
        self.set_active_nav("cartera")
        self.limpiar_work_area()
        CarteraView(self).render()

    def show_recibos(self) -> None:
        self.set_active_nav("recibos")
        self.limpiar_work_area()
        RecibosView(self).render()

    def show_reportes(self) -> None:
        self.set_active_nav("reportes")
        self.limpiar_work_area()
        ReportesView(self).render()

    def show_config(self) -> None:
        self.set_active_nav("config")
        self.limpiar_work_area()
        ConfigView(self).render()

    def navegar_a(self, nav: str) -> None:
        actions = {
            "dashboard": self.show_dashboard,
            "ingresos": self.show_ingresos,
            "egresos": self.show_egresos,
            "facturacion": self.show_facturacion,
            "inventario": self.show_inventario,
            "nomina": self.show_nomina,
            "cxc": lambda: self.show_cuentas("cobrar"),
            "cxp": lambda: self.show_cuentas("pagar"),
            "presupuestos": self.show_presupuestos,
            "recurrentes": self.show_recurrentes,
            "contactos": self.show_contactos,
            "cartera": self.show_cartera,
            "recibos": self.show_recibos,
            "reportes": self.show_reportes,
            "config": self.show_config,
        }
        fn = actions.get(nav)
        if fn:
            fn()

    def refrescar_vista_actual(self) -> None:
        nav = self.active_nav
        if nav == "ingresos":
            self.show_ingresos()
        elif nav == "egresos":
            self.show_egresos()
        elif nav == "facturacion":
            self.show_facturacion()
        elif nav == "inventario":
            self.show_inventario()
        elif nav == "nomina":
            self.show_nomina()
        elif nav == "cxp":
            self.show_cuentas("pagar")
        elif nav == "cxc":
            self.show_cuentas("cobrar")
        elif nav == "presupuestos":
            self.show_presupuestos(self.presupuestos_mes)
        elif nav == "recurrentes":
            self.show_recurrentes()
        elif nav == "cartera":
            self.show_cartera()
        elif nav == "contactos":
            self.show_contactos()
        elif nav == "recibos":
            self.show_recibos()
        elif nav == "reportes":
            self.show_reportes()
        elif nav == "config":
            self.show_config()
        else:
            self.show_dashboard()

    def consumir_busqueda(self, nav: str) -> dict | None:
        """Entrega (una sola vez) la búsqueda pendiente para la vista indicada."""
        pend = self.pending_search
        if not pend or pend.get("nav") != nav:
            return None
        if pend.get("id") is None:
            self.pending_search = None
        return dict(pend)

    def abrir_resultado(self, item: dict) -> None:
        nav = item.get("nav")
        if not nav:
            return
        self.pending_search = {"nav": nav, "q": "", "id": item.get("id")}
        self.navegar_a(nav)

    # ------------------------------------------------------------------
    # Acciones
    # ------------------------------------------------------------------
    def abrir_nuevo_ingreso(self) -> None:
        self.mostrar_dialogo_nuevo("ingreso")

    def abrir_nuevo_gasto(self) -> None:
        self.mostrar_dialogo_nuevo("egreso")

    def mostrar_dialogo_nuevo(self, tipo_inicial: str | None = None) -> None:
        from .quick_add import abrir_registro_rapido

        try:
            abrir_registro_rapido(self, tipo_inicial)
        except Exception as exc:
            dialogs.show_error(self.root, exc)

    def abrir_importador(self, tipo_inicial: str | None = "ingreso") -> None:
        from .importar import abrir_importador

        try:
            abrir_importador(self, tipo_inicial)
        except Exception as exc:
            dialogs.show_error(self.root, exc)

    def abrir_calculadora(self) -> None:
        from .calculadora import abrir_calculadora

        try:
            abrir_calculadora(self)
        except Exception as exc:
            dialogs.show_error(self.root, exc)

    def abrir_ayuda(self) -> None:
        from .ayuda import abrir_ayuda

        try:
            abrir_ayuda(self)
        except Exception as exc:
            dialogs.show_error(self.root, exc)

    def abrir_acerca(self) -> None:
        from .ayuda import abrir_acerca

        try:
            abrir_acerca(self)
        except Exception as exc:
            dialogs.show_error(self.root, exc)

    def abrir_espacios(self) -> None:
        from .perfiles import abrir_gestor

        try:
            abrir_gestor(self)
        except Exception as exc:
            dialogs.show_error(self.root, exc)

    def editar_movimiento(self, tipo: str, row) -> None:
        """Abre el diálogo de edición de un ingreso o egreso."""
        try:
            es_ingreso = tipo == "ingreso"
            datos = dict(row)
            rid = int(datos.get("id"))
            completo = models.get_ingreso(rid) if es_ingreso else models.get_egreso(rid)
            if completo:
                datos = dict(completo)
            cats = models.nombres_categorias(tipo) or ["Otros"]
            if datos.get("categoria") and datos["categoria"] not in cats:
                cats.append(datos["categoria"])

            def on_save(data):
                if es_ingreso:
                    models.actualizar_ingreso(rid, **data)
                else:
                    models.actualizar_egreso(rid, **data)
                self.refrescar_vista_actual()
                self.toast("Movimiento actualizado")

            dialogs.movimiento_dialog(
                self.root,
                self.COLORS,
                self.config,
                "Editar ingreso" if es_ingreso else "Editar egreso",
                cats,
                models.listar_contactos(),
                datos,
                on_save,
                tipo=tipo,
            )
        except Exception as exc:
            dialogs.show_error(self.root, exc)

    def do_backup(self) -> None:
        try:
            path = backup.crear_backup()
            registrar_evento(f"Copia de seguridad manual creada: {path.name}")
            self.toast(f"Copia de seguridad creada: {path.name}", "success")
        except Exception as e:
            dialogs.show_error(self.root, e)

    def _exportar_todo(self) -> None:
        try:
            path = reports.exportar_csv()
            self.toast(f"Tablas exportadas a {path}", "success")
        except Exception as e:
            dialogs.show_error(self.root, e)

    def _abrir_carpeta_datos(self) -> None:
        try:
            open_data_folder()
        except Exception as e:
            dialogs.show_error(self.root, e)

    def cargar_demo(self) -> None:
        kind_id = self.profile.get("kind", "negocio")
        forzar = False
        try:
            if demo.hay_datos():
                if not dialogs.ask_yes_no(
                    self.root,
                    "Datos de ejemplo",
                    "Este espacio ya tiene datos.\n\n¿Desea agregar de todos modos los datos de ejemplo? "
                    "Se sumarán a los existentes (puede eliminarlos después uno por uno).",
                ):
                    return
                forzar = True
            conteos = demo.cargar_datos_ejemplo(kind_id, forzar=forzar)
            partes = [f"{v} {k.replace('_', ' ')}" for k, v in conteos.items() if v]
            detalle = ", ".join(partes) if partes else "sin cambios"
            registrar_evento(f"Datos de ejemplo cargados ({kind_id}): {detalle}")
            self.refrescar_vista_actual()
            self.toast(f"Datos de ejemplo cargados: {detalle}", "success")
        except Exception as e:
            dialogs.show_error(self.root, e)

    # ------------------------------------------------------------------
    # Tema, cierre y reinicio
    # ------------------------------------------------------------------
    def toggle_theme(self) -> None:
        self.config["theme"] = "light" if self.is_dark else "dark"
        save_config(self.config)
        self.reiniciar()

    def reiniciar(self) -> None:
        """Reabre la aplicación (cambio de tema o de espacio contable)."""
        try:
            if self._toast_after is not None:
                self.root.after_cancel(self._toast_after)
        except Exception:
            pass
        self.root.destroy()
        root = tk.Tk()
        ContabilidadApp(root)
        root.mainloop()

    def on_close(self) -> None:
        try:
            geom = self.root.winfo_geometry()
            if _GEOM_RE.match(geom):
                self.config["window_geometry"] = geom
            save_config(self.config)
        except Exception:
            pass
        if self.config.get("auto_backup", True):
            try:
                backup.crear_backup()
            except Exception as exc:
                registrar_evento(f"No se pudo crear el respaldo automático al cerrar: {exc}")
        try:
            self.root.destroy()
        except tk.TclError:
            pass
