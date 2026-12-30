"""Pruebas del módulo de facturación y su integración contable/inventario."""
import pytest

from contabilidad_pro import facturacion, inventario, models


def _item(desc="Consultoría", cant=1, precio=100, producto_id=None):
    return {"descripcion": desc, "cantidad": cant, "precio_unitario": precio, "producto_id": producto_id}


def test_crear_factura_calcula_totales_e_impuesto():
    res = facturacion.crear_factura(
        "2026-03-10",
        "Cliente Uno",
        [_item("Servicio A", 2, "50,50"), _item("Servicio B", 1, 99)],
        impuesto_pct="10",
        notas="Prueba",
    )
    assert res["numero"] == "F-0001"
    assert res["subtotal"] == 2 * 5050 + 9900
    assert res["impuesto"] == round(res["subtotal"] * 0.10)
    assert res["total"] == res["subtotal"] + res["impuesto"]
    fact = facturacion.get_factura(res["id"])
    assert fact["estado"] == "emitida"
    assert fact["cliente"] == "Cliente Uno"
    items = facturacion.items_factura(res["id"])
    assert len(items) == 2
    assert items[0]["importe"] == 10100


def test_numeracion_consecutiva():
    a = facturacion.crear_factura("2026-03-10", "A", [_item()])
    b = facturacion.crear_factura("2026-03-10", "B", [_item()])
    assert (a["numero"], b["numero"]) == ("F-0001", "F-0002")


def test_cliente_desde_contacto():
    cid = models.crear_contacto("María López", "cliente")
    res = facturacion.crear_factura("2026-03-10", "", [_item()], contacto_id=cid)
    fact = facturacion.get_factura(res["id"])
    assert fact["cliente"] == "María López"
    assert fact["contacto_id"] == cid


def test_validaciones_basicas():
    with pytest.raises(ValueError):
        facturacion.crear_factura("2026-03-10", "", [_item()])
    with pytest.raises(ValueError):
        facturacion.crear_factura("2026-03-10", "Cliente", [])
    with pytest.raises(ValueError):
        facturacion.crear_factura("2026-03-10", "Cliente", [_item(precio=0)])
    with pytest.raises(ValueError):
        facturacion.crear_factura("2026-03-10", "Cliente", [_item(cant=0)])
    with pytest.raises(ValueError):
        facturacion.crear_factura("2026-03-10", "Cliente", [_item()], impuesto_pct=150)
    with pytest.raises(ValueError):
        facturacion.crear_factura("2026-03-10", "Cliente", [_item()], fecha_vencimiento="2026-03-01")


def test_factura_con_producto_descuenta_stock_y_anular_restaura():
    pid = inventario.crear_producto("Café 250g", precio_venta=4, stock_inicial=10)
    res = facturacion.crear_factura(
        "2026-03-10", "Cliente", [_item("Café 250g", 3, "4,00", producto_id=pid)]
    )
    assert res["stock_descontado"] is True
    assert inventario.get_producto(pid)["stock"] == 7
    movs = inventario.listar_movimientos(pid)
    assert any(m["tipo"] == "salida" and m["motivo"] == "Factura F-0001" for m in movs)

    facturacion.anular_factura(res["id"], motivo="Error")
    assert inventario.get_producto(pid)["stock"] == 10
    fact = facturacion.get_factura(res["id"])
    assert fact["estado"] == "anulada"
    assert fact["stock_descontado"] == 0


def test_factura_con_stock_insuficiente_es_atomica():
    pid = inventario.crear_producto("Taza", precio_venta=2, stock_inicial=2)
    with pytest.raises(ValueError, match="insuficiente"):
        facturacion.crear_factura("2026-03-10", "Cliente", [_item("Taza", 5, 2, producto_id=pid)])
    assert inventario.get_producto(pid)["stock"] == 2
    assert facturacion.contar_facturas() == 0


def test_producto_requiere_cantidad_entera():
    pid = inventario.crear_producto("Café", precio_venta=4, stock_inicial=10)
    with pytest.raises(ValueError):
        facturacion.crear_factura("2026-03-10", "Cliente", [_item("Café", 1.5, 4, producto_id=pid)])


def test_descontar_stock_false_no_toca_inventario():
    pid = inventario.crear_producto("Café", precio_venta=4, stock_inicial=10)
    res = facturacion.crear_factura(
        "2026-03-10", "Cliente", [_item("Café", 2, 4, producto_id=pid)], descontar_stock=False
    )
    assert res["stock_descontado"] is False
    assert inventario.get_producto(pid)["stock"] == 10


def test_marcar_pagada_crea_ingreso_y_no_duplica():
    res = facturacion.crear_factura("2026-03-10", "Cliente", [_item("Servicio", 1, 250)], impuesto_pct=16)
    ingreso_id = facturacion.marcar_factura_pagada(res["id"], fecha="2026-03-15")
    ing = models.get_ingreso(ingreso_id)
    assert ing is not None
    assert int(ing["monto"]) == res["total"]
    assert ing["categoria"] == "Ventas"
    assert "F-0001" in ing["descripcion"]
    fact = facturacion.get_factura(res["id"])
    assert fact["estado"] == "pagada" and fact["ingreso_id"] == ingreso_id
    with pytest.raises(ValueError):
        facturacion.marcar_factura_pagada(res["id"])


def test_anular_factura_pagada_elimina_ingreso_y_restaura_stock():
    pid = inventario.crear_producto("Café", precio_venta=4, stock_inicial=5)
    res = facturacion.crear_factura("2026-03-10", "Cliente", [_item("Café", 2, 4, producto_id=pid)])
    ingreso_id = facturacion.marcar_factura_pagada(res["id"], fecha="2026-03-11")
    assert inventario.get_producto(pid)["stock"] == 3
    facturacion.anular_factura(res["id"])
    assert models.get_ingreso(ingreso_id) is None
    assert inventario.get_producto(pid)["stock"] == 5
    fact = facturacion.get_factura(res["id"])
    assert fact["estado"] == "anulada" and fact["ingreso_id"] is None
    with pytest.raises(ValueError):
        facturacion.marcar_factura_pagada(res["id"])
    with pytest.raises(ValueError):
        facturacion.anular_factura(res["id"])


def test_eliminar_factura_pagada_se_bloquea_y_emitida_restaura_stock():
    pid = inventario.crear_producto("Café", precio_venta=4, stock_inicial=5)
    pagada = facturacion.crear_factura("2026-03-10", "A", [_item("Café", 1, 4, producto_id=pid)])
    facturacion.marcar_factura_pagada(pagada["id"])
    with pytest.raises(ValueError, match="Anúlela"):
        facturacion.eliminar_factura(pagada["id"])

    emitida = facturacion.crear_factura("2026-03-10", "B", [_item("Café", 2, 4, producto_id=pid)])
    assert inventario.get_producto(pid)["stock"] == 2
    facturacion.eliminar_factura(emitida["id"])
    assert facturacion.get_factura(emitida["id"]) is None
    assert inventario.get_producto(pid)["stock"] == 4  # 5 - 1 (pagada) + 2 restauradas - 2 descontadas = 4


def test_listar_filtrar_y_resumen():
    a = facturacion.crear_factura("2026-03-10", "Alfa", [_item(precio=100)])
    b = facturacion.crear_factura("2026-03-11", "Beta", [_item(precio=200)])
    facturacion.marcar_factura_pagada(b["id"], fecha="2026-03-12")
    assert len(facturacion.listar_facturas(q="alfa")) == 1
    assert len(facturacion.listar_facturas(estado="pagada")) == 1
    assert facturacion.contar_facturas() == 2
    res = facturacion.resumen_facturacion()
    assert res["pendientes"] == 1
    assert res["por_cobrar"] == 10000
    assert res["vencidas"] == 0
    facturacion.anular_factura(a["id"])
    assert facturacion.resumen_facturacion()["pendientes"] == 0
