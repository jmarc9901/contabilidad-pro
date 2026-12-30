"""Pruebas de importación inteligente de CSV."""
import datetime as dt
from pathlib import Path

import pytest

from contabilidad_pro import importers, models


def test_leer_csv_detecta_encoding_delimitador_y_encabezado(tmp_path):
    p = tmp_path / "extracto.csv"
    p.write_text(
        "Fecha;Concepto;Importe;Categoría;Cliente\n"
        "05/01/2026;Venta de prueba;1.234,50;Ventas;Juan\n"
        "06/01/2026;Otra venta;20,00;Ventas;Ana\n",
        encoding="cp1252",
    )
    leido = importers.leer_csv(p)
    assert leido["encoding"] == "cp1252"
    assert leido["delimiter"] == ";"
    assert leido["has_header"] is True
    assert leido["headers"] == ["Fecha", "Concepto", "Importe", "Categoría", "Cliente"]
    assert len(leido["rows"]) == 2
    assert leido["total_filas"] == 2


def test_leer_csv_sin_encabezado_e_inferencia_de_columnas(tmp_path):
    p = tmp_path / "sin.csv"
    p.write_text("2026-02-01,Alquiler,150.00,Operativos\n2026-02-03,Luz,20.5,Servicios\n", encoding="utf-8")
    leido = importers.leer_csv(p)
    assert leido["has_header"] is False
    assert leido["headers"] == ["Columna 1", "Columna 2", "Columna 3", "Columna 4"]
    assert len(leido["rows"]) == 2
    mp = importers.mapear_columnas(leido["headers"], leido["rows"])
    assert mp["fecha"] == "Columna 1"
    assert mp["descripcion"] == "Columna 2"
    assert mp["monto"] == "Columna 3"


def test_leer_csv_tabulador_y_bom(tmp_path):
    p = tmp_path / "tsv.csv"
    p.write_text("fecha\tdescripcion\tmonto\n2026-03-01\tVenta\t10,50\n", encoding="utf-8-sig")
    leido = importers.leer_csv(p)
    assert leido["encoding"] == "utf-8-sig"
    assert leido["delimiter"] == "\t"
    assert leido["has_header"] is True
    assert leido["rows"] == [["2026-03-01", "Venta", "10,50"]]


def test_mapear_columnas_sinonimos():
    headers = ["Fecha", "Concepto", "Importe", "Rubro", "Observaciones", "Proveedor", "Tipo"]
    mp = importers.mapear_columnas(headers)
    assert mp["fecha"] == "Fecha"
    assert mp["descripcion"] == "Concepto"
    assert mp["monto"] == "Importe"
    assert mp["categoria"] == "Rubro"
    assert mp["notas"] == "Observaciones"
    assert mp["contacto"] == "Proveedor"
    assert mp["tipo"] == "Tipo"


def test_parse_fecha_celda():
    assert importers.parse_fecha_celda("05/01/2026") == "2026-01-05"
    assert importers.parse_fecha_celda("01/05/2026", "mdy") == "2026-01-05"
    assert importers.parse_fecha_celda("2026-01-05", "ymd") == "2026-01-05"
    assert importers.parse_fecha_celda("2026-01-05 10:30:00") == "2026-01-05"
    assert importers.parse_fecha_celda(dt.date(2026, 2, 3)) == "2026-02-03"
    serial = (dt.date(2026, 1, 5) - dt.date(1899, 12, 30)).days
    assert importers.parse_fecha_celda(serial) == "2026-01-05"
    with pytest.raises(ValueError):
        importers.parse_fecha_celda("32/13/2026")
    with pytest.raises(ValueError):
        importers.parse_fecha_celda("")


def test_parse_monto_celda():
    assert importers.parse_monto_celda("1.234,50") == pytest.approx(1234.5)
    assert importers.parse_monto_celda("1,234.50") == pytest.approx(1234.5)
    assert importers.parse_monto_celda("1.234,50", decimal=",") == pytest.approx(1234.5)
    assert importers.parse_monto_celda("1,234.50", decimal=".") == pytest.approx(1234.5)
    assert importers.parse_monto_celda("$ 20") == pytest.approx(20.0)
    assert importers.parse_monto_celda("(15,00)") == pytest.approx(-15.0)
    assert importers.parse_monto_celda(12.5) == pytest.approx(12.5)
    with pytest.raises(ValueError):
        importers.parse_monto_celda("abc")
    with pytest.raises(ValueError):
        importers.parse_monto_celda("")


def test_importar_movimientos_dry_run_real_y_duplicados(tmp_path):
    headers = ["Fecha", "Concepto", "Importe", "Categoría", "Cliente"]
    filas = [
        ["05/01/2026", "Venta de prueba", "1.234,50", "Ventas", "Juan"],
        ["06/01/2026", "Otra venta", "-20,00", "", ""],
        ["32/13/2026", "Mala fecha", "10", "", ""],
        ["07/01/2026", "Sin monto", "", "", ""],
    ]
    mp = {"fecha": "Fecha", "descripcion": "Concepto", "monto": "Importe", "categoria": "Categoría", "contacto": "Cliente"}
    prev = importers.importar_movimientos("ingreso", headers, filas, mp, dry_run=True)
    assert prev["total"] == 4
    assert prev["importados"] == 1
    assert len(prev["errores"]) == 3
    assert prev["vista_previa"][0]["fecha"] == "2026-01-05"
    assert prev["vista_previa"][0]["monto"] == 123450
    assert models.contar_ingresos() == 0  # dry_run no guarda nada

    real = importers.importar_movimientos("ingreso", headers, filas, mp, categoria_default="Ventas")
    assert real["importados"] == 1
    assert len(real["errores"]) == 3
    rows = models.listar_ingresos()
    assert rows[0]["monto"] == 123450
    assert rows[0]["fecha"] == "2026-01-05"
    assert rows[0]["categoria"] == "Ventas"

    # Reimportar: la fila válida se detecta como duplicada.
    otra = importers.importar_movimientos("ingreso", headers, filas[:1], mp, categoria_default="Ventas")
    assert otra["importados"] == 0
    assert otra["duplicados"] == 1
    assert models.contar_ingresos() == 1


def test_importar_egresos_negativos_y_crear_contacto():
    headers = ["fecha", "descripcion", "monto", "categoria", "contacto"]
    filas = [["2026-01-05", "Compra de insumos", "-50,00", "Operativos", "Proveedor Nuevo"]]
    mp = {"fecha": "fecha", "descripcion": "descripcion", "monto": "monto", "categoria": "categoria", "contacto": "contacto"}
    res = importers.importar_movimientos("egreso", headers, filas, mp, crear_contactos=True)
    assert res["importados"] == 1
    eg = models.listar_egresos()[0]
    assert eg["monto"] == 5000
    provs = models.listar_contactos(tipo="proveedor")
    assert [p["nombre"] for p in provs] == ["Proveedor Nuevo"]
    assert eg["contacto_id"] == provs[0]["id"]


def test_importar_columna_tipo_mixta():
    headers = ["fecha", "detalle", "importe", "tipo"]
    filas = [
        ["2026-01-05", "Venta", "20", "ingreso"],
        ["2026-01-06", "Luz", "10", "gasto"],
    ]
    mp = {"fecha": "fecha", "descripcion": "detalle", "monto": "importe", "tipo": "tipo"}
    res = importers.importar_movimientos("egreso", headers, filas, mp, usar_columna_tipo=True)
    assert res["importados"] == 2
    assert models.contar_ingresos() == 1
    assert models.contar_egresos() == 1


def test_importar_requiere_columnas_obligatorias():
    with pytest.raises(ValueError):
        importers.importar_movimientos("ingreso", ["Desc", "Monto"], [["x", "1"]], {"fecha": None, "descripcion": "Desc", "monto": "Monto"})
    with pytest.raises(ValueError):
        importers.importar_movimientos("ingreso", ["Fecha", "Desc"], [["2026-01-01", "x"]], {"fecha": "Fecha", "descripcion": "Desc", "monto": None})
    with pytest.raises(ValueError):
        importers.importar_movimientos("otro", ["Fecha"], [], {})


def test_exportar_plantilla(tmp_path):
    out = importers.exportar_plantilla("ingreso", tmp_path / "plantilla.csv")
    assert out.exists()
    leido = importers.leer_csv(out)
    assert leido["headers"][:4] == ["fecha", "descripcion", "monto", "categoria"]
    assert len(leido["rows"]) == 2
