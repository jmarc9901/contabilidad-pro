"""Asistente de importación de movimientos desde CSV (extractos bancarios, Excel, etc.)."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from .. import fechas, importers, models
from . import dialogs
from .widgets import (
    FONT,
    RoundedPanel,
    ScrollableFrame,
    make_entry,
    make_tree,
    money,
    round_button,
    round_rect,
)

_ETIQUETAS_CAMPOS = {
    "fecha": "Fecha",
    "descripcion": "Descripción / Concepto",
    "monto": "Monto / Importe",
    "categoria": "Categoría",
    "notas": "Notas",
    "contacto": "Contacto (cliente / proveedor)",
    "tipo": "Tipo (ingreso/egreso)",
}

_FORMATOS_FECHA = [
    ("auto", "Automático (dd/mm/aaaa o AAAA-MM-DD)"),
    ("dmy", "Día / Mes / Año"),
    ("mdy", "Mes / Día / Año"),
    ("ymd", "Año / Mes / Día"),
]

_FORMATOS_DECIMAL = [
    ("auto", "Automático (1.234,56 o 1,234.56)"),
    (",", "Coma decimal (1.234,56)"),
    (".", "Punto decimal (1,234.56)"),
]


def abrir_importador(app, tipo_inicial: str | None = "ingreso") -> None:
    colors = app.COLORS
    config = app.config
    dec = int(config.get("decimal_places", 2))
    terms = app.kind.get("terms", {})
    dlg = tk.Toplevel(app.root)
    dlg.title("Importar movimientos desde CSV")
    dlg.configure(bg=colors["bg_card"])
    dlg.transient(app.root)
    dlg.minsize(820, 640)

    estado: dict = {
        "path": None,
        "headers": [],
        "rows": [],
        "total_filas": 0,
        "meta": {},
        "combos": {},
    }

    raiz = tk.Frame(dlg, bg=colors["bg_card"])
    raiz.pack(fill=tk.BOTH, expand=True, padx=22, pady=18)
    tk.Label(
        raiz, text="Importar desde CSV", font=(FONT, 18, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]
    ).pack(anchor=tk.W)
    tk.Label(
        raiz,
        text="Desde un extracto del banco o una hoja de Excel guardada como CSV. Primero probamos sin guardar nada; usted revisa y luego importa.",
        font=(FONT, 9),
        bg=colors["bg_card"],
        fg=colors["text_secondary"],
        wraplength=760,
        justify=tk.LEFT,
    ).pack(anchor=tk.W, pady=(2, 10))

    scroll = ScrollableFrame(raiz, colors, bg_key="bg_card")
    scroll.pack(fill=tk.BOTH, expand=True)
    inner = scroll.inner

    # ------------------------------------------------------------------
    # 1) Archivo
    # ------------------------------------------------------------------
    p1 = RoundedPanel(inner, colors, radius=14, padding=12)
    p1.pack(fill=tk.X, pady=(0, 10))
    b1 = p1.body
    tk.Label(b1, text="1. Elija el archivo", font=(FONT, 11, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]).pack(
        anchor=tk.W
    )
    fila_archivo = tk.Frame(b1, bg=colors["bg_card"])
    fila_archivo.pack(fill=tk.X, pady=(8, 0))
    e_archivo = make_entry(fila_archivo, colors, width=60, font_size=10)
    e_archivo.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=6)
    lbl_info = tk.Label(
        b1, text="Aún no ha elegido un archivo.", font=(FONT, 8), bg=colors["bg_card"], fg=colors["text_muted"], anchor=tk.W
    )
    lbl_info.pack(fill=tk.X, pady=(6, 0))

    # ------------------------------------------------------------------
    # 2) Tipo y opciones
    # ------------------------------------------------------------------
    p2 = RoundedPanel(inner, colors, radius=14, padding=12)
    p2.pack(fill=tk.X, pady=(0, 10))
    b2 = p2.body
    tk.Label(b2, text="2. Tipo de movimiento y opciones", font=(FONT, 11, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]).pack(
        anchor=tk.W
    )

    etiqueta_ing = str(terms.get("ingreso_singular", "ingreso")).capitalize()
    etiqueta_egr = str(terms.get("egreso_singular", "egreso")).capitalize()
    tipo_var = tk.StringVar(value="egreso" if tipo_inicial == "egreso" else "ingreso")

    seg = tk.Canvas(b2, height=42, bg=colors["bg_card"], highlightthickness=0, bd=0, cursor="hand2")
    seg.pack(fill=tk.X, pady=(8, 8))

    def dibujar_seg() -> None:
        seg.delete("all")
        w = seg.winfo_width()
        if w <= 1:
            w = 700
        round_rect(seg, 1, 1, w - 1, 41, 20, fill=colors["bg_hover"], outline=colors["border"])
        if tipo_var.get() == "ingreso":
            round_rect(seg, 4, 4, w / 2 - 2, 38, 17, fill=colors["success"], outline="")
            seg.create_text(w / 4, 21, text=etiqueta_ing, fill="white", font=(FONT, 10, "bold"))
            seg.create_text(3 * w / 4, 21, text=etiqueta_egr, fill=colors["text_secondary"], font=(FONT, 10, "bold"))
        else:
            round_rect(seg, w / 2 + 2, 4, w - 4, 38, 17, fill=colors["danger"], outline="")
            seg.create_text(w / 4, 21, text=etiqueta_ing, fill=colors["text_secondary"], font=(FONT, 10, "bold"))
            seg.create_text(3 * w / 4, 21, text=etiqueta_egr, fill="white", font=(FONT, 10, "bold"))

    def click_seg(e) -> None:
        w = seg.winfo_width() or 1
        tipo_var.set("ingreso" if e.x < w / 2 else "egreso")
        dibujar_seg()
        _refrescar_categorias()

    seg.bind("<Configure>", lambda _e: dibujar_seg())
    seg.bind("<Button-1>", click_seg)

    opciones = tk.Frame(b2, bg=colors["bg_card"])
    opciones.pack(fill=tk.X)

    def _combo_opciones(parent, label, values, row, col, width=30) -> ttk.Combobox:
        tk.Label(parent, text=label, font=(FONT, 8), bg=colors["bg_card"], fg=colors["text_secondary"]).grid(
            row=row, column=col, sticky="w", padx=(0, 12), pady=(0, 3)
        )
        cb = ttk.Combobox(parent, values=values, width=width, state="readonly", font=(FONT, 9))
        cb.grid(row=row + 1, column=col, sticky="w", padx=(0, 12), pady=(0, 8))
        return cb

    cb_fecha_fmt = _combo_opciones(
        opciones, "Formato de fecha en el archivo", [lbl for _, lbl in _FORMATOS_FECHA], 0, 0, 32
    )
    cb_fecha_fmt.set(_FORMATOS_FECHA[0][1])
    cb_decimal = _combo_opciones(
        opciones, "Separador decimal", [lbl for _, lbl in _FORMATOS_DECIMAL], 0, 1, 32
    )
    cb_decimal.set(_FORMATOS_DECIMAL[0][1])

    tk.Label(opciones, text="Fecha por defecto (si la celda viene vacía)", font=(FONT, 8), bg=colors["bg_card"], fg=colors["text_secondary"]).grid(
        row=0, column=2, sticky="w", pady=(0, 3)
    )
    e_fecha_def = make_entry(opciones, colors, width=18, font_size=9)
    e_fecha_def.grid(row=1, column=2, sticky="w", pady=(0, 8))
    e_fecha_def.insert(0, fechas.hoy().strftime("%Y-%m-%d"))

    tk.Label(opciones, text="Descripción por defecto", font=(FONT, 8), bg=colors["bg_card"], fg=colors["text_secondary"]).grid(
        row=2, column=0, sticky="w", pady=(0, 3)
    )
    e_desc_def = make_entry(opciones, colors, width=30, font_size=9)
    e_desc_def.grid(row=3, column=0, sticky="w", pady=(0, 8))
    e_desc_def.insert(0, "Movimiento importado")

    tk.Label(opciones, text="Categoría por defecto", font=(FONT, 8), bg=colors["bg_card"], fg=colors["text_secondary"]).grid(
        row=2, column=1, sticky="w", pady=(0, 3)
    )
    cb_cat_def = ttk.Combobox(opciones, width=22, font=(FONT, 9))
    cb_cat_def.grid(row=3, column=1, sticky="w", pady=(0, 8))

    def _refrescar_categorias() -> None:
        cats = models.nombres_categorias(tipo_var.get()) or ["Otros"]
        cb_cat_def.configure(values=cats)
        if cb_cat_def.get().strip() not in cats:
            cb_cat_def.set("Otros" if "Otros" in cats else cats[0])

    chk_row = tk.Frame(b2, bg=colors["bg_card"])
    chk_row.pack(fill=tk.X, pady=(2, 0))
    chk_contactos = tk.BooleanVar(value=True)
    chk_duplicados = tk.BooleanVar(value=True)
    chk_tipo_col = tk.BooleanVar(value=False)
    for texto, var in (
        ("Crear contactos nuevos que aparezcan", chk_contactos),
        ("Evitar duplicados (misma fecha, descripción, monto y categoría)", chk_duplicados),
        ("Usar la columna «Tipo» si existe (ingreso/egreso por fila)", chk_tipo_col),
    ):
        tk.Checkbutton(
            chk_row,
            text=texto,
            variable=var,
            bg=colors["bg_card"],
            fg=colors["text_primary"],
            selectcolor=colors["input_bg"],
            activebackground=colors["bg_card"],
            activeforeground=colors["text_primary"],
            font=(FONT, 9),
            anchor=tk.W,
        ).pack(anchor=tk.W)

    # ------------------------------------------------------------------
    # 3) Mapeo de columnas
    # ------------------------------------------------------------------
    p3 = RoundedPanel(inner, colors, radius=14, padding=12)
    p3.pack(fill=tk.X, pady=(0, 10))
    b3 = p3.body
    tk.Label(b3, text="3. ¿Qué significa cada columna?", font=(FONT, 11, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]).pack(
        anchor=tk.W
    )
    tk.Label(
        b3,
        text="Al elegir un archivo lo adivinamos por usted. Solo cambie lo que haga falta.",
        font=(FONT, 8),
        bg=colors["bg_card"],
        fg=colors["text_muted"],
    ).pack(anchor=tk.W, pady=(0, 8))
    grid_map = tk.Frame(b3, bg=colors["bg_card"])
    grid_map.pack(fill=tk.X)
    for i, campo in enumerate(importers.CAMPOS_IMPORTABLES):
        r, c = divmod(i, 3)
        celda = tk.Frame(grid_map, bg=colors["bg_card"])
        celda.grid(row=r, column=c, sticky="ew", padx=(0, 14), pady=4)
        grid_map.grid_columnconfigure(c, weight=1)
        tk.Label(
            celda, text=_ETIQUETAS_CAMPOS[campo], font=(FONT, 8), bg=colors["bg_card"], fg=colors["text_secondary"]
        ).pack(anchor=tk.W)
        cb = ttk.Combobox(celda, values=["(Ninguna)"], state="readonly", width=22, font=(FONT, 9))
        cb.set("(Ninguna)")
        cb.pack(fill=tk.X, pady=(2, 0), ipady=3)
        estado["combos"][campo] = cb

    # ------------------------------------------------------------------
    # Resultado / vista previa
    # ------------------------------------------------------------------
    p4 = RoundedPanel(inner, colors, radius=14, padding=12)
    p4.pack(fill=tk.X, pady=(0, 4))
    b4 = p4.body
    lbl_resumen = tk.Label(
        b4,
        text="Cuando elija un archivo y pulse «Probar», aquí verá cuántos movimientos se importarían, cuáles se omitirían y por qué.",
        font=(FONT, 9),
        bg=colors["bg_card"],
        fg=colors["text_secondary"],
        anchor=tk.W,
        justify=tk.LEFT,
        wraplength=760,
    )
    lbl_resumen.pack(fill=tk.X)
    self_prev_wrap = tk.Frame(b4, bg=colors["bg_card"])
    self_prev_wrap.pack(fill=tk.X, pady=(8, 0))
    prev_wrap = self_prev_wrap
    err_wrap = tk.Frame(b4, bg=colors["bg_card"])
    err_wrap.pack(fill=tk.X, pady=(6, 0))

    # ------------------------------------------------------------------
    # Lógica
    # ------------------------------------------------------------------
    def _set_archivo(path: Path) -> None:
        try:
            data = importers.previsualizar_csv(path, max_filas=400)
        except Exception as exc:
            dialogs.show_error(dlg, f"No se pudo leer el archivo: {exc}")
            return
        headers = data["headers"]
        rows = data["rows"]
        estado.update(
            {
                "path": str(path),
                "headers": headers,
                "rows": rows,
                "total_filas": data["total_filas"],
                "meta": data,
            }
        )
        e_archivo.delete(0, tk.END)
        e_archivo.insert(0, str(path))
        delim = str(data.get("delimiter", ","))
        delim_txt = {"\t": "tabulador", ",": "coma", ";": "punto y coma", "|": "barra"}.get(delim, repr(delim))
        lbl_info.configure(
            text=(
                f"{path.name} · {data['total_filas']} fila(s) de datos · codificación {data.get('encoding', '?')} · "
                f"separador: {delim_txt} · {'con fila de encabezados' if data.get('has_header') else 'sin encabezados (columnas genéricas)'}"
            ),
            fg=colors["text_secondary"],
        )
        valores = ["(Ninguna)"] + headers
        sugerido = importers.mapear_columnas(headers, rows)
        for campo, cb in estado["combos"].items():
            cb.configure(values=valores)
            val = sugerido.get(campo)
            cb.set(val if val in headers else "(Ninguna)")
        if not sugerido.get("tipo"):
            chk_tipo_col.set(False)
        _limpiar_resultados()
        lbl_resumen.configure(
            text="Archivo cargado. Revise el mapeo y pulse «Probar» para ver el resultado sin guardar nada.",
            fg=colors["text_secondary"],
        )

    def _elegir_archivo(_e=None) -> None:
        path = filedialog.askopenfilename(
            parent=dlg,
            title="Seleccionar archivo CSV",
            filetypes=[("Archivos CSV", "*.csv"), ("Archivos de texto", "*.txt"), ("Todos los archivos", "*.*")],
        )
        if path:
            _set_archivo(Path(path))

    e_archivo.bind("<Return>", lambda _e: _cargar_desde_entry())
    round_button(fila_archivo, "Elegir archivo…", colors, _elegir_archivo, kind="primary", height=36, padx=14).pack(
        side=tk.LEFT, padx=(8, 0)
    )
    round_button(b1, "Usar ejemplo (crear plantilla)", colors, lambda: _usar_plantilla(), kind="secondary", height=32, font_size=9, bold=False, padx=12).pack(
        anchor=tk.W, pady=(8, 0)
    )

    def _cargar_desde_entry() -> None:
        txt = e_archivo.get().strip().strip('"')
        if txt and Path(txt).exists():
            _set_archivo(Path(txt))
        else:
            dialogs.show_error(dlg, "Escriba la ruta de un archivo CSV existente o use «Elegir archivo…»")

    def _usar_plantilla() -> None:
        try:
            path = importers.exportar_plantilla(tipo_var.get())
            _set_archivo(path)
            app.toast(f"Plantilla de ejemplo creada en {path.name}", "info")
        except Exception as exc:
            dialogs.show_error(dlg, exc)

    def _mapeo() -> dict:
        m = {}
        for campo, cb in estado["combos"].items():
            val = cb.get()
            m[campo] = None if (not val or val == "(Ninguna)") else val
        return m

    def _mapeo_inverso(opciones, etiqueta) -> str:
        for valor, lbl in opciones:
            if lbl == etiqueta:
                return valor
        return opciones[0][0]

    def _limpiar_resultados() -> None:
        for w in prev_wrap.winfo_children():
            w.destroy()
        for w in err_wrap.winfo_children():
            w.destroy()

    def _mostrar_resultado(res: dict, ejecutado: bool) -> None:
        _limpiar_resultados()
        total = int(res.get("total", 0))
        imp = int(res.get("importados", 0))
        dup = int(res.get("duplicados", 0))
        errs = res.get("errores", [])
        color_key = "success" if not errs else ("warning" if imp else "danger")
        if ejecutado:
            texto = f"Importación terminada: {imp} movimiento(s) guardado(s)"
        else:
            texto = f"Prueba (sin guardar): se importarían {imp} movimiento(s)"
        texto += f" de {total} fila(s)"
        if dup:
            texto += f" · {dup} duplicado(s) omitido(s)"
        if errs:
            texto += f" · {len(errs)} fila(s) con error"
        lbl_resumen.configure(text=texto, fg=colors[color_key])

        # Vista previa
        prev = res.get("vista_previa", [])
        if prev:
            tk.Label(
                prev_wrap,
                text="Vista previa (primeras filas interpretadas)" if not ejecutado else "Muestra de lo importado",
                font=(FONT, 9, "bold"),
                bg=colors["bg_card"],
                fg=colors["text_primary"],
            ).pack(anchor=tk.W, pady=(2, 4))
            tree = make_tree(
                prev_wrap,
                ("Fila", "Tipo", "Fecha", "Descripción", "Monto", "Categoría", "Contacto", "Estado"),
                colors,
                col_widths={"Fila": 44, "Tipo": 70, "Fecha": 86, "Descripción": 200, "Monto": 96, "Categoría": 100, "Contacto": 110, "Estado": 86},
                height=min(8, max(3, len(prev))),
            )
            for it in prev[:25]:
                tree.insert(
                    "",
                    tk.END,
                    values=(
                        it["fila"],
                        it["tipo"].capitalize(),
                        it["fecha"],
                        it["descripcion"],
                        money(config, it["monto"]),
                        it["categoria"],
                        it.get("contacto", ""),
                        "Duplicado" if it.get("duplicado") else "Se importa",
                    ),
                )
        # Errores
        if errs:
            tk.Label(
                err_wrap,
                text=f"Filas con problemas ({len(errs)}; se muestran hasta 12)",
                font=(FONT, 9, "bold"),
                bg=colors["bg_card"],
                fg=colors["danger"],
            ).pack(anchor=tk.W, pady=(4, 4))
            etree = make_tree(
                err_wrap,
                ("Fila", "Problema", "Datos"),
                colors,
                col_widths={"Fila": 50, "Problema": 260, "Datos": 380},
                height=min(6, max(2, len(errs))),
            )
            for e in errs[:12]:
                etree.insert("", tk.END, values=(e.get("fila", ""), e.get("error", ""), " | ".join(e.get("datos", []))))

    def _ejecutar(dry_run: bool) -> None:
        path = estado.get("path")
        if not path or not Path(path).exists():
            dialogs.show_error(dlg, "Primero elija un archivo CSV")
            return
        try:
            datos = importers.leer_csv(path) if not dry_run else {
                "headers": estado["headers"],
                "rows": estado["rows"],
                "total_filas": estado["total_filas"],
            }
            headers = datos["headers"]
            rows = datos["rows"]
            if estado["total_filas"] > len(rows) and dry_run:
                # La prueba se hace con todas las filas para dar contadores exactos.
                completos = importers.leer_csv(path)
                headers, rows = completos["headers"], completos["rows"]
            mapping = _mapeo()
            kwargs = dict(
                dry_run=dry_run,
                base=fechas.hoy(),
                fecha_formato=_mapeo_inverso(_FORMATOS_FECHA, cb_fecha_fmt.get()),
                decimal=_mapeo_inverso(_FORMATOS_DECIMAL, cb_decimal.get()),
                categoria_default=(cb_cat_def.get().strip() or "Otros"),
                fecha_default=e_fecha_def.get().strip() or None,
                descripcion_default=e_desc_def.get().strip() or "Movimiento importado",
                crear_contactos=bool(chk_contactos.get()),
                evitar_duplicados=bool(chk_duplicados.get()),
                usar_columna_tipo=bool(chk_tipo_col.get()),
            )
            if dry_run:
                res = importers.importar_movimientos(tipo_var.get(), headers, rows, mapping, **kwargs)
                _mostrar_resultado(res, ejecutado=False)
                return
            res = importers.importar_movimientos(tipo_var.get(), headers, rows, mapping, **kwargs)
        except Exception as exc:
            dialogs.show_error(dlg, exc)
            return
        _mostrar_resultado(res, ejecutado=True)
        try:
            app.refrescar_vista_actual()
        except Exception:
            pass
        msg = f"Importados {res.get('importados', 0)} movimiento(s)"
        if res.get("errores"):
            msg += f" · {len(res['errores'])} con error"
        app.toast(msg, "success" if res.get("importados") else "warning")
        if res.get("importados"):
            btn_importar.pack_forget()

    def _probar() -> None:
        _ejecutar(True)

    def _importar() -> None:
        try:
            completos = importers.leer_csv(estado["path"])
        except Exception as exc:
            dialogs.show_error(dlg, exc)
            return
        if not dialogs.ask_yes_no(
            dlg,
            "Confirmar importación",
            f"Se importarán las {completos['total_filas']} fila(s) del archivo como {etiqueta_ing if tipo_var.get() == 'ingreso' else etiqueta_egr}.\n\n"
            "¿Desea continuar? (Se recomienda haber pulsado «Probar» antes).",
        ):
            return
        _ejecutar(False)

    # ------------------------------------------------------------------
    # Botones inferiores
    # ------------------------------------------------------------------
    pie = tk.Frame(raiz, bg=colors["bg_card"])
    pie.pack(fill=tk.X, pady=(12, 0))
    round_button(pie, "Cerrar", colors, dlg.destroy, kind="secondary", height=40, bold=False, padx=18).pack(side=tk.RIGHT)
    btn_importar = round_button(pie, "Importar", colors, _importar, kind="success", height=40, padx=22)
    btn_importar.pack(side=tk.RIGHT, padx=(0, 8))
    round_button(pie, "Probar (sin guardar)", colors, _probar, kind="primary", height=40, padx=20).pack(side=tk.RIGHT, padx=(0, 8))

    dlg.bind("<Escape>", lambda _e: dlg.destroy())
    _refrescar_categorias()
    dibujar_seg()

    dlg.update_idletasks()
    dialogs.center_on_parent(dlg, app.root, 860, min(780, max(640, dlg.winfo_screenheight() - 90)))
    try:
        dlg.grab_set()
    except tk.TclError:
        pass


# Alias en español por comodidad
abrir_importador_csv = abrir_importador
