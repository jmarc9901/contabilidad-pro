"""Pruebas de reportes, paginación y backup portable."""
import tempfile
import zipfile
from pathlib import Path

from contabilidad_pro import backup, db, models, reports

import datetime as dt


def _sembrar():
    models.crear_ingreso("2024-01-05", "Venta 1", 100, "Ventas")
    models.crear_ingreso("2024-01-10", "Servicio", 50.50, "Servicios")
    models.crear_egreso("2024-01-06", "Compra", 30.25, "Operativos")


def test_estado_resultados():
    _sembrar()
    res = reports.estado_resultados("2024-01-01", "2024-01-31")
    assert res["total_ingresos"] == 15050
    assert res["total_egresos"] == 3025
    assert res["utilidad"] == 12025


def test_por_categoria_centavos():
    _sembrar()
    cats = dict(reports.por_categoria("ingresos", "2024-01-01", "2024-01-31"))
    assert cats["Ventas"] == 10000
    assert cats["Servicios"] == 5050


def test_paginacion_listar():
    for i in range(5):
        models.crear_ingreso("2024-01-05", f"Venta {i}", 10, "Ventas")
    page1 = models.listar_ingresos(limit=2, offset=0)
    page2 = models.listar_ingresos(limit=2, offset=2)
    assert len(page1) == 2
    assert len(page2) == 2
    assert models.contar_ingresos() == 5
    # Los ids de ambas páginas no se solapan
    ids1 = {r["id"] for r in page1}
    ids2 = {r["id"] for r in page2}
    assert not (ids1 & ids2)


def test_contar_recibos_y_paginacion():
    models.crear_recibo("2024-01-01", "C1", 1, tipo="cobro")
    models.crear_recibo("2024-01-01", "C2", 2, tipo="cobro")
    assert models.contar_recibos() == 2
    assert len(models.listar_recibos(limit=1, offset=0)) == 1


def test_antiguedad_bucket_totales():
    # Una CxC vencida hace 10 días -> bucket 1-30 días
    venc = (dt.date.today() - dt.timedelta(days=10)).strftime("%Y-%m-%d")
    models.crear_cuenta_cobrar("2024-01-01", "Crédito", 100, venc, "Juan")
    buckets = dict(reports.antiguedad_bucket_totales("cobrar"))
    assert buckets.get("1-30 días", 0) == 10000


def test_backup_portable_roundtrip():
    _sembrar()
    with tempfile.TemporaryDirectory() as d:
        dest = Path(d) / "bkp.zip"
        if backup._pyzipper_disponible():
            backup.exportar_portable(dest, password="secreto")
            # Reemplazar por otra copia distinta
            models.crear_ingreso("2024-01-07", "Extra", 7, "Otros")
            # Contraseña incorrecta: se informa y no se tocan los datos.
            try:
                backup.importar_portable(dest, password="incorrecta")
                raise AssertionError("Debió rechazar la contraseña incorrecta")
            except ValueError:
                pass
            assert models.contar_ingresos() == 3
            backup.importar_portable(dest, password="secreto")
            assert models.contar_ingresos() == 2  # la copia original (sin el "Extra")
        else:
            # Sin pyzipper el cifrado AES no está disponible: debe avisarse
            # claramente en lugar de crear un ZIP "protegido" de mentira.
            import pytest

            with pytest.raises(RuntimeError):
                backup.exportar_portable(dest, password="secreto")
            # El respaldo sin contraseña sí funciona y restaura la copia.
            backup.exportar_portable(dest)
            models.crear_ingreso("2024-01-07", "Extra", 7, "Otros")
            backup.importar_portable(dest)
            assert models.contar_ingresos() == 2


def test_backup_portable_sin_password():
    _sembrar()
    with tempfile.TemporaryDirectory() as d:
        dest = Path(d) / "bkp2.zip"
        backup.exportar_portable(dest)
        with zipfile.ZipFile(dest) as z:
            assert "contabilidad.db" in z.namelist()