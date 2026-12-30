"""Ayuda rápida y ventana «Acerca de»."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .. import DESARROLLADOR, __version__
from ..paths import data_dir, logs_dir
from . import dialogs
from .widgets import (
    FONT,
    RoundedPanel,
    ScrollableFrame,
    round_button,
    theme_colors,
)


def _seccion(parent, colors: dict, titulo: str, texto: str) -> None:
    panel = RoundedPanel(parent, colors, radius=14, padding=14)
    panel.pack(fill=tk.X, pady=(0, 10))
    tk.Label(
        panel.body, text=titulo, font=(FONT, 12, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]
    ).pack(anchor=tk.W)
    tk.Label(
        panel.body,
        text=texto,
        font=(FONT, 10),
        bg=colors["bg_card"],
        fg=colors["text_secondary"],
        justify=tk.LEFT,
        anchor=tk.W,
        wraplength=720,
    ).pack(anchor=tk.W, pady=(6, 0))


def abrir_ayuda(app) -> None:
    colors = app.COLORS
    terms = app.kind.get("terms", {})
    ing = terms.get("ingreso_singular", "ingreso")
    egr = terms.get("egreso_singular", "egreso")

    dlg = tk.Toplevel(app.root)
    dlg.title("Guía rápida — Contabilidad Pro")
    dlg.configure(bg=colors["bg_main"])
    dlg.transient(app.root)
    dlg.minsize(780, 620)

    raiz = tk.Frame(dlg, bg=colors["bg_main"])
    raiz.pack(fill=tk.BOTH, expand=True, padx=26, pady=20)
    tk.Label(
        raiz, text="Guía rápida", font=(FONT, 22, "bold"), bg=colors["bg_main"], fg=colors["text_primary"]
    ).pack(anchor=tk.W)
    tk.Label(
        raiz,
        text="Lo esencial para usar Contabilidad Pro sin saber de contabilidad.",
        font=(FONT, 10),
        bg=colors["bg_main"],
        fg=colors["text_secondary"],
    ).pack(anchor=tk.W, pady=(2, 12))

    scroll = ScrollableFrame(raiz, colors, bg_key="bg_main")
    scroll.pack(fill=tk.BOTH, expand=True)
    inner = scroll.inner

    _seccion(
        inner,
        colors,
        "1. Primeros pasos (menos de un minuto)",
        f"• Pulse «+ Nuevo movimiento» (o Ctrl+N) y escriba lo que pasó: por ejemplo «Almuerzo 12,50 ayer» o «Venta 150 efectivo».\n"
        f"• La aplicación entiende el monto, la fecha, la categoría y el contacto. Revise la vista previa y pulse «Guardar movimiento».\n"
        f"• Anote cada {ing} y cada {egr} el mismo día que ocurra. Con eso su resumen mensual siempre estará al día.\n"
        f"• En {terms.get('dashboard', 'el resumen')} verá cuánto entró, cuánto salió y cuánto le quedó este mes.",
    )
    _seccion(
        inner,
        colors,
        "2. Lenguaje natural en el registro rápido",
        "Puede escribir como habla:\n"
        "• «Almuerzo 12,50» — entiende gasto, monto y categoría (Comida).\n"
        "• «Gasolina 40 ayer» — interpreta la fecha de ayer.\n"
        "• «Cobro factura 200 a María» — ingreso vinculado al contacto María.\n"
        "• «Pago luz 850 el 5» — fecha el día 5 del mes actual.\n"
        "• «Sueldo 15000 hoy» — ingreso en la categoría Sueldo.\n"
        "Montos: puede usar «12,50», «1.250,00» o «1,250.00». Fechas: «hoy», «ayer», «12/05», «12 de mayo».",
    )
    _seccion(
        inner,
        colors,
        "3. Atajos de teclado",
        "• Ctrl+N — nuevo movimiento (registro rápido)\n"
        "• Ctrl+K — paleta de comandos y búsqueda global (busca en movimientos, contactos, facturas, productos, cuentas, cartera y recibos)\n"
        "• Ctrl+F — ir al buscador de la vista actual\n"
        "• Ctrl+D — resumen (dashboard)    · Ctrl+I — ingresos    · Ctrl+E — egresos/gastos\n"
        "• Ctrl+P — presupuestos    · Ctrl+R — recurrentes    · Ctrl+T — reportes\n"
        "• Ctrl+B — crear copia de seguridad    · F1 — esta ayuda",
    )
    _seccion(
        inner,
        colors,
        "4. Presupuestos, recurrentes y reportes",
        "• En Presupuestos fije cuánto quiere gastar al mes por categoría; la barra cambia de color al acercarse al límite.\n"
        "• En Recurrentes registre pagos o ingresos fijos (alquiler, sueldo, internet). La app los anota automáticamente al abrirse cuando vencen.\n"
        "• En Reportes elija un período, vea su evolución mes a mes, desglose por categoría, antigüedad de deudas, estimación de impuestos y exporte a CSV o PDF.\n"
        "• Puede cerrar un mes para protegerlo de cambios; reábralo cuando lo necesite.",
    )
    _seccion(
        inner,
        colors,
        "5. Respaldos y privacidad",
        "• Todo funciona sin internet: sus datos viven solo en este equipo, en la carpeta de datos que se muestra en Configuración.\n"
        "• Al cerrar se crea una copia de seguridad automática (puede desactivarla en Configuración).\n"
        "• En Configuración → Respaldos puede crear una copia ahora, restaurar una anterior o exportar un respaldo portable .zip (con contraseña AES-256 si instala el paquete opcional pyzipper).\n"
        "• Antes de restaurar o importar se guarda automáticamente una copia de seguridad previa.",
    )
    _seccion(
        inner,
        colors,
        "6. Facturación, inventario y nómina (espacios de negocio)",
        "• Facturación: cree facturas numeradas (F-0001, F-0002…) con los ítems que necesite y su impuesto. Al emitirla, los productos del inventario descuentan stock; con «Abrir PDF» obtiene una factura lista para imprimir o enviar.\n"
        "• Al marcarla como pagada se crea automáticamente el ingreso en «Ventas». Al anularla se elimina ese ingreso y se devuelve el stock al inventario.\n"
        "• Inventario: registre productos con precio de costo, precio de venta y stock mínimo. Cada entrada, salida (venta, consumo, pérdida) o ajuste queda en el historial; los productos con stock bajo se avisan en la lista y se pueden filtrar.\n"
        "• Nómina: registre empleados con su salario y anote los pagos. Cada pago crea su egreso en la categoría «Nómina» y lo mantiene vinculado; si elimina el pago también se elimina su egreso.\n"
        "• Para registrar un ingreso o gasto en otra moneda (USD, EUR, MLC…), edite o cree el movimiento desde su lista: elija la moneda, escriba el monto en esa moneda y la tasa de cambio (la app propone la guardada en el conversor). El listado muestra el monto convertido y el original.",
    )
    _seccion(
        inner,
        colors,
        "7. Espacios contables",
        "Puede llevar varios espacios separados (por ejemplo «Mi Negocio» y «Gastos de casa») desde el enlace «Cambiar o crear espacio» en la barra lateral. Cada uno tiene sus propios movimientos, categorías y configuración. Las secciones de Facturación, Inventario y Nómina aparecen en los espacios de tipo negocio o empresa.",
    )

    pie = tk.Frame(raiz, bg=colors["bg_main"])
    pie.pack(fill=tk.X, pady=(12, 0))
    round_button(pie, "Cerrar", colors, dlg.destroy, kind="primary", height=40, padx=22).pack(side=tk.RIGHT)
    round_button(
        pie, "Abrir calculadora de monedas", colors, lambda: app.abrir_calculadora(), kind="secondary", height=40, bold=False, padx=16
    ).pack(side=tk.RIGHT, padx=(0, 8))
    round_button(
        pie, "Acerca de", colors, lambda: abrir_acerca(app), kind="secondary", height=40, bold=False, padx=16
    ).pack(side=tk.LEFT)

    dlg.bind("<Escape>", lambda _e: dlg.destroy())
    dlg.update_idletasks()
    dialogs.center_on_parent(dlg, app.root, 860, min(760, max(620, dlg.winfo_screenheight() - 90)))


def abrir_acerca(app) -> None:
    colors = app.COLORS
    dlg = tk.Toplevel(app.root)
    dlg.title("Acerca de Contabilidad Pro")
    dlg.configure(bg=colors["bg_card"])
    dlg.transient(app.root)
    dlg.resizable(False, False)

    cont = tk.Frame(dlg, bg=colors["bg_card"])
    cont.pack(fill=tk.BOTH, expand=True, padx=30, pady=24)
    marca = tk.Frame(cont, bg=colors["bg_card"])
    marca.pack(fill=tk.X)
    logo = tk.Canvas(marca, width=52, height=52, bg=colors["bg_card"], highlightthickness=0, bd=0)
    logo.pack(side=tk.LEFT, padx=(0, 12))
    logo.create_oval(2, 2, 50, 50, fill=colors["primary"], outline="")
    logo.create_text(26, 26, text="CP", fill="white", font=(FONT, 15, "bold"))
    col = tk.Frame(marca, bg=colors["bg_card"])
    col.pack(side=tk.LEFT)
    tk.Label(col, text="Contabilidad Pro", font=(FONT, 18, "bold"), bg=colors["bg_card"], fg=colors["text_primary"]).pack(
        anchor=tk.W
    )
    tk.Label(
        col,
        text=f"Versión {__version__} · 100 % offline · En español",
        font=(FONT, 9),
        bg=colors["bg_card"],
        fg=colors["text_secondary"],
    ).pack(anchor=tk.W)
    tk.Label(
        col,
        text=f"Desarrollado por {DESARROLLADOR}",
        font=(FONT, 9, "bold"),
        bg=colors["bg_card"],
        fg=colors["primary"],
    ).pack(anchor=tk.W, pady=(2, 0))

    tk.Label(
        cont,
        text="Contabilidad simple para personas, negocios, hogares e inversiones.\nSin cuentas en la nube, sin suscripciones y sin enviar sus datos a ningún servidor.",
        font=(FONT, 10),
        bg=colors["bg_card"],
        fg=colors["text_primary"],
        justify=tk.LEFT,
        wraplength=480,
    ).pack(anchor=tk.W, pady=(16, 10))

    info = (
        f"Desarrollador: {DESARROLLADOR}\n"
        f"© 2026 {DESARROLLADOR} · Licencia MIT (uso libre y gratuito, vea LICENSE)\n"
        f"Carpeta de datos: {data_dir()}\n"
        f"Registros (logs): {logs_dir()}\n\n"
        "Componentes: Python + Tkinter + SQLite (incluidos en la app).\n"
        "Opcionales: reportlab (PDF), Pillow (iconos/logo), pyzipper (cifrado AES-256 de respaldos)."
    )
    panel = tk.Frame(cont, bg=colors["input_bg"])
    panel.pack(fill=tk.X, pady=(4, 0))
    tk.Label(
        panel,
        text=info,
        font=(FONT, 9),
        bg=colors["input_bg"],
        fg=colors["text_secondary"],
        justify=tk.LEFT,
        anchor=tk.W,
        wraplength=500,
        padx=12,
        pady=10,
    ).pack(anchor=tk.W)

    pie = tk.Frame(cont, bg=colors["bg_card"])
    pie.pack(fill=tk.X, pady=(16, 0))
    round_button(pie, "Cerrar", colors, dlg.destroy, kind="primary", height=40, padx=22).pack(side=tk.RIGHT)

    dlg.bind("<Escape>", lambda _e: dlg.destroy())
    dlg.update_idletasks()
    dialogs.center_on_parent(dlg, app.root, 560, dlg.winfo_reqheight() + 20)
    try:
        dlg.grab_set()
    except tk.TclError:
        pass
