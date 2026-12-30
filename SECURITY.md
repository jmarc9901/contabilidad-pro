# Seguridad

## Alcance

**Contabilidad Pro** es una aplicación de escritorio **100 % offline**: no tiene servidores, cuentas en la nube, telemetría ni conexiones de red. Los datos contables viven únicamente en el equipo del usuario (`%LOCALAPPDATA%\ContabilidadPro`).

Esto reduce mucho la superficie de ataque, pero siguen siendo importantes:

- La integridad de los respaldos portables `.zip` y su cifrado AES-256 opcional.
- La validación de entradas en importadores CSV y en la base de datos SQLite.
- La cadena de suministro: dependencias de Python, GitHub Actions y los ejecutables publicados en *Releases*.

## Versiones soportadas

| Versión | Soporte de seguridad |
|---|---|
| 2.1.x | Sí |
| 2.0.x y anteriores | No (actualice a la última versión) |

## Cómo informar de una vulnerabilidad

Si encuentra un problema de seguridad, **no abra un issue público con detalles explotables**.

1. Use **Security → Report a vulnerability** (Private vulnerability reporting) en este repositorio de GitHub; o
2. Si esa opción no está disponible, abra un issue indicando solo que necesita contactar en privado con el mantenedor.

Incluya, si puede:

- Versión de Contabilidad Pro y de Python.
- Pasos para reproducir el problema.
- Impacto esperado (p. ej. lectura de archivos fuera de la carpeta de datos, ejecución de código al importar un CSV, contraseña AES débil).

## Compromisos

- Acusar recibo en un plazo razonable (orientativo: 7 días).
- Publicar una corrección y una nueva versión con notas en `CHANGELOG.md`.
- Dar crédito a quien informe, salvo que prefiera permanecer en el anonimato.

## Buenas prácticas para usuarios

- Descargue los ejecutables solo desde la sección **Releases** oficial de este repositorio.
- Use contraseñas largas y únicas para los respaldos portables cifrados.
- Guarde copias de seguridad en un lugar distinto al equipo donde trabaja.
- No comparta su carpeta de datos ni sus respaldos sin cifrar.
