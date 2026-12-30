"""Pruebas de CRUD e integridad contable."""
import pytest

from contabilidad_pro import models


def test_crear_y_listar_ingreso_centavos():
    rid = models.crear_ingreso("2024-01-05", "Venta mostrador", 100.50, "Ventas")
    rows = models.listar_ingresos()
    assert len(rows) == 1
    # El monto se guarda en centavos (enteros)
    assert rows[0]["monto"] == 10050
    assert rows[0]["id"] == rid


def test_actualizar_ingreso():
    rid = models.crear_ingreso("2024-01-05", "Venta A", 10, "Ventas")
    models.actualizar_ingreso(rid, "2024-01-06", "Venta B", 20.25, "Ventas")
    row = models.get_ingreso(rid)
    assert row["descripcion"] == "Venta B"
    assert row["monto"] == 2025


def test_eliminar_ingreso():
    rid = models.crear_ingreso("2024-01-05", "x", 5, "Otros")
    models.eliminar_ingreso(rid)
    assert models.get_ingreso(rid) is None


def test_egreso_centavos():
    eid = models.crear_egreso("2024-02-01", "Compra", 30.75, "Operativos")
    row = models.get_egreso(eid)
    assert row["monto"] == 3075


def test_cuenta_cobrar_y_marcado_genera_ingreso():
    cid = models.crear_cuenta_cobrar("2024-01-01", "Crédito Juan", 50, "2024-01-20", "Juan")
    res = models.marcar_cobrado(cid, registrar_ingreso=True, generar_recibo=False)
    assert res["ingreso_id"] is not None
    ing = models.get_ingreso(res["ingreso_id"])
    assert ing["monto"] == 5000  # no duplica la conversión (50 -> 5000)
    assert models.get_cuenta_cobrar(cid)["pagado"] == 1


def test_cuenta_pagar_y_marcado_genera_egreso():
    cid = models.crear_cuenta_pagar("2024-01-01", "Factura luz", 80, "2024-01-15", "Proveedor")
    res = models.marcar_pagado(cid, registrar_egreso=True, generar_recibo=False)
    eg = models.get_egreso(res["egreso_id"])
    assert eg["monto"] == 8000
    assert models.get_cuenta_pagar(cid)["pagado"] == 1


def test_periodo_cerrado_bloquea_edicion():
    cid = models.crear_ingreso("2024-03-10", "Venta", 10, "Ventas")
    models.cerrar_periodo("2024-03")
    with pytest.raises(ValueError):
        models.actualizar_ingreso(cid, "2024-03-11", "Cambio", 20, "Ventas")
    with pytest.raises(ValueError):
        models.crear_ingreso("2024-03-12", "Nueva", 5, "Ventas")
    models.reabrir_periodo("2024-03")
    models.actualizar_ingreso(cid, "2024-03-11", "Abierto", 20, "Ventas")


def test_recibos_numeracion_secuencial():
    r1 = models.crear_recibo("2024-01-01", "Cobro", 10, tipo="cobro")
    r2 = models.crear_recibo("2024-01-01", "Cobro", 20, tipo="cobro")
    assert r1["numero"] == "REC-0001"
    assert r2["numero"] == "REC-0002"


def test_recibo_monto_centavos():
    r = models.crear_recibo("2024-01-01", "Cobro", 12.34, tipo="cobro")
    assert models.get_recibo(r["id"])["monto"] == 1234


def test_migracion_centavos_legacy():
    """Simula una BD vieja con montos REAL y fuerza la re-migración."""
    from contabilidad_pro import db

    # Insertar un monto REAL (como si viniera de una versión antigua)
    db.execute("INSERT INTO ingresos (fecha, descripcion, monto, categoria) VALUES (?,?,?,?)",
               ("2023-01-01", "Legacy", 250.75, "Otros"))
    # Forzar que la migración vuelva a correr
    db.execute("DELETE FROM meta WHERE key='money_in_cents'")
    db.init_db()
    rows = db.fetchall("SELECT monto FROM ingresos WHERE descripcion='Legacy'")
    assert rows and int(rows[0]["monto"]) == 25075