"""Pruebas de validación y montos en centavos."""
import pytest

from contabilidad_pro import models


def test_validate_monto_centavos():
    assert models.validate_monto(10) == 1000
    assert models.validate_monto(10.5) == 1050
    assert models.validate_monto(10.555) == 1056  # redondea al centavo (1055.5 -> 1056)
    assert models.validate_monto(0.99) == 99


def test_validate_monto_tolera_coma():
    assert models.validate_monto("10,50") == 1050
    assert models.validate_monto("1.000,50") == 100050


def test_validate_monto_rechaza_zero_negativo():
    with pytest.raises(ValueError):
        models.validate_monto(0)
    with pytest.raises(ValueError):
        models.validate_monto(-5)
    with pytest.raises(ValueError):
        models.validate_monto("")


def test_validar_fecha_formato():
    assert models.validate_fecha("2024-01-31") == "2024-01-31"
    with pytest.raises(ValueError):
        models.validate_fecha("31-01-2024")
    with pytest.raises(ValueError):
        models.validate_fecha("2024-13-01")


def test_periodo_de_fecha():
    assert models.periodo_de_fecha("2024-03-15") == "2024-03"