"""Registro rápido e inteligente: escriba «Almuerzo 12,50 ayer» y la app lo entiende."""

from __future__ import annotations

import datetime as dt
import tkinter as tk
from tkinter import ttk

from .. import fechas, models, smart
from ..logging_setup import registrar_evento
from . import dialogs
from .widgets import (
    FONT,
    DateEntry,
    centavos_a_texto,
    make_entry,
    money,
    round_button,
    round_rect,
    show_toast,
    texto_a_valor,
)


def _formatear_centavos(cents: int, dec: int) -> str:
    return centavos_a_texto(int(cents), dec)


def abrir_registro_rapido(app, tipo_inicial: str | None = None) -> None:
    colors = app.COLORS
    config = app.config
    terms = app.kind.get("terms", {})
    kind_id = app.profile.get("kind", "negocio")
    dec = int(config.get("decimal_places", 2))
    currency = str(config.get("currency", "$"))

    cats_por_tipo = {
        "ingreso": models.nombres_categorias("ingreso") or ["Otros"],
        "egreso": models.nombres_categorias("egreso") or ["Otros"],
    }
    contactos = models.listar_contactos()
    contacto_por_norm = {}
    contacto_display = {}
    for c in contactos:
        disp = f"{c['id']} — {c['nombre']}"
        contacto_por_norm[smart.normalizar(c["nombre"])] = disp
        contacto_display[disp] = c["nombre"]

    dlg = tk.Toplevel(app.root)
    dlg.title("Registro rápido")
    dlg.configure(bg=colors["bg_card"])
    dlg.transient(app.root)
    dlg.resizable(False, False)

    cont = tk.Frame(dlg, bg=colors["bg_card"])
    cont.pack(fill=tk.BOTH, expand=True, padx=26, pady=22)

    tk.Label(
        cont, text="Anotar movimiento", font=(FONT, 18, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]
    ).pack(anchor=tk.W)
    tk.Label(
        cont,
        text="Escriba como habla: «Almuerzo 12,50 ayer», «Cobro factura 200 a María», «Gasolina 40».",
        font=(FONT, 10),
        bg=colors["bg_card"],
        fg=colors["text_secondary"],
    ).pack(anchor=tk.W, pady=(2, 14))

    tipo_var = tk.StringVar(value=tipo_inicial if tipo_inicial in ("ingreso", "egreso") else "egreso")
    estado = {"forzar_tipo": False, "ultimo_contacto_nuevo": "", "cats_actuales": list(cats_por_tipo[tipo_var.get()])}

    # --- Selector de tipo ------------------------------------------------
    label_ing = str(terms.get("ingreso_singular", "ingreso")).capitalize()
    label_eg = str(terms.get("egreso_singular", "egreso")).capitalize()
    seg = tk.Canvas(cont, height=46, bg=colors["bg_card"], highlightthickness=0, bd=0, cursor="hand2")
    seg.pack(fill=tk.X)

    def dibujar_seg() -> None:
        seg.delete("all")
        w = seg.winfo_width()
        if w <= 1:
            w = 560
        round_rect(seg, 1, 1, w - 1, 45, 22, fill=colors["bg_hover"], outline=colors["border"])
        if tipo_var.get() == "ingreso":
            round_rect(seg, 4, 4, w / 2 - 2, 42, 19, fill=colors["success"], outline="")
            seg.create_text(w / 4, 23, text=label_ing, fill="white", font=(FONT, 10, "bold"))
            seg.create_text(3 * w / 4, 23, text=label_eg, fill=colors["text_secondary"], font=(FONT, 10, "bold"))
        else:
            round_rect(seg, w / 2 + 2, 4, w - 4, 42, 19, fill=colors["danger"], outline="")
            seg.create_text(w / 4, 23, text=label_ing, fill=colors["text_secondary"], font=(FONT, 10, "bold"))
            seg.create_text(3 * w / 4, 23, text=label_eg, fill="white", font=(FONT, 10, "bold"))

    # --- Entrada inteligente ----------------------------------------------
    tk.Label(
        cont, text="¿Qué pasó? (lenguaje natural)", font=(FONT, 9, "bold"), bg=colors["bg_card"], fg=colors["text_secondary"]
    ).pack(anchor=tk.W, pady=(12, 4))
    texto_var = tk.StringVar()
    smart_entry = tk.Entry(
        cont,
        textvariable=texto_var,
        font=(FONT, 13),
        bg=colors["input_bg"],
        fg=colors["text_primary"],
        relief=tk.FLAT,
        insertbackground=colors["text_primary"],
        highlightthickness=2,
        highlightbackground=colors["input_border"],
        highlightcolor=colors["primary"],
    )
    smart_entry.pack(fill=tk.X, ipady=10)

    preview = tk.Label(
        cont,
        text="Escriba una descripción y un monto, por ejemplo: Almuerzo 12,50",
        font=(FONT, 10, "bold"),
        bg=colors["bg_card"],
        fg=colors["text_secondary"],
        anchor=tk.W,
        justify=tk.LEFT,
        wraplength=560,
    )
    preview.pack(fill=tk.X, pady=(8, 4))

    chips_row = tk.Frame(cont, bg=colors["bg_card"])
    chips_row.pack(fill=tk.X, pady=(0, 6))

    # --- Campos editables ---------------------------------------------------
    tk.Frame(cont, bg=colors["border"], height=1).pack(fill=tk.X, pady=(8, 4))

    vars_campos = {
        "desc": tk.StringVar(),
        "monto": tk.StringVar(),
        "fecha": tk.StringVar(value=dt.date.today().strftime("%Y-%m-%d")),
        "cat": tk.StringVar(),
        "contacto": tk.StringVar(value="(Ninguno)"),
        "notas": tk.StringVar(),
    }

    def _col(parent, label: str, **pack_kw) -> tk.Frame:
        col = tk.Frame(parent, bg=colors["bg_card"])
        col.pack(**pack_kw)
        tk.Label(col, text=label, font=(FONT, 9), bg=colors["bg_card"], fg=colors["text_secondary"]).pack(
            anchor=tk.W, pady=(0, 4)
        )
        return col

    fila1 = tk.Frame(cont, bg=colors["bg_card"])
    fila1.pack(fill=tk.X, pady=(8, 8))
    col_desc = _col(fila1, "Descripción", side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
    e_desc = make_entry(col_desc, colors, width=30, font_size=11)
    e_desc.configure(textvariable=vars_campos["desc"])
    e_desc.pack(fill=tk.X, ipady=7)
    col_monto = _col(fila1, f"Monto ({currency.strip()})", side=tk.LEFT)
    e_monto = make_entry(col_monto, colors, width=14, font_size=12)
    e_monto.configure(textvariable=vars_campos["monto"])
    e_monto.pack(fill=tk.X, ipady=7)

    fila2 = tk.Frame(cont, bg=colors["bg_card"])
    fila2.pack(fill=tk.X, pady=(0, 2))
    col_fecha = _col(fila2, "Fecha", side=tk.LEFT, padx=(0, 10))
    de_fecha = DateEntry(col_fecha, colors, width=11)
    de_fecha.var = vars_campos["fecha"]
    de_fecha.entry.configure(textvariable=vars_campos["fecha"])
    de_fecha.pack()

    col_cat = _col(fila2, "Categoría", side=tk.LEFT, padx=(0, 10))
    cb_cat = ttk.Combobox(col_cat, textvariable=vars_campos["cat"], values=estado["cats_actuales"], width=17, font=(FONT, 10))
    cb_cat.pack(ipady=5)

    col_cont = _col(fila2, "Contacto", side=tk.LEFT, fill=tk.X, expand=True)
    cb_contacto = ttk.Combobox(
        col_cont,
        textvariable=vars_campos["contacto"],
        values=["(Ninguno)"] + list(contacto_display.keys()),
        width=22,
        font=(FONT, 10),
    )
    cb_contacto.pack(fill=tk.X, ipady=5)

    fila3 = tk.Frame(cont, bg=colors["bg_card"])
    fila3.pack(fill=tk.X, pady=(8, 0))
    col_notas = _col(fila3, "Notas (opcional)", side=tk.LEFT, fill=tk.X, expand=True)
    e_notas = make_entry(col_notas, colors, width=40, font_size=10)
    e_notas.configure(textvariable=vars_campos["notas"])
    e_notas.pack(fill=tk.X, ipady=6)

    chk_frame = tk.Frame(cont, bg=colors["bg_card"], height=26)
    chk_frame.pack(fill=tk.X, pady=(8, 0))
    chk_frame.pack_propagate(False)
    chk_var = tk.BooleanVar(value=True)
    chk_nuevo = tk.Checkbutton(
        chk_frame,
        text="",
        variable=chk_var,
        bg=colors["bg_card"],
        fg=colors["text_primary"],
        selectcolor=colors["input_bg"],
        activebackground=colors["bg_card"],
        activeforeground=colors["text_primary"],
        font=(FONT, 9),
        anchor=tk.W,
    )
    hint_contacto = tk.Label(
        chk_frame,
        text="",
        font=(FONT, 8),
        bg=colors["bg_card"],
        fg=colors["text_muted"],
        anchor=tk.W,
    )

    def _mostrar_contacto_nuevo(nombre: str) -> None:
        estado["ultimo_contacto_nuevo"] = nombre
        if nombre:
            hint_contacto.pack_forget()
            chk_nuevo.configure(text=f"Guardar «{nombre}» como contacto nuevo en la agenda")
            chk_var.set(True)
            chk_nuevo.pack(anchor=tk.W)
        else:
            chk_nuevo.pack_forget()
            hint_contacto.configure(text="Sugerencia: «… a María» o «… de Juan» vincula el contacto automáticamente.")
            hint_contacto.pack(anchor=tk.W)

    # --- Lógica de interpretación -------------------------------------------
    def _cargar_cats() -> None:
        cats = list(cats_por_tipo[tipo_var.get()])
        actual = vars_campos["cat"].get().strip()
        if actual and actual not in cats:
            cats.append(actual)
        if not cats:
            cats = ["Otros"]
        estado["cats_actuales"] = cats
        cb_cat.configure(values=cats)
        if not actual:
            vars_campos["cat"].set(cats[0])

    def _dibujar_preview(res: dict | None) -> None:
        if not res:
            preview.configure(
                text="Escriba una descripción y un monto, por ejemplo: Almuerzo 12,50",
                fg=colors["text_secondary"],
            )
            return
        if not res.get("valido"):
            preview.configure(text=smart.resumen_parse(res, currency, dec), fg=colors["text_secondary"])
            return
        texto = smart.resumen_parse(res, currency, dec)
        if res.get("confianza", 0) >= 0.8:
            texto += "  ·  ¡Listo para guardar!"
        elif res.get("confianza", 0) >= 0.6:
            texto += "  ·  Revise los campos antes de guardar"
        preview.configure(
            text=texto,
            fg=colors["success"] if res.get("tipo") == "ingreso" else colors["danger"],
        )

    def _aplicar_resultado(res: dict, actualizar_tipo: bool = True) -> None:
        if actualizar_tipo and tipo_var.get() != res.get("tipo") and res.get("tipo") in ("ingreso", "egreso"):
            tipo_var.set(res["tipo"])
            estado["cats_actuales"] = list(cats_por_tipo[tipo_var.get()])
            cb_cat.configure(values=estado["cats_actuales"])
            actual = vars_campos["cat"].get().strip()
            if actual not in estado["cats_actuales"]:
                vars_campos["cat"].set(estado["cats_actuales"][0] if estado["cats_actuales"] else "Otros")
            dibujar_seg()
            try:
                _dibujar_chips()
            except NameError:
                pass

        cats = list(estado["cats_actuales"])
        desc = res.get("descripcion") or ""
        if desc and not (desc in ("Gasto", "Ingreso") and not res.get("valido")):
            vars_campos["desc"].set(desc)
        if res.get("monto_centavos") is not None:
            vars_campos["monto"].set(_formatear_centavos(int(res["monto_centavos"]), dec))
        if res.get("fecha"):
            vars_campos["fecha"].set(res["fecha"])
        cat = res.get("categoria")
        if cat:
            if cat not in cats:
                cats.append(cat)
                cb_cat.configure(values=cats)
            vars_campos["cat"].set(cat)
        nombre_contacto = (res.get("contacto") or "").strip()
        if nombre_contacto:
            clave = smart.normalizar(nombre_contacto)
            disp = contacto_por_norm.get(clave)
            if disp:
                vars_campos["contacto"].set(disp)
                _mostrar_contacto_nuevo("")
            else:
                vars_campos["contacto"].set("(Ninguno)")
                _mostrar_contacto_nuevo(nombre_contacto)
        else:
            vars_campos["contacto"].set("(Ninguno)")
            _mostrar_contacto_nuevo("")

    def _parsear(forzar_tipo: bool = False) -> None:
        texto = texto_var.get().strip()
        if not texto:
            _dibujar_preview(None)
            return
        res = smart.parse_movimiento(
            texto,
            tipo_default=tipo_var.get(),
            kind_id=kind_id,
            categorias=cats_por_tipo,
            base=fechas.hoy(),
        )
        if forzar_tipo:
            res["tipo"] = tipo_var.get()
            # Recalcular categoría para el tipo forzado si la sugerida no aplica
            if res.get("categoria") not in cats_por_tipo[tipo_var.get()]:
                res["categoria"] = None
        _aplicar_resultado(res, actualizar_tipo=not forzar_tipo)
        _dibujar_preview(res)

    def _on_text(_e=None) -> None:
        if texto_var.get().strip():
            estado["forzar_tipo"] = False
        _parsear(forzar_tipo=estado["forzar_tipo"])

    def _click_seg(e) -> None:
        ancho = seg.winfo_width() or 1
        nuevo = "ingreso" if e.x < ancho / 2 else "egreso"
        if nuevo == tipo_var.get():
            return
        tipo_var.set(nuevo)
        estado["forzar_tipo"] = True
        estado["cats_actuales"] = list(cats_por_tipo[nuevo])
        actual = vars_campos["cat"].get().strip()
        cats = list(estado["cats_actuales"])
        cb_cat.configure(values=cats)
        if actual not in cats:
            vars_campos["cat"].set(cats[0] if cats else "Otros")
        dibujar_seg()
        _dibujar_chips()
        if texto_var.get().strip():
            _parsear(forzar_tipo=True)
        else:
            _dibujar_preview(None)

    def _rellenar_chip(texto: str) -> None:
        texto_var.set(texto)
        smart_entry.icursor(tk.END)
        smart_entry.focus_set()
        estado["forzar_tipo"] = False
        _parsear(forzar_tipo=False)

    def _dibujar_chips() -> None:
        for w in chips_row.winfo_children():
            w.destroy()
        tk.Label(chips_row, text="Ejemplos:", font=(FONT, 8), bg=colors["bg_card"], fg=colors["text_muted"]).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        if tipo_var.get() == "ingreso":
            ejemplos = ["Cobro factura 200 a María", "Venta 150 efectivo", "Sueldo 15000 hoy"]
        else:
            ejemplos = ["Almuerzo 12,50", "Gasolina 40 ayer", "Pago luz 850 el 5"]
        for ej in ejemplos:
            lbl = tk.Label(
                chips_row,
                text=ej,
                font=(FONT, 8),
                bg=colors["input_bg"],
                fg=colors["text_secondary"],
                padx=8,
                pady=3,
                cursor="hand2",
            )
            lbl.pack(side=tk.LEFT, padx=3)
            lbl.bind("<Button-1>", lambda _e, t=ej: _rellenar_chip(t))

    dibujar_seg()
    _cargar_cats()
    _dibujar_chips()
    _mostrar_contacto_nuevo("")

    seg.bind("<Configure>", lambda _e: dibujar_seg())
    seg.bind("<Button-1>", _click_seg)
    smart_entry.bind("<KeyRelease>", _on_text)
    cb_contacto.configure(values=["(Ninguno)"] + list(contacto_display.keys()))

    # --- Guardar -------------------------------------------------------------
    def _guardar(_e=None) -> None:
        try:
            fecha_iso = fechas.parse_fecha(vars_campos["fecha"].get())
            desc = vars_campos["desc"].get().strip()
            if not desc:
                raise ValueError("Escriba una descripción breve (por ejemplo: Almuerzo)")
            monto_txt = vars_campos["monto"].get().strip()
            if not monto_txt:
                raise ValueError("Escriba el monto (por ejemplo: 12,50)")
            monto = texto_a_valor(monto_txt)
            cat = (vars_campos["cat"].get() or "Otros").strip() or "Otros"
            tipo = tipo_var.get() if tipo_var.get() in ("ingreso", "egreso") else "egreso"
            cid = None
            val_cont = vars_campos["contacto"].get().strip()
            if val_cont and val_cont != "(Ninguno)" and "—" in val_cont:
                try:
                    cid = int(val_cont.split("—", 1)[0].strip())
                except ValueError:
                    cid = None
            if cid is None and estado["ultimo_contacto_nuevo"] and chk_var.get() and chk_nuevo.winfo_ismapped():
                cid = models.crear_contacto(
                    estado["ultimo_contacto_nuevo"],
                    tipo="cliente" if tipo == "ingreso" else "proveedor",
                )
            if tipo == "ingreso":
                rid = models.crear_ingreso(fecha_iso, desc, monto_txt, cat, notas=vars_campos["notas"].get().strip(), contacto_id=cid)
            else:
                rid = models.crear_egreso(fecha_iso, desc, monto_txt, cat, notas=vars_campos["notas"].get().strip(), contacto_id=cid)
            if cat not in cats_por_tipo[tipo]:
                try:
                    if tipo == "ingreso":
                        models.agregar_categoria_ingreso(cat)
                    else:
                        models.agregar_categoria_egreso(cat)
                except Exception:
                    pass
                cats_por_tipo[tipo].append(cat)
            row = models.get_ingreso(rid) if tipo == "ingreso" else models.get_egreso(rid)
            monto_cents = row["monto"] if row else int(round(monto * 100))
            registrar_evento(f"Registro rápido: {tipo} {rid} {desc} {monto_cents}")
            dlg.destroy()
            try:
                app.refrescar_vista_actual()
            except Exception:
                pass
            show_toast(
                app.root,
                colors,
                f"{'Ingreso' if tipo == 'ingreso' else 'Gasto'} guardado: {money(config, monto_cents)} · {cat}",
                "success",
            )
        except Exception as e:
            dialogs.show_error(dlg, e)

    bf = tk.Frame(cont, bg=colors["bg_card"])
    bf.pack(fill=tk.X, pady=(16, 0))
    guardar = round_button(bf, "Guardar movimiento", colors, _guardar, kind="primary", height=44, font_size=11, padx=24)
    guardar.pack(side=tk.RIGHT)
    cancelar = round_button(bf, "Cancelar", colors, dlg.destroy, kind="secondary", height=44, bold=False, padx=20)
    cancelar.pack(side=tk.RIGHT, padx=10)

    for w in (smart_entry, e_desc, e_monto):
        w.bind("<Return>", _guardar)
    dlg.bind("<Escape>", lambda _e: dlg.destroy())

    smart_entry.focus_set()
    dlg.update_idletasks()
    w = max(620, dlg.winfo_reqwidth() + 10)
    h = max(470, dlg.winfo_reqheight() + 10)
    dialogs.center_on_parent(dlg, app.root, w, h)
    try:
        dlg.grab_set()
    except tk.TclError:
        pass
