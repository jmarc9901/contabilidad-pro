"""Copias de seguridad, restauración y respaldo portátil.

* Los backups internos usan la API de backup de SQLite (seguros incluso con
  WAL activo y la aplicación abierta).
* El respaldo portátil (.zip) incluye un ``manifest.json`` con metadatos y
  puede cifrarse con AES-256 si está instalado ``pyzipper``. Si se pide
  contraseña y ``pyzipper`` no está disponible se informa claramente en vez
  de generar un ZIP engañosamente "protegido".
"""

from __future__ import annotations

import datetime as dt
import hashlib
import io
import json
import shutil
import sqlite3
import tempfile
import zipfile
from pathlib import Path
from typing import Any, Optional

from .paths import backups_dir, config_path, data_dir, db_path

BACKUP_KEEP_DEFECTO = 10
_DB_NAME = "contabilidad.db"
_CFG_NAME = "config.json"
_MANIFEST = "manifest.json"
_ALLOWED = {_DB_NAME, _CFG_NAME, _MANIFEST}


# ---------------------------------------------------------------------------
# Utilidades internas
# ---------------------------------------------------------------------------

def _version_app() -> str:
    try:
        from . import __version__

        return str(__version__)
    except Exception:  # pragma: no cover
        return "?"


def _leer_config_actual() -> dict[str, Any]:
    from .config import load_config

    try:
        return load_config()
    except Exception:
        return {}


def _eliminar_archivos_wal(ruta_db: Path) -> None:
    for suffix in ("-wal", "-shm", "-journal"):
        try:
            Path(str(ruta_db) + suffix).unlink(missing_ok=True)
        except OSError:
            pass


def _borrar_backup_completo(db_file: Path) -> None:
    """Elimina un backup y su config emparejado."""
    try:
        db_file.unlink(missing_ok=True)
    except OSError:
        pass
    nombre = db_file.name
    if nombre.startswith("backup_") and nombre.endswith(".db"):
        cfg = db_file.parent / ("config_" + nombre[len("backup_"):-3] + ".json")
        try:
            cfg.unlink(missing_ok=True)
        except OSError:
            pass


def _podar_backups(mantener: int) -> None:
    """Conserva solo los ``mantener`` backups automáticos más recientes.

    Los backups especiales (pre_restore, pre_import, manuales con etiqueta)
    no se eliminan automáticamente.
    """
    if mantener is None or int(mantener) <= 0:
        return
    import re

    auto_re = re.compile(r"^backup_\d{8}_\d{6}(?:_\d+)?\.db$")
    autos: list[Path] = []
    for f in backups_dir().glob("backup_*.db"):
        if auto_re.match(f.name):
            autos.append(f)

    def _clave(p: Path) -> tuple[int, int]:
        m = re.match(r"^backup_(\d{8})_(\d{6})(?:_(\d+))?\.db$", p.name)
        if not m:
            return (0, 0)
        return (int(m.group(1) + m.group(2)), int(m.group(3) or 0))

    autos.sort(key=_clave, reverse=True)
    for viejo in autos[int(mantener):]:
        _borrar_backup_completo(viejo)


def _config_backup_path(db_file: Path) -> Path:
    nombre = db_file.name
    if nombre.startswith("backup_") and nombre.endswith(".db"):
        return db_file.parent / ("config_" + nombre[len("backup_"):-3] + ".json")
    return db_file.parent / f"config_{db_file.stem}.json"


# ---------------------------------------------------------------------------
# Backups internos
# ---------------------------------------------------------------------------

def crear_backup(etiqueta: str = "", mantener: Optional[int] = None, incluir_config: bool = True) -> Path:
    """Crea una copia consistente de la BD y la configuración del espacio activo."""
    from . import db

    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    sufijo = f"_{etiqueta}" if etiqueta else ""
    dest_dir = backups_dir()
    dest = dest_dir / f"backup_{stamp}{sufijo}.db"
    # Evitar colisiones si se hacen dos backups en el mismo segundo.
    n = 2
    while dest.exists():
        dest = dest_dir / f"backup_{stamp}{sufijo}_{n}.db"
        n += 1
    src = db_path()
    if not src.exists():
        raise FileNotFoundError("No hay base de datos para respaldar")
    db.backup_to(dest, src)
    if incluir_config:
        cfg = config_path()
        try:
            if not cfg.exists():
                # Garantiza que el respaldo incluya la configuración efectiva
                # aunque el usuario aún no la haya guardado (load_config la
                # crea con los valores por defecto).
                _leer_config_actual()
            if cfg.exists():
                shutil.copy2(cfg, _config_backup_path(dest))
        except OSError:
            pass
    if not etiqueta and mantener is None:
        cfg_dict = _leer_config_actual()
        try:
            mantener = int(cfg_dict.get("backup_keep", BACKUP_KEEP_DEFECTO))
        except (TypeError, ValueError):
            mantener = BACKUP_KEEP_DEFECTO
        _podar_backups(mantener)
    return dest


def listar_backups() -> list[Path]:
    return sorted(backups_dir().glob("backup_*.db"), key=lambda p: p.name, reverse=True)


def info_backup(archivo: Any) -> dict[str, Any]:
    p = Path(archivo)
    datos: dict[str, Any] = {"ruta": str(p), "nombre": p.name, "existe": p.exists(), "tamano": 0, "fecha": ""}
    if not p.exists():
        return datos
    try:
        st = p.stat()
        datos["tamano"] = st.st_size
        datos["fecha"] = dt.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M")
    except OSError:
        pass
    datos["config"] = _config_backup_path(p).exists()
    return datos


def verificar_integridad(archivo: Any) -> dict[str, Any]:
    """Comprueba que un archivo .db sea una base SQLite sana."""
    from . import db

    p = Path(archivo)
    if not p.exists():
        return {"ok": False, "resultado": ["El archivo no existe"], "claves_foraneas": 0}
    try:
        return db.integrity_check(p)
    except sqlite3.DatabaseError as exc:
        return {"ok": False, "resultado": [f"No es una base de datos válida: {exc}"], "claves_foraneas": 0}


def restaurar_backup(backup_file: Path) -> None:
    """Restaura un backup interno (o un .db externo) tras validarlo."""
    from . import db

    backup_file = Path(backup_file)
    if not backup_file.exists():
        raise FileNotFoundError("Archivo de backup no encontrado")
    diag = verificar_integridad(backup_file)
    if not diag.get("ok"):
        detalle = "; ".join(str(x) for x in diag.get("resultado", [])[:2])
        raise ValueError(f"El archivo no parece una copia de seguridad válida ({detalle})")

    # Respaldo de seguridad antes de restaurar.
    if db_path().exists():
        crear_backup("pre_restore", incluir_config=False)

    _eliminar_archivos_wal(db_path())
    shutil.copy2(backup_file, db_path())

    cfg_bak = _config_backup_path(backup_file)
    if cfg_bak.exists():
        try:
            data = json.loads(cfg_bak.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                shutil.copy2(cfg_bak, config_path())
        except (OSError, json.JSONDecodeError):
            pass

    # Migrar esquema si la copia viene de una versión anterior.
    try:
        db.init_db()
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Respaldo portátil (.zip, con cifrado AES opcional)
# ---------------------------------------------------------------------------

def _pyzipper_disponible() -> bool:
    try:
        import pyzipper  # noqa: F401

        return True
    except ImportError:
        return False


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def exportar_portable(destino: Any, password: str = "", incluir_config: bool = True) -> Path:
    """Respalda la BD y la configuración en un único .zip transportable.

    Si ``password`` no está vacío, el ZIP se cifra con AES-256 (requiere el
    paquete opcional ``pyzipper``). Sin contraseña se genera un ZIP normal.
    """
    from . import db

    destino = Path(destino)
    if destino.exists() and destino.is_dir():
        stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        destino = destino / f"respaldo_portable_{stamp}.zip"
    destino.parent.mkdir(parents=True, exist_ok=True)
    src = db_path()
    if not src.exists():
        raise FileNotFoundError("No hay base de datos para respaldar")

    password = password or ""
    if password and not _pyzipper_disponible():
        raise RuntimeError(
            "El cifrado con contraseña (AES-256) requiere el paquete opcional «pyzipper».\n\n"
            "Instálelo con:  pip install pyzipper\n"
            "Mientras tanto puede crear el respaldo sin contraseña o guardarlo en una unidad segura."
        )

    # Instantánea consistente de la BD (aunque WAL esté activo).
    with tempfile.TemporaryDirectory(prefix="cp_backup_") as tmp:
        snapshot = Path(tmp) / _DB_NAME
        db.backup_to(snapshot, src)
        db_bytes = snapshot.read_bytes()

    cfg_bytes: Optional[bytes] = None
    if incluir_config:
        cfg = config_path()
        try:
            if not cfg.exists():
                _leer_config_actual()
            if cfg.exists():
                data = json.loads(cfg.read_text(encoding="utf-8"))
                # Nunca incluir la contraseña maestra en el respaldo.
                if isinstance(data, dict):
                    data.pop("backup_password", None)
                cfg_bytes = json.dumps(data, indent=2, ensure_ascii=False).encode("utf-8")
        except (OSError, json.JSONDecodeError):
            cfg_bytes = None

    manifest = {
        "app": "Contabilidad Pro",
        "version": _version_app(),
        "created_at": dt.datetime.now().isoformat(timespec="seconds"),
        "schema_version": int(getattr(db, "SCHEMA_VERSION", 0)),
        "files": {_DB_NAME: {"sha256": _sha256(db_bytes), "size": len(db_bytes)}},
        "has_config": cfg_bytes is not None,
        "encrypted": bool(password),
        "encryption": "aes-256" if password else "none",
    }
    if cfg_bytes is not None:
        manifest["files"][_CFG_NAME] = {"sha256": _sha256(cfg_bytes), "size": len(cfg_bytes)}
    manifest_bytes = json.dumps(manifest, indent=2, ensure_ascii=False).encode("utf-8")

    if password:
        import pyzipper

        with pyzipper.AESZipFile(destino, "w", compression=pyzipper.ZIP_DEFLATED, encryption=pyzipper.WZ_AES) as z:
            z.setpassword(password.encode("utf-8"))
            z.setencryption(pyzipper.WZ_AES, nbits=256)
            z.writestr(_MANIFEST, manifest_bytes)
            z.writestr(_DB_NAME, db_bytes)
            if cfg_bytes is not None:
                z.writestr(_CFG_NAME, cfg_bytes)
    else:
        with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr(_MANIFEST, manifest_bytes)
            z.writestr(_DB_NAME, db_bytes)
            if cfg_bytes is not None:
                z.writestr(_CFG_NAME, cfg_bytes)
    return destino


def leer_manifiesto_portable(origen: Any, password: str = "") -> dict[str, Any]:
    """Lee el manifiesto de un respaldo portátil (si existe)."""
    datos, _ = _abrir_portable(Path(origen), password)
    if _MANIFEST in datos:
        try:
            m = json.loads(datos[_MANIFEST].decode("utf-8"))
            return m if isinstance(m, dict) else {}
        except (UnicodeDecodeError, json.JSONDecodeError):
            return {}
    return {}


def _abrir_portable(origen: Path, password: str) -> tuple[dict[str, bytes], str]:
    """Devuelve el contenido (solo archivos permitidos) y el método de cifrado."""
    if not origen.exists():
        raise FileNotFoundError("Archivo de respaldo no encontrado")
    password = password or ""
    aes_disponible = _pyzipper_disponible()
    datos: dict[str, bytes] = {}
    cifrado = "none"

    if aes_disponible:
        import pyzipper

        try:
            with pyzipper.AESZipFile(origen, "r") as z:
                if password:
                    z.setpassword(password.encode("utf-8"))
                nombres = z.namelist()
                if not nombres:
                    raise ValueError("El archivo ZIP está vacío")
                for nombre in nombres:
                    if nombre not in _ALLOWED:
                        continue
                    try:
                        datos[nombre] = z.read(nombre)
                    except RuntimeError as exc:
                        msg = str(exc).lower()
                        if "password" in msg or "encrypted" in msg or "decrypt" in msg or "bad" in msg:
                            if password:
                                raise ValueError("Contraseña incorrecta o archivo dañado") from exc
                            raise ValueError("Este respaldo está cifrado: escriba la contraseña para restaurarlo") from exc
                        raise
                    except (zipfile.BadZipFile, EOFError) as exc:
                        raise ValueError("Contraseña incorrecta o archivo dañado") from exc
        except zipfile.BadZipFile as exc:
            raise ValueError("El archivo seleccionado no es un respaldo ZIP válido") from exc
        except ValueError:
            raise
        except Exception as exc:  # pyzipper puede lanzar otras excepciones con contraseñas erróneas
            texto = str(exc).lower()
            if "password" in texto or "decrypt" in texto or "aes" in texto or "mac" in texto:
                raise ValueError("Contraseña incorrecta o archivo dañado") from exc
            raise ValueError(f"No se pudo leer el respaldo: {exc}") from exc
        # Detectar cifrado real (bandera de la entrada).
        try:
            with zipfile.ZipFile(origen) as z_plain:
                if any(info.flag_bits & 0x1 for info in z_plain.infolist() if info.filename in _ALLOWED):
                    cifrado = "aes-256"
        except Exception:
            pass
    else:
        try:
            with zipfile.ZipFile(origen, "r") as z:
                nombres = z.namelist()
                if not nombres:
                    raise ValueError("El archivo ZIP está vacío")
                for info in z.infolist():
                    if info.filename not in _ALLOWED:
                        continue
                    if info.flag_bits & 0x1:
                        raise ValueError(
                            "Este respaldo está cifrado (AES-256) y requiere el paquete opcional «pyzipper» "
                            "para restaurarlo:  pip install pyzipper"
                        )
                    datos[info.filename] = z.read(info.filename)
        except zipfile.BadZipFile as exc:
            raise ValueError("El archivo seleccionado no es un respaldo ZIP válido") from exc

    if _DB_NAME not in datos:
        raise ValueError("El respaldo no contiene el archivo de base de datos esperado")
    return datos, cifrado


def importar_portable(origen: Any, password: str = "") -> Path:
    """Restaura la BD desde un .zip portátil, respaldando la actual antes.

    Valida el archivo, verifica la integridad de la base de datos restaurada
    y solo entonces reemplaza los datos actuales.
    """
    from . import db

    origen = Path(origen)
    datos, _ = _abrir_portable(origen, password or "")
    db_bytes = datos[_DB_NAME]

    # Verificar manifiesto (integridad) si está disponible.
    if _MANIFEST in datos:
        try:
            manifest = json.loads(datos[_MANIFEST].decode("utf-8"))
            esperado = (manifest.get("files") or {}).get(_DB_NAME, {}).get("sha256")
            if esperado and _sha256(db_bytes) != esperado:
                raise ValueError("El respaldo está dañado (la verificación de integridad no coincide)")
        except (UnicodeDecodeError, json.JSONDecodeError, AttributeError):
            pass

    with tempfile.TemporaryDirectory(prefix="cp_import_") as tmp:
        tmp_db = Path(tmp) / _DB_NAME
        tmp_db.write_bytes(db_bytes)
        try:
            diag = db.integrity_check(tmp_db)
        except sqlite3.DatabaseError as exc:
            raise ValueError("El respaldo no contiene una base de datos válida") from exc
        if not diag.get("ok"):
            detalle = "; ".join(str(x) for x in diag.get("resultado", [])[:2])
            raise ValueError(f"La base de datos del respaldo está dañada ({detalle})")

    if db_path().exists():
        crear_backup("pre_import", incluir_config=False)

    destino_db = db_path()
    destino_db.parent.mkdir(parents=True, exist_ok=True)
    _eliminar_archivos_wal(destino_db)
    destino_db.write_bytes(db_bytes)

    if _CFG_NAME in datos:
        try:
            cfg_data = json.loads(datos[_CFG_NAME].decode("utf-8"))
            if isinstance(cfg_data, dict):
                destino_cfg = config_path()
                destino_cfg.parent.mkdir(parents=True, exist_ok=True)
                destino_cfg.write_text(json.dumps(cfg_data, indent=2, ensure_ascii=False), encoding="utf-8")
        except (UnicodeDecodeError, json.JSONDecodeError, OSError):
            pass

    try:
        db.init_db()
    except Exception:
        pass
    return destino_db


def ruta_exportacion_sugerida(nombre: str = "respaldo_portable") -> Path:
    """Ruta por defecto para el diálogo de guardado (carpeta de documentos)."""
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M")
    base = data_dir()
    return base / f"{nombre}_{stamp}.zip"


def carpeta_backups() -> Path:
    return backups_dir()


def tamano_total_backups() -> int:
    total = 0
    for f in backups_dir().glob("*"):
        if f.is_file():
            try:
                total += f.stat().st_size
            except OSError:
                pass
    return total
