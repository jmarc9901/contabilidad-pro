"""Conversor de monedas offline con tasas configurables por el usuario.

Las tasas se guardan en la configuración del espacio contable
(``tipos_cambio``) como **unidades de la moneda base por 1 unidad de cada
moneda**; por defecto la moneda base es el peso cubano (CUP), de modo que
1 USD = 400 significa que el usuario definió 400 CUP por dólar.

No hay conexión a internet: la app nunca descarga cotizaciones. El usuario
actualiza las tasas a mano según su realidad (banco, CADECA, mercado informal,
etc.). Esto es intencional: 100 % offline y sin datos erróneos o inventados.
"""

from __future__ import annotations

from typing import Any, Optional

from .numeros import formatear_moneda, parse_numero

MONEDAS: dict[str, dict[str, str]] = {
    "CUP": {"nombre": "Peso cubano", "simbolo": "$", "bandera": "🇨🇺"},
    "USD": {"nombre": "Dólar estadounidense", "simbolo": "USD", "bandera": "🇺🇸"},
    "MLC": {"nombre": "Moneda libremente convertible", "simbolo": "MLC", "bandera": "🇨🇺"},
    "EUR": {"nombre": "Euro", "simbolo": "€", "bandera": "🇪🇺"},
    "USDT": {"nombre": "Tether (USDT)", "simbolo": "USDT", "bandera": "🪙"},
    "BTC": {"nombre": "Bitcoin", "simbolo": "BTC", "bandera": "₿"},
}

MONEDA_BASE = "CUP"

# Todas equivalen a 1 por defecto: el usuario debe ajustar sus tasas.
TASAS_DEFECTO: dict[str, float] = {codigo: 1.0 for codigo in MONEDAS}


def nombre_moneda(codigo: str) -> str:
    return MONEDAS.get((codigo or "").upper(), {}).get("nombre", codigo)


def simbolo_moneda(codigo: str) -> str:
    return MONEDAS.get((codigo or "").upper(), {}).get("simbolo", codigo)


def cargar_tasas(config: Optional[dict[str, Any]] = None) -> dict[str, float]:
    """Devuelve las tasas completas (siempre incluye todas las monedas)."""
    if config is None:
        from .config import load_config

        config = load_config()
    guardadas = config.get("tipos_cambio") or {}
    tasas = dict(TASAS_DEFECTO)
    if isinstance(guardadas, dict):
        for codigo in MONEDAS:
            try:
                valor = float(guardadas.get(codigo, tasas[codigo]))
                if valor > 0:
                    tasas[codigo] = valor
            except (TypeError, ValueError):
                pass
    return tasas


def guardar_tasas(tasas: dict[str, Any], config: Optional[dict[str, Any]] = None) -> dict[str, float]:
    """Valida y guarda las tasas en la configuración del espacio activo."""
    from .config import load_config, save_config

    if config is None:
        config = load_config()
    limpias: dict[str, float] = {}
    for codigo in MONEDAS:
        try:
            valor = parse_numero(tasas.get(codigo, 1.0))
        except (ValueError, TypeError):
            valor = 1.0
        if valor <= 0:
            raise ValueError(f"La tasa de {codigo} debe ser mayor a cero")
        limpias[codigo] = round(valor, 6)
    config["tipos_cambio"] = limpias
    if "moneda_base" not in config:
        config["moneda_base"] = MONEDA_BASE
    save_config(config)
    return limpias


def convertir(monto: Any, origen: str, destino: str, tasas: Optional[dict[str, float]] = None) -> float:
    """Convierte ``monto`` de ``origen`` a ``destino`` usando tasas en CUP."""
    valor = parse_numero(monto) if isinstance(monto, str) else float(monto)
    if tasas is None:
        tasas = cargar_tasas()
    origen = (origen or "").upper()
    destino = (destino or "").upper()
    if origen not in MONEDAS or destino not in MONEDAS:
        raise ValueError("Moneda no soportada")
    t_origen = float(tasas.get(origen, 1.0)) or 1.0
    t_destino = float(tasas.get(destino, 1.0)) or 1.0
    if origen == destino:
        return valor
    # ``t`` = unidades de la moneda base (CUP) por 1 unidad de la moneda.
    return valor * t_origen / t_destino


def tasa_cruzada(origen: str, destino: str, tasas: Optional[dict[str, float]] = None) -> float:
    """Cuántas unidades de ``destino`` equivalen a 1 de ``origen``."""
    return convertir(1.0, origen, destino, tasas)


def formatear(monto: float, codigo: str, decimales: int = 2) -> str:
    return formatear_moneda(monto, simbolo_moneda(codigo), decimales)
