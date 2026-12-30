"""Gestor de espacios contables: crear, usar, duplicar y eliminar."""

from __future__ import annotations

import json
import tkinter as tk
from tkinter import messagebox

from .. import demo, profiles
from ..paths import DEFAULT_PROFILE_ID, config_path_for
from . import dialogs
from .widgets import FONT, RoundedPanel, make_tree, round_button, secondary_btn


def _leer_config_perfil(profile_id: str) -> dict:
    ruta = config_path_for(profile_id)
    if not ruta.exists():
        return {}
    try:
        data = json.loads(ruta.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _escribir_config_perfil(profile_id: str, data: dict) -> None:
    ruta = config_path_for(profile_id)
    try:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def _resumen_estadisticas(stats: dict) -> str:
    mov = int(stats.get("movimientos") or 0)
    ing = int(stats.get("ingresos") or 0)
    egr = int(stats.get("egresos") or 0)
    ultima = stats.get("ultima_fecha") or "—"
    if mov == 0:
        return "Espacio vacío: aún no tiene ingresos ni egresos registrados."
    return f"{mov} movimiento(s): {ing} ingreso(s) y {egr} egreso(s) · Último movimiento: {ultima}"


def abrir_gestor(app) -> None:
    colors = app.COLORS
    dlg = tk.Toplevel(app.root)
    dlg.title("Mis espacios contables")
    dlg.configure(bg=colors["bg_card"])
    dlg.transient(app.root)
    dlg.minsize(760, 500)
    try:
        dlg.grab_set()
    except tk.TclError:
        pass

    # Encabezado -----------------------------------------------------------
    head = tk.Frame(dlg, bg=colors["bg_card"])
    head.pack(fill=tk.X, padx=22, pady=(18, 4))
    tk.Label(
        head,
        text="Mis espacios contables",
        font=(FONT, 16, "bold"),
        bg=colors["bg_card"],
        fg=colors["text_primary"],
    ).pack(anchor=tk.W)
    tk.Label(
        head,
        text=(
            "Cada espacio guarda sus propios movimientos, categorías, contactos y configuración. "
            "Cambia entre ellos cuando quieras sin mezclar la información."
        ),
        font=(FONT, 9),
        bg=colors["bg_card"],
        fg=colors["text_secondary"],
        wraplength=780,
        justify=tk.LEFT,
    ).pack(anchor=tk.W, pady=(3, 0))

    # Lista de espacios ----------------------------------------------------
    panel = RoundedPanel(dlg, colors, radius=16, padding=10)
    panel.pack(fill=tk.BOTH, expand=True, padx=20, pady=(10, 6))
    tree = make_tree(
        panel.body,
        ("Nombre", "Tipo de contabilidad", "Movimientos", "Última fecha", "En uso"),
        colors,
        col_widths={
            "Nombre": 230,
            "Tipo de contabilidad": 190,
            "Movimientos": 100,
            "Última fecha": 110,
            "En uso": 80,
        },
        height=10,
    )

    detalle_var = tk.StringVar(value="")
    detalle = tk.Label(
        dlg,
        textvariable=detalle_var,
        font=(FONT, 9),
        bg=colors["bg_card"],
        fg=colors["text_secondary"],
        anchor=tk.W,
        justify=tk.LEFT,
        wraplength=800,
    )
    detalle.pack(fill=tk.X, padx=24, pady=(2, 2))

    conteo_var = tk.StringVar(value="")
    tk.Label(
        dlg,
        textvariable=conteo_var,
        font=(FONT, 8),
        bg=colors["bg_card"],
        fg=colors["text_muted"],
        anchor=tk.W,
    ).pack(fill=tk.X, padx=24, pady=(0, 10))

    def _regrab() -> None:
        try:
            if dlg.winfo_exists():
                dlg.grab_set()
        except tk.TclError:
            pass

    def _actualizar_detalle(_e=None) -> None:
        sel = tree.selection()
        if not sel:
            detalle_var.set("Seleccione un espacio para ver su detalle.")
            return
        pid = str(sel[0])
        perfil = next((p for p in profiles.listar_perfiles() if str(p.get("id")) == pid), None)
        if not perfil:
            detalle_var.set("")
            return
        stats = profiles.estadisticas_perfil(pid)
        partes = [_resumen_estadisticas(stats)]
        creado = str(perfil.get("created_at") or "")[:10]
        if creado:
            partes.append(f"Creado el {creado}")
        if pid == DEFAULT_PROFILE_ID:
            partes.append("Espacio principal (no se puede eliminar)")
        detalle_var.set(" · ".join(partes))

    def refresh(select_id: str | None = None) -> None:
        actual = tree.selection()
        if not select_id and actual:
            select_id = str(actual[0])
        activo = str(profiles.perfil_activo().get("id") or "")
        if not select_id:
            select_id = activo
        tree.delete(*tree.get_children())
        lista = profiles.listar_perfiles()
        for p in lista:
            pid = str(p.get("id"))
            stats = profiles.estadisticas_perfil(pid)
            tipo = profiles.get_kind(p.get("kind", "negocio"))["label"]
            en_uso = "● En uso" if pid == activo else ""
            tree.insert(
                "",
                tk.END,
                iid=pid,
                values=(
                    p.get("name", ""),
                    tipo,
                    str(stats.get("movimientos", 0)),
                    stats.get("ultima_fecha") or "—",
                    en_uso,
                ),
            )
        conteo = len(lista)
        conteo_var.set(f"{conteo} espacio(s) contable(s) · El espacio en uso se abre al iniciar la aplicación.")
        if select_id and tree.exists(select_id):
            tree.selection_set(select_id)
            tree.focus(select_id)
            tree.see(select_id)
        _actualizar_detalle()

    tree.bind("<<TreeviewSelect>>", _actualizar_detalle)

    def _seleccionado() -> str | None:
        sel = tree.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccione un espacio de la lista.", parent=dlg)
            _regrab()
            return None
        return str(sel[0])

    def _perfil(pid: str) -> dict | None:
        return next((p for p in profiles.listar_perfiles() if str(p.get("id")) == pid), None)

    # Acciones -------------------------------------------------------------
    def usar() -> None:
        pid = _seleccionado()
        if pid is None:
            return
        activo = str(profiles.perfil_activo().get("id") or "")
        if pid == activo:
            dialogs.show_ok(dlg, "Ese espacio ya está en uso.")
            _regrab()
            return
        try:
            profiles.cambiar_perfil(pid)
        except Exception as e:
            dialogs.show_error(dlg, e)
            _regrab()
            return
        try:
            dlg.destroy()
        except tk.TclError:
            pass
        app.reiniciar()

    def nuevo() -> None:
        form = dialogs.FormDialog(
            dlg,
            colors,
            "Nuevo espacio contable",
            540,
            560,
            subtitle=(
                "Elija el tipo de contabilidad según lo que va a llevar. "
                "Podrá cambiar la moneda y los decimales cuando quiera en Configuración."
            ),
        )
        nombre = form.add_entry("Nombre del espacio", "")
        kinds = profiles.listar_kinds()
        opciones = [f"{kid} — {data['label']}" for kid, data in kinds]
        combo = form.add_combo("Tipo de contabilidad", opciones, opciones[0] if opciones else "", readonly=True)
        moneda = form.add_entry("Moneda (símbolo o código)", str(kinds[0][1].get("currency", "$")) if kinds else "$")
        dec_var = form.add_combo("Decimales", ["0", "1", "2"], "2", readonly=True)
        abrir_var = form.add_check("Abrir este espacio al crearlo", value=False)
        demo_var = form.add_check("Cargar datos de ejemplo en el nuevo espacio", value=False)

        def _kid_actual() -> str:
            return (combo.get() or "").split("—", 1)[0].strip()

        def _al_cambiar_tipo(_e=None) -> None:
            kid = _kid_actual()
            data = profiles.get_kind(kid)
            moneda.delete(0, tk.END)
            moneda.insert(0, str(data.get("currency", "$")))
            dec_var.set(str(data.get("decimals", 2)))

        combo.bind("<<ComboboxSelected>>", _al_cambiar_tipo)

        def save():
            nombre_txt = nombre.get().strip()
            if not nombre_txt:
                raise ValueError("Escriba un nombre para el espacio.")
            kid = _kid_actual()
            if kid not in profiles.KINDS:
                raise ValueError("Seleccione un tipo de contabilidad válido.")
            moneda_txt = moneda.get().strip() or str(profiles.get_kind(kid).get("currency", "$"))
            try:
                decimales = max(0, min(2, int(dec_var.get())))
            except (TypeError, ValueError):
                decimales = int(profiles.get_kind(kid).get("decimals", 2))
            abrir = bool(abrir_var.get())
            con_demo = bool(demo_var.get())
            perfil = profiles.crear_perfil(
                nombre_txt,
                kid,
                activar=abrir,
                theme=app.config.get("theme", "light"),
            )
            pid = str(perfil["id"])

            # Ajustar moneda/decimales iniciales en la configuración del nuevo espacio.
            cfg_nuevo = _leer_config_perfil(pid)
            cfg_nuevo["currency"] = moneda_txt
            cfg_nuevo["decimal_places"] = decimales
            _escribir_config_perfil(pid, cfg_nuevo)

            error_demo = ""
            if con_demo:
                anterior = str(profiles.perfil_activo().get("id") or "")
                try:
                    if not abrir:
                        profiles.cambiar_perfil(pid)
                    demo.cargar_datos_ejemplo(kid, forzar=True)
                except Exception as exc:
                    error_demo = str(exc)
                finally:
                    if not abrir and anterior:
                        try:
                            profiles.cambiar_perfil(anterior)
                        except Exception:
                            pass

            if abrir:
                try:
                    dlg.destroy()
                except tk.TclError:
                    pass
                app.root.after(80, app.reiniciar)
                return False

            refresh(select_id=pid)
            _regrab()
            if error_demo:
                app.toast(
                    f"Espacio «{perfil['name']}» creado, pero no se cargaron los ejemplos: {error_demo}",
                    "warning",
                    duration=4200,
                )
            elif con_demo:
                app.toast(f"Espacio «{perfil['name']}» creado con datos de ejemplo", "success")
            else:
                app.toast(f"Espacio «{perfil['name']}» creado. Selecciónelo y pulse «Usar este espacio».", "success", duration=3600)
            return True

        form.set_save(save)
        nombre.focus_set()
        form.bind("<Return>", lambda _e: form._on_save())

    def renombrar() -> None:
        pid = _seleccionado()
        if pid is None:
            return
        perfil = _perfil(pid)
        if not perfil:
            refresh()
            return
        actual = str(perfil.get("name") or "")
        nuevo = dialogs.prompt_text(dlg, "Renombrar espacio", "Nuevo nombre del espacio:", initial=actual)
        _regrab()
        if nuevo is None:
            return
        nuevo = nuevo.strip()
        if not nuevo:
            dialogs.show_error(dlg, "El nombre no puede estar vacío.")
            _regrab()
            return
        if nuevo == actual:
            return
        try:
            profiles.renombrar_perfil(pid, nuevo)
        except Exception as e:
            dialogs.show_error(dlg, e)
            _regrab()
            return
        # Mantener sincronizado el nombre de la empresa si no había sido personalizado.
        activo = str(profiles.perfil_activo().get("id") or "")
        if pid == activo:
            if str(app.config.get("company_name") or "") in ("", actual):
                app.config["company_name"] = nuevo
                try:
                    from ..config import save_config

                    save_config(app.config)
                except Exception:
                    pass
            try:
                app.profile["name"] = nuevo
                app.actualizar_identidad()
            except Exception:
                pass
        else:
            cfg = _leer_config_perfil(pid)
            if str(cfg.get("company_name") or "") in ("", actual):
                cfg["company_name"] = nuevo
                _escribir_config_perfil(pid, cfg)
        refresh(select_id=pid)
        _regrab()
        app.toast(f"Espacio renombrado a «{nuevo}»", "success")

    def duplicar() -> None:
        pid = _seleccionado()
        if pid is None:
            return
        perfil = _perfil(pid)
        if not perfil:
            refresh()
            return
        sugerido = f"{perfil.get('name', 'Espacio')} (copia)"
        nuevo = dialogs.prompt_text(
            dlg,
            "Duplicar espacio",
            "Nombre del nuevo espacio (se copiarán movimientos, categorías y configuración):",
            initial=sugerido,
        )
        _regrab()
        if nuevo is None:
            return
        nuevo = nuevo.strip() or sugerido
        try:
            copia = profiles.duplicar_perfil(pid, nuevo)
        except Exception as e:
            dialogs.show_error(dlg, e)
            _regrab()
            return
        refresh(select_id=str(copia["id"]))
        _regrab()
        app.toast(f"Espacio duplicado: «{copia['name']}»", "success", duration=3600)

    def eliminar() -> None:
        pid = _seleccionado()
        if pid is None:
            return
        if pid == DEFAULT_PROFILE_ID:
            dialogs.show_error(dlg, "El espacio principal no se puede eliminar.")
            _regrab()
            return
        activo = str(profiles.perfil_activo().get("id") or "")
        if pid == activo:
            dialogs.show_error(
                dlg,
                "No puede eliminar el espacio que está en uso. Cambie primero a otro espacio y vuelva a intentarlo.",
            )
            _regrab()
            return
        perfil = _perfil(pid)
        if not perfil:
            refresh()
            return
        stats = profiles.estadisticas_perfil(pid)
        mov = int(stats.get("movimientos") or 0)
        detalle_mov = f" Se borrarán {mov} movimiento(s) junto con contactos, cuentas, recibos y configuración." if mov else (
            " También se borrarán sus contactos, cuentas, recibos y configuración."
        )
        if not dialogs.confirm_delete(
            dlg,
            f"¿Eliminar el espacio «{perfil.get('name', pid)}»?{detalle_mov}\n\nEsta acción no se puede deshacer.",
        ):
            _regrab()
            return
        try:
            profiles.eliminar_perfil(pid)
        except Exception as e:
            dialogs.show_error(dlg, e)
            _regrab()
            return
        refresh(select_id=activo)
        _regrab()
        app.toast("Espacio eliminado", "success")

    # Botonera -------------------------------------------------------------
    btns = tk.Frame(dlg, bg=colors["bg_card"])
    btns.pack(fill=tk.X, padx=22, pady=(4, 18))

    izq = tk.Frame(btns, bg=colors["bg_card"])
    izq.pack(side=tk.LEFT)
    usar_btn = round_button(izq, "Usar este espacio", colors, usar, kind="primary", height=40, padx=16)
    usar_btn.pack(side=tk.LEFT, padx=(0, 6))
    secondary_btn(izq, "Nuevo…", colors, nuevo)
    secondary_btn(izq, "Duplicar…", colors, duplicar)

    der = tk.Frame(btns, bg=colors["bg_card"])
    der.pack(side=tk.RIGHT)
    secondary_btn(der, "Renombrar…", colors, renombrar)
    secondary_btn(der, "Eliminar", colors, eliminar)
    secondary_btn(der, "Cerrar", colors, dlg.destroy)

    tree.bind("<Double-1>", lambda _e: usar())
    tree.bind("<Return>", lambda _e: usar())
    dlg.bind("<Escape>", lambda _e: dlg.destroy())
    dlg.bind("<F5>", lambda _e: refresh())

    refresh()
    dialogs.center_on_parent(dlg, app.root, 860, 580)
    _regrab()
