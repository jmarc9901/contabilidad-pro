"""Pruebas de movimientos recurrentes."""
import pytest

from contabilidad_pro import models


def test_siguiente_ocurrencia():
    assert models.siguiente_ocurrencia("2024-01-15", "diaria", 1) == "2024-01-16"
    assert models.siguiente_ocurrencia("2024-01-15", "semanal", 2) == "2024-01-29"
    assert models.siguiente_ocurrencia("2024-01-15", "quincenal", 1) == "2024-01-30"
    assert models.siguiente_ocurrencia("2024-01-31", "mensual", 1) == "2024-02-29"
    assert models.siguiente_ocurrencia("2024-02-29", "anual", 1) == "2025-02-28"
    with pytest.raises(ValueError):
        models.siguiente_ocurrencia("2024-01-15", "rara", 1)


def test_procesar_recurrentes_crea_vencidos_una_sola_vez():
    rid = models.crear_recurrente("egreso", "Alquiler", 100, "Operativos", "mensual", 1, "2024-01-15")
    creados = models.procesar_recurrentes("2024-03-20")
    fechas_creadas = [c["fecha"] for c in creados]
    assert fechas_creadas == ["2024-01-15", "2024-02-15", "2024-03-15"]
    assert models.sumar_egresos() == 30000
    row = models.get_egreso(creados[0]["movimiento_id"])
    assert row["descripcion"] == "Alquiler"
    assert row["categoria"] == "Operativos"
    assert "Recurrente" in (row["notas"] or "")
    assert models.get_recurrente(rid)["proxima_fecha"] == "2024-04-15"
    assert models.get_recurrente(rid)["ultima_ejecucion"] == "2024-03-15"

    # Llamar de nuevo el mismo día no duplica nada.
    assert models.procesar_recurrentes("2024-03-20") == []
    assert models.contar_egresos() == 3


def test_procesar_recurrentes_ingreso():
    models.crear_recurrente("ingreso", "Sueldo", 850, "Sueldo", "mensual", 1, "2024-05-01")
    creados = models.procesar_recurrentes("2024-05-31")
    assert len(creados) == 1
    assert creados[0]["tipo"] == "ingreso"
    assert models.sumar_ingresos() == 85000


def test_recurrente_inactivo_no_se_procesa():
    rid = models.crear_recurrente("egreso", "Pausado", 10, "Otros", "mensual", 1, "2024-01-01", activo=False)
    assert models.procesar_recurrentes("2024-06-01") == []
    assert models.contar_egresos() == 0
    r = models.get_recurrente(rid)
    models.actualizar_recurrente(rid, r["tipo"], r["descripcion"], 10, "Otros", "mensual", 1, "2024-06-10", activo=True)
    creados = models.procesar_recurrentes("2024-06-10")
    assert [c["fecha"] for c in creados] == ["2024-06-10"]


def test_recurrente_con_periodo_cerrado_no_avanza():
    rid = models.crear_recurrente("egreso", "Cerrado", 20, "Otros", "mensual", 1, "2024-02-10")
    models.cerrar_periodo("2024-02")
    res = models.procesar_recurrentes("2024-04-01")
    assert len(res) == 1 and "error" in res[0]
    assert models.contar_egresos() == 0
    assert models.get_recurrente(rid)["proxima_fecha"] == "2024-02-10"
    models.reabrir_periodo("2024-02")
    res = models.procesar_recurrentes("2024-04-01")
    assert [c["fecha"] for c in res] == ["2024-02-10", "2024-03-10"]
    assert models.get_recurrente(rid)["proxima_fecha"] == "2024-04-10"


def test_recurrente_validaciones_y_crud():
    with pytest.raises(ValueError):
        models.crear_recurrente("otro", "X", 10)
    with pytest.raises(ValueError):
        models.crear_recurrente("egreso", "  ", 10)
    with pytest.raises(ValueError):
        models.crear_recurrente("egreso", "X", 0)
    with pytest.raises(ValueError):
        models.crear_recurrente("egreso", "X", 10, frecuencia="rara")
    with pytest.raises(ValueError):
        models.crear_recurrente("egreso", "X", 10, cada="abc")
    rid = models.crear_recurrente("egreso", "X", "10,50", "Otros", "semanal", 2, "2024-01-01")
    row = models.get_recurrente(rid)
    assert row["monto"] == 1050 and row["cada"] == 2
    models.eliminar_recurrente(rid)
    assert models.get_recurrente(rid) is None
    with pytest.raises(ValueError):
        models.actualizar_recurrente(99999, "egreso", "X", 10)
