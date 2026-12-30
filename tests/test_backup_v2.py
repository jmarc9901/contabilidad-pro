"""Pruebas de backups internos, retención, restauración y respaldo portátil."""
import json
import re
import zipfile

import pytest

from contabilidad_pro import backup, db, models
from contabilidad_pro.config import load_config, save_config


def test_crear_backup_y_verificar_integridad():
    models.crear_ingreso("2024-01-05", "Venta", 10, "Ventas")
    b = backup.crear_backup("manual_test")
    assert b.exists() and "manual_test" in b.name
    assert b in backup.listar_backups()
    diag = backup.verificar_integridad(b)
    assert diag["ok"] is True
    info = backup.info_backup(b)
    assert info["existe"] and info["tamano"] > 0 and info["fecha"]
    # El config emparejado se copia junto al backup.
    assert info["config"] is True


def test_retencion_de_backups_automaticos():
    cfg = load_config()
    viejo = cfg.get("backup_keep", 10)
    cfg["backup_keep"] = 3
    save_config(cfg)
    try:
        for _ in range(5):
            backup.crear_backup()
        auto = [p for p in backup.listar_backups() if re.match(r"^backup_\d{8}_\d{6}(?:_\d+)?\.db$", p.name)]
        assert len(auto) == 3
    finally:
        cfg = load_config()
        cfg["backup_keep"] = viejo
        save_config(cfg)


def test_restaurar_backup_interno():
    models.crear_ingreso("2024-01-05", "Venta original", 10, "Ventas")
    b = backup.crear_backup("para_restaurar")
    models.crear_ingreso("2024-01-06", "Venta posterior", 20, "Ventas")
    assert models.contar_ingresos() == 2
    backup.restaurar_backup(b)
    assert models.contar_ingresos() == 1
    assert models.listar_ingresos()[0]["descripcion"] == "Venta original"


def test_restaurar_archivo_invalido(tmp_path):
    malo = tmp_path / "malo.db"
    malo.write_bytes(b"no es una base de datos")
    with pytest.raises(ValueError):
        backup.restaurar_backup(malo)
    with pytest.raises(FileNotFoundError):
        backup.restaurar_backup(tmp_path / "noexiste.db")


def test_portable_sin_password_manifiesto_y_roundtrip(tmp_path):
    models.crear_ingreso("2024-01-05", "Venta 1", 10, "Ventas")
    dest = tmp_path / "portable.zip"
    backup.exportar_portable(dest)
    with zipfile.ZipFile(dest) as z:
        nombres = z.namelist()
        assert "contabilidad.db" in nombres
        assert "manifest.json" in nombres
        manifiesto = json.loads(z.read("manifest.json"))
        assert manifiesto["encrypted"] is False
        assert manifiesto["files"]["contabilidad.db"]["sha256"]
        assert manifiesto["schema_version"] == db.SCHEMA_VERSION
        assert manifiesto["has_config"] is True
        assert "config.json" in nombres
    assert backup.leer_manifiesto_portable(dest)["app"] == "Contabilidad Pro"

    models.crear_ingreso("2024-01-07", "Extra", 7, "Otros")
    backup.importar_portable(dest)
    assert models.contar_ingresos() == 1


def test_portable_zip_danado_o_sin_db(tmp_path):
    malo = tmp_path / "malo.zip"
    malo.write_bytes(b"esto no es un zip")
    with pytest.raises(ValueError):
        backup.importar_portable(malo)

    sin_db = tmp_path / "sin_db.zip"
    with zipfile.ZipFile(sin_db, "w") as z:
        z.writestr("otro.txt", "hola")
    with pytest.raises(ValueError):
        backup.importar_portable(sin_db)

    # ZIP con una BD corrupta: se rechaza y no se pierden los datos actuales.
    models.crear_ingreso("2024-01-05", "Venta 1", 10, "Ventas")
    corrupta = tmp_path / "corrupta.zip"
    with zipfile.ZipFile(corrupta, "w") as z:
        z.writestr("contabilidad.db", b"basura que no es sqlite")
    with pytest.raises(ValueError):
        backup.importar_portable(corrupta)
    assert models.contar_ingresos() == 1


def test_portable_con_password(tmp_path):
    models.crear_ingreso("2024-01-05", "Venta 1", 10, "Ventas")
    dest = tmp_path / "cifrado.zip"
    if not backup._pyzipper_disponible():
        with pytest.raises(RuntimeError):
            backup.exportar_portable(dest, password="clave")
        assert not dest.exists()
        return
    backup.exportar_portable(dest, password="clave")
    assert backup.leer_manifiesto_portable(dest, "clave")["encrypted"] is True
    models.crear_ingreso("2024-01-07", "Extra", 7, "Otros")
    with pytest.raises(ValueError):
        backup.importar_portable(dest, password="mala")
    with pytest.raises(ValueError):
        backup.importar_portable(dest, password="")
    assert models.contar_ingresos() == 2
    backup.importar_portable(dest, password="clave")
    assert models.contar_ingresos() == 1


def test_backup_to_e_integrity_check(tmp_path):
    models.crear_ingreso("2024-01-05", "Venta", 10, "Ventas")
    snap = db.backup_to(tmp_path / "snap.db")
    assert snap.exists()
    assert db.integrity_check(snap)["ok"] is True
    # El snapshot es una BD SQLite independiente y consultable.
    import sqlite3

    con = sqlite3.connect(str(snap))
    try:
        assert con.execute("SELECT COUNT(*) FROM ingresos").fetchone()[0] == 1
    finally:
        con.close()
