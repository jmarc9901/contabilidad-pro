"""Pruebas del registro rápido en lenguaje natural."""
import datetime as dt

from contabilidad_pro import smart

BASE = dt.date(2026, 5, 10)


def test_egreso_simple_con_fecha_relativa():
    r = smart.parse_movimiento("Almuerzo 12,50 ayer", tipo_default="egreso", kind_id="personal", base=BASE)
    assert r["valido"] is True
    assert r["tipo"] == "egreso"
    assert r["monto"] == 12.5
    assert r["monto_centavos"] == 1250
    assert r["descripcion"].lower() == "almuerzo"
    assert r["fecha"] == "2026-05-09"
    assert r["categoria"] == "Comida"


def test_venta_con_contacto_autocategoria():
    r = smart.parse_movimiento("Venta 100 cliente Juan", tipo_default="egreso", kind_id="negocio", base=BASE)
    assert r["tipo"] == "ingreso"
    assert r["monto"] == 100.0
    assert r["categoria"] == "Ventas"
    assert r["contacto"] == "Juan"
    assert r["fecha"] == "2026-05-10"
    assert r["categoria_reconocida"] is True


def test_cobro_factura_es_ingreso():
    r = smart.parse_movimiento("Cobro factura 200 a Maria", tipo_default="egreso", kind_id="negocio", base=BASE)
    assert r["tipo"] == "ingreso"
    assert r["monto"] == 200.0
    assert r["contacto"] == "Maria"


def test_staking_cripto():
    r = smart.parse_movimiento("Staking 12,5 USDT", tipo_default="egreso", kind_id="cripto", base=BASE)
    assert r["tipo"] == "ingreso"
    assert r["monto"] == 12.5
    assert r["categoria"] == "Staking"


def test_alquiler_personal():
    r = smart.parse_movimiento("Pago alquiler 150 hace 2 dias", tipo_default="egreso", kind_id="personal", base=BASE)
    assert r["tipo"] == "egreso"
    assert r["monto"] == 150.0
    assert r["categoria"] == "Vivienda"
    assert r["fecha"] == "2026-05-08"


def test_sin_monto_no_es_valido():
    r = smart.parse_movimiento("sin monto", tipo_default="egreso", kind_id="negocio", base=BASE)
    assert r["valido"] is False
    assert r["monto"] is None


def test_monto_con_separador_de_miles():
    r = smart.parse_movimiento("Compra de mercancía 1.250,75", tipo_default="egreso", kind_id="negocio", base=BASE)
    assert r["valido"] is True
    assert r["monto"] == 1250.75
    assert r["monto_centavos"] == 125075
    assert r["categoria"] == "Operativos"


def test_resumen_parse_texto():
    r = smart.parse_movimiento("Taxi 5", tipo_default="egreso", kind_id="personal", base=BASE)
    texto = smart.resumen_parse(r, "$", 2)
    assert "gasto" in texto.lower()
    assert "5" in texto
