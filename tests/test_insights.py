"""Pruebas de los mensajes útiles (insights)."""
import datetime as dt

from contabilidad_pro import fechas, insights, models
from contabilidad_pro.config import DEFAULT_CONFIG


def _cfg(**extra):
    return {**DEFAULT_CONFIG, **extra}


def test_insight_sin_datos_invita_a_empezar():
    res = insights.generar_insights(_cfg(), "negocio")
    assert len(res) == 1
    assert res[0]["nivel"] == "info"
    assert "Empieza" in res[0]["titulo"]
    for clave in ("nivel", "titulo", "texto", "nav", "accion", "prioridad"):
        assert clave in res[0]


def test_insights_alertas_priorizadas():
    hoy = dt.date.today()
    mes = fechas.mes_actual(hoy)
    fi, _ff = fechas.rango_mes(mes)
    vencida = (hoy - dt.timedelta(days=5)).strftime("%Y-%m-%d")
    models.crear_cuenta_cobrar("2024-01-01", "Factura vencida", 100, vencida, "Juan")
    models.guardar_presupuesto(mes, "egreso", "Operativos", 50)
    models.crear_egreso(fi, "Compra grande", 80, "Operativos")
    models.crear_ingreso(fi, "Venta", 200, "Ventas")

    res = insights.generar_insights(_cfg(alert_days=7), "negocio", hoy=hoy)
    assert len(res) <= 5
    titulos = [r["titulo"] for r in res]
    assert any("cobro" in t.lower() and "vencido" in t.lower() for t in titulos)
    assert any("presupuesto" in t.lower() for t in titulos)
    # Los niveles más graves van primero.
    prioridades = [r["prioridad"] for r in res]
    assert prioridades == sorted(prioridades, reverse=True)
    assert res[0]["nivel"] == "danger"


def test_insight_ahorro_positivo_y_cartera():
    hoy = dt.date.today()
    fi, _ = fechas.rango_mes(fechas.mes_actual(hoy))
    models.crear_ingreso(fi, "Venta", 1000, "Ventas")
    models.crear_egreso(fi, "Compra", 100, "Operativos")
    res = insights.generar_insights(_cfg(), "negocio", hoy=hoy)
    assert any("ahorro" in r["titulo"].lower() for r in res)

    models.crear_activo("Bitcoin", tipo="cripto", simbolo="BTC", cantidad=1, precio_compra=100, precio_actual=150)
    res_c = insights.generar_insights(_cfg(currency="USDT"), "cripto", hoy=hoy)
    assert any("cartera" in r["titulo"].lower() for r in res_c)


def test_insight_sin_actividad_este_mes():
    mes_anterior = fechas.sumar_meses_texto(fechas.mes_actual(), -1)
    fi, _ = fechas.rango_mes(mes_anterior)
    models.crear_egreso(fi, "Gasto viejo", 10, "Otros")
    res = insights.generar_insights(_cfg(), "personal")
    assert any("todavía no tiene movimientos" in r["titulo"].lower() for r in res)
