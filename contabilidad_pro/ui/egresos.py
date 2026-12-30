"""Pantalla de egresos."""

from __future__ import annotations

from .movimientos import MovimientosView


class EgresosView(MovimientosView):
    tipo = "egreso"
