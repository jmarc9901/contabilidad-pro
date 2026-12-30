"""Pruebas del módulo de inventario (productos, stock y movimientos)."""
import pytest

from contabilidad_pro import inventario


def test_crear_producto_con_stock_inicial_registra_entrada():
    pid = inventario.crear_producto(
        "Café 250g", "Bebidas", precio_costo="2,50", precio_venta="4,00", stock_inicial=10, stock_minimo=3
    )
    p = inventario.get_producto(pid)
    assert p["stock"] == 10
    assert p["precio_costo"] == 250
    assert p["precio_venta"] == 400
    assert p["stock_minimo"] == 3
    movs = inventario.listar_movimientos(pid)
    assert len(movs) == 1
    assert movs[0]["tipo"] == "entrada" and movs[0]["cantidad"] == 10
    assert movs[0]["motivo"] == "Stock inicial"


def test_nombre_duplicado_se_rechaza():
    inventario.crear_producto("Taza")
    with pytest.raises(ValueError):
        inventario.crear_producto("taza")


def test_entrada_salida_y_ajuste():
    import datetime as dt

    hoy = dt.date.today().strftime("%Y-%m-%d")
    pid = inventario.crear_producto("Arroz 1kg", precio_venta=2, stock_inicial=5)
    inventario.registrar_movimiento(pid, "entrada", 3, hoy, motivo="Compra")
    assert inventario.get_producto(pid)["stock"] == 8
    inventario.registrar_movimiento(pid, "salida", 2, hoy, motivo="Venta")
    assert inventario.get_producto(pid)["stock"] == 6
    inventario.registrar_movimiento(pid, "ajuste", -1, hoy, motivo="Merma")
    assert inventario.get_producto(pid)["stock"] == 5
    inventario.registrar_movimiento(pid, "ajuste", "+2", hoy, motivo="Recuento")
    assert inventario.get_producto(pid)["stock"] == 7
    assert len(inventario.listar_movimientos(pid)) == 5
    ultimo = inventario.listar_movimientos(pid, limite=1)[0]
    assert ultimo["tipo"] == "ajuste" and ultimo["cantidad"] == 2


def test_salida_sin_stock_falla_sin_modificar():
    pid = inventario.crear_producto("Harina", stock_inicial=2)
    with pytest.raises(ValueError, match="insuficiente"):
        inventario.registrar_movimiento(pid, "salida", 5)
    assert inventario.get_producto(pid)["stock"] == 2
    assert len(inventario.listar_movimientos(pid)) == 1


def test_ajuste_negativo_mayor_al_stock_falla():
    pid = inventario.crear_producto("Azúcar", stock_inicial=2)
    with pytest.raises(ValueError):
        inventario.registrar_movimiento(pid, "ajuste", -3)
    assert inventario.get_producto(pid)["stock"] == 2


def test_cantidades_no_enteras_o_invalidas():
    pid = inventario.crear_producto("Sal", stock_inicial=1)
    with pytest.raises(ValueError):
        inventario.registrar_movimiento(pid, "entrada", "1,5")
    with pytest.raises(ValueError):
        inventario.registrar_movimiento(pid, "entrada", 0)
    with pytest.raises(ValueError):
        inventario.registrar_movimiento(pid, "ajuste", 0)
    with pytest.raises(ValueError):
        inventario.registrar_movimiento(pid, "invalido", 1)
    with pytest.raises(ValueError):
        inventario.registrar_movimiento(pid, "entrada", -2)


def test_actualizar_producto_y_bajo_stock():
    pid = inventario.crear_producto("Leche", precio_costo=1, precio_venta=2, stock_inicial=1, stock_minimo=2)
    assert inventario.resumen_inventario()["bajo_stock"] == 1
    inventario.actualizar_producto(pid, "Leche en polvo", "Lácteos", "1,50", "2,50", stock_minimo=0)
    p = inventario.get_producto(pid)
    assert p["nombre"] == "Leche en polvo"
    assert p["precio_costo"] == 150 and p["precio_venta"] == 250
    assert inventario.resumen_inventario()["bajo_stock"] == 0
    assert inventario.listar_productos(q="polvo")[0]["id"] == pid
    assert inventario.categorias_productos() == ["Lácteos"]


def test_resumen_inventario_valores():
    p1 = inventario.crear_producto("A", precio_costo=2, precio_venta=5, stock_inicial=3)
    p2 = inventario.crear_producto("B", precio_costo=1, precio_venta=2, stock_inicial=4)
    res = inventario.resumen_inventario()
    assert res["productos"] == 2
    assert res["unidades"] == 7
    assert res["valor_costo"] == 3 * 200 + 4 * 100
    assert res["valor_venta"] == 3 * 500 + 4 * 200
    assert p1 and p2


def test_eliminar_producto_con_movimientos_requiere_confirmacion():
    pid = inventario.crear_producto("Galletas", stock_inicial=2)
    with pytest.raises(ValueError, match="movimiento"):
        inventario.eliminar_producto(pid)
    assert inventario.get_producto(pid) is not None
    inventario.eliminar_producto(pid, forzar=True)
    assert inventario.get_producto(pid) is None
    assert inventario.listar_movimientos(pid) == []
