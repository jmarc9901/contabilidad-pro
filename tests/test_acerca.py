"""Pruebas de la ventana «Acerca de» y de los metadatos del desarrollador."""
import inspect
from pathlib import Path

from contabilidad_pro import DESARROLLADOR, __version__
from contabilidad_pro.ui import ayuda


def test_desarrollador_en_metadatos():
    assert DESARROLLADOR == "Juan Marcos Bravo Medina — JMarc"


def test_version_formato_semver():
    partes = __version__.split(".")
    assert len(partes) == 3
    assert all(p.isdigit() for p in partes)


def test_acerca_de_muestra_al_desarrollador():
    fuente = inspect.getsource(ayuda.abrir_acerca)
    assert "DESARROLLADOR" in fuente
    assert "Desarrollado por" in fuente
    assert "© 2026" in fuente


def test_instalador_y_app_comparten_version():
    iss = (Path(__file__).resolve().parent.parent / "installer" / "ContabilidadPro.iss").read_text(encoding="utf-8")
    assert f'#define MyAppVersion "{__version__}"' in iss
    assert f"VersionInfoVersion={__version__}.0" in iss
