# Contribuir a Contabilidad Pro

¡Gracias por su interés! Este proyecto es pequeño y artesanal: se agradecen los informes de errores claros, las mejoras de documentación y las propuestas bien explicadas.

## Principios del proyecto

1. **100 % offline**: nada de servidores, cuentas en la nube, telemetría ni descarga de datos. La calculadora usa tasas que escribe el usuario.
2. **En español**: interfaz, documentación, mensajes de error y nombres de funciones de dominio.
3. **Sin dependencias obligatorias nuevas**: Tkinter y SQLite vienen con Python. Los PDF (`reportlab`), el cifrado AES (`pyzipper`) y el logo (`Pillow`) son opcionales y la app debe seguir funcionando (con avisos claros) si faltan.
4. **Datos a salvo**: cualquier cambio de esquema sube `SCHEMA_VERSION` y migra las bases anteriores sin borrar información. Los montos se guardan en centavos enteros.
5. **Cambios pequeños y enfocados**: un pull request por tema, con pruebas.

## Entorno de desarrollo

```bat
git clone https://github.com/jmarc9901/contabilidad-pro.git
cd contabilidad-pro
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
python main.py
```

## Antes de enviar un pull request

```bat
python -X utf8 -m pytest -q
python -X utf8 -m compileall -q contabilidad_pro
python -X utf8 -c "import contabilidad_pro.ui.app"
```

- Añada pruebas para la lógica nueva (los módulos de dominio no necesitan Tkinter).
- Si toca la interfaz, pruebe a mano la vista afectada y compruebe que los diálogos no recortan botones.
- Actualice `CHANGELOG.md` y, si procede, `README.md`, `docs/MANUAL.md`, `README_USUARIO.md` y la ayuda `F1` (`ui/ayuda.py`).
- Abra el pull request contra `main` siguiendo la plantilla. La rama `main` está protegida: exige pasar CI (`Pruebas (Windows · Python 3.12)` y `Pruebas (Windows · Python 3.13)`), resolver las conversaciones y no permite *force push* ni borrado.

## Estilo

- Español en comentarios, docstrings, mensajes y UI.
- Python 3.10+ con `from __future__ import annotations`.
- SQL siempre parametrizado; nunca concatene entradas del usuario.
- Respete los patrones existentes de `models.py` (validación + auditoría) y de `ui/widgets.py` (temas, `RoundedPanel`, `ScrollableFrame`).

## Seguridad

No abra issues públicos con detalles explotables: siga [SECURITY.md](SECURITY.md).

## Licencia

Al contribuir, acepta que su aporte se publique bajo la licencia MIT del proyecto.
