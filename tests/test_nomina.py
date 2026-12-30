"""Pruebas del módulo de nómina y su integración con egresos."""
import pytest

from contabilidad_pro import models, nomina


def test_crear_empleado_y_salario_en_centavos():
    eid = nomina.crear_empleado("Juan Pérez", "Vendedor", "3500,50", notas="Turno diurno")
    emp = nomina.get_empleado(eid)
    assert emp["nombre"] == "Juan Pérez"
    assert emp["cargo"] == "Vendedor"
    assert emp["salario"] == 350050
    assert emp["activo"] == 1


def test_validaciones_empleado():
    with pytest.raises(ValueError):
        nomina.crear_empleado("")
    nomina.crear_empleado("Ana")
    with pytest.raises(ValueError):
        nomina.crear_empleado("ana")
    with pytest.raises(ValueError):
        nomina.crear_empleado("Luis", salario=-5)


def test_pago_nomina_crea_egreso_vinculado():
    eid = nomina.crear_empleado("Juan Pérez", "Vendedor", 3500)
    res = nomina.registrar_pago_nomina(eid, "2026-03-15", concepto="Quincena marzo")
    assert res["pago_id"] > 0
    assert res["monto"] == 350000
    eg = models.get_egreso(res["egreso_id"])
    assert eg is not None
    assert int(eg["monto"]) == 350000
    assert eg["categoria"] == "Nómina"
    assert "Juan Pérez" in eg["descripcion"] and "Quincena marzo" in eg["descripcion"]
    pago = nomina.listar_pagos_nomina(empleado_id=eid)[0]
    assert pago["egreso_id"] == res["egreso_id"]
    assert pago["empleado_nombre"] == "Juan Pérez"


def test_pago_con_monto_personalizado_y_sin_egreso():
    eid = nomina.crear_empleado("Ana", "Contadora", 1000)
    res = nomina.registrar_pago_nomina(eid, "2026-03-15", monto="250,25", crear_egreso=False)
    assert res["egreso_id"] is None
    assert res["monto"] == 25025
    assert models.get_egreso(1) is None


def test_pago_sin_salario_ni_monto_falla():
    eid = nomina.crear_empleado("Sin Salario")
    with pytest.raises(ValueError):
        nomina.registrar_pago_nomina(eid, "2026-03-15")
    with pytest.raises(ValueError):
        nomina.registrar_pago_nomina(9999, "2026-03-15", monto=10)


def test_eliminar_pago_elimina_egreso():
    eid = nomina.crear_empleado("Juan", salario=100)
    res = nomina.registrar_pago_nomina(eid, "2026-03-15")
    assert models.get_egreso(res["egreso_id"]) is not None
    borro = nomina.eliminar_pago_nomina(res["pago_id"])
    assert borro is True
    assert models.get_egreso(res["egreso_id"]) is None
    assert nomina.listar_pagos_nomina() == []


def test_eliminar_empleado_con_pagos_se_bloquea():
    eid = nomina.crear_empleado("Juan", salario=100)
    nomina.registrar_pago_nomina(eid, "2026-03-15")
    with pytest.raises(ValueError, match="inactivo"):
        nomina.eliminar_empleado(eid)
    nomina.actualizar_empleado(eid, "Juan", "Vendedor", 120, activo=False)
    assert nomina.get_empleado(eid)["activo"] == 0
    assert nomina.listar_empleados(solo_activos=True) == []


def test_eliminar_empleado_sin_pagos():
    eid = nomina.crear_empleado("Temporal")
    nomina.eliminar_empleado(eid)
    assert nomina.get_empleado(eid) is None


def test_resumen_nomina():
    a = nomina.crear_empleado("A", salario=1000)
    nomina.crear_empleado("B", salario=500)
    c = nomina.crear_empleado("C", salario=999)
    nomina.actualizar_empleado(c, "C", salario=999, activo=False)
    import datetime as dt

    hoy = dt.date.today().strftime("%Y-%m-%d")
    nomina.registrar_pago_nomina(a, hoy)
    res = nomina.resumen_nomina()
    assert res["empleados_activos"] == 2
    assert res["nomina_mensual"] == 150000
    assert res["pagos_mes"] == 1
    assert res["pagado_mes"] == 100000


def test_busqueda_y_contador():
    eid = nomina.crear_empleado("María Gómez", "Atención al cliente", 800)
    nomina.registrar_pago_nomina(eid, "2026-03-15", concepto="Aguinaldo")
    assert len(nomina.listar_pagos_nomina(q="María")) == 1
    assert len(nomina.listar_pagos_nomina(q="Aguinaldo")) == 1
    assert len(nomina.listar_pagos_nomina(q="otro")) == 0
    assert nomina.contar_pagos_nomina(empleado_id=eid) == 1
