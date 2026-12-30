#!/usr/bin/env python3
"""Punto de entrada — Contabilidad Pro."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

# Permitir ejecución directa sin instalar el paquete
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from contabilidad_pro.ui.app import ContabilidadApp  # noqa: E402


def main() -> None:
    root = tk.Tk()
    ContabilidadApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
