"""Configuración persistente en AppData."""

from __future__ import annotations

import json
from copy import deepcopy
from typing import Any

from .paths import config_path, migrate_legacy_data

DEFAULT_CONFIG: dict[str, Any] = {
    "theme": "light",
    "primary_color": "#4F46E5",
    "success_color": "#059669",
    "danger_color": "#DC2626",
    "warning_color": "#D97706",
    "company_name": "Mi Negocio",
    "company_address": "",
    "company_phone": "",
    "company_email": "",
    "company_tax_id": "",
    "company_logo": "",
    "receipt_footer": "Documento interno generado con Contabilidad Pro",
    "currency": "$",
    "decimal_places": 2,
    "date_format": "%Y-%m-%d",
    "auto_backup": True,
    "backup_keep": 10,
    "language": "es",
    "alert_days": 7,
    "recibo_next": 1,
    "tax_rate": 0.0,
    "tax_base": "ingresos",
    "window_geometry": "",
    "show_tips": True,
    "moneda_base": "CUP",
    "tipos_cambio": {"CUP": 1.0, "USD": 1.0, "MLC": 1.0, "EUR": 1.0, "USDT": 1.0, "BTC": 1.0},
}


def load_config() -> dict[str, Any]:
    migrate_legacy_data()
    path = config_path()
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return {**DEFAULT_CONFIG, **data}
        except (OSError, json.JSONDecodeError):
            pass
    cfg = deepcopy(DEFAULT_CONFIG)
    save_config(cfg)
    return cfg


def save_config(config: dict[str, Any]) -> None:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
