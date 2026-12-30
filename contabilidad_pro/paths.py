"""Rutas de datos del usuario (AppData), nunca junto al .exe.

Cada "espacio contable" (perfil) tiene su propia base de datos y su propia
configuración. El espacio principal usa los archivos clásicos
(`contabilidad.db` / `config.json`) para conservar los datos existentes.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path
from typing import Any


APP_DIR_NAME = "ContabilidadPro"
DEFAULT_PROFILE_ID = "default"
DEFAULT_PROFILE: dict[str, Any] = {"id": DEFAULT_PROFILE_ID, "name": "Mi Negocio", "kind": "negocio"}


def is_frozen() -> bool:
    return getattr(sys, "frozen", False)


def resource_dir() -> Path:
    """Carpeta de recursos empaquetados (logo, etc.)."""
    if is_frozen():
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def install_dir() -> Path:
    """Carpeta del ejecutable o del proyecto en desarrollo."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
    if base:
        root = Path(base) / APP_DIR_NAME
    else:
        root = Path.home() / f".{APP_DIR_NAME}"
    root.mkdir(parents=True, exist_ok=True)
    return root


# ---------- Espacios contables (perfiles) ----------

def perfiles_path() -> Path:
    return data_dir() / "perfiles.json"


def hay_perfiles() -> bool:
    return perfiles_path().exists()


def load_profiles() -> dict[str, Any]:
    path = perfiles_path()
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("profiles"), list) and data["profiles"]:
                return data
        except (OSError, json.JSONDecodeError):
            pass
    return {"active": DEFAULT_PROFILE_ID, "profiles": [dict(DEFAULT_PROFILE)]}


def save_profiles(data: dict[str, Any]) -> None:
    path = perfiles_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def active_profile() -> dict[str, Any]:
    data = load_profiles()
    for p in data["profiles"]:
        if p.get("id") == data.get("active"):
            return p
    return data["profiles"][0]


def set_active_profile(profile_id: str) -> None:
    data = load_profiles()
    if any(p.get("id") == profile_id for p in data["profiles"]):
        data["active"] = profile_id
        save_profiles(data)


def nuevo_id_perfil(nombre: str, data: dict[str, Any] | None = None) -> str:
    data = data or load_profiles()
    existentes = {p.get("id") for p in data["profiles"]}
    base = re.sub(r"[^a-z0-9]+", "-", (nombre or "").lower().strip()) or "espacio"
    base = base.strip("-") or "espacio"
    if base == DEFAULT_PROFILE_ID:
        base = "espacio"
    pid = base
    n = 2
    while pid in existentes:
        pid = f"{base}-{n}"
        n += 1
    return pid


def db_path_for(profile_id: str) -> Path:
    if profile_id == DEFAULT_PROFILE_ID:
        return data_dir() / "contabilidad.db"
    return data_dir() / f"contabilidad_{profile_id}.db"


def config_path_for(profile_id: str) -> Path:
    if profile_id == DEFAULT_PROFILE_ID:
        return data_dir() / "config.json"
    return data_dir() / f"config_{profile_id}.json"


def db_path() -> Path:
    return db_path_for(active_profile().get("id", DEFAULT_PROFILE_ID))


def config_path() -> Path:
    return config_path_for(active_profile().get("id", DEFAULT_PROFILE_ID))


# ---------- Carpetas comunes ----------

def backups_dir() -> Path:
    path = data_dir() / "backups"
    path.mkdir(parents=True, exist_ok=True)
    return path


def recibos_dir() -> Path:
    path = data_dir() / "recibos"
    path.mkdir(parents=True, exist_ok=True)
    return path


def facturas_dir() -> Path:
    path = data_dir() / "facturas"
    path.mkdir(parents=True, exist_ok=True)
    return path


def export_dir() -> Path:
    path = data_dir() / "exportaciones"
    path.mkdir(parents=True, exist_ok=True)
    return path


def logs_dir() -> Path:
    path = data_dir() / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def logo_path() -> Path | None:
    for candidate in (
        resource_dir() / "logo.png",
        install_dir() / "logo.png",
        data_dir() / "logo.png",
    ):
        if candidate.exists():
            return candidate
    return None


def migrate_legacy_data() -> None:
    """Copia BD/config antiguos desde la carpeta del exe/proyecto al espacio principal."""
    dest_db = db_path_for(DEFAULT_PROFILE_ID)
    dest_cfg = config_path_for(DEFAULT_PROFILE_ID)
    source_root = install_dir()

    for name, dest in (("contabilidad.db", dest_db), ("config.json", dest_cfg)):
        src = source_root / name
        if src.exists() and not dest.exists():
            try:
                shutil.copy2(src, dest)
            except OSError:
                pass

    # También mirar cwd (desarrollo / arranque desde otra carpeta)
    cwd = Path.cwd()
    for name, dest in (("contabilidad.db", dest_db), ("config.json", dest_cfg)):
        src = cwd / name
        if src.exists() and not dest.exists() and src.resolve() != dest.resolve():
            try:
                shutil.copy2(src, dest)
            except OSError:
                pass


def open_data_folder() -> None:
    path = data_dir()
    if sys.platform == "win32":
        os.startfile(path)  # noqa: S606
    else:
        import subprocess

        subprocess.Popen(["xdg-open", str(path)])
