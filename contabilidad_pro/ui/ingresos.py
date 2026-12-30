"""Pantalla de ingresos."""

from __future__ import annotations

from .movimientos import MovimientosView


class IngresosView(MovimientosView):
    tipo = "ingreso"
