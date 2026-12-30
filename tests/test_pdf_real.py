"""Pruebas reales de PDF de facturas y respaldo portable cifrado (AES).

Se omiten automáticamente si las dependencias opcionales no están instaladas
(``reportlab``, ``pyzipper``), como ocurre en un entorno mínimo.
"""
from pathlib import Path

import pytest

from contabilidad_pro import backup, facturacion, inventario, models, pdf_docs


def test_pdf_factura_se_genera_y_regenera(tmp_path):
    pytest.importorskip("reportlab")
    pid = inventario.crear_producto("Café 250g", precio_venta=4, stock_inicial=5)
    res = facturacion.crear_factura(
        "2026-03-10",
        "Cliente PDF",
        [
            {"descripcion": "Café 250g", "cantidad": 2, "precio_unitario": "4,00", "producto_id": pid},
            {"descripcion": "Entrega a domicilio", "cantidad": 1, "precio_unitario": 2.5},
        ],
        impuesto_pct=10,
        notas="Factura de prueba",
    )
    path = pdf_docs.generar_pdf_factura(res["id"])
    assert path.exists()
    assert path.stat().st_size > 1000
    assert path.read_bytes()[:5] == b"%PDF-"
    fact = facturacion.get_factura(res["id"])
    assert fact["pdf_path"] == str(path)
    # Regenerar sobrescribe sin errores
    path2 = pdf_docs.generar_pdf_factura(res["id"])
    assert path2 == path and path.exists()


def test_pdf_factura_con_muchos_items_pagina(tmp_path):
    pytest.importorskip("reportlab")
    items = [{"descripcion": f"Producto de prueba número {i}", "cantidad": 1, "precio_unitario": 1} for i in range(40)]
    res = facturacion.crear_factura("2026-03-10", "Cliente con muchos ítems", items)
    path = pdf_docs.generar_pdf_factura(res["id"])
    assert path.exists() and path.stat().st_size > 1000


def test_pdf_recibo_real(tmp_path):
    pytest.importorskip("reportlab")
    rec = models.crear_recibo("2026-03-10", "Pago de servicio", 150, contacto_nombre="Juan")
    rid = rec["id"] if isinstance(rec, dict) else rec
    path = pdf_docs.generar_pdf_recibo(rid)
    assert path.exists() and path.read_bytes()[:5] == b"%PDF-"


def test_backup_portable_cifrado_aes_ida_y_vuelta(tmp_path):
    pytest.importorskip("pyzipper")
    models.crear_ingreso("2026-03-10", "Venta secreta", 123.45, "Ventas")
    dest = tmp_path / "respaldo_cifrado.zip"
    backup.exportar_portable(dest, password="ClaveSegura123")
    assert dest.exists()
    # Sin contraseña no debe poder abrirse
    with pytest.raises(Exception):
        backup.importar_portable(dest, password="")
    # Con contraseña correcta restaura y conserva los datos
    backup.importar_portable(dest, password="ClaveSegura123")
    rows = models.listar_ingresos()
    assert any(r["descripcion"] == "Venta secreta" for r in rows)
    # Contraseña incorrecta falla claramente
    with pytest.raises(Exception):
        backup.importar_portable(dest, password="otra")


def test_backup_portable_sin_password_es_zip_normal(tmp_path):
    models.crear_egreso("2026-03-10", "Gasto portable", 10, "Operativos")
    dest = tmp_path / "respaldo.zip"
    backup.exportar_portable(dest, password="")
    assert dest.exists()
    resultado = backup.importar_portable(dest, password="")
    assert isinstance(resultado, Path) or resultado is not None
    assert any(r["descripcion"] == "Gasto portable" for r in models.listar_egresos())
