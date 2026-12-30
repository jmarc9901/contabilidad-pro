"""Números, montos y su escritura en letras (español).

Todo el dinero se guarda en **centavos enteros** para evitar errores de
redondeo. Este módulo centraliza el parseo de entradas hispanas y la
conversión a texto legible (incluidos recibos con el monto en letras).
"""

from __future__ import annotations

import math
import re
from typing import Any, Optional

# ---------------------------------------------------------------------------
# Parseo y formato
# ---------------------------------------------------------------------------

_CURRENCY_CHARS = "$€£¥₿"
_CURRENCY_WORDS = re.compile(
    r"\b(?:usd|usdt|cup|mlc|eur|gbp|ars|mxn|cop|clp|pen|dop|ves|brl|btc)\b",
    re.IGNORECASE,
)


def parse_numero(valor: Any) -> float:
    """Convierte una entrada numérica hispana a float.

    - ``'10,50'``    -> 10.5   (coma decimal)
    - ``'10.50'``    -> 10.5   (punto decimal)
    - ``'1.000'``    -> 1000   (varios puntos => separador de miles)
    - ``'1.000,50'`` -> 1000.5 (último separador = decimal)
    - ``'$ 1 250,75'`` -> 1250.75
    """
    if valor is None:
        raise ValueError("El monto es obligatorio")
    if isinstance(valor, (int, float)):
        return float(valor)

    s = str(valor).strip()
    if not s:
        raise ValueError("El monto es obligatorio")

    negativo = False
    if s.startswith("(") and s.endswith(")"):
        negativo = True
        s = s[1:-1]
    s = s.replace("\u00a0", " ").strip()

    # Quitar símbolos de moneda y códigos (USD, CUP, ...), conservar signos.
    for ch in _CURRENCY_CHARS:
        s = s.replace(ch, "")
    s = _CURRENCY_WORDS.sub("", s)
    s = s.replace(" ", "")

    if s.startswith("-"):
        negativo = True
        s = s[1:]
    elif s.startswith("+"):
        s = s[1:]

    if not s or not re.fullmatch(r"[\d.,]+", s):
        raise ValueError(f"«{valor}» no es un número válido")

    if "," in s and "." in s:
        # El último separador que aparece es el decimal.
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        partes = s.split(",")
        if len(partes) > 2 and all(len(p) == 3 for p in partes[1:]) and 1 <= len(partes[0]) <= 3:
            # Varias comas con grupos de 3 => separador de miles (1,000,000)
            s = "".join(partes)
        elif len(partes) == 2:
            # Una sola coma es decimal en español (10,50 / 10,555).
            s = partes[0] + "." + partes[1]
        else:
            raise ValueError(f"«{valor}» no es un número válido")
    elif "." in s:
        partes = s.split(".")
        if len(partes) > 2:
            # Varios puntos con grupos de 3 => separador de miles (1.250.000).
            if all(len(p) == 3 for p in partes[1:]) and 1 <= len(partes[0]) <= 3:
                s = "".join(partes)
            else:
                raise ValueError(f"«{valor}» no es un número válido")
        elif len(partes[1]) == 3 and 1 <= len(partes[0]) <= 3 and partes[0] != "0":
            # Un punto seguido de 3 cifras es separador de miles (1.000).
            s = partes[0] + partes[1]
        # En cualquier otro caso (10.50, 20.5) el punto es decimal.

    try:
        numero = float(s)
    except ValueError as exc:  # pragma: no cover - defensivo
        raise ValueError(f"«{valor}» no es un número válido") from exc
    return -numero if negativo else numero


def centavos(valor: Any) -> int:
    """Convierte un monto a centavos enteros."""
    return int(round(parse_numero(valor) * 100))


def formatear_numero(valor: float, dec: int = 2, miles: bool = True) -> str:
    """Formatea un número con separador de miles y decimales."""
    dec = max(0, min(8, int(dec)))
    if miles:
        return f"{float(valor):,.{dec}f}"
    return f"{float(valor):.{dec}f}"


def formatear_moneda(
    valor: Any,
    currency: str = "$",
    dec: int = 2,
    *,
    centavos_entrada: bool = False,
    signo: bool = False,
) -> str:
    """Formatea un monto como moneda.

    ``centavos_entrada=True`` indica que ``valor`` ya está en centavos.
    """
    numero = float(valor) / 100 if centavos_entrada else float(valor)
    cur = str(currency or "$").strip() or "$"
    sep = " " if len(cur) > 1 and not cur.endswith(" ") else ""
    texto = f"{cur}{sep}{formatear_numero(abs(numero), dec)}"
    if numero < 0:
        return f"-{texto}"
    if signo and numero > 0:
        return f"+{texto}"
    return texto


def porcentaje(parte: float, total: float, dec: int = 1) -> float:
    if not total:
        return 0.0
    return round(parte / total * 100, dec)


# ---------------------------------------------------------------------------
# Monto en letras
# ---------------------------------------------------------------------------

_UNIDADES = [
    "cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho",
    "nueve", "diez", "once", "doce", "trece", "catorce", "quince",
    "dieciséis", "diecisiete", "dieciocho", "diecinueve", "veinte",
    "veintiuno", "veintidós", "veintitrés", "veinticuatro", "veinticinco",
    "veintiséis", "veintisiete", "veintiocho", "veintinueve",
]
_DECENAS = {
    30: "treinta", 40: "cuarenta", 50: "cincuenta", 60: "sesenta",
    70: "setenta", 80: "ochenta", 90: "noventa",
}
_CENTENAS = {
    100: "ciento", 200: "doscientos", 300: "trescientos", 400: "cuatrocientos",
    500: "quinientos", 600: "seiscientos", 700: "setecientos",
    800: "ochocientos", 900: "novecientos",
}


def _apocope(texto: str) -> str:
    """'veintiuno' -> 'veintiún', 'uno' -> 'un' (delante de mil/millón)."""
    if texto.endswith("veintiuno"):
        return texto[: -len("veintiuno")] + "veintiún"
    if texto == "uno":
        return "un"
    if texto.endswith(" uno"):
        return texto[:-4] + " un"
    return texto


def _hasta_999(n: int) -> str:
    if n < 30:
        return _UNIDADES[n]
    if n < 100:
        decena, unidad = divmod(n, 10)
        base = _DECENAS[decena * 10]
        return f"{base} y {_UNIDADES[unidad]}" if unidad else base
    centena, resto = divmod(n, 100)
    if n == 100:
        return "cien"
    base = _CENTENAS[centena * 100]
    return f"{base} {_hasta_999(resto)}" if resto else base


def _hasta_999999(n: int) -> str:
    miles, resto = divmod(n, 1000)
    if miles == 0:
        return _hasta_999(resto)
    if miles == 1:
        base = "mil"
    else:
        base = f"{_apocope(_hasta_999(miles))} mil"
    return f"{base} {_hasta_999(resto)}" if resto else base


def numero_a_letras(n: int) -> str:
    """Escribe un entero no negativo en letras (hasta billones)."""
    n = int(n)
    if n < 0:
        return f"menos {numero_a_letras(-n)}"
    if n < 1000:
        return _hasta_999(n)
    if n < 1_000_000:
        return _hasta_999999(n)
    if n < 1_000_000_000_000:
        millones, resto = divmod(n, 1_000_000)
        if millones == 1:
            base = "un millón"
        else:
            base = f"{_apocope(_hasta_999999(millones))} millones"
        return f"{base} {_hasta_999999(resto)}" if resto else base
    billones, resto = divmod(n, 1_000_000_000_000)
    if billones == 1:
        base = "un billón"
    else:
        base = f"{_apocope(_hasta_999999(billones))} billones"
    return f"{base} {numero_a_letras(resto)}" if resto else base


_NOMBRES_MONEDA = {
    "$": ("peso", "pesos"),
    "cup": ("peso", "pesos"),
    "peso": ("peso", "pesos"),
    "usd": ("dólar", "dólares"),
    "dolar": ("dólar", "dólares"),
    "dólar": ("dólar", "dólares"),
    "eur": ("euro", "euros"),
    "€": ("euro", "euros"),
    "mlc": ("MLC", "MLC"),
    "usdt": ("USDT", "USDT"),
    "btc": ("bitcóin", "bitcoines"),
}


def nombre_moneda(currency: str) -> tuple[str, str]:
    clave = str(currency or "$").strip().lower()
    return _NOMBRES_MONEDA.get(clave, (clave.upper() or "unidad", (clave.upper() or "unidad") + "s"))


def monto_en_letras(cents: Any, currency: str = "$") -> str:
    """Devuelve el monto en letras, p. ej. ``doce pesos con cincuenta centavos``."""
    total = int(round(float(cents)))
    entero, decimales = divmod(abs(total), 100)
    sing, plur = nombre_moneda(currency)
    texto = f"{_apocope(numero_a_letras(entero))} {sing if entero == 1 else plur}"
    if decimales:
        texto += f" con {_apocope(numero_a_letras(decimales))} {'centavo' if decimales == 1 else 'centavos'}"
    if total < 0:
        texto = "menos " + texto
    return texto


def redondear(valor: float, dec: int = 2) -> float:
    factor = 10 ** int(dec)
    return math.floor(float(valor) * factor + 0.5) / factor


def clamp(valor: float, minimo: float, maximo: float) -> float:
    return max(minimo, min(maximo, valor))
