## Resumen

<!-- Describa brevemente qué cambia y por qué. -->

## Tipo de cambio

- [ ] Corrección de error
- [ ] Nueva funcionalidad
- [ ] Documentación
- [ ] Pruebas / CI / mantenimiento

## Lista de verificación

- [ ] `python -X utf8 -m pytest -q` pasa en local (162 pruebas o más).
- [ ] `python -X utf8 -m compileall -q contabilidad_pro` e `import contabilidad_pro.ui.app` funcionan.
- [ ] Si cambia la base de datos, `db.SCHEMA_VERSION` sube y la migración conserva los datos existentes.
- [ ] La app sigue siendo **100 % offline**, en español y sin dependencias obligatorias nuevas (las opcionales se degradan con mensaje claro).
- [ ] Actualicé `CHANGELOG.md` y la documentación si el cambio es visible para el usuario.

## Notas para quien revisa

<!-- Cualquier detalle sobre migraciones, compatibilidad o pruebas manuales. -->
