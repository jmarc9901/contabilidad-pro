"""Widgets de UI reutilizables — estilo moderno con esquinas redondeadas."""

from __future__ import annotations

import calendar
import datetime as dt
import re
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk
from typing import Callable, Optional

from .. import fechas
from .. import numeros as _numeros

FONT = "Segoe UI"
_HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def _hex_to_rgb(color: str) -> tuple[int, int, int]:
    c = color.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def _mix(color: str, other: str, amount: float) -> str:
    r1, g1, b1 = _hex_to_rgb(color)
    r2, g2, b2 = _hex_to_rgb(other)
    r = int(r1 + (r2 - r1) * amount)
    g = int(g1 + (g2 - g1) * amount)
    b = int(b1 + (b2 - b1) * amount)
    return f"#{r:02x}{g:02x}{b:02x}"


def _valid_hex(color, fallback: str) -> str:
    try:
        c = str(color or "").strip()
        if _HEX_RE.match(c):
            return c.lower()
    except Exception:
        pass
    return fallback


def theme_colors(config: dict, is_dark: bool) -> dict:
    """Paleta moderna y coherente (claro y oscuro) con color de acento configurable."""
    config = config or {}
    if is_dark:
        base = {
            "bg_main": "#0A0F1C",
            "bg_card": "#131B2C",
            "bg_sidebar": "#0D1422",
            "bg_hover": "#1B2538",
            "text_primary": "#F3F6FB",
            "text_secondary": "#94A3B8",
            "text_muted": "#64748B",
            "border": "#1F2B44",
            "success": "#10B981",
            "success_hover": "#34D399",
            "success_soft": "#06372B",
            "danger": "#F04438",
            "danger_hover": "#F97066",
            "danger_soft": "#3F1212",
            "warning": "#F79009",
            "warning_hover": "#FDB022",
            "warning_soft": "#3B2506",
            "input_bg": "#0F1728",
            "input_border": "#243150",
            "white": "#FFFFFF",
        }
        accent = _valid_hex(config.get("primary_color"), "#4F46E5")
        base["primary"] = _mix(accent, "#FFFFFF", 0.24)
        base["primary_hover"] = _mix(accent, "#FFFFFF", 0.38)
        base["primary_soft"] = _mix(accent, base["bg_card"], 0.76)
        return base

    base = {
        "bg_main": "#F5F6FA",
        "bg_card": "#FFFFFF",
        "bg_sidebar": "#FFFFFF",
        "bg_hover": "#F3F4F8",
        "text_primary": "#111827",
        "text_secondary": "#6B7280",
        "text_muted": "#9CA3AF",
        "border": "#E8EAF2",
        "success": "#059669",
        "success_hover": "#0E9F5B",
        "success_soft": "#E7F8F0",
        "danger": "#DC2626",
        "danger_hover": "#C81E1E",
        "danger_soft": "#FEECEB",
        "warning": "#D97706",
        "warning_hover": "#B45309",
        "warning_soft": "#FEF3E6",
        "input_bg": "#F3F4F8",
        "input_border": "#E3E6F0",
        "white": "#FFFFFF",
    }
    accent = _valid_hex(config.get("primary_color"), "#4F46E5")
    base["primary"] = accent
    base["primary_hover"] = _mix(accent, "#000000", 0.14)
    base["primary_soft"] = _mix(accent, "#FFFFFF", 0.88)
    return base


def round_rect(canvas: tk.Canvas, x1: float, y1: float, x2: float, y2: float, r: float, **kwargs):
    """Dibuja un rectángulo con esquinas redondeadas sobre un Canvas."""
    r = max(0.0, min(r, abs(x2 - x1) / 2, abs(y2 - y1) / 2))
    pts = [
        x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
        x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
        x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
    ]
    return canvas.create_polygon(pts, smooth=True, **kwargs)


def _outer_bg(parent, colors: dict) -> str:
    try:
        bg = parent.cget("bg")
        if bg:
            return str(bg)
    except (tk.TclError, AttributeError):
        pass
    return colors["bg_main"]


class RoundedPanel(tk.Frame):
    """Panel con esquinas redondeadas y borde sutil. Los hijos van en `.body`."""

    def __init__(
        self,
        parent,
        colors: dict,
        radius: int = 18,
        padding: int = 16,
        bg_key: str = "bg_card",
        border_key: str = "border",
        border_width: int = 1,
    ):
        super().__init__(parent, bg=_outer_bg(parent, colors), bd=0, highlightthickness=0)
        self.colors = colors
        self.radius = radius
        self.padding = padding
        self.card_color = colors[bg_key]
        self.border_color = colors[border_key]
        self.border_width = border_width
        self._altura = 0
        self.canvas = tk.Canvas(self, bg=_outer_bg(parent, colors), highlightthickness=0, bd=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.body = tk.Frame(self.canvas, bg=self.card_color)
        self._win = self.canvas.create_window(padding, padding, window=self.body, anchor="nw")
        self.canvas.bind("<Configure>", self._on_canvas)
        self.body.bind("<Configure>", self._on_body)

    def set_style(
        self,
        bg_key: Optional[str] = None,
        border_key: Optional[str] = None,
        border_width: Optional[int] = None,
    ) -> None:
        if bg_key:
            self.card_color = self.colors[bg_key]
            self.body.configure(bg=self.card_color)
        if border_key:
            self.border_color = self.colors[border_key]
        if border_width is not None:
            self.border_width = border_width
        self._draw()

    def _draw(self) -> None:
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        if w <= 2 or h <= 2:
            return
        self.canvas.delete("bg")
        round_rect(
            self.canvas,
            1,
            1,
            w - 1,
            h - 1,
            self.radius,
            fill=self.card_color,
            outline=self.border_color,
            width=self.border_width,
            tags="bg",
        )
        self.canvas.tag_lower("bg")

    def _on_canvas(self, e) -> None:
        relleno = max(e.height - 2 * self.padding, 1)
        # Si el panel recibió más alto del que necesita su contenido (p. ej. un
        # listado expansible), estiramos el cuerpo para llenarlo. Si no, dejamos
        # que el cuerpo use su alto natural (height=0) para que pueda crecer al
        # añadir filas dinámicamente (categorías, presupuestos, etc.).
        try:
            alto_natural = self.body.winfo_reqheight()
        except tk.TclError:
            alto_natural = 0
        alto_item = relleno if relleno > alto_natural + 1 else 0
        self.canvas.itemconfigure(
            self._win,
            width=max(e.width - 2 * self.padding, 1),
            height=alto_item,
        )
        self._draw()

    def _on_body(self, _e=None) -> None:
        try:
            h = self.body.winfo_reqheight() + 2 * self.padding
            if self._altura != h:
                self._altura = h
                self.canvas.configure(height=h)
            w = self.canvas.winfo_width()
            if w > 1:
                self.canvas.itemconfigure(self._win, width=max(w - 2 * self.padding, 1))
            self._draw()
        except tk.TclError:
            pass


class ScrollableFrame(tk.Frame):
    """Contenedor con desplazamiento vertical; los hijos se agregan en ``.inner``."""

    def __init__(self, parent, colors: dict, bg_key: str = "bg_main"):
        bg = colors[bg_key]
        super().__init__(parent, bg=bg, bd=0, highlightthickness=0)
        self.colors = colors
        self._wheel_bound = False
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.vsb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self._on_yscroll)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", self._on_inner)
        self.canvas.bind("<Configure>", self._on_canvas)
        self.canvas.bind("<Enter>", lambda _e: self._bind_wheel())
        self.canvas.bind("<Leave>", lambda _e: self._unbind_wheel())
        self.inner.bind("<Enter>", lambda _e: self._bind_wheel())
        self.inner.bind("<Leave>", lambda _e: self._unbind_wheel())

    def _on_yscroll(self, lo, hi) -> None:
        if float(lo) <= 0.0 and float(hi) >= 1.0:
            self.vsb.pack_forget()
        else:
            if not self.vsb.winfo_ismapped():
                self.vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.vsb.set(lo, hi)

    def _on_inner(self, _e=None) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas(self, e) -> None:
        self.canvas.itemconfigure(self._win, width=max(e.width, 1))

    def _bind_wheel(self) -> None:
        if not self._wheel_bound:
            self.canvas.bind_all("<MouseWheel>", self._on_wheel)
            self._wheel_bound = True

    def _unbind_wheel(self) -> None:
        if self._wheel_bound:
            self.canvas.unbind_all("<MouseWheel>")
            self._wheel_bound = False

    def _on_wheel(self, e) -> None:
        try:
            if not self.winfo_exists():
                return
            bbox = self.canvas.bbox("all")
            if not bbox:
                return
            contenido = bbox[3] - bbox[1]
            visible = self.canvas.winfo_height()
            if contenido <= visible:
                return
            delta = int(getattr(e, "delta", 0) or 0)
            pasos = -1 if delta > 0 else 1
            if abs(delta) >= 120:
                pasos = -int(delta / 120)
            self.canvas.yview_scroll(pasos * 2, "units")
        except tk.TclError:
            pass

    def scroll_to_top(self) -> None:
        try:
            self.canvas.yview_moveto(0.0)
        except tk.TclError:
            pass

    def destroy(self) -> None:
        self._unbind_wheel()
        super().destroy()


def round_button(
    parent,
    text: str,
    colors: dict,
    command: Callable,
    kind: str = "primary",
    height: int = 38,
    font_size: int = 10,
    bold: bool = True,
    padx: int = 18,
    min_width: int = 0,
) -> tk.Canvas:
    """Botón tipo píldora dibujado en Canvas. No se empaqueta solo."""
    outer = _outer_bg(parent, colors)
    weight = "bold" if bold else "normal"
    fnt = tkfont.Font(family=FONT, size=font_size, weight=weight)
    width = max(fnt.measure(text) + 2 * padx, min_width)
    cv = tk.Canvas(parent, width=width, height=height, bg=outer, highlightthickness=0, bd=0, cursor="hand2")
    radius = height / 2
    font = (FONT, font_size, "bold") if bold else (FONT, font_size)

    def palette(state: str) -> tuple[str, str, str]:
        if kind == "secondary":
            fill = colors["bg_card"] if state == "normal" else colors["bg_hover"]
            return fill, colors["border"], colors["text_primary"]
        if kind == "ghost":
            fill = outer if state == "normal" else colors["bg_hover"]
            return fill, "", colors["text_primary"]
        base = colors.get(kind, colors["primary"])
        hover = colors.get(f"{kind}_hover") or _mix(base, "#000000", 0.12)
        return (base if state == "normal" else hover), "", colors["white"]

    def draw(state: str = "normal") -> None:
        cv.delete("all")
        fill, outline, fg = palette(state)
        if outline:
            round_rect(cv, 1, 1, width - 1, height - 1, radius, fill=fill, outline=outline, width=1)
        else:
            round_rect(cv, 0, 0, width, height, radius, fill=fill, outline="")
        cv.create_text(width / 2, height / 2, text=text, fill=fg, font=font)

    draw()
    cv.bind("<Enter>", lambda _e: draw("hover"))
    cv.bind("<Leave>", lambda _e: draw("normal"))
    cv.bind("<Button-1>", lambda _e: command())
    return cv


def kpi_card(
    parent,
    colors: dict,
    titulo: str,
    valor: str,
    ayuda: str = "",
    color_key: str = "primary",
    sub: str = "",
    sub_color_key: Optional[str] = None,
    wraplength: int = 220,
    valor_size: int = 20,
) -> RoundedPanel:
    """Tarjeta de indicador (no se empaqueta; el llamador decide)."""
    panel = RoundedPanel(parent, colors, radius=18, padding=16)
    body = panel.body
    color = colors.get(color_key, colors["primary"])
    head = tk.Frame(body, bg=colors["bg_card"])
    head.pack(fill=tk.X, anchor=tk.W)
    dot = tk.Canvas(head, width=10, height=10, bg=colors["bg_card"], highlightthickness=0, bd=0)
    dot.create_oval(1, 1, 9, 9, fill=color, outline="")
    dot.pack(side=tk.LEFT, padx=(0, 8))
    tk.Label(head, text=titulo, font=(FONT, 10), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(side=tk.LEFT)
    tk.Label(
        body, text=valor, font=(FONT, valor_size, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]
    ).pack(anchor=tk.W, pady=(10, 0))
    if sub:
        tk.Label(
            body,
            text=sub,
            font=(FONT, 9, "bold"),
            bg=colors["bg_card"],
            fg=colors.get(sub_color_key or color_key, colors["text_secondary"]),
            wraplength=wraplength,
            justify=tk.LEFT,
        ).pack(anchor=tk.W, pady=(3, 0))
    if ayuda:
        tk.Label(
            body,
            text=ayuda,
            font=(FONT, 8),
            bg=colors["bg_card"],
            fg=colors["text_secondary"],
            wraplength=wraplength,
            justify=tk.LEFT,
        ).pack(anchor=tk.W, pady=(4, 0))
    return panel


class ProgressBar(tk.Canvas):
    """Barra de progreso redondeada y ligera."""

    def __init__(self, parent, colors: dict, width: int = 220, height: int = 10, bg_key: str = "bg_card"):
        self.colors = colors
        self._bg = colors[bg_key]
        super().__init__(parent, width=width, height=height, bg=self._bg, highlightthickness=0, bd=0)
        self._width = width
        self._height = height
        self._pct = 0.0
        self._color = colors["primary"]
        self.bind("<Configure>", self._on_configure)
        self._draw()

    def set(self, pct: float, color_key: Optional[str] = None, max_pct: float = 100.0) -> None:
        self._pct = max(0.0, min(100.0, float(pct or 0) / max(1.0, float(max_pct)) * 100.0))
        if color_key:
            self._color = self.colors.get(color_key, self.colors["primary"])
        self._draw()

    def _on_configure(self, e) -> None:
        self._width = max(e.width, 1)
        self._height = max(e.height, 1)
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        w = max(self._width, 1)
        h = max(self._height, 1)
        round_rect(self, 0, 0, w, h, h / 2, fill=self.colors["bg_hover"], outline="")
        fill_w = max(h if self._pct > 0 else 0, w * self._pct / 100.0)
        if self._pct > 0:
            round_rect(self, 0, 0, min(fill_w, w), h, h / 2, fill=self._color, outline="")


def draw_icon(canvas: tk.Canvas, kind: str, cx: float, cy: float, color: str) -> None:
    """Iconos simples de línea, dibujados con primitivas."""
    w = 1.8

    def line(x1, y1, x2, y2):
        canvas.create_line(cx + x1, cy + y1, cx + x2, cy + y2, fill=color, width=w, capstyle=tk.ROUND)

    if kind == "dashboard":
        for dx in (-6, 2):
            for dy in (-6, 2):
                canvas.create_rectangle(cx + dx, cy + dy, cx + dx + 4, cy + dy + 4, outline=color, width=w)
    elif kind == "ingresos":
        line(0, -7, 0, 5)
        line(-4, 1, 0, 5)
        line(4, 1, 0, 5)
        line(-7, 7, 7, 7)
    elif kind == "egresos":
        line(0, 7, 0, -5)
        line(-4, -1, 0, -5)
        line(4, -1, 0, -5)
        line(-7, -7, 7, -7)
    elif kind in ("cxc", "cxp"):
        canvas.create_oval(cx - 7, cy - 7, cx + 7, cy + 7, outline=color, width=w)
        if kind == "cxc":
            line(0, -4, 0, 4)
            line(-3, 1, 0, 4)
            line(3, 1, 0, 4)
        else:
            line(0, 4, 0, -4)
            line(-3, -1, 0, -4)
            line(3, -1, 0, -4)
    elif kind == "contactos":
        canvas.create_oval(cx - 3, cy - 8, cx + 3, cy - 2, outline=color, width=w)
        canvas.create_arc(cx - 7, cy - 1, cx + 7, cy + 11, start=0, extent=180, style=tk.ARC, outline=color, width=w)
    elif kind == "cartera":
        line(-6, 7, -6, 2)
        line(0, 7, 0, -3)
        line(6, 7, 6, -7)
    elif kind == "recibos":
        canvas.create_rectangle(cx - 6, cy - 8, cx + 6, cy + 8, outline=color, width=w)
        line(-3, -3, 3, -3)
        line(-3, 0, 3, 0)
        line(-3, 3, 1, 3)
    elif kind == "reportes":
        line(-8, 7, 8, 7)
        line(-5, 5, -5, 0)
        line(0, 5, 0, -4)
        line(5, 5, 5, -7)
    elif kind == "presupuestos":
        canvas.create_oval(cx - 8, cy - 8, cx + 8, cy + 8, outline=color, width=w)
        canvas.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, outline=color, width=w)
        canvas.create_oval(cx - 1.5, cy - 1.5, cx + 1.5, cy + 1.5, fill=color, outline=color)
    elif kind == "recurrentes":
        canvas.create_arc(cx - 7, cy - 7, cx + 7, cy + 7, start=30, extent=140, style=tk.ARC, outline=color, width=w)
        line(5, -6, 7, -1)
        line(5, -6, 1, -4)
        canvas.create_arc(cx - 7, cy - 7, cx + 7, cy + 7, start=210, extent=140, style=tk.ARC, outline=color, width=w)
        line(-5, 6, -7, 1)
        line(-5, 6, -1, 4)
    elif kind == "calendario":
        canvas.create_rectangle(cx - 7, cy - 6, cx + 7, cy + 7, outline=color, width=w)
        line(-7, cy * 0 - 2, 7, -2)
        line(-3, -8, -3, -5)
        line(3, -8, 3, -5)
        for dx in (-4, 0, 4):
            canvas.create_oval(cx + dx - 1, cy + 1, cx + dx + 1, cy + 3, fill=color, outline=color)
    elif kind == "buscar":
        canvas.create_oval(cx - 7, cy - 7, cx + 1, cy + 1, outline=color, width=w)
        line(1, 1, 7, 7)
    elif kind == "ayuda":
        canvas.create_oval(cx - 8, cy - 8, cx + 8, cy + 8, outline=color, width=w)
        canvas.create_text(cx, cy + 0.5, text="?", fill=color, font=(FONT, 10, "bold"))
    elif kind == "calculadora":
        canvas.create_rectangle(cx - 6, cy - 8, cx + 6, cy + 8, outline=color, width=w)
        line(-3, -4, 3, -4)
        for dx in (-3, 0, 3):
            for dy in (0, 4):
                canvas.create_oval(cx + dx - 0.9, cy + dy - 0.9, cx + dx + 0.9, cy + dy + 0.9, fill=color, outline=color)
    elif kind == "importar":
        line(0, -7, 0, 3)
        line(-4, -1, 0, 3)
        line(4, -1, 0, 3)
        line(-7, 4, -7, 7)
        line(-7, 7, 7, 7)
        line(7, 4, 7, 7)
    elif kind == "exportar":
        line(0, 3, 0, -7)
        line(-4, -3, 0, -7)
        line(4, -3, 0, -7)
        line(-7, 4, -7, 7)
        line(-7, 7, 7, 7)
        line(7, 4, 7, 7)
    elif kind == "config":
        for yy, px in ((-5, -3), (0, 3), (5, -1)):
            line(-7, yy, 7, yy)
            canvas.create_oval(cx + px - 2, cy + yy - 2, cx + px + 2, cy + yy + 2, fill=color, outline=color)
    elif kind == "facturacion":
        canvas.create_rectangle(cx - 6, cy - 7, cx + 6, cy + 7, outline=color, width=w)
        line(-3, -3, 3, -3)
        line(-3, 0, 3, 0)
        line(-3, 3, 1, 3)
        line(3, 3, 3, 6)
    elif kind == "inventario":
        canvas.create_rectangle(cx - 7, cy - 3, cx + 7, cy + 7, outline=color, width=w)
        line(-7, -3, 0, -7)
        line(7, -3, 0, -7)
        line(0, -7, 0, 0)
        line(-7, -3, 0, 0)
        line(7, -3, 0, 0)
    elif kind == "nomina":
        canvas.create_oval(cx - 3, cy - 7, cx + 3, cy - 1, outline=color, width=w)
        canvas.create_arc(cx - 7, cy, cx + 7, cy + 13, start=0, extent=180, outline=color, width=w)
    else:
        canvas.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, outline=color, width=w)


def apply_tree_style(colors: dict) -> None:
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure(
        "Custom.Treeview",
        background=colors["bg_card"],
        foreground=colors["text_primary"],
        fieldbackground=colors["bg_card"],
        rowheight=40,
        font=(FONT, 10),
        borderwidth=0,
        relief="flat",
    )
    style.configure(
        "Custom.Treeview.Heading",
        background=colors["bg_card"],
        foreground=colors["text_secondary"],
        relief="flat",
        borderwidth=0,
        font=(FONT, 9, "bold"),
        padding=(10, 10),
    )
    style.map("Custom.Treeview.Heading", background=[("active", colors["bg_hover"])])
    style.map(
        "Custom.Treeview",
        background=[("selected", colors["primary"])],
        foreground=[("selected", colors["white"])],
    )
    try:
        style.layout("Custom.Treeview", [("Custom.Treeview.treearea", {"sticky": "nswe"})])
    except tk.TclError:
        pass
    style.configure(
        "TCombobox",
        fieldbackground=colors["input_bg"],
        background=colors["bg_card"],
        foreground=colors["text_primary"],
        arrowcolor=colors["text_secondary"],
        bordercolor=colors["border"],
        lightcolor=colors["border"],
        darkcolor=colors["border"],
        padding=6,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", colors["input_bg"])],
        foreground=[("readonly", colors["text_primary"])],
        selectbackground=[("readonly", colors["primary_soft"])],
        selectforeground=[("readonly", colors["text_primary"])],
    )
    style.configure(
        "Vertical.TScrollbar",
        background=colors["bg_hover"],
        troughcolor=colors["bg_main"],
        bordercolor=colors["bg_main"],
        arrowcolor=colors["text_secondary"],
    )
    try:
        root = tk._default_root
        if root is not None:
            root.option_add("*TCombobox*Listbox.background", colors["bg_card"])
            root.option_add("*TCombobox*Listbox.foreground", colors["text_primary"])
            root.option_add("*TCombobox*Listbox.selectBackground", colors["primary"])
            root.option_add("*TCombobox*Listbox.selectForeground", colors["white"])
            root.option_add("*TCombobox*Listbox.font", (FONT, 10))
    except Exception:
        pass


def make_entry(parent, colors: dict, width: int = 20, font_size: int = 10) -> tk.Entry:
    """Campo con fondo suave; al enfocar muestra un anillo del color principal."""
    return tk.Entry(
        parent,
        font=(FONT, font_size),
        bg=colors["input_bg"],
        fg=colors["text_primary"],
        relief=tk.FLAT,
        width=width,
        insertbackground=colors["text_primary"],
        highlightthickness=1,
        highlightbackground=colors["input_bg"],
        highlightcolor=colors["primary"],
    )


def labeled_entry(parent, colors: dict, label: str, width: int = 15) -> tk.Entry:
    tk.Label(
        parent, text=label, font=(FONT, 9), bg=_outer_bg(parent, colors), fg=colors["text_secondary"]
    ).pack(side=tk.LEFT, padx=(0, 6))
    e = make_entry(parent, colors, width=width, font_size=10)
    e.pack(side=tk.LEFT, padx=8, ipady=6)
    return e


def field(parent, colors: dict, label: str, width: int = 18) -> tk.Entry:
    """Campo con la etiqueta encima (más claro y moderno)."""
    col = tk.Frame(parent, bg=colors["bg_card"])
    col.pack(side=tk.LEFT, padx=(0, 12))
    tk.Label(
        col, text=label, font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]
    ).pack(anchor=tk.W, pady=(0, 4))
    e = make_entry(col, colors, width=width, font_size=11)
    e.pack(ipady=7)
    return e


def primary_btn(parent, text: str, colors: dict, command: Callable, color_key: str = "primary") -> tk.Canvas:
    kind = color_key if color_key in ("primary", "success", "danger", "warning") else "primary"
    b = round_button(parent, text, colors, command, kind=kind, height=38, padx=16)
    b.pack(side=tk.LEFT, padx=5, pady=2)
    return b


def secondary_btn(parent, text: str, colors: dict, command: Callable) -> tk.Canvas:
    b = round_button(parent, text, colors, command, kind="secondary", height=38, font_size=10, bold=False, padx=14)
    b.pack(side=tk.LEFT, padx=5, pady=2)
    return b


def make_tree(parent, columns: tuple, colors: dict, col_widths: Optional[dict] = None, height: int = 14) -> ttk.Treeview:
    apply_tree_style(colors)
    wrap = tk.Frame(parent, bg=colors["bg_card"])
    wrap.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 10))
    tree = ttk.Treeview(wrap, columns=columns, show="headings", height=height, style="Custom.Treeview")
    for col in columns:
        tree.heading(col, text=col, anchor=tk.W)
        w = 120
        if col_widths and col in col_widths:
            w = col_widths[col]
        elif col in ("Descripción", "Concepto", "Notas"):
            w = 260
        tree.column(col, width=w, anchor=tk.W, minwidth=40)
    sb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
    tree.configure(yscroll=sb.set)
    tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    sb.pack(side=tk.RIGHT, fill=tk.Y)
    return tree


# ---------------------------------------------------------------------------
# Fechas: selector con calendario
# ---------------------------------------------------------------------------

class CalendarPopup(tk.Toplevel):
    """Calendario emergente para elegir una fecha con el ratón."""

    def __init__(self, parent, colors: dict, anchor_widget, value: Optional[str] = None, on_select: Optional[Callable] = None):
        super().__init__(parent)
        self.colors = colors
        self.on_select = on_select
        self.overrideredirect(True)
        try:
            self.transient(parent.winfo_toplevel())
        except tk.TclError:
            pass
        base = fechas.hoy()
        if value:
            try:
                base = dt.date.fromisoformat(fechas.parse_fecha(value))
            except (ValueError, TypeError):
                base = fechas.hoy()
        self._anio = base.year
        self._mes = base.month
        self._seleccion = base
        self.configure(bg=colors["border"])
        outer = tk.Frame(self, bg=colors["bg_card"])
        outer.pack(padx=1, pady=1)
        self._contenedor = outer
        self._draw()
        try:
            self.update_idletasks()
            x = anchor_widget.winfo_rootx()
            y = anchor_widget.winfo_rooty() + anchor_widget.winfo_height() + 4
            w = self.winfo_reqwidth()
            h = self.winfo_reqheight()
            sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
            if x + w > sw:
                x = max(sw - w - 8, 0)
            if y + h > sh:
                y = max(anchor_widget.winfo_rooty() - h - 4, 0)
            self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
            self.lift()
            self.grab_set()
        except tk.TclError:
            pass
        self.bind("<Escape>", lambda _e: self._cerrar())

    def _cerrar(self) -> None:
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()

    def _elegir(self, dia: dt.date) -> None:
        cb = self.on_select
        self._cerrar()
        if cb:
            cb(dia.strftime("%Y-%m-%d"))

    def _mover(self, delta: int) -> None:
        total = self._anio * 12 + (self._mes - 1) + delta
        self._anio, m0 = divmod(total, 12)
        self._mes = m0 + 1
        self._draw()

    def _draw(self) -> None:
        c = self.colors
        for w in self._contenedor.winfo_children():
            w.destroy()
        header = tk.Frame(self._contenedor, bg=c["bg_card"])
        header.pack(fill=tk.X, padx=8, pady=(8, 4))
        nav = dict(font=(FONT, 12, "bold"), bg=c["bg_card"], fg=c["text_secondary"], cursor="hand2", padx=8)
        izq = tk.Label(header, text="‹", **nav)
        izq.pack(side=tk.LEFT)
        izq.bind("<Button-1>", lambda _e: self._mover(-1))
        cerrar = tk.Label(header, text="✕", font=(FONT, 8), bg=c["bg_card"], fg=c["text_muted"], cursor="hand2", padx=4)
        cerrar.pack(side=tk.RIGHT, padx=(6, 0))
        cerrar.bind("<Button-1>", lambda _e: self._cerrar())
        der = tk.Label(header, text="›", **nav)
        der.pack(side=tk.RIGHT)
        der.bind("<Button-1>", lambda _e: self._mover(1))
        tk.Label(
            header,
            text=f"{fechas.MESES[self._mes - 1].capitalize()} {self._anio}",
            font=(FONT, 10, "bold"),
            bg=c["bg_card"],
            fg=c["text_primary"],
        ).pack(side=tk.LEFT, fill=tk.X, expand=True)

        grid = tk.Frame(self._contenedor, bg=c["bg_card"])
        grid.pack(padx=8)
        for i, d in enumerate(fechas.DIAS_CORTOS):
            tk.Label(grid, text=d[:2].capitalize(), font=(FONT, 8, "bold"), bg=c["bg_card"], fg=c["text_muted"], width=4).grid(
                row=0, column=i, pady=(0, 2)
            )
        cal = calendar.Calendar(firstweekday=0)
        hoy = fechas.hoy()
        filas = cal.monthdatescalendar(self._anio, self._mes)
        for r, semana in enumerate(filas, start=1):
            for col, dia in enumerate(semana):
                en_mes = dia.month == self._mes
                es_hoy = dia == hoy
                bg = c["bg_card"]
                fg = c["text_primary"] if en_mes else c["text_muted"]
                if es_hoy:
                    bg = c["primary_soft"]
                    fg = c["primary"]
                lbl = tk.Label(
                    grid, text=str(dia.day), font=(FONT, 9, "bold" if es_hoy else "normal"), bg=bg, fg=fg, width=4, pady=4, cursor="hand2"
                )
                lbl.grid(row=r, column=col, padx=1, pady=1)
                lbl.bind("<Button-1>", lambda _e, d=dia: self._elegir(d))
                lbl.bind("<Enter>", lambda e, w=lbl, color=c["bg_hover"]: w.configure(bg=color))
                lbl.bind("<Leave>", lambda e, w=lbl, color=bg: w.configure(bg=color))

        pie = tk.Frame(self._contenedor, bg=c["bg_card"])
        pie.pack(fill=tk.X, padx=8, pady=8)
        for texto, fecha in (("Hoy", hoy), ("Ayer", hoy - dt.timedelta(days=1))):
            b = tk.Label(pie, text=texto, font=(FONT, 8, "bold"), bg=c["input_bg"], fg=c["text_primary"], padx=8, pady=3, cursor="hand2")
            b.pack(side=tk.LEFT, padx=(0, 6))
            b.bind("<Button-1>", lambda _e, f=fecha: self._elegir(f))


class DateEntry(tk.Frame):
    """Entrada de fecha con botón de calendario. Acepta fechas naturales ('hoy', 'ayer')."""

    def __init__(
        self,
        parent,
        colors: dict,
        width: int = 12,
        value: str = "",
        bg_key: str = "bg_card",
        on_change: Optional[Callable] = None,
    ):
        super().__init__(parent, bg=colors[bg_key])
        self.colors = colors
        self._bg_key = bg_key
        self._on_change = on_change
        self.var = tk.StringVar(value=value)
        self.entry = make_entry(self, colors, width=width, font_size=10)
        self.entry.configure(textvariable=self.var)
        self.entry.pack(side=tk.LEFT, ipady=6)
        self.btn = tk.Canvas(self, width=26, height=28, bg=colors["input_bg"], highlightthickness=0, cursor="hand2")
        self.btn.pack(side=tk.LEFT, padx=(2, 0))
        draw_icon(self.btn, "calendario", 13, 14, colors["text_secondary"])
        self.btn.bind("<Button-1>", self._abrir_calendario)

    def _abrir_calendario(self, _e=None):
        try:
            CalendarPopup(self, self.colors, self.btn, value=self.get(), on_select=self._set_from_cal)
        except tk.TclError:
            pass

    def _set_from_cal(self, iso: str) -> None:
        self.var.set(iso)
        if self._on_change:
            self._on_change()

    def get(self) -> str:
        return self.var.get()

    def set(self, value: str) -> None:
        self.var.set(value)

    def delete(self, first, last=None) -> None:
        self.entry.delete(first, last)

    def insert(self, index, text) -> None:
        self.entry.insert(index, text)

    def focus_set(self) -> None:  # type: ignore[override]
        self.entry.focus_set()


# ---------------------------------------------------------------------------
# Avisos breves (toasts)
# ---------------------------------------------------------------------------

def show_toast(root, colors: dict, message: str, kind: str = "success", duration: int = 2800) -> None:
    """Muestra un aviso breve no bloqueante en la parte inferior de la ventana."""
    try:
        if root is None or not root.winfo_exists():
            return
        palette = {
            "success": ("success", "✓"),
            "error": ("danger", "✕"),
            "warning": ("warning", "!"),
            "info": ("primary", "i"),
        }
        color_key, icon = palette.get(kind, palette["info"])
        bg = colors[color_key]
        top = tk.Toplevel(root)
        top.overrideredirect(True)
        try:
            top.attributes("-topmost", True)
        except tk.TclError:
            pass
        top.configure(bg=bg)
        texto = str(message)
        if len(texto) > 96:
            texto = texto[:93] + "…"
        tk.Label(
            top, text=f"  {icon}  {texto}  ", bg=bg, fg=colors["white"], font=(FONT, 10, "bold"), pady=10, padx=12
        ).pack()
        top.update_idletasks()
        w = top.winfo_reqwidth()
        h = top.winfo_reqheight()
        try:
            rx, ry = root.winfo_rootx(), root.winfo_rooty()
            rw, rh = root.winfo_width(), root.winfo_height()
            x = rx + (rw - w) // 2
            y = ry + rh - h - 64
            top.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        except tk.TclError:
            pass
        top.bind("<Button-1>", lambda _e: top.destroy())
        toasts = getattr(root, "_toasts", None)
        if toasts is None:
            toasts = []
            try:
                setattr(root, "_toasts", toasts)
            except Exception:
                pass
        toasts.append(top)

        def _cerrar() -> None:
            try:
                top.destroy()
            except tk.TclError:
                pass

        top.after(max(600, int(duration)), _cerrar)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Gráfico de barras agrupadas (Canvas)
# ---------------------------------------------------------------------------

def draw_bar_chart(
    canvas: tk.Canvas,
    items: list[dict],
    series: list[tuple[str, str, str]],
    colors: dict,
    config: Optional[dict] = None,
    labels_key: str = "etiqueta",
) -> None:
    """Dibuja barras agrupadas. ``series`` = [(clave, etiqueta, color_hex), ...]."""
    try:
        canvas.delete("chart")
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        if w <= 20 or h <= 20:
            return
        if not items:
            canvas.create_text(w / 2, h / 2, text="Sin datos para mostrar", fill=colors["text_secondary"], font=(FONT, 10), tags="chart")
            return
        usar_escala = config is not None
        left = 62 if usar_escala else 10
        right = 12
        top = 30
        bottom = h - 26
        if bottom - top < 24:
            return
        plot_w = max(w - left - right, 10)
        plot_h = bottom - top
        max_val = 0.0
        for it in items:
            for clave, _lbl, _col in series:
                try:
                    max_val = max(max_val, float(it.get(clave) or 0))
                except (TypeError, ValueError):
                    pass
        if max_val <= 0:
            canvas.create_text(w / 2, h / 2, text="Sin movimientos en el período", fill=colors["text_secondary"], font=(FONT, 10), tags="chart")
            return
        # Escala "bonita"
        import math

        magnitud = 10 ** max(0, int(math.floor(math.log10(max_val))) - 1)
        paso = max(magnitud, 1.0)
        while max_val / paso > 4:
            paso *= 2 if paso * 2 * 4 >= max_val else 2.5
            if max_val / paso <= 4:
                break
        techo = paso * max(1, int(math.ceil(max_val / paso - 1e-9)))
        # Rejilla y etiquetas del eje Y
        pasos = 4
        for i in range(pasos + 1):
            val = techo * i / pasos
            y = bottom - plot_h * i / pasos
            canvas.create_line(left, y, w - right, y, fill=colors["border"], dash=(2, 3), tags="chart")
            if usar_escala:
                canvas.create_text(
                    left - 6, y, text=short_money(config, int(round(val))), anchor=tk.E, fill=colors["text_muted"], font=(FONT, 8), tags="chart"
                )
        n = len(items)
        gw = plot_w / n
        k = max(1, len(series))
        bar_w = max(6.0, min(24.0, (gw * 0.62) / k))
        sep = 4.0
        for i, it in enumerate(items):
            total_w = k * bar_w + (k - 1) * sep
            x0 = left + i * gw + (gw - total_w) / 2
            for j, (clave, _lbl, color) in enumerate(series):
                try:
                    val = float(it.get(clave) or 0)
                except (TypeError, ValueError):
                    val = 0.0
                if val <= 0:
                    continue
                bh = max(2.0, val / techo * plot_h) if val > 0 else 0.0
                x = x0 + j * (bar_w + sep)
                round_rect(canvas, x, bottom - bh, x + bar_w, bottom, min(4.0, bar_w / 2), fill=color, outline="", tags="chart")
            etiqueta = str(it.get(labels_key) or "")
            canvas.create_text(
                left + i * gw + gw / 2, bottom + 13, text=etiqueta, fill=colors["text_secondary"], font=(FONT, 8), tags="chart"
            )
        # Leyenda (arriba a la izquierda)
        fnt = tkfont.Font(family=FONT, size=8)
        lx = left
        for _clave, etiqueta, color in series:
            canvas.create_rectangle(lx, 9, lx + 9, 18, fill=color, outline="", tags="chart")
            canvas.create_text(lx + 14, 13.5, text=etiqueta, anchor=tk.W, fill=colors["text_secondary"], font=(FONT, 8), tags="chart")
            lx += 14 + fnt.measure(etiqueta) + 18
    except tk.TclError:
        pass


def money(config: dict, value: float, decimal_places: Optional[int] = None) -> str:
    """Formatea un monto almacenado como centavos (entero) a moneda legible."""
    dec = int(decimal_places if decimal_places is not None else config.get("decimal_places", 2))
    cur = str(config.get("currency", "$"))
    try:
        return _numeros.formatear_moneda(float(value or 0), cur, dec, centavos_entrada=True)
    except (TypeError, ValueError):
        return f"{cur} 0"


def short_money(config: dict, cents: float) -> str:
    """Formato compacto para ejes de gráficos: $1,2 M / $12 k."""
    valor = float(cents or 0) / 100.0
    cur = str(config.get("currency", "$")).strip() or "$"
    sep = " " if len(cur) > 1 and not cur.endswith(" ") else ""
    signo = "-" if valor < 0 else ""
    v = abs(valor)
    if v >= 1_000_000:
        return f"{signo}{cur}{sep}{v / 1_000_000:.1f}M".replace(".0M", "M")
    if v >= 1_000:
        return f"{signo}{cur}{sep}{v / 1_000:.0f}k"
    return f"{signo}{cur}{sep}{v:.0f}"


def centavos_a_texto(cents: int, dec: int = 2) -> str:
    """Convierte centavos a texto editable (p. ej. 12345 -> '123.45')."""
    return f"{int(cents) / 100:.{int(dec)}f}"


def texto_a_valor(texto) -> float:
    """Parsea una entrada numérica hispana (delega en ``numeros.parse_numero``).

    - '10,50'    -> 10.5
    - '1.000,50' -> 1000.5
    - '1.000'    -> 1000
    - ''         -> 0.0
    """
    if texto is None or not str(texto).strip():
        return 0.0
    return _numeros.parse_numero(texto)
