"""Paleta de comandos (Ctrl+K): acciones rápidas y búsqueda global."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .. import fechas, models, smart
from . import dialogs
from .widgets import FONT, apply_tree_style, draw_icon, money


class CommandPalette(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        colors = app.COLORS
        self.colors = colors
        self.items: list[dict] = []
        self.title("Comandos y búsqueda")
        self.configure(bg=colors["border"])
        self.transient(app.root)
        self.resizable(False, False)
        apply_tree_style(colors)

        wrap = tk.Frame(self, bg=colors["bg_card"])
        wrap.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)

        row = tk.Frame(wrap, bg=colors["bg_card"])
        row.pack(fill=tk.X, padx=16, pady=(14, 6))
        icon = tk.Canvas(row, width=26, height=26, bg=colors["bg_card"], highlightthickness=0, bd=0)
        icon.pack(side=tk.LEFT, padx=(0, 8))
        draw_icon(icon, "buscar", 13, 13, colors["text_secondary"])
        self.var = tk.StringVar()
        self.entry = tk.Entry(
            row,
            textvariable=self.var,
            font=(FONT, 13),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
            relief=tk.FLAT,
            insertbackground=colors["text_primary"],
            highlightthickness=0,
        )
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6)

        tk.Label(
            wrap,
            text="↑ ↓ moverse  ·  Enter ejecutar  ·  Esc cerrar  ·  Escriba para buscar en movimientos, contactos, cuentas, cartera y recibos",
            font=(FONT, 8),
            bg=colors["bg_card"],
            fg=colors["text_muted"],
            anchor=tk.W,
        ).pack(fill=tk.X, padx=18, pady=(0, 8))

        tk.Frame(wrap, bg=colors["border"], height=1).pack(fill=tk.X)

        list_wrap = tk.Frame(wrap, bg=colors["bg_card"])
        list_wrap.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.listbox = tk.Listbox(
            list_wrap,
            font=(FONT, 10),
            bg=colors["bg_card"],
            fg=colors["text_primary"],
            selectbackground=colors["primary"],
            selectforeground=colors["white"],
            relief=tk.FLAT,
            highlightthickness=0,
            activestyle="none",
            height=13,
            exportselection=False,
        )
        sb = ttk.Scrollbar(list_wrap, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=sb.set)
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        self._comandos = app.acciones_comandos()
        self.var.trace_add("write", lambda *_: self._refrescar())
        self.entry.bind("<Down>", self._on_down)
        self.entry.bind("<Up>", self._on_up)
        self.entry.bind("<Return>", self._on_enter)
        self.entry.bind("<KP_Enter>", self._on_enter)
        self.entry.bind("<Escape>", lambda _e: self.destroy())
        self.listbox.bind("<Double-1>", lambda _e: self._ejecutar())
        self.bind("<Escape>", lambda _e: self.destroy())
        self.protocol("WM_DELETE_WINDOW", self.destroy)

        self._refrescar()

        w, h = 680, 450
        try:
            self.update_idletasks()
            px, py = app.root.winfo_rootx(), app.root.winfo_rooty()
            pw = app.root.winfo_width()
            x = px + max((pw - w) // 2, 0)
            y = py + 90
            self.geometry(f"{w}x{h}+{max(x, 0)}+{max(y, 0)}")
            self.lift()
            self.entry.focus_set()
            self.grab_set()
        except tk.TclError:
            pass

    # ---- construcción de la lista ------------------------------------------
    def _refrescar(self) -> None:
        q = self.var.get().strip()
        nq = smart.normalizar(q) if q else ""
        palabras = [p for p in nq.split() if p]
        items: list[dict] = []

        def coincide(texto: str) -> bool:
            nt = smart.normalizar(texto)
            return all(p in nt for p in palabras)

        comandos = [c for c in self._comandos if not palabras or coincide(f"{c['titulo']} {c.get('detalle', '')}")]
        if palabras:
            comandos.sort(key=lambda c: (0 if smart.normalizar(c["titulo"]).startswith(palabras[0]) else 1, c["titulo"]))

        for c in comandos[:12 if palabras else 30]:
            atajo = f"   ({c['atajo']})" if c.get("atajo") else ""
            items.append(
                {
                    "texto": f"  {c['titulo']}{atajo} — {c.get('detalle', '')}".rstrip(" —"),
                    "run": c["run"],
                }
            )

        if len(q) >= 2:
            try:
                resultados = models.buscar_global(q, limite_por_grupo=4)
            except Exception:
                resultados = []
            if resultados:
                items.append({"texto": "", "run": None, "separador": True})
                for r in resultados:
                    monto_txt = ""
                    if r.get("monto") is not None:
                        monto_txt = f" · {money(self.app.config, r['monto'])}"
                    items.append(
                        {
                            "texto": f"  {r['grupo']} › {r['titulo']} — {r['subtitulo']}{monto_txt}",
                            "run": (lambda item=r: self.app.abrir_resultado(item)),
                        }
                    )

        self.listbox.delete(0, tk.END)
        self.items = []
        for it in items:
            if it.get("separador"):
                self.listbox.insert(tk.END, "  ────────────────────────────────────────────")
                self.listbox.itemconfigure(tk.END, fg=self.colors["text_muted"])
                self.items.append({"run": None, "separador": True})
                continue
            self.listbox.insert(tk.END, it["texto"])
            self.items.append(it)

        if not self.items:
            self.listbox.insert(tk.END, "  Sin resultados. Pruebe con otra palabra.")
            self.listbox.itemconfigure(tk.END, fg=self.colors["text_secondary"])
            self.items.append({"run": None})

        primero = self._primer_seleccionable(0)
        if primero is not None:
            self.listbox.selection_clear(0, tk.END)
            self.listbox.selection_set(primero)
            self.listbox.activate(primero)
            self.listbox.see(primero)

    def _primer_seleccionable(self, desde: int, paso: int = 1):
        i = desde
        while 0 <= i < len(self.items):
            if not self.items[i].get("separador") and self.items[i].get("run") is not None:
                return i
            i += paso
        return None

    # ---- navegación ---------------------------------------------------------
    def _mover(self, delta: int) -> None:
        cur = self.listbox.curselection()
        actual = cur[0] if cur else -1
        i = actual + delta
        while 0 <= i < len(self.items):
            if not self.items[i].get("separador") and self.items[i].get("run") is not None:
                self.listbox.selection_clear(0, tk.END)
                self.listbox.selection_set(i)
                self.listbox.activate(i)
                self.listbox.see(i)
                return
            i += delta

    def _on_down(self, _e=None):
        self._mover(1)
        return "break"

    def _on_up(self, _e=None):
        self._mover(-1)
        return "break"

    def _on_enter(self, _e=None):
        self._ejecutar()
        return "break"

    def _ejecutar(self) -> None:
        cur = self.listbox.curselection()
        if not cur:
            return
        i = cur[0]
        if i >= len(self.items):
            return
        run = self.items[i].get("run")
        if run is None:
            return
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()
        try:
            run()
        except Exception as e:
            dialogs.show_error(self.app.root, e)
