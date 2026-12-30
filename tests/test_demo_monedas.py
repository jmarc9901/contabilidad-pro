"""Pruebas de conversor de monedas y datos de ejemplo."""
import pytest

from contabilidad_pro import demo, fechas, models, monedas, paths, profiles
from contabilidad_pro.config import load_config


def test_monedas_convertir_y_tasas():
    tasas = {"CUP": 1.0, "USD": 400.0, "MLC": 250.0, "EUR": 440.0, "USDT": 395.0, "BTC": 40000.0}
    assert monedas.convertir(10, "USD", "CUP", tasas) == pytest.approx(4000.0)
    assert monedas.convertir(4000, "CUP", "USD", tasas) == pytest.approx(10.0)
    assert monedas.convertir(10, "USD", "USD", tasas) == pytest.approx(10.0)
    assert monedas.tasa_cruzada("USD", "EUR", tasas) == pytest.approx(400.0 / 440.0)
    assert monedas.convertir("12,50", "USDT", "CUP", tasas) == pytest.approx(4937.5)
    with pytest.raises(ValueError):
        monedas.convertir(10, "XXX", "CUP", tasas)

    cargadas = monedas.cargar_tasas({"tipos_cambio": {"USD": 420, "CUP": 1, "invalida": 3}})
    assert cargadas["USD"] == 420.0
    assert set(cargadas) == set(monedas.MONEDAS)


def test_monedas_guardar_tasas_en_config():
    cfg_antes = load_config()
    try:
        guardadas = monedas.guardar_tasas({"CUP": 1, "USD": 420, "MLC": 250, "EUR": 450, "USDT": 420, "BTC": 50000})
        assert guardadas["USD"] == 420.0
        assert load_config()["tipos_cambio"]["USD"] == 420.0
        with pytest.raises(ValueError):
            monedas.guardar_tasas({"CUP": 1, "USD": 0})
    finally:
        from contabilidad_pro.config import save_config

        save_config(cfg_antes)


def test_demo_negocio_completo():
    res = demo.cargar_datos_ejemplo("negocio")
    assert res["ingresos"] > 0 and res["egresos"] > 0
    assert res["presupuestos"] >= 1 and res["recurrentes"] >= 1
    assert res["cuentas_por_cobrar"] >= 1
    assert demo.hay_datos() is True
    with pytest.raises(ValueError):
        demo.cargar_datos_ejemplo("negocio")
    # Los presupuestos de ejemplo tienen montos realistas (en centavos).
    estados = models.estado_presupuestos()
    assert estados
    for e in estados:
        assert e["presupuesto"] > 0
        assert e["real"] > 0
        assert 0.5 < e["real"] / e["presupuesto"] < 2.0
    # Hay actividad en el mes actual y en meses anteriores.
    assert len(models.listar_meses_con_datos()) >= 3
    # Los recurrentes de ejemplo no se disparan solos al instante.
    assert models.procesar_recurrentes() == []


def test_demo_cripto_en_perfil_temporal():
    pf = paths.perfiles_path()
    antes = pf.read_text(encoding="utf-8") if pf.exists() else None
    try:
        p = profiles.crear_perfil("Demo Cripto Prueba", "cripto")
        res = demo.cargar_datos_ejemplo("cripto")
        assert res["activos"] == 3
        assert len(models.listar_activos()) == 3
        cartera = models.resumen_cartera()
        assert cartera["valor"] > 0
        resumen = models.resumen_por_activo(models.listar_activos())
        assert len(resumen) == 3
        assert round(sum(a["peso_pct"] for a in resumen), 0) == 100
        assert len(models.historial_activo(models.listar_activos()[0]["id"])) >= 1
        assert monedas.cargar_tasas()["CUP"] == 1.0
        profiles.cambiar_perfil("default")
        profiles.eliminar_perfil(p["id"])
    finally:
        if antes is None:
            pf.unlink(missing_ok=True)
        else:
            pf.write_text(antes, encoding="utf-8")
        for f in paths.data_dir().glob("contabilidad_*.db*"):
            f.unlink(missing_ok=True)
        for f in paths.data_dir().glob("config_*.json"):
            f.unlink(missing_ok=True)


def test_fechas_rango_mes_actual_coherente():
    mes = fechas.mes_actual()
    fi, ff = fechas.rango_mes(mes)
    assert fi <= ff and fi.startswith(mes)
