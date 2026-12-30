"""Asistente de primer uso: tipo de contabilidad, moneda y datos de ejemplo."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .. import profiles
from .widgets import FONT, RoundedPanel, make_entry, round_button, theme_colors


def mostrar_bienvenida(root: tk.Tk, config: dict) -> dict | None:
    """Muestra el asistente de bienvenida.

    Devuelve un diccionario con ``nombre``, ``kind``, ``currency``,
    ``decimals`` y ``demo`` (bool), o ``None`` si se cancela.
    """
    colors = theme_colors(config, config.get("theme", "light") == "dark")
    dlg = tk.Toplevel(root)
    dlg.title("Bienvenido a Contabilidad Pro")
    dlg.configure(bg=colors["bg_sidebar"])
    dlg.transient(root)
    dlg.grab_set()
    dlg.resizable(False, False)
    resultado: dict = {}

    cont = tk.Frame(dlg, bg=colors["bg_sidebar"])
    cont.pack(fill=tk.BOTH, expand=True, padx=36, pady=28)

    tk.Label(
        cont,
        text="CONTABILIDAD SIMPLE",
        font=(FONT, 9, "bold"),
        bg=colors["bg_sidebar"],
        fg=colors["primary"],
    ).pack(anchor=tk.W)
    tk.Label(
        cont,
        text="¿Qué quieres llevar?",
        font=(FONT, 24, "bold"),
        bg=colors["bg_sidebar"],
        fg=colors["text_primary"],
    ).pack(anchor=tk.W, pady=(4, 2))
    tk.Label(
        cont,
        text="Elige una opción para empezar. Podrás crear más espacios después.",
        font=(FONT, 10),
        bg=colors["bg_sidebar"],
        fg=colors["text_secondary"],
    ).pack(anchor=tk.W, pady=(0, 16))

    seleccion = tk.StringVar(value="personal")
    tarjetas: dict[str, RoundedPanel] = {}

    def elegir(kid: str) -> None:
        seleccion.set(kid)
        for k, panel in tarjetas.items():
            if k == kid:
                panel.set_style(bg_key="primary_soft", border_key="primary", border_width=2)
            else:
                panel.set_style(bg_key="bg_card", border_key="border", border_width=1)
            fondo = colors["primary_soft"] if k == kid else colors["bg_card"]
            for w in panel.body.winfo_children():
                w.configure(bg=fondo)

    for kid, data in profiles.listar_kinds():
        panel = RoundedPanel(cont, colors, radius=14, padding=12)
        panel.pack(fill=tk.X, pady=5)
        titulo = tk.Label(
            panel.body,
            text=data["label"],
            font=(FONT, 11, "bold"),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
            anchor=tk.W,
            cursor="hand2",
        )
        titulo.pack(fill=tk.X)
        desc = tk.Label(
            panel.body,
            text=data["desc"],
            font=(FONT, 9),
            bg=colors["bg_card"],
            fg=colors["text_secondary"],
            anchor=tk.W,
            cursor="hand2",
        )
        desc.pack(fill=tk.X, pady=(1, 0))
        for w in (panel, panel.canvas, panel.body, titulo, desc):
            w.bind("<Button-1>", lambda _e, k=kid: elegir(k))
        tarjetas[kid] = panel

    tk.Label(
        cont,
        text="Nombre del espacio (opcional)",
        font=(FONT, 9, "bold"),
        bg=colors["bg_sidebar"],
        fg=colors["text_secondary"],
    ).pack(anchor=tk.W, pady=(14, 4))
    nombre = make_entry(cont, colors, width=50, font_size=12)
    nombre.pack(fill=tk.X, ipady=8)

    # --- Moneda y decimales ------------------------------------------------
    fila = tk.Frame(cont, bg=colors["bg_sidebar"])
    fila.pack(fill=tk.X, pady=(12, 0))

    col_mon = tk.Frame(fila, bg=colors["bg_sidebar"])
    col_mon.pack(side=tk.LEFT)
    tk.Label(
        col_mon,
        text="Símbolo o código de moneda",
        font=(FONT, 9, "bold"),
        bg=colors["bg_sidebar"],
        fg=colors["text_secondary"],
    ).pack(anchor=tk.W, pady=(0, 4))
    moneda = make_entry(col_mon, colors, width=12, font_size=11)
    moneda.insert(0, str(config.get("currency", "$") or "$"))
    moneda.pack(ipady=7)
    tk.Label(
        col_mon,
        text="Ej.: $, CUP, USD, EUR",
        font=(FONT, 8),
        bg=colors["bg_sidebar"],
        fg=colors["text_muted"],
    ).pack(anchor=tk.W, pady=(3, 0))

    col_dec = tk.Frame(fila, bg=colors["bg_sidebar"])
    col_dec.pack(side=tk.LEFT, padx=(24, 0))
    tk.Label(
        col_dec,
        text="Decimales",
        font=(FONT, 9, "bold"),
        bg=colors["bg_sidebar"],
        fg=colors["text_secondary"],
    ).pack(anchor=tk.W, pady=(0, 4))
    dec_var = tk.StringVar(value=str(int(config.get("decimal_places", 2))))
    cb_dec = ttk.Combobox(col_dec, textvariable=dec_var, values=["0", "1", "2"], state="readonly", width=6, font=(FONT, 10))
    cb_dec.pack(ipady=4)
    tk.Label(
        col_dec,
        text="0 para monedas sin centavos",
        font=(FONT, 8),
        bg=colors["bg_sidebar"],
        fg=colors["text_muted"],
    ).pack(anchor=tk.W, pady=(3, 0))

    demo_var = tk.BooleanVar(value=False)
    tk.Checkbutton(
        cont,
        text="Cargar datos de ejemplo para probar la aplicación (puede borrarlos después)",
        variable=demo_var,
        bg=colors["bg_sidebar"],
        fg=colors["text_primary"],
        selectcolor=colors["input_bg"],
        activebackground=colors["bg_sidebar"],
        activeforeground=colors["text_primary"],
        font=(FONT, 9),
        anchor=tk.W,
    ).pack(anchor=tk.W, pady=(14, 0))

    btns = tk.Frame(cont, bg=colors["bg_sidebar"])
    btns.pack(fill=tk.X, pady=(20, 0))

    def crear() -> None:
        resultado["nombre"] = nombre.get().strip()
        resultado["kind"] = seleccion.get()
        resultado["currency"] = moneda.get().strip() or "$"
        try:
            resultado["decimals"] = max(0, min(2, int(dec_var.get() or 2)))
        except ValueError:
            resultado["decimals"] = 2
        resultado["demo"] = bool(demo_var.get())
        dlg.destroy()

    empezar = round_button(btns, "Empezar", colors, crear, kind="primary", height=46, font_size=11, padx=28)
    empezar.pack(side=tk.RIGHT)
    ahora = round_button(btns, "Ahora no", colors, dlg.destroy, kind="secondary", height=46, bold=False, padx=22)
    ahora.pack(side=tk.RIGHT, padx=10)

    nombre.bind("<Return>", lambda _e: crear())
    dlg.bind("<Return>", lambda _e: crear())
    elegir("personal")
    dlg.update_idletasks()
    w = 580
    h = dlg.winfo_reqheight() + 10
    try:
        x = max((root.winfo_screenwidth() - w) // 2, 0)
        y = max((root.winfo_screenheight() - h) // 2, 0)
    except tk.TclError:
        x, y = 100, 100
    dlg.geometry(f"{w}x{h}+{x}+{y}")
    dlg.protocol("WM_DELETE_WINDOW", dlg.destroy)
    try:
        dlg.wait_visibility()
        dlg.wait_window()
    except tk.TclError:
        pass
    return resultado or None
