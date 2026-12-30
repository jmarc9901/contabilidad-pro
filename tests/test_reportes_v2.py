"""Pruebas de evolución mensual, comparativos, impuestos y exportación CSV."""
from contabilidad_pro import models, reports


def _sembrar_2024():
    models.crear_ingreso("2024-01-05", "Venta 1", 100, "Ventas")
    models.crear_ingreso("2024-01-10", "Servicio", 50.50, "Servicios")
    models.crear_egreso("2024-01-06", "Compra", 30.25, "Operativos")
    models.crear_ingreso("2024-02-03", "Venta 2", 200, "Ventas")
    models.crear_egreso("2024-02-04", "Compra 2", 80, "Operativos")


def test_evolucion_mensual_y_flujo_caja():
    _sembrar_2024()
    evo = reports.evolucion_mensual(2, hasta="2024-02")
    assert len(evo) == 2
    assert evo[0]["mes"] == "2024-01"
    assert evo[0]["ingresos"] == 15050
    assert evo[0]["egresos"] == 3025
    assert evo[0]["utilidad"] == 12025
    assert evo[0]["acumulado"] == 12025
    assert evo[1]["mes"] == "2024-02"
    assert evo[1]["ingresos"] == 20000
    assert evo[1]["egresos"] == 8000
    assert evo[1]["utilidad"] == 12000
    assert evo[1]["acumulado"] == 24025
    assert evo[1]["etiqueta"] == "Feb 24"
    assert reports.flujo_caja(2, hasta="2024-02") == evo


def test_evolucion_mensual_meses_vacios():
    _sembrar_2024()
    evo = reports.evolucion_mensual(4, hasta="2024-03")
    assert [m["mes"] for m in evo] == ["2023-12", "2024-01", "2024-02", "2024-03"]
    assert evo[0]["ingresos"] == 0 and evo[0]["egresos"] == 0
    assert evo[2]["acumulado"] == 24025


def test_comparativo_mensual():
    _sembrar_2024()
    comp = reports.comparativo_mensual("2024-02")
    assert comp["mes"] == "2024-02" and comp["mes_anterior"] == "2024-01"
    assert comp["actual"]["total_ingresos"] == 20000
    assert comp["previo"]["total_ingresos"] == 15050
    assert comp["dif"]["total_ingresos"] == 4950
    assert comp["pct"]["total_egresos"] == round((8000 - 3025) / 3025 * 100, 1)
    assert comp["dif"]["utilidad"] == 12000 - 12025


def test_resumen_periodo():
    _sembrar_2024()
    res = reports.resumen_periodo("2024-01-01", "2024-01-31")
    assert res["total_ingresos"] == 15050
    assert res["total_egresos"] == 3025
    assert res["n_ingresos"] == 2 and res["n_egresos"] == 1
    assert res["dias"] == 31
    assert res["margen_pct"] == round(12025 / 15050 * 100, 1)


def test_estimacion_impuestos():
    _sembrar_2024()
    imp = reports.estimacion_impuestos("2024-01-01", "2024-01-31", 10, "ingresos")
    assert imp["base_valor"] == 15050
    assert imp["impuesto"] == 1505.0
    assert imp["neto"] == 12025 - 1505.0
    imp2 = reports.estimacion_impuestos("2024-01-01", "2024-01-31", 25, "utilidad")
    assert imp2["base_valor"] == 12025
    assert imp2["impuesto"] == 12025 * 0.25
    # Sin tasa no hay impuesto.
    assert reports.estimacion_impuestos("2024-01-01", "2024-01-31", 0)["impuesto"] == 0


def test_top_categorias():
    _sembrar_2024()
    top = reports.top_categorias("egresos", "2024-01-01", "2024-02-29", limite=2)
    assert top[0]["categoria"] == "Operativos"
    assert top[0]["total"] == 11025
    assert top[0]["pct"] == 100.0


def test_exportar_csv_tabla_y_carpeta(tmp_path):
    _sembrar_2024()
    path = reports.exportar_csv_tabla("ingresos", tmp_path)
    assert path.exists() and path.name == "ingresos.csv"
    raw = path.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")  # BOM para Excel
    texto = raw.decode("utf-8-sig")
    lineas = texto.splitlines()
    assert lineas[0] == "fecha,descripcion,monto,categoria,notas,contacto"
    assert any("Venta 2,200.00,Ventas" in ln for ln in lineas)

    out = reports.exportar_csv(tmp_path / "todo")
    nombres = {p.name for p in out.iterdir()}
    for esperado in ("ingresos.csv", "egresos.csv", "cuentas_cobrar.csv", "contactos.csv", "presupuestos.csv"):
        assert esperado in nombres

    path_cc = reports.exportar_csv_tabla("cuentas_por_cobrar", tmp_path)
    assert path_cc.exists()
    try:
        reports.exportar_csv_tabla("no_existe", tmp_path)
        raise AssertionError("Debió rechazar una tabla inválida")
    except ValueError:
        pass
