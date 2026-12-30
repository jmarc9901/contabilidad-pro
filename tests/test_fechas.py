"""Pruebas de fechas en lenguaje natural y utilidades de meses."""
import datetime as dt

import pytest

from contabilidad_pro import fechas

BASE = dt.date(2026, 5, 10)  # domingo


@pytest.mark.parametrize(
    "texto,esperado",
    [
        ("hoy", "2026-05-10"),
        ("ayer", "2026-05-09"),
        ("anteayer", "2026-05-08"),
        ("mañana", "2026-05-11"),
        ("hace 3 días", "2026-05-07"),
        ("hace 2 semanas", "2026-04-26"),
        ("2026-04-05", "2026-04-05"),
        ("05/04/2026", "2026-04-05"),
        ("5/4", "2026-04-05"),
        ("12 de mayo", "2026-05-12"),
        ("mayo 2026", "2026-05-01"),
        ("lunes", "2026-05-04"),
        ("15", "2026-05-15"),
        ("", "2026-05-10"),
    ],
)
def test_parse_fecha(texto, esperado):
    assert fechas.parse_fecha(texto, base=BASE) == esperado


def test_parse_fecha_invalida():
    for malo in ("32/13/2026", "no es fecha", "31/02/2026"):
        with pytest.raises(ValueError):
            fechas.parse_fecha(malo, base=BASE)


def test_sumar_meses_fin_de_mes():
    assert fechas.sumar_meses("2024-01-31", 1) == "2024-02-29"
    assert fechas.sumar_meses("2025-01-31", 1) == "2025-02-28"
    assert fechas.sumar_meses("2024-12-15", 1) == "2025-01-15"
    assert fechas.sumar_meses("2024-03-31", -1) == "2024-02-29"


def test_meses_y_etiquetas():
    assert fechas.mes_actual(BASE) == "2026-05"
    assert fechas.rango_mes("2026-02") == ("2026-02-01", "2026-02-28")
    assert fechas.rango_mes("2024-02") == ("2024-02-01", "2024-02-29")
    assert fechas.sumar_meses_texto("2026-01", -1) == "2025-12"
    assert fechas.sumar_meses_texto("2025-12", 1) == "2026-01"
    assert fechas.etiqueta_mes("2026-05") == "May 26"
    assert fechas.nombre_mes("2026-05") == "Mayo 2026"
    assert fechas.ultimos_meses(3, base=BASE) == ["2026-03", "2026-04", "2026-05"]


def test_rango_periodo():
    assert fechas.rango_periodo("mes", base=BASE) == ("2026-05-01", "2026-05-31")
    assert fechas.rango_periodo("mes_anterior", base=BASE) == ("2026-04-01", "2026-04-30")
    assert fechas.rango_periodo("anio", base=BASE) == ("2026-01-01", "2026-12-31")
    assert fechas.rango_periodo("hoy", base=BASE) == ("2026-05-10", "2026-05-10")
    assert fechas.rango_periodo("30d", base=BASE) == ("2026-04-11", "2026-05-10")
    with pytest.raises(ValueError):
        fechas.rango_periodo("invalido", base=BASE)


def test_dias_entre():
    assert fechas.dias_entre("2026-05-01", "2026-05-10") == 9
    assert fechas.dias_entre("2026-05-10", "2026-05-01") == -9
