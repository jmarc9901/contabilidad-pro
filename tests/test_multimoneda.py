"""Pruebas de movimientos en moneda extranjera (monto base + monto original)."""
import pytest

from contabilidad_pro import models


def test_ingreso_en_moneda_extranjera_convierte_a_moneda_base():
    rid = models.crear_ingreso(
        "2026-03-10", "Venta en USD", None, "Ventas", moneda="USD", monto_original=100, tasa_cambio=400
    )
    row = models.get_ingreso(rid)
    assert int(row["monto"]) == 4_000_000  # 40.000,00 en centavos
    assert row["moneda"] == "USD"
    assert int(row["monto_original"]) == 10000
    assert row["tasa_cambio"] == 400.0


def test_egreso_en_moneda_extranjera_con_tasa_hispana():
    eid = models.crear_egreso(
        "2026-03-10", "Compra EUR", "50", "Operativos", moneda="EUR", tasa_cambio="1.080,5"
    )
    row = models.get_egreso(eid)
    assert row["moneda"] == "EUR"
    assert int(row["monto_original"]) == 5000
    assert int(row["monto"]) == int(round(5000 * 1080.5))


def test_sin_moneda_extranjera_comportamiento_clasico():
    rid = models.crear_ingreso("2026-03-10", "Venta", 150.25, "Ventas")
    row = models.get_ingreso(rid)
    assert int(row["monto"]) == 15025
    assert row["moneda"] == ""
    assert row["monto_original"] is None
    assert row["tasa_cambio"] == 1.0


def test_actualizar_a_base_limpia_metadatos_divisa():
    rid = models.crear_ingreso(
        "2026-03-10", "Venta USD", None, "Ventas", moneda="USD", monto_original=10, tasa_cambio=400
    )
    models.actualizar_ingreso(rid, "2026-03-11", "Venta en base", 5000, "Ventas")
    row = models.get_ingreso(rid)
    assert int(row["monto"]) == 500000
    assert row["moneda"] == ""
    assert row["monto_original"] is None
    assert row["tasa_cambio"] == 1.0


def test_actualizar_manteniendo_divisa():
    eid = models.crear_egreso(
        "2026-03-10", "Compra USD", None, "Operativos", moneda="USD", monto_original=20, tasa_cambio=400
    )
    models.actualizar_egreso(
        eid, "2026-03-10", "Compra USD", None, "Operativos", moneda="USD", monto_original=25, tasa_cambio=410
    )
    row = models.get_egreso(eid)
    assert int(row["monto_original"]) == 2500
    assert int(row["monto"]) == int(round(2500 * 410))
    assert row["tasa_cambio"] == 410.0


def test_validaciones_moneda():
    with pytest.raises(ValueError):
        models.crear_ingreso("2026-03-10", "x", 10, moneda="USD", tasa_cambio=0)
    with pytest.raises(ValueError):
        models.crear_ingreso("2026-03-10", "x", 10, moneda="USD")
    with pytest.raises(ValueError):
        models.crear_ingreso("2026-03-10", "x", 10, monto_original=10, tasa_cambio=400)
    with pytest.raises(ValueError):
        models.crear_egreso("2026-03-10", "x", None, moneda="EUR", monto_original=0, tasa_cambio=100)


def test_operaciones_se_suman_en_moneda_base():
    models.crear_ingreso("2026-03-10", "USD", None, "Ventas", moneda="USD", monto_original=10, tasa_cambio=400)
    models.crear_ingreso("2026-03-10", "Base", 100, "Ventas")
    assert models.sumar_ingresos(fecha_ini="2026-03-01", fecha_fin="2026-03-31") == 400000 + 10000
