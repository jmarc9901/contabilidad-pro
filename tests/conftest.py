"""Fixture global: aísla los datos del usuario en una carpeta temporal."""
import os
import sys
import tempfile
from pathlib import Path

import pytest

# Desviar los datos a una carpeta temporal ANTES de importar la app.
_TMP = tempfile.mkdtemp(prefix="contabilidad_pro_test_")
_APP = Path(_TMP) / "ContabilidadPro"
os.environ["LOCALAPPDATA"] = _TMP

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session", autouse=True)
def _init_db_session():
    from contabilidad_pro import db

    db.init_db()
    yield


@pytest.fixture(autouse=True)
def _clean_db():
    """Limpia las tablas entre pruebas para aislarlas."""
    from contabilidad_pro import db

    with db.get_conn() as conn:
        for t in (
            "factura_items",
            "facturas",
            "inventario_movimientos",
            "productos",
            "nomina_pagos",
            "empleados",
            "recibos",
            "ingresos",
            "egresos",
            "cuentas_por_cobrar",
            "cuentas_por_pagar",
            "periodos_cerrados",
            "contactos",
            "activos",
            "activos_historial",
            "presupuestos",
            "recurrentes",
            "auditoria",
        ):
            conn.execute(f"DELETE FROM {t}")
    yield