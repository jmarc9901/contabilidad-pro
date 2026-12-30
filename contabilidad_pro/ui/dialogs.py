"""Diálogos modales comunes."""

from __future__ import annotations

import datetime as dt
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
from typing import Callable, Optional

from .. import fechas, models
from .widgets import FONT, DateEntry, apply_tree_style, centavos_a_texto, make_entry, round_button, texto_a_valor


def center_on_parent(dialog: tk.Toplevel, parent: tk.Tk | tk.Toplevel, w: int, h: int) -> None:
    dialog.update_idletasks()
    try:
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        if pw <= 1 or ph <= 1:
            x = max((dialog.winfo_screenwidth() - w) // 2, 0)
            y = max((dialog.winfo_screenheight() - h) // 2, 0)
        else:
            x = px + (pw - w) // 2
            y = py + (ph - h) // 2
    except tk.TclError:
        x, y = 100, 100
    dialog.geometry(f"{w}x{h}+{max(x, 0)}+{max(y, 0)}")


def confirm_delete(parent, msg: str = "¿Eliminar el registro seleccionado?") -> bool:
    return bool(messagebox.askyesno("Confirmar", msg, parent=parent))


def show_error(parent, err: Exception | str) -> None:
    messagebox.showerror("Error", str(err), parent=parent)


def show_ok(parent, msg: str) -> None:
    messagebox.showinfo("Listo", msg, parent=parent)


def ask_yes_no(parent, titulo: str, msg: str) -> bool:
    return bool(messagebox.askyesno(titulo, msg, parent=parent))


def prompt_text(parent, titulo: str, prompt: str, initial: str = "") -> Optional[str]:
    return simpledialog.askstring(titulo, prompt, initialvalue=initial, parent=parent)


class FormDialog(tk.Toplevel):
    def __init__(self, parent, colors: dict, title: str, width: int = 480, height: int = 420, subtitle: str = ""):
        super().__init__(parent)
        self.colors = colors
        self.result = None
        self._parent = parent
        self._width = width
        self._height_min = height
        self.title(title)
        self.configure(bg=colors["bg_card"])
        self.transient(parent)
        apply_tree_style(colors)
        self.body = tk.Frame(self, bg=colors["bg_card"])
        self.body.pack(fill=tk.BOTH, expand=True, padx=26, pady=20)
        tk.Label(
            self.body, text=title, font=(FONT, 16, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]
        ).pack(anchor=tk.W, pady=(0, 2 if subtitle else 14))
        if subtitle:
            tk.Label(
                self.body, text=subtitle, font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"], wraplength=width - 60, justify=tk.LEFT
            ).pack(anchor=tk.W, pady=(0, 12))
        # La botonera se empaqueta antes que los campos (side=BOTTOM) para que
        # nunca quede recortada aunque el formulario tenga muchos campos.
        self.btns = tk.Frame(self.body, bg=colors["bg_card"])
        self.btns.pack(side=tk.BOTTOM, fill=tk.X, pady=(14, 0))
        cancelar = round_button(self.btns, "Cancelar", colors, self.destroy, kind="secondary", height=42, bold=False, padx=20)
        cancelar.pack(side=tk.LEFT)
        guardar = round_button(self.btns, "Guardar", colors, self._on_save, kind="primary", height=42, padx=22)
        guardar.pack(side=tk.RIGHT)
        self.fields = tk.Frame(self.body, bg=colors["bg_card"])
        self.fields.pack(fill=tk.BOTH, expand=True)
        self._save_cb: Optional[Callable] = None
        self.bind("<Escape>", lambda _e: self.destroy())
        self.update_idletasks()
        self._ajustar_tamano()
        try:
            self.grab_set()
        except tk.TclError:
            pass
        # Los campos se añaden después de construir el diálogo; recalculamos
        # el alto cuando ya están todos para que nada quede oculto.
        self.after_idle(self._ajustar_tamano)

    def _ajustar_tamano(self) -> None:
        """Ajusta el alto del diálogo al contenido real (sin salirse de la pantalla)."""
        try:
            if not self.winfo_exists():
                return
            self.update_idletasks()
            sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
            w = max(self._width, min(self.winfo_reqwidth() + 4, max(360, sw - 60)))
            h = max(self._height_min, self.winfo_reqheight() + 4)
            h = min(h, max(320, sh - 90))
            center_on_parent(self, self._parent, w, h)
        except tk.TclError:
            pass

    def set_save(self, cb: Callable) -> None:
        self._save_cb = cb

    def _on_save(self) -> None:
        if self._save_cb:
            try:
                ok = self._save_cb()
            except Exception as e:
                show_error(self, e)
                return
            if ok is False:
                return
        self.destroy()

    def _label(self, label: str) -> None:
        tk.Label(
            self.fields, text=label, font=(FONT, 9, "bold"), bg=self.colors["bg_card"], fg=self.colors["text_secondary"]
        ).pack(anchor=tk.W)

    def add_entry(self, label: str, value: str = "", width: int = 40) -> tk.Entry:
        self._label(label)
        e = make_entry(self.fields, self.colors, width=width, font_size=11)
        e.insert(0, value)
        e.pack(fill=tk.X, ipady=8, pady=(4, 12))
        return e

    def add_date(self, label: str, value: str = "", width: int = 14) -> DateEntry:
        """Campo de fecha con calendario (acepta fechas naturales como «hoy»)."""
        self._label(label)
        de = DateEntry(
            self.fields,
            self.colors,
            width=width,
            value=value or dt.date.today().strftime("%Y-%m-%d"),
            bg_key="bg_card",
        )
        de.pack(anchor=tk.W, pady=(4, 12))
        return de

    def add_combo(self, label: str, values: list, value: str = "", readonly: bool = False) -> ttk.Combobox:
        self._label(label)
        cb = ttk.Combobox(self.fields, font=(FONT, 11), values=list(values), state="readonly" if readonly else "normal")
        if value:
            cb.set(value)
        elif values:
            cb.set(values[0])
        cb.pack(fill=tk.X, pady=(4, 12), ipady=5)
        return cb

    def add_check(self, label: str, value: bool = True) -> tk.BooleanVar:
        var = tk.BooleanVar(value=bool(value))
        tk.Checkbutton(
            self.fields,
            text=label,
            variable=var,
            bg=self.colors["bg_card"],
            fg=self.colors["text_primary"],
            selectcolor=self.colors["input_bg"],
            activebackground=self.colors["bg_card"],
            activeforeground=self.colors["text_primary"],
            font=(FONT, 10),
            anchor=tk.W,
        ).pack(anchor=tk.W, pady=(0, 10))
        return var

    def add_text(self, label: str, value: str = "", height: int = 3) -> tk.Text:
        self._label(label)
        t = tk.Text(
            self.fields,
            font=(FONT, 10),
            bg=self.colors["input_bg"],
            fg=self.colors["text_primary"],
            relief=tk.FLAT,
            height=height,
            insertbackground=self.colors["text_primary"],
            highlightthickness=1,
            highlightbackground=self.colors["input_border"],
            highlightcolor=self.colors["primary"],
            wrap=tk.WORD,
        )
        t.insert("1.0", value)
        t.pack(fill=tk.X, pady=(4, 12))
        return t


def _contacto_combo_values(contactos: list) -> list[str]:
    return ["(Ninguno)"] + [f"{c['id']} — {c['nombre']}" for c in contactos]


def _contacto_id_from_combo(val: str) -> Optional[int]:
    if val and val != "(Ninguno)" and "—" in val:
        try:
            return int(val.split("—", 1)[0].strip())
        except ValueError:
            return None
    return None


def movimiento_dialog(
    parent,
    colors: dict,
    config: dict,
    titulo: str,
    categorias: list[str],
    contactos: list,
    initial: Optional[dict] = None,
    on_save: Optional[Callable] = None,
    tipo: str = "",
) -> None:
    initial = initial or {}
    from .. import monedas

    dlg = FormDialog(
        parent,
        colors,
        titulo,
        520,
        560,
        subtitle=(
            "Fechas: «hoy», «ayer», «12/05» o «12 de mayo». Para otra moneda elija el código, "
            "escriba el monto en esa moneda y la tasa; se convierte a la moneda del espacio."
        ),
    )
    fecha = dlg.add_entry("Fecha", initial.get("fecha", dt.date.today().strftime("%Y-%m-%d")))
    desc = dlg.add_entry("Descripción", initial.get("descripcion", ""))
    _dec = int(config.get("decimal_places", 2))
    extranjera = bool(initial.get("moneda"))
    if extranjera and initial.get("monto_original") is not None:
        monto_txt = centavos_a_texto(int(initial["monto_original"]), _dec)
    elif initial.get("monto") is not None:
        monto_txt = centavos_a_texto(int(initial["monto"]), _dec)
    else:
        monto_txt = ""
    monto = dlg.add_entry("Monto", monto_txt)
    opciones_moneda = ["Moneda del espacio"] + [
        f"{codigo} — {datos['nombre']}" for codigo, datos in monedas.MONEDAS.items()
    ]
    moneda_combo = dlg.add_combo("Moneda", opciones_moneda, "Moneda del espacio", readonly=True)
    if extranjera:
        for op in opciones_moneda:
            if op.startswith(f"{str(initial['moneda']).upper()} —"):
                moneda_combo.set(op)
                break
    try:
        _tasas = monedas.cargar_tasas(config)
    except Exception:
        _tasas = {}
    tasa_valor = ""
    if extranjera and initial.get("tasa_cambio"):
        tasa_valor = str(initial.get("tasa_cambio"))
    tasa = dlg.add_entry("Tasa de cambio (moneda del espacio por 1 unidad de la moneda elegida)", tasa_valor)

    def _codigo_moneda() -> str:
        valor = (moneda_combo.get() or "").strip()
        if not valor or valor == "Moneda del espacio" or "—" not in valor:
            return ""
        return valor.split("—", 1)[0].strip().upper()

    def _al_elegir_moneda(_e=None):
        codigo = _codigo_moneda()
        if codigo:
            actual = tasa.get().strip()
            if not actual or actual in {str(v) for v in _tasas.values()}:
                tasa.delete(0, tk.END)
                tasa.insert(0, str(_tasas.get(codigo, "")))

    moneda_combo.bind("<<ComboboxSelected>>", _al_elegir_moneda)

    cats = list(categorias or ["Otros"])
    if initial.get("categoria") and initial["categoria"] not in cats:
        cats.append(initial["categoria"])
    cat = dlg.add_combo("Categoría", cats, initial.get("categoria", cats[0] if cats else "Otros"))
    nombres = _contacto_combo_values(contactos)
    contacto = dlg.add_combo("Contacto", nombres)
    if initial.get("contacto_id"):
        for n in nombres:
            if n.startswith(f"{initial['contacto_id']} —"):
                contacto.set(n)
                break
    notas = dlg.add_entry("Notas", initial.get("notas", "") or "")

    def save():
        try:
            fecha_iso = fechas.parse_fecha(fecha.get())
        except ValueError as exc:
            show_error(dlg, exc)
            return False
        categoria = (cat.get() or "Otros").strip() or "Otros"
        codigo = _codigo_moneda()
        data = {
            "fecha": fecha_iso,
            "descripcion": desc.get().strip(),
            "categoria": categoria,
            "notas": notas.get().strip(),
            "contacto_id": _contacto_id_from_combo(contacto.get()),
        }
        if codigo:
            data["monto"] = None
            data["moneda"] = codigo
            data["monto_original"] = texto_a_valor(monto.get())
            data["tasa_cambio"] = tasa.get().strip()
        else:
            data["monto"] = texto_a_valor(monto.get())
        if on_save:
            on_save(data)
        if tipo in ("ingreso", "egreso") and categoria not in categorias:
            try:
                if tipo == "ingreso":
                    models.agregar_categoria_ingreso(categoria)
                else:
                    models.agregar_categoria_egreso(categoria)
            except Exception:
                pass
        return True

    dlg.set_save(save)
    desc.focus_set()
    dlg.bind("<Return>", lambda _e: dlg._on_save())


def cuenta_dialog(
    parent,
    colors: dict,
    titulo: str,
    contactos: list,
    es_cobrar: bool = True,
    initial: Optional[dict] = None,
    on_save: Optional[Callable] = None,
    config: Optional[dict] = None,
) -> None:
    initial = initial or {}
    dlg = FormDialog(
        parent,
        colors,
        titulo,
        520,
        520,
        subtitle="Las fechas aceptan formatos como 2026-05-12, 12/05, «hoy» o «dentro de 15 días».",
    )
    fecha = dlg.add_entry("Fecha", initial.get("fecha", dt.date.today().strftime("%Y-%m-%d")))
    desc = dlg.add_entry("Descripción", initial.get("descripcion", ""))
    label_contacto = "Cliente" if es_cobrar else "Proveedor"
    texto = dlg.add_entry(label_contacto, initial.get("cliente") or initial.get("proveedor") or "")
    _dec = int((config or {}).get("decimal_places", 2))
    _m = initial.get("monto")
    monto = dlg.add_entry("Monto", centavos_a_texto(int(_m), _dec) if _m is not None else "")
    venc = dlg.add_entry(
        "Vencimiento",
        initial.get("fecha_vencimiento", (dt.date.today() + dt.timedelta(days=30)).strftime("%Y-%m-%d")),
    )
    nombres = _contacto_combo_values(contactos)
    contacto = dlg.add_combo("Contacto (agenda)", nombres)
    if initial.get("contacto_id"):
        for n in nombres:
            if n.startswith(f"{initial['contacto_id']} —"):
                contacto.set(n)
                break

    def save():
        try:
            fecha_iso = fechas.parse_fecha(fecha.get())
            venc_iso = fechas.parse_fecha(venc.get())
        except ValueError as exc:
            show_error(dlg, exc)
            return False
        cid = _contacto_id_from_combo(contacto.get())
        nombre = texto.get().strip()
        if not nombre and cid:
            c = models.get_contacto(cid)
            if c:
                nombre = c["nombre"]
        data = {
            "fecha": fecha_iso,
            "descripcion": desc.get().strip(),
            "monto": texto_a_valor(monto.get()),
            "fecha_vencimiento": venc_iso,
            "contacto_id": cid,
        }
        if es_cobrar:
            data["cliente"] = nombre
        else:
            data["proveedor"] = nombre
        if on_save:
            on_save(data)
        return True

    dlg.set_save(save)
    desc.focus_set()
    dlg.bind("<Return>", lambda _e: dlg._on_save())


def cobrar_pagar_dialog(parent, colors: dict, titulo: str, on_confirm: Callable) -> None:
    dlg = tk.Toplevel(parent)
    dlg.title(titulo)
    dlg.configure(bg=colors["bg_card"])
    dlg.transient(parent)
    apply_tree_style(colors)
    center_on_parent(dlg, parent, 430, 250)
    tk.Label(dlg, text=titulo, font=(FONT, 14, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]).pack(
        anchor=tk.W, padx=24, pady=(20, 8)
    )
    reg_var = tk.BooleanVar(value=True)
    pdf_var = tk.BooleanVar(value=True)
    tk.Checkbutton(
        dlg,
        text="Registrar el movimiento de caja automáticamente",
        variable=reg_var,
        bg=colors["bg_card"],
        fg=colors["text_primary"],
        selectcolor=colors["input_bg"],
        activebackground=colors["bg_card"],
        activeforeground=colors["text_primary"],
        font=(FONT, 10),
    ).pack(anchor=tk.W, padx=24)
    tk.Checkbutton(
        dlg,
        text="Generar recibo en PDF (requiere reportlab)",
        variable=pdf_var,
        bg=colors["bg_card"],
        fg=colors["text_primary"],
        selectcolor=colors["input_bg"],
        activebackground=colors["bg_card"],
        activeforeground=colors["text_primary"],
        font=(FONT, 10),
    ).pack(anchor=tk.W, padx=24, pady=8)

    def ok():
        try:
            on_confirm(reg_var.get(), pdf_var.get())
            dlg.destroy()
        except Exception as e:
            show_error(dlg, e)

    bf = tk.Frame(dlg, bg=colors["bg_card"])
    bf.pack(fill=tk.X, padx=24, pady=(10, 16))
    b_cancel = round_button(bf, "Cancelar", colors, dlg.destroy, kind="secondary", height=40, bold=False, padx=18)
    b_cancel.pack(side=tk.LEFT)
    b_ok = round_button(bf, "Confirmar", colors, ok, kind="success", height=40, padx=22)
    b_ok.pack(side=tk.RIGHT)
    dlg.bind("<Escape>", lambda _e: dlg.destroy())
    dlg.bind("<Return>", lambda _e: ok())
    try:
        dlg.grab_set()
    except tk.TclError:
        pass
