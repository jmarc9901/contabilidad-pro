"""Pruebas de presupuestos mensuales por categoría."""
import pytest

from contabilidad_pro import fechas, models


def test_presupuesto_estado_y_upsert():
    mes = fechas.mes_actual()
    fi, _ff = fechas.rango_mes(mes)
    models.guardar_presupuesto(mes, "egreso", "Operativos", 100)
    models.crear_egreso(fi, "Compra", 85, "Operativos")

    estados = models.estado_presupuestos(mes)
    assert len(estados) == 1
    e = estados[0]
    assert e["presupuesto"] == 10000
    assert e["real"] == 8500
    assert e["restante"] == 1500
    assert e["pct"] == 85.0
    assert e["cerca"] is True
    assert e["excedido"] is False

    # Guardar la misma categoría y mes actualiza (no duplica).
    models.guardar_presupuesto(mes, "egreso", "Operativos", 80)
    assert len(models.listar_presupuestos(mes)) == 1
    e = models.estado_presupuestos(mes)[0]
    assert e["presupuesto"] == 8000
    assert e["excedido"] is True
    assert e["restante"] == -500

    resumen = models.resumen_presupuestos(mes)
    assert resumen["total"] == 8000
    assert resumen["real"] == 8500
    assert resumen["excedidos"] == 1
    assert resumen["cantidad"] == 1


def test_presupuesto_ingresos_separado_de_egresos():
    mes = fechas.mes_actual()
    fi, _ = fechas.rango_mes(mes)
    models.guardar_presupuesto(mes, "ingreso", "Ventas", 500)
    models.crear_ingreso(fi, "Venta", 200, "Ventas")
    estados = models.estado_presupuestos(mes)
    assert len(estados) == 1
    assert estados[0]["tipo"] == "ingreso"
    assert estados[0]["real"] == 20000
    assert estados[0]["pct"] == 40.0
    # El resumen de egresos no mezcla presupuestos de ingreso.
    assert models.resumen_presupuestos(mes)["total"] == 0


def test_copiar_presupuestos_entre_meses():
    mes = fechas.mes_actual()
    siguiente = fechas.sumar_meses_texto(mes, 1)
    models.guardar_presupuesto(mes, "egreso", "Operativos", 100)
    models.guardar_presupuesto(mes, "egreso", "Servicios", 50)
    assert models.copiar_presupuestos(mes, siguiente) == 2
    # Copiar otra vez no duplica ni sobreescribe.
    assert models.copiar_presupuestos(mes, siguiente) == 0
    assert models.copiar_presupuestos(mes, mes) == 0
    cats = {r["categoria"]: r["monto"] for r in models.listar_presupuestos(siguiente)}
    assert cats == {"Operativos": 10000, "Servicios": 5000}


def test_sugerir_presupuestos_promedio():
    mes = fechas.mes_actual()
    anterior = fechas.sumar_meses_texto(mes, -1)
    fi, ff = fechas.rango_mes(anterior)
    models.crear_egreso(fi, "Compra 1", 60, "Operativos")
    models.crear_egreso(ff, "Compra 2", 90, "Operativos")
    sugg = models.sugerir_presupuestos(mes, "egreso", meses=3)
    assert sugg and sugg[0]["categoria"] == "Operativos"
    assert sugg[0]["total"] == 15000
    assert sugg[0]["promedio"] == 5000  # 150 / 3 meses
    assert sugg[0]["movimientos"] == 2


def test_presupuesto_validaciones_y_eliminar():
    mes = fechas.mes_actual()
    with pytest.raises(ValueError):
        models.guardar_presupuesto("2026-13", "egreso", "Operativos", 10)
    with pytest.raises(ValueError):
        models.guardar_presupuesto("mal", "egreso", "Operativos", 10)
    with pytest.raises(ValueError):
        models.guardar_presupuesto(mes, "otro", "Operativos", 10)
    with pytest.raises(ValueError):
        models.guardar_presupuesto(mes, "egreso", "  ", 10)
    with pytest.raises(ValueError):
        models.guardar_presupuesto(mes, "egreso", "Operativos", 0)
    pid = models.guardar_presupuesto(mes, "egreso", "Operativos", 10)
    models.eliminar_presupuesto(pid)
    assert models.listar_presupuestos(mes) == []


def test_renombrar_y_eliminar_categoria_actualiza_presupuestos():
    mes = fechas.mes_actual()
    models.agregar_categoria_egreso("PruebaCat")
    models.guardar_presupuesto(mes, "egreso", "PruebaCat", 50)
    models.renombrar_categoria("egreso", "PruebaCat", "PruebaCat2")
    assert models.listar_presupuestos(mes)[0]["categoria"] == "PruebaCat2"
    models.eliminar_categoria("egreso", "PruebaCat2")
    assert models.listar_presupuestos(mes) == []
