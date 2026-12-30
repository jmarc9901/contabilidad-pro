"""Calculadora de monedas 100 % offline con tasas editables por el usuario."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .. import monedas
from ..numeros import formatear_numero
from . import dialogs
from .widgets import FONT, make_entry, money, round_button, show_toast, texto_a_valor


def abrir_calculadora(app) -> None:
    colors = app.COLORS
    config = app.config
    tasas_guardadas = monedas.cargar_tasas(config)

    dlg = tk.Toplevel(app.root)
    dlg.title("Calculadora de monedas")
    dlg.configure(bg=colors["bg_card"])
    dlg.transient(app.root)
    dlg.resizable(False, False)

    cont = tk.Frame(dlg, bg=colors["bg_card"])
    cont.pack(fill=tk.BOTH, expand=True, padx=26, pady=20)

    tk.Label(cont, text="Calculadora de monedas", font=(FONT, 17, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]).pack(
        anchor=tk.W
    )
    tk.Label(
        cont,
        text="Funciona sin internet. Usted decide las tasas: actualícelas a mano según su banco o su realidad.",
        font=(FONT, 9),
        bg=colors["bg_card"],
        fg=colors["text_secondary"],
        wraplength=520,
        justify=tk.LEFT,
    ).pack(anchor=tk.W, pady=(2, 14))

    # --- Conversión ---------------------------------------------------------
    caja = tk.Frame(cont, bg=colors["bg_card"])
    caja.pack(fill=tk.X)

    col_m = tk.Frame(caja, bg=colors["bg_card"])
    col_m.pack(side=tk.LEFT, padx=(0, 10))
    tk.Label(col_m, text="Monto", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(anchor=tk.W, pady=(0, 4))
    e_monto = make_entry(col_m, colors, width=16, font_size=14)
    e_monto.insert(0, "1")
    e_monto.pack(ipady=8)

    col_de = tk.Frame(caja, bg=colors["bg_card"])
    col_de.pack(side=tk.LEFT, padx=(0, 6))
    tk.Label(col_de, text="De", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(anchor=tk.W, pady=(0, 4))
    cb_de = ttk.Combobox(col_de, values=list(monedas.MONEDAS.keys()), width=6, state="readonly", font=(FONT, 11))
    cb_de.pack(ipady=6)

    col_swap = tk.Frame(caja, bg=colors["bg_card"])
    col_swap.pack(side=tk.LEFT, padx=4, pady=(18, 0))
    btn_swap = round_button(col_swap, "⇄", colors, lambda: _swap(), kind="secondary", height=36, font_size=12, padx=10)
    btn_swap.pack()

    col_a = tk.Frame(caja, bg=colors["bg_card"])
    col_a.pack(side=tk.LEFT, padx=(6, 0))
    tk.Label(col_a, text="A", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(anchor=tk.W, pady=(0, 4))
    cb_a = ttk.Combobox(col_a, values=list(monedas.MONEDAS.keys()), width=6, state="readonly", font=(FONT, 11))
    cb_a.pack(ipady=6)

    base = str(config.get("moneda_base", "CUP")).upper()
    if base not in monedas.MONEDAS:
        base = "CUP"
    cb_de.set(base)
    cb_a.set("USD" if base != "USD" else "EUR")

    res_panel = tk.Frame(cont, bg=colors["primary_soft"])
    res_panel.pack(fill=tk.X, pady=(14, 4))
    lbl_resultado = tk.Label(
        res_panel, text="", font=(FONT, 20, "bold"), bg=colors["primary_soft"], fg=colors["primary"], pady=10
    )
    lbl_resultado.pack(anchor=tk.W, padx=14)
    lbl_tasa = tk.Label(cont, text="", font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"])
    lbl_tasa.pack(anchor=tk.W, pady=(2, 10))

    # --- Tasas ----------------------------------------------------------------
    tk.Frame(cont, bg=colors["border"], height=1).pack(fill=tk.X, pady=(4, 8))
    tk.Label(
        cont, text="Tasas de cambio (cuántos CUP vale 1 unidad de cada moneda)", font=(FONT, 10, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]
    ).pack(anchor=tk.W)
    tk.Label(
        cont,
        text="Ejemplo: si 1 USD = 400 CUP, escriba 400 en USD. El CUP es la moneda base y vale 1.",
        font=(FONT, 8),
        bg=colors["bg_card"],
        fg=colors["text_muted"],
    ).pack(anchor=tk.W, pady=(0, 8))

    grid = tk.Frame(cont, bg=colors["bg_card"])
    grid.pack(fill=tk.X)
    rate_entries: dict[str, tk.Entry] = {}
    codigos = [c for c in monedas.MONEDAS if c != "CUP"]
    for i, code in enumerate(codigos):
        r, c = divmod(i, 3)
        celda = tk.Frame(grid, bg=colors["bg_card"])
        celda.grid(row=r, column=c, sticky="w", padx=(0, 14), pady=4)
        tk.Label(
            celda,
            text=f"{code} · {monedas.nombre_moneda(code)}",
            font=(FONT, 8),
            bg=colors["bg_card"],
            fg=colors["text_secondary"],
        ).pack(anchor=tk.W)
        e = make_entry(celda, colors, width=11, font_size=10)
        e.insert(0, formatear_numero(tasas_guardadas.get(code, 1.0), 4).replace(",", ""))
        e.pack(ipady=5, pady=(2, 0))
        rate_entries[code] = e
    rate_entries["CUP"] = None  # type: ignore[assignment]

    def _tasas_temp():
        tasas = {"CUP": 1.0}
        for code in codigos:
            txt = rate_entries[code].get().strip()
            if not txt:
                return None
            try:
                val = texto_a_valor(txt)
            except ValueError:
                return None
            if val <= 0:
                return None
            tasas[code] = val
        return tasas

    def _recalcular(_e=None) -> None:
        origen, destino = cb_de.get(), cb_a.get()
        tasas = _tasas_temp() or monedas.cargar_tasas(config)
        try:
            monto = texto_a_valor(e_monto.get()) if e_monto.get().strip() else 0.0
        except ValueError:
            lbl_resultado.config(text="Monto no válido")
            return
        try:
            convertido = monedas.convertir(monto, origen, destino, tasas)
            dec = 6 if destino == "BTC" else 2
            lbl_resultado.config(text=monedas.formatear(convertido, destino, dec))
            tasa = monedas.tasa_cruzada(origen, destino, tasas)
            lbl_tasa.config(
                text=f"Tasa usada: 1 {origen} = {formatear_numero(tasa, 4)} {destino}   ·   1 {destino} = {formatear_numero(monedas.tasa_cruzada(destino, origen, tasas), 4)} {origen}"
            )
        except Exception as exc:
            lbl_resultado.config(text="—")
            lbl_tasa.config(text=str(exc))

    def _swap() -> None:
        a, b = cb_de.get(), cb_a.get()
        cb_de.set(b)
        cb_a.set(a)
        _recalcular()

    def _guardar() -> None:
        tasas = _tasas_temp()
        if tasas is None:
            dialogs.show_error(dlg, "Las tasas deben ser números mayores a cero. Ejemplo: 400 o 400,50")
            return
        try:
            guardadas = monedas.guardar_tasas({**tasas, "CUP": 1.0}, config)
        except Exception as exc:
            dialogs.show_error(dlg, exc)
            return
        for code in codigos:
            rate_entries[code].delete(0, tk.END)
            rate_entries[code].insert(0, formatear_numero(guardadas.get(code, 1.0), 4).replace(",", ""))
        _recalcular()
        registrar = getattr(app, "toast", None)
        if callable(registrar):
            registrar("Tasas de cambio guardadas", "success")
        else:
            show_toast(app.root, colors, "Tasas de cambio guardadas", "success")

    for code in codigos:
        rate_entries[code].bind("<KeyRelease>", _recalcular)
    for w in (cb_de, cb_a):
        w.bind("<<ComboboxSelected>>", _recalcular)
    e_monto.bind("<KeyRelease>", _recalcular)

    bf = tk.Frame(cont, bg=colors["bg_card"])
    bf.pack(fill=tk.X, pady=(14, 0))
    round_button(bf, "Guardar tasas", colors, _guardar, kind="primary", height=40, padx=18).pack(side=tk.LEFT)
    round_button(bf, "Cerrar", colors, dlg.destroy, kind="secondary", height=40, bold=False, padx=18).pack(side=tk.RIGHT)

    dlg.bind("<Escape>", lambda _e: dlg.destroy())
    _recalcular()
    e_monto.focus_set()
    e_monto.selection_range(0, tk.END)
    dlg.update_idletasks()
    dialogs.center_on_parent(dlg, app.root, 580, max(520, dlg.winfo_reqheight() + 10))
    try:
        dlg.grab_set()
    except tk.TclError:
        pass
