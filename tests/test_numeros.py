"""Pruebas de parseo de números, formato de moneda y monto en letras."""
import pytest

from contabilidad_pro import numeros


@pytest.mark.parametrize(
    "entrada,esperado",
    [
        ("10,50", 10.5),
        ("10.50", 10.5),
        ("1.000", 1000.0),
        ("1.000,50", 1000.5),
        ("1,000.50", 1000.5),
        ("$ 1 250,75", 1250.75),
        ("(20,00)", -20.0),
        ("-5,5", -5.5),
        ("12", 12.0),
        ("1,000,000", 1000000.0),
    ],
)
def test_parse_numero_formatos(entrada, esperado):
    assert numeros.parse_numero(entrada) == pytest.approx(esperado)


def test_parse_numero_invalido():
    for malo in ("", "abc", None, "12x"):
        with pytest.raises(ValueError):
            numeros.parse_numero(malo)


def test_centavos_redondeo():
    assert numeros.centavos("10,555") == 1056
    assert numeros.centavos("1.000,50") == 100050


def test_formatear_moneda():
    assert numeros.formatear_moneda(1234.5, "$") == "$1,234.50"
    assert numeros.formatear_moneda(123456, "$", 2, centavos_entrada=True) == "$1,234.56"
    assert numeros.formatear_moneda(100, "USDT", 2) == "USDT 100.00"
    assert numeros.formatear_moneda(-50, "$") == "-$50.00"
    assert numeros.formatear_moneda(50, "$", signo=True) == "+$50.00"


def test_numero_a_letras():
    assert numeros.numero_a_letras(0) == "cero"
    assert numeros.numero_a_letras(16) == "dieciséis"
    assert numeros.numero_a_letras(21) == "veintiuno"
    assert numeros.numero_a_letras(100) == "cien"
    assert numeros.numero_a_letras(101) == "ciento uno"
    assert numeros.numero_a_letras(1000) == "mil"
    assert numeros.numero_a_letras(21000) == "veintiún mil"
    assert numeros.numero_a_letras(1000000) == "un millón"
    assert numeros.numero_a_letras(1000100) == "un millón cien"
    assert numeros.numero_a_letras(2500000) == "dos millones quinientos mil"


def test_monto_en_letras():
    assert numeros.monto_en_letras(100, "$") == "un peso"
    assert numeros.monto_en_letras(200, "$") == "dos pesos"
    assert numeros.monto_en_letras(100, "USD") == "un dólar"
    assert numeros.monto_en_letras(2101, "EUR") == "veintiún euros con un centavo"
    assert numeros.monto_en_letras(123456, "$") == "mil doscientos treinta y cuatro pesos con cincuenta y seis centavos"
    assert numeros.monto_en_letras(1500, "USDT") == "quince USDT"
    assert numeros.monto_en_letras(0, "$") == "cero pesos"


def test_porcentaje_y_redondear():
    assert numeros.porcentaje(25, 200) == 12.5
    assert numeros.porcentaje(1, 0) == 0.0
    assert numeros.redondear(10.555, 2) == pytest.approx(10.56)
    assert numeros.clamp(15, 0, 10) == 10
