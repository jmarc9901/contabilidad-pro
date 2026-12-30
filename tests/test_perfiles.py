"""Pruebas de espacios contables, tipos de contabilidad y cartera."""

import pytest

from contabilidad_pro import models, paths, profiles


@pytest.fixture(autouse=True)
def _limpiar_perfiles():
    pf = paths.perfiles_path()
    antes = pf.read_text(encoding="utf-8") if pf.exists() else None
    yield
    if antes is None:
        if pf.exists():
            pf.unlink()
    else:
        pf.write_text(antes, encoding="utf-8")
    for f in paths.data_dir().glob("contabilidad_*.db"):
        f.unlink(missing_ok=True)
    for f in paths.data_dir().glob("config_*.json"):
        f.unlink(missing_ok=True)


def test_kinds_completos():
    assert set(profiles.ORDER) == set(profiles.KINDS)
    for kid in profiles.ORDER:
        k = profiles.get_kind(kid)
        assert "Otros" in k["income_cats"]
        assert "Otros" in k["expense_cats"]
        for sec in ("dashboard", "ingresos", "egresos", "reportes", "config"):
            assert sec in k["sections"]
        assert k["terms"]["dashboard"]
    assert profiles.get_kind("cripto")["has_portfolio"] is True
    assert "cartera" in profiles.get_kind("cripto")["sections"]
    assert "cartera" not in profiles.get_kind("personal")["sections"]


def test_perfil_por_defecto_sin_archivo():
    assert not paths.hay_perfiles()
    assert paths.active_profile()["id"] == "default"
    assert paths.db_path() == paths.data_dir() / "contabilidad.db"


def test_registrar_perfil_default():
    p = profiles.registrar_perfil_default("Ferretería X")
    assert p["id"] == "default"
    assert paths.hay_perfiles()
    assert paths.active_profile()["name"] == "Ferretería X"
    profiles.registrar_perfil_default("Otro")
    assert len(profiles.listar_perfiles()) == 1


def test_crear_perfil_aisla_datos():
    perfil = profiles.crear_perfil("Mi Casa", "hogar")
    assert perfil["id"] == "mi-casa"
    assert paths.active_profile()["id"] == "mi-casa"
    assert paths.db_path() == paths.data_dir() / "contabilidad_mi-casa.db"
    assert paths.db_path().exists()
    cats_eg = {r["nombre"] for r in models.listar_categorias_egresos()}
    assert {"Casa", "Comida", "Otros"} <= cats_eg
    assert "Mi Casa" in paths.config_path_for("mi-casa").read_text(encoding="utf-8")

    models.crear_egreso("2024-05-01", "Mercado", 25, "Comida")
    assert models.contar_egresos() == 1
    profiles.cambiar_perfil("default")
    assert models.contar_egresos() == 0
    profiles.cambiar_perfil("mi-casa")
    assert models.contar_egresos() == 1


def test_eliminar_perfil_protegido():
    profiles.crear_perfil("Temporal", "personal")
    with pytest.raises(ValueError):
        profiles.eliminar_perfil("default")
    profiles.eliminar_perfil("temporal")
    assert paths.active_profile()["id"] == "default"
    assert not paths.db_path_for("temporal").exists()


def test_cartera_calcula_ganancia():
    models.crear_activo(
        "Bitcoin", tipo="cripto", simbolo="BTC", cantidad="0,5", precio_compra=20000, precio_actual=30000
    )
    models.crear_activo("Apple", tipo="accion", simbolo="AAPL", cantidad=10, precio_compra=150)
    res = models.resumen_cartera()
    assert res["invertido"] == pytest.approx(11500)
    assert res["valor"] == pytest.approx(16500)
    assert res["ganancia"] == pytest.approx(5000)
    assert res["ganancia_pct"] == pytest.approx(43.48, abs=0.01)


def test_cartera_validaciones_y_crud():
    with pytest.raises(ValueError):
        models.crear_activo("", cantidad=1, precio_compra=1)
    with pytest.raises(ValueError):
        models.crear_activo("X", tipo="raro", cantidad=1, precio_compra=1)
    with pytest.raises(ValueError):
        models.crear_activo("X", cantidad=0, precio_compra=1)
    with pytest.raises(ValueError):
        models.crear_activo("X", cantidad=1, precio_compra="abc")

    aid = models.crear_activo("X", cantidad=2, precio_compra=3)
    models.actualizar_activo(aid, "X2", "otro", cantidad=2, precio_compra=3, precio_actual=5)
    assert models.resumen_cartera()["ganancia"] == pytest.approx(4)
    models.eliminar_activo(aid)
    assert models.listar_activos() == []
