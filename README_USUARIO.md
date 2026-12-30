# Contabilidad Pro 2.1 — Contabilidad simple para todos

Software de contabilidad sencilla, en **un solo PC con Windows** y **sin internet**.
Sirve para **negocios, casa, finanzas personales, inversiones y cripto**.
Cada tipo tiene su propio **espacio contable** con categorías y pantallas pensadas para ese uso.

Para el manual completo vea `docs\MANUAL.md`. Dentro de la app, pulse `F1` para la guía rápida.

## Primer uso

1. Al abrir por primera vez, elija **qué quiere controlar**: Negocio, Personal, Hogar, Inversiones o Cripto.
2. Escriba un nombre para su espacio (por ejemplo: «Mis finanzas» o «Ferretería»).
3. Elija moneda y decimales. Si quiere ver la app con datos antes de empezar, marque **Cargar datos de ejemplo**.
4. Pulse **Empezar**. La aplicación crea las categorías y pantallas adecuadas.

Si ya usaba la versión anterior, sus datos se conservan como el espacio **Mi Negocio**.

## Lo más útil: anotar en segundos

Pulse **+ Nuevo movimiento** (o `Ctrl+N`) y escriba como habla:

- «Almuerzo 12,50 ayer» → gasto en Comida, 12,50, fecha de ayer.
- «Venta 150 efectivo» → ingreso en Ventas, 150,00, hoy.
- «Cobro factura 200 a María» → ingreso de 200,00 vinculado al contacto María.
- «Pago luz 850 el 5» → gasto en Servicios el día 5 del mes actual.
- «Sueldo 15000 hoy» → ingreso en Sueldo, 15.000,00, hoy.

La vista previa se actualiza mientras escribe. Puede corregir cualquier campo antes de pulsar **Guardar movimiento**.

Montos: `12,50`, `1.250,00`, `1,250.00`, `$150`. Fechas: `hoy`, `ayer`, `12/05`, `12 de mayo`, `el 5`.

## Sus espacios contables

- En la barra lateral verá el **espacio actual**. Pulse **Cambiar o crear espacio** para crear, usar, duplicar, renombrar o eliminar espacios.
- El espacio principal no se puede eliminar y siempre debe existir al menos uno.
- Cada espacio guarda sus propios movimientos, configuración y categorías por separado.
- **Negocio** muestra Dashboard, Ingresos, Egresos, Facturación, Inventario, Nómina, Por Cobrar, Por Pagar, Presupuestos, Recurrentes, Contactos, Recibos, Reportes y Configuración. Si la ventana es baja, desplace la barra lateral con la rueda del ratón.
- **Personal** y **Hogar** muestran Resumen, Ingresos, Gastos, Presupuestos, Recurrentes, Reportes y Configuración.
- **Inversiones** y **Cripto** añaden **Cartera**: cuánto tiene, cuánto puso y cuánto ganó.

## Cómo leer los números (sin tecnicismos)

En el **Dashboard / Resumen** cada tarjeta tiene una explicación corta:

- **Ingresos del mes**: todo el dinero que entró.
- **Gastos / Egresos del mes**: todo el dinero que salió.
- **Ahorro o Utilidad neta**: lo que le quedó (ingresos menos egresos).
- **Por cobrar** (negocio): dinero que todavía le deben.
- **Valor de tu cartera** (inversiones / cripto): lo que valen hoy sus activos.

Además verá **consejos prácticos** («Lo que conviene saber hoy»): cobros vencidos, presupuestos cerca del límite, si gastó más que el mes pasado, su mayor categoría de gasto, etc. Cada consejo tiene un botón para ir directo a la pantalla relacionada.

## Facturación, inventario y nómina (negocio)

- **Facturación**: pulse **+ Nueva factura**, elija o escriba el cliente y agregue ítems (productos del inventario o servicios libres). El impuesto es opcional. Al pulsar **Emitir factura** se asigna un número (`F-0001`, `F-0002`…), los productos descuentan stock y puede abrir el PDF con **Abrir PDF**. **Marcar pagada** crea el ingreso en «Ventas»; **Anular** lo elimina y devuelve el stock al inventario.
- **Inventario**: registre productos con costo, precio de venta y stock mínimo. Use **Entrada**, **Salida** y **Ajuste** para mover existencias (las salidas no pueden dejar el stock en negativo). El filtro **Solo bajo stock** le avisa de lo que debe reponer.
- **Nómina**: registre empleados con su salario y anote los pagos con **Registrar pago**; cada pago crea automáticamente un egreso en la categoría «Nómina». Si elimina el pago, también se elimina su egreso.
- **Otra moneda en un movimiento**: edite o cree el ingreso/egreso desde su lista, elija la moneda (USD, EUR…), escriba el monto en esa moneda y la tasa de cambio. El listado muestra el monto convertido y el original.

## Presupuestos y recurrentes

- **Presupuestos** (`Ctrl+P`): fije un límite mensual por categoría. La barra cambia de color al acercarse (ámbar, desde el 80 %) o superar (rojo) el límite. La app puede **sugerir** límites según sus últimos 3 meses y **copiar** los del mes anterior.
- **Recurrentes** (`Ctrl+R`): alquiler, sueldo, internet… Se registran solos al abrir la app cuando vencen. Puede activarlos, pausarlos, editarlos, procesarlos ahora o eliminarlos.

## Cartera (inversiones y cripto)

Registre cada activo con nombre, tipo (cripto, acción, fondo, inmueble, otro), cantidad (acepta decimales, ej. `0,005 BTC`), precio de compra y precio actual.

- **Valor actual** = cantidad × precio actual.
- **Invertido** = cantidad × precio de compra.
- **Ganancia / Pérdida** = valor actual menos invertido (en dinero y en %).
- **Historial**: guarde nuevos precios para ver la evolución del activo.

## Uso diario

- **Nuevo** (arriba a la derecha) o `Ctrl+N`: registra un ingreso o un gasto en segundos.
- **Ingresos** / **Gastos**: anote lo que entra y lo que sale, con categoría y fecha. Busque, edite, elimine o exporte a CSV.
- **Negocio**: use **Por Cobrar** / **Por Pagar** para créditos; al cobrar o pagar puede generar un recibo con monto en letras. En **Recibos** puede abrir el PDF (requiere `reportlab`; sin él el recibo se guarda igual).
- **Reportes** (`Ctrl+T`): resultados por período, evolución mensual, flujo de caja, categorías, antigüedad de deudas, estimación orientativa de impuestos, cierre de mes y exportación a CSV/PDF.
- **Importar CSV**: cargue extractos del banco o de Excel; la app detecta el formato, sugiere las columnas, evita duplicados y le dice qué filas fallaron.
- **Calculadora de monedas** (barra lateral): convierta entre CUP, USD, MLC, EUR, USDT y BTC con las tasas que usted mismo escriba. Funciona sin internet.
- **Paleta de comandos** (`Ctrl+K`): busque y vaya a cualquier sección, o encuentre movimientos, contactos, cuentas, activos, recibos, facturas, productos y empleados.
- Los montos se guardan en centavos enteros para evitar errores de redondeo. Puede escribir `12,50` o `12.50`.
- Un **mes cerrado** (desde Reportes) no permite crear ni editar movimientos con fecha en ese mes; reábralo cuando lo necesite.

## Dónde están sus datos

Todo se guarda en:

`C:\Users\<su_usuario>\AppData\Local\ContabilidadPro\`

- `perfiles.json` — lista de espacios y cuál está en uso
- `contabilidad.db` — base de datos del espacio principal
- `contabilidad_<espacio>.db` — base de datos de otros espacios
- `config.json` / `config_<espacio>.json` — preferencias de cada espacio
- `backups\` — respaldos (`backup_<fecha>.db` y `config_<fecha>.json`)
- `recibos\` — PDF de recibos generados
- `facturas\` — PDF de facturas generados
- `exportaciones\` — CSV y plantillas
- `logs\` — registro de errores

En **Configuración → Abrir carpeta de datos** puede verla al instante.

**Importante:** desinstalar el programa **no borra** esta carpeta. Copie esa carpeta a otro PC si cambia de equipo, o use un respaldo portable.

## Backup

- Automático al cerrar la app (si está activado en Configuración). Respalda el espacio activo y conserva las últimas copias (10 por defecto).
- Manual: `Ctrl+B` o **Configuración → Crear copia ahora**.
- Restaurar: **Configuración → Respaldos → Restaurar** (antes se guarda una copia de seguridad automática).
- **Verificar**: comprueba la integridad de una copia.
- **Exportar respaldo portable…**: guarda el espacio activo en un único `.zip`, con contraseña opcional (AES-256 si está instalado `pyzipper`), para USB u otra carpeta.
- **Importar respaldo portable…**: recupera ese `.zip` (verifica integridad y crea antes un respaldo de seguridad).

## Configuración

- **Empresa**: nombre, dirección, teléfono, email, identificación fiscal, logo para PDF, pie de página de recibos.
- **Preferencias**: moneda, decimales, días de aviso antes de vencer, respaldos a conservar, tasa de impuestos estimada (orientativa) y copia automática al cerrar.
- **Apariencia**: tema claro/oscuro, color de acento y consejos.
- **Categorías**: cree, renombre, cambie el color o elimine categorías de ingresos y gastos.
- **Respaldos**, **Datos** (importar/exportar CSV, plantillas, datos de ejemplo, abrir carpeta) y **Ayuda** (guía, «Acerca de», registro de errores).

## Atajos

| Atajo | Acción |
|-------|--------|
| Ctrl+N | Nuevo movimiento (registro rápido) |
| Ctrl+K | Paleta de comandos y búsqueda global |
| Ctrl+F | Buscar en la pantalla actual |
| Ctrl+D | Resumen / Dashboard |
| Ctrl+I | Ingresos |
| Ctrl+E | Egresos / Gastos |
| Ctrl+P | Presupuestos |
| Ctrl+R | Recurrentes |
| Ctrl+T | Reportes |
| Ctrl+B | Crear copia de seguridad |
| F5 | Actualizar la vista actual |
| F1 | Guía rápida |
| Esc | Cerrar diálogos / paleta |

## Compilar desde código (desarrollador)

```bat
pip install -r requirements.txt
pip install -r requirements-dev.txt
python main.py
pyinstaller "Contabilidad Pro.spec"
```

Luego compile `installer\ContabilidadPro.iss` con Inno Setup 6+.

Dependencias opcionales: `reportlab` (PDF de recibos, facturas y reportes), `pyzipper` (cifrado AES-256 de respaldos portables), `Pillow` (logo). La app funciona sin ellas y avisa con un mensaje claro cuando se necesitan.

Desarrollado por **Juan Marcos Bravo Medina — JMarc**.

Licencia: MIT (vea `LICENSE`).
