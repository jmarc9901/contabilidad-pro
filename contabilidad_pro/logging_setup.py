"""Registro de errores (logs) y captura de excepciones no controladas."""

from __future__ import annotations

import datetime as dt
import logging
import sys
import traceback
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any, Optional

from .paths import data_dir

_MARCA = "_contabilidad_pro_handler"


def log_dir() -> Path:
    path = data_dir() / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def log_path() -> Path:
    return log_dir() / "contabilidad.log"


def configurar_logging(nivel: int = logging.INFO) -> Path:
    """Configura un log rotativo en la carpeta de datos. Es idempotente."""
    ruta = log_path()
    root = logging.getLogger()
    root.setLevel(nivel)
    for h in list(root.handlers):
        if getattr(h, _MARCA, False):
            return ruta
    handler = RotatingFileHandler(ruta, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    setattr(handler, _MARCA, True)
    handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s", "%Y-%m-%d %H:%M:%S")
    )
    root.addHandler(handler)
    return ruta


def registrar_evento(mensaje: str, *, nivel: int = logging.INFO, exc_info: bool = False) -> None:
    logging.getLogger("contabilidad_pro").log(nivel, mensaje, exc_info=exc_info)


def leer_log(limite: int = 200) -> str:
    """Últimas líneas del registro (para mostrarlo en Configuración/Ayuda)."""
    ruta = log_path()
    if not ruta.exists():
        return ""
    try:
        lineas = ruta.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    return "\n".join(lineas[-max(1, int(limite)):])


def _texto_error(exc_type: Any, exc: Any) -> str:
    ts = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    tb = "".join(traceback.format_exception(exc_type, exc, exc.__traceback__))
    return f"[{ts}] Error no controlado: {exc_type.__name__}: {exc}\n{tb}"


def instalar_excepthook(root: Any = None, mostrar_dialogo: bool = True) -> None:
    """Registra errores no controlados y (en la UI) muestra un aviso amable."""
    log = logging.getLogger("contabilidad_pro")

    def _reportar(exc_type, exc, tb) -> None:  # noqa: ANN001
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc, tb)
            return
        log.error("Error no controlado: %s: %s\n%s", exc_type.__name__, exc, "".join(traceback.format_exception(exc_type, exc, tb)))
        if root is not None and mostrar_dialogo:
            try:
                from tkinter import messagebox

                messagebox.showerror(
                    "Error inesperado",
                    "Ocurrió un error inesperado, pero tus datos están a salvo.\n\n"
                    f"Detalle: {exc}\n\n"
                    "El detalle técnico se guardó en el registro de la aplicación\n"
                    "(Configuración → Ayuda y diagnóstico).",
                    parent=root,
                )
            except Exception:
                pass

    def _hook(exc_type, exc, tb) -> None:  # noqa: ANN001
        _reportar(exc_type, exc, tb)

    sys.excepthook = _hook
    if root is not None:
        try:
            root.report_callback_exception = _reportar
        except Exception:
            pass


def instalado_handler() -> Optional[bool]:
    root = logging.getLogger()
    return any(getattr(h, _MARCA, False) for h in root.handlers) or None
