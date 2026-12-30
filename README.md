# Contabilidad Pro 2.1

**Contabilidad simple, inteligente y 100 % offline para negocios, hogares, finanzas personales, inversiones y cripto.**

Aplicación de escritorio para Windows (Python + Tkinter + SQLite) pensada para personas que no saben de contabilidad: se escribe lo que pasó con palabras normales y la app se encarga del resto. Sin cuentas en la nube, sin suscripciones, sin internet y sin enviar datos a ningún servidor.

[![CI](https://github.com/jmarc9901/contabilidad-pro/actions/workflows/ci.yml/badge.svg)](https://github.com/jmarc9901/contabilidad-pro/actions/workflows/ci.yml)
[![Última versión](https://img.shields.io/github/v/release/jmarc9901/contabilidad-pro?label=release)](https://github.com/jmarc9901/contabilidad-pro/releases/latest)
[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB.svg)](https://www.python.org/)

> Versión actual: **2.1.1** · Idioma: **español** · Licencia: **MIT** · Desarrollado por **Juan Marcos Bravo Medina — JMarc**

---

## Índice

- [Novedades de la versión 2.1](#novedades-de-la-versión-21)
- [Novedades de la versión 2.0](#novedades-de-la-versión-20)
- [Facturación, inventario y nómina](#facturación-inventario-y-nómina)
- [Inicio rápido](#inicio-rápido)
- [Registro rápido con lenguaje natural](#registro-rápido-con-lenguaje-natural)
- [Secciones de la aplicación](#secciones-de-la-aplicación)
- [Espacios contables](#espacios-contables)
- [Presupuestos y recurrentes](#presupuestos-y-recurrentes)
- [Reportes](#reportes)
- [Importar desde CSV](#importar-desde-csv)
- [Calculadora de monedas](#calculadora-de-monedas)
- [Respaldos y privacidad](#respaldos-y-privacidad)
- [Atajos de teclado](#atajos-de-teclado)
- [Dónde se guardan los datos](#dónde-se-guardan-los-datos)
- [Instalación y uso](#instalación-y-uso)
- [Desarrollo y pruebas](#desarrollo-y-pruebas)
- [Compilar el ejecutable y el instalador](#compilar-el-ejecutable-y-el-instalador)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Documentación y hoja de ruta](#documentación-y-hoja-de-ruta)
- [Licencia](#licencia)

---

## Novedades de la versión 2.1

La versión 2.1 **resuelve los límites funcionales** de la versión 2.0 y completa la operación diaria de un negocio, manteniendo todo offline y conservando sus datos:

- **Facturación completa**: facturas numeradas (`F-0001`, `F-0002`…) con ítems libres o productos del inventario, impuesto configurable, vencimiento, notas, PDF con datos de la empresa y monto en letras.
  - Al emitir una factura con productos se **descuenta el inventario** (de forma atómica: si falta stock no se crea nada).
  - **Marcar pagada** crea automáticamente el ingreso en la categoría «Ventas»; **Anular** elimina ese ingreso y **restaura el stock**.
  - Búsqueda, filtro por estado, resumen (por cobrar, facturado del mes, vencidas) y exportación CSV.
- **Inventario**: productos con categoría, precio de costo, precio de venta, stock mínimo y notas; entradas, salidas y ajustes con historial y trazabilidad; aviso y filtro de productos con **bajo stock**; valorización a costo y a venta; exportación CSV.
- **Nómina**: empleados con cargo, salario, estado activo/inactivo y notas; pagos que **crean su egreso vinculado** en la categoría «Nómina» (si elimina el pago, se elimina el egreso); resumen mensual y exportación CSV de empleados y pagos.
- **Multi-moneda por movimiento**: registre o edite ingresos y egresos en USD, EUR, MLC, USDT… con su tasa de cambio; la app guarda el monto convertido a la moneda del espacio (todos los reportes y totales siguen siendo comparables) y muestra también el monto original en el listado.
- **Barra lateral desplazable** para los espacios de negocio, que ahora tienen catorce secciones.
- **Búsqueda global (`Ctrl+K`)** ampliada a facturas, productos y empleados.
- **Datos de ejemplo** enriquecidos con productos, facturas y empleados para conocer las nuevas secciones al instante.
- **Más pruebas**: de 119 a 162 pruebas automáticas, incluidas pruebas reales de PDF de facturas y de respaldo cifrado AES-256 cuando las dependencias opcionales están instaladas.

Vea el detalle completo en [CHANGELOG.md](CHANGELOG.md).

---

## Facturación, inventario y nómina

Estas tres secciones aparecen en los espacios de tipo **Negocio / Empresa** y trabajan integradas entre sí y con la contabilidad:

| Módulo | Qué hace | Integración |
|---|---|---|
| **Facturación** | Emite facturas con varios ítems (productos o servicios), impuesto, vencimiento y notas; genera su PDF. | Al emitir descuenta stock; al marcar pagada crea el ingreso en «Ventas»; al anular elimina el ingreso y restaura el stock. |
| **Inventario** | Productos con costo, precio de venta, stock mínimo; entradas, salidas y ajustes con historial. | Las facturas descuentan stock y las anulaciones lo devuelven. Avisa de productos con bajo stock. |
| **Nómina** | Empleados con salario mensual; pagos con concepto, monto, fecha y notas. | Cada pago crea un egreso en la categoría «Nómina» y queda vinculado; los reportes y presupuestos lo incluyen automáticamente. |

Consejos de uso:

- En **Inventario**, el stock inicial se registra como una entrada «Stock inicial»; después el stock solo cambia con entradas, salidas, ajustes o facturas.
- En **Facturación**, puede agregar ítems libres (servicios) o elegir un producto: se rellenan descripción y precio de venta, y la cantidad debe ser entera. Si no quiere tocar el inventario, desmarque «Descontar del inventario los productos facturados».
- Una factura pagada no se elimina directamente: primero se anula (lo que revierte el ingreso y el stock) y luego puede eliminarse.
- En **Nómina**, si un empleado tiene pagos registrados no se elimina: edítelo y márquelo como inactivo.
- Los archivos exportados (CSV) y las facturas PDF se guardan en la carpeta de datos del espacio (`exportaciones/` y `facturas/`).

### Movimientos en otra moneda

En **Ingresos** o **Egresos**, cree o edite un movimiento desde su lista y elija la moneda (USD, EUR, MLC, USDT…). Escriba el monto **en esa moneda** y la tasa de cambio (unidades de la moneda del espacio por 1 unidad de la divisa; la app propone la tasa guardada en la calculadora de monedas). El movimiento se guarda convertido a la moneda del espacio y el listado muestra ambos montos: `$40.000,00 (USD 100,00)`. El registro rápido (`Ctrl+N`) sigue usando la moneda del espacio.

---

## Novedades de la versión 2.0

La versión 2.0 se centra en **hacerle la vida más fácil al usuario**:

- **Registro rápido en lenguaje natural**: escriba «Almuerzo 12,50 ayer» o «Cobro factura 200 a María» y la app deduce tipo, monto, fecha, categoría y contacto.
- **Autocategorización en español** con diccionarios por tipo de espacio (negocio, personal, hogar, inversiones, cripto).
- **Paleta de comandos y búsqueda global (`Ctrl+K`)**: navegue y busque en movimientos, contactos, cuentas, cartera y recibos desde un solo lugar.
- **Dashboard más útil**: comparación con el mes anterior, gráficos, consejos priorizados en lenguaje sencillo («insights»), presupuestos del mes y actividad reciente.
- **Presupuestos mensuales por categoría** con barras de avance, sugerencias basadas en el histórico y copia de un mes a otro.
- **Movimientos recurrentes**: alquiler, sueldo, internet… se registran solos al abrir la app cuando vencen.
- **Reportes completos**: evolución mensual, flujo de caja, desglose por categoría, antigüedad de saldos, comparativo mensual, cierre/reapertura de meses y estimación orientativa de impuestos; exportación a CSV y PDF.
- **Importador CSV inteligente**: detecta codificación, delimitador y encabezados, sugiere el mapeo de columnas, evita duplicados y reporta errores fila por fila.
- **Calculadora de monedas offline** (CUP, USD, MLC, EUR, USDT, BTC) con tasas configurables por el usuario.
- **Respaldos más seguros**: copia con la API de SQLite, verificación de integridad, retención configurable, respaldo portable `.zip` con contraseña AES-256 (opcional) y copia de seguridad previa antes de restaurar o importar.
- **Recibos con monto en letras** y datos de la empresa; exportación a PDF.
- **Gestión de categorías** (crear, renombrar y eliminar reasignando movimientos) y **datos de ejemplo** para probar sin riesgo.
- **Espacios contables** mejorados: crear, usar, duplicar, renombrar y eliminar (con protección del espacio principal).
- **Onboarding amigable**, guía rápida (`F1`), «Acerca de», registro de auditoría y de errores (logs).
- **Rendimiento**: modo WAL en SQLite, índices y consultas optimizadas.

Vea el detalle completo en [CHANGELOG.md](CHANGELOG.md).

---

## Inicio rápido

1. Ejecute `Contabilidad Pro.exe` (instalado) o `python main.py` (desde el código).
2. Si es su primer uso, elija **qué quiere controlar** (Negocio, Personal, Hogar, Inversiones o Cripto), escriba un nombre para su espacio y pulse **Empezar**.
   - Si quiere ver la app con datos antes de empezar, marque **Cargar datos de ejemplo** (se guardan como movimientos normales: puede eliminarlos uno por uno o eliminar el espacio; para probar sin ensuciar su contabilidad real, use un espacio aparte).
3. Pulse **+ Nuevo movimiento** (o `Ctrl+N`) y escriba lo que pasó. Revise la vista previa y guarde.
4. En el **Dashboard** verá cuánto entró, cuánto salió y cuánto le quedó este mes.

Si ya usaba la versión anterior, sus datos se conservan en el espacio **Mi Negocio** (no se migra ni se borra nada).

---

## Registro rápido con lenguaje natural

El botón **+ Nuevo movimiento** (`Ctrl+N`) abre el registro rápido. Escriba como habla y la vista previa se actualiza al instante:

| Usted escribe | La app entiende |
|---|---|
| `Almuerzo 12,50 ayer` | Gasto · Comida · 12,50 · fecha de ayer |
| `Gasolina 40 ayer` | Gasto · Transporte · 40,00 · ayer |
| `Venta 150 efectivo` | Ingreso · Ventas · 150,00 · hoy |
| `Sueldo 15000 hoy` | Ingreso · Sueldo · 15.000,00 · hoy |
| `Cobro factura 200 a María` | Ingreso · 200,00 · contacto María |
| `Pago luz 850 el 5` | Gasto · Servicios · 850,00 · día 5 del mes actual |
| `Taxi 5` | Gasto · Transporte · 5,00 · hoy |

- **Montos**: acepta `12,50`, `1.250,00`, `1,250.00`, `$150`, `150 CUP`, etc.
- **Fechas**: `hoy`, `ayer`, `anteayer`, `12/05`, `12 de mayo`, `el 5`, `hace 3 días`.
- **Tipo**: palabras como «gasté», «pagué», «compré» indican gasto; «cobré», «vendí», «me pagaron», «ingreso» indican ingreso.
- **Categoría y contacto**: se sugieren automáticamente; siempre puede cambiarlos antes de guardar.
- Si la frase es ambigua, la app muestra su mejor interpretación y usted decide.

> La «inteligencia» son reglas y diccionarios en español. No hay inteligencia artificial en la nube, no requiere internet y responde al instante.

---

## Secciones de la aplicación

Cada tipo de espacio muestra solo las secciones que necesita:

| Sección | Negocio | Personal / Hogar | Inversiones / Cripto |
|---|:---:|:---:|:---:|
| Dashboard / Resumen | ✔ | ✔ | ✔ |
| Ingresos | ✔ | ✔ | ✔ |
| Egresos / Gastos | ✔ | ✔ | ✔ |
| Facturación | ✔ | — | — |
| Inventario | ✔ | — | — |
| Nómina | ✔ | — | — |
| Por Cobrar / Por Pagar | ✔ | — | — |
| Contactos y Recibos | ✔ | — | — |
| Cartera (inversiones) | — | — | ✔ |
| Presupuestos | ✔ | ✔ | ✔ |
| Recurrentes | ✔ | ✔ | ✔ |
| Reportes | ✔ | ✔ | ✔ |
| Configuración | ✔ | ✔ | ✔ |

- **Dashboard**: tarjetas del mes (ingresos, egresos y ahorro/utilidad), comparación con el mes anterior, evolución, consejos prácticos, presupuestos del mes y actividad reciente. Puede moverse entre meses.
- **Ingresos / Egresos**: listado con búsqueda, filtros por fecha, edición, eliminación y exportación CSV. Los montos se guardan en centavos enteros para evitar errores de redondeo. Admiten moneda extranjera y tasa de cambio por movimiento.
- **Facturación** (Negocio): facturas numeradas con ítems, impuesto, PDF, cobro y anulación; integrada con ingresos e inventario.
- **Inventario** (Negocio): productos, stock, stock mínimo, entradas, salidas, ajustes e historial.
- **Nómina** (Negocio): empleados, pagos y su egreso contable vinculado.
- **Por Cobrar / Por Pagar** (Negocio): créditos a clientes y deudas con proveedores; al cobrar o pagar se genera un recibo. Avisos de vencimiento configurables.
- **Contactos** (Negocio): clientes y proveedores con su saldo pendiente.
- **Recibos** (Negocio): comprobantes numerados, con monto en letras, datos de la empresa y exportación a PDF.
- **Cartera** (Inversiones / Cripto): activos con cantidad (acepta decimales, p. ej. `0,005 BTC`), precio de compra, precio actual, valor actual, invertido y ganancia/pérdida en dinero y porcentaje. Historial de precios por activo.

---

## Espacios contables

Puede llevar varias contabilidades separadas en el mismo equipo (por ejemplo «Mi Negocio» y «Gastos de casa»).

- En la barra lateral, pulse **Cambiar o crear espacio**.
- Cada espacio tiene su propio tipo, base de datos, configuración, categorías y secciones.
- Puede **crear**, **usar**, **duplicar** (copia completa de datos y configuración), **renombrar** y **eliminar** espacios.
- El espacio principal no se puede eliminar y siempre debe existir al menos uno.

Tipos disponibles:

| Tipo | Pensado para |
|---|---|
| **Negocio / Empresa** | Ventas, gastos, clientes, cobros, pagos y recibos |
| **Personal** | Sueldo, gastos y cuánto le queda cada mes |
| **Hogar / Casa** | Gastos de la casa y aportes de cada persona |
| **Inversiones** | Acciones, fondos y bienes: cuánto puso y cuánto vale hoy |
| **Cripto** | Bitcoin, Ethereum y más: cantidades, precio y ganancia |

---

## Presupuestos y recurrentes

### Presupuestos (`Ctrl+P`)

- Fije un límite mensual por categoría de gasto (o de ingreso).
- La barra de avance cambia de color al acercarse o superar el límite.
- La app puede **sugerir** presupuestos a partir del promedio histórico de sus gastos.
- Copie los presupuestos de un mes a otro con un clic.
- Navegue entre meses para revisar el pasado o planear el siguiente.
- Si no define límites, el Dashboard se lo recordará sin molestarle.

### Recurrentes (`Ctrl+R`)

- Registre pagos o ingresos fijos: alquiler, sueldo, internet, suscripciones, aportes.
- Cada uno tiene monto, categoría, contacto, frecuencia y próxima fecha.
- Al abrir la aplicación se registran automáticamente los que ya vencieron y se muestra un aviso.
- Puede pausar, editar, procesar manualmente o eliminar un recurrente.

---

## Reportes

En **Reportes** (`Ctrl+T`):

- **Período**: use los presets (este mes, mes anterior, este año, últimos 12 meses, últimos 30 días, hoy) o fechas personalizadas.
- **Estado de resultados**: ingresos, egresos y resultado del período.
- **Desglose por categoría** y principales categorías.
- **Evolución mensual** y **flujo de caja** de los últimos meses.
- **Comparativo mensual** contra el mes anterior.
- **Antigüedad de saldos** pendientes por cobrar y por pagar.
- **Estimación orientativa de impuestos**: porcentaje configurable sobre ingresos o utilidad. Es solo una ayuda para apartar dinero; no sustituye a un contador.
- **Cierre de mes**: bloquee un mes para evitar cambios accidentales en sus movimientos; reábralo cuando lo necesite.
- **Exportar**: CSV de la tabla que está viendo o un PDF del reporte.

---

## Importar desde CSV

Pensado para extractos bancarios y hojas de cálculo (Excel, Google Sheets exportado a CSV).

1. Pulse **Importar CSV** (en la barra superior, en Configuración o desde la paleta `Ctrl+K`).
2. Elija el archivo y el tipo de movimiento (ingreso o egreso; si el archivo trae una columna «Tipo», puede usarla fila por fila).
3. La app detecta automáticamente codificación (UTF-8, Windows-1252, Latin-1), delimitador (coma, punto y coma, tabulador, barra vertical) y fila de encabezados.
4. Revise la vista previa y el mapeo sugerido de columnas: fecha, descripción, monto, categoría, notas, contacto y tipo.
5. Ajuste las opciones (crear contactos nuevos, evitar duplicados, usar la columna «Tipo» si existe, valores por defecto) e importe.
6. Al final verá cuántas filas se importaron y qué filas tuvieron problemas, sin abortar toda la importación por un error.

También puede descargar una **plantilla CSV** desde el importador.

---

## Calculadora de monedas

Herramienta offline para convertir entre **CUP, USD, MLC, EUR, USDT y BTC**.

- Usted define las tasas a mano según su realidad (banco, CADECA, mercado informal, etc.). La app **nunca** descarga cotizaciones ni inventa tasas.
- Las tasas se guardan por espacio contable como unidades de CUP por 1 unidad de cada moneda (moneda base: CUP; 1 USD = 400 significa 400 CUP por dólar).
- Convierta cualquier monto y vea la **tasa cruzada** entre dos monedas.
- La calculadora es una herramienta de consulta: los movimientos se registran en la moneda de su espacio (la configuración permite cambiar símbolo y decimales, pero no llevar saldos separados por moneda).

---

## Respaldos y privacidad

- **100 % offline**: todo vive en su equipo, en la carpeta de datos que se muestra en Configuración. Sin telemetría, sin cuentas, sin servidores.
- **Copia automática al cerrar** (activable en Configuración), con retención configurable (`Respaldos a conservar`, por defecto 10).
- **Copia manual**: `Ctrl+B` o **Configuración → Crear copia ahora**.
- Cada copia se verifica con la comprobación de integridad de SQLite.
- **Restaurar**: desde Configuración puede ver, verificar, restaurar o eliminar copias. Antes de restaurar se guarda automáticamente una copia previa de seguridad.
- **Respaldo portable `.zip`**: guarda el espacio activo (base de datos y configuración) en un único archivo con manifiesto y suma SHA-256, ideal para USB u otra carpeta.
  - Con contraseña opcional se cifra con **AES-256** (requiere el paquete opcional `pyzipper`; si no está instalado, la app lo indica con un mensaje claro).
  - **Restaurar portable**: verifica integridad, crea copia previa y sustituye el espacio activo.
- **Registro de auditoría**: las acciones importantes (crear, editar, eliminar, cobrar, respaldos, cierres…) quedan registradas y pueden exportarse.
- **Registro de errores (logs)**: en la carpeta `logs`; visible desde Configuración → Ayuda → Ver últimas líneas del registro.

---

## Atajos de teclado

| Atajo | Acción |
|---|---|
| `Ctrl+N` | Nuevo movimiento (registro rápido con lenguaje natural) |
| `Ctrl+K` | Paleta de comandos y búsqueda global |
| `Ctrl+F` | Ir al buscador de la pantalla actual |
| `Ctrl+D` | Dashboard / Resumen |
| `Ctrl+I` | Ingresos |
| `Ctrl+E` | Egresos / Gastos |
| `Ctrl+P` | Presupuestos |
| `Ctrl+R` | Recurrentes |
| `Ctrl+T` | Reportes |
| `Ctrl+B` | Crear copia de seguridad ahora |
| `F5` | Actualizar la vista actual |
| `F1` | Guía rápida |
| `Esc` | Cerrar diálogos y la paleta de comandos |

La **paleta de comandos (`Ctrl+K`)** permite además: ir a Contactos, Por Cobrar, Por Pagar, Cartera, Recibos, Configuración; importar CSV; abrir la calculadora de monedas; cargar datos de ejemplo; cambiar de espacio; abrir la ayuda o «Acerca de». También busca directamente en sus datos: al elegir un resultado abre la pantalla correspondiente con el registro seleccionado.

---

## Dónde se guardan los datos

Todo se guarda en:

```
C:\Users\<su_usuario>\AppData\Local\ContabilidadPro\
```

| Archivo / carpeta | Contenido |
|---|---|
| `perfiles.json` | Lista de espacios contables y cuál está activo |
| `contabilidad.db` | Base de datos del espacio principal |
| `contabilidad_<espacio>.db` | Base de datos de los demás espacios |
| `config.json` / `config_<espacio>.json` | Preferencias de cada espacio |
| `backups\` | Copias de seguridad (`backup_<fecha>.db` y `config_<fecha>.json`) |
| `recibos\` | Recibos PDF generados |
| `facturas\` | Facturas PDF generadas |
| `exportaciones\` | Archivos CSV exportados / plantillas |
| `logs\` | Registros de errores y actividad de la app |

En **Configuración → Abrir carpeta de datos** puede abrirla al instante.

**Importante:** desinstalar el programa **no borra** esta carpeta. Para cambiar de PC, copie la carpeta completa o use un respaldo portable.

---

## Instalación y uso

### Descargar la versión lista para usar

En [**Releases**](https://github.com/jmarc9901/contabilidad-pro/releases/latest) están los archivos de la última versión:

- **`ContabilidadPro_Setup_2.1.1.exe`** — instalador para Windows (crea accesos directos y desinstalador; no borra sus datos al desinstalar).
- **`Contabilidad.Pro.2.1.1.exe`** — ejecutable portable; no requiere instalar Python ni nada más (GitHub sustituye los espacios del nombre por puntos al publicar el archivo; dentro del ZIP se llama `Contabilidad Pro 2.1.1.exe`).
- **`ContabilidadPro_2.1.1_portable.zip`** — ejecutable portable junto con este README, la guía de usuario, el manual, el historial de cambios y la licencia.
- **`SHA256SUMS.txt`** — sumas SHA-256 para comprobar la integridad de las descargas (`certutil -hashfile <archivo> SHA256` en Windows).

Los ejecutables no están firmados con un certificado de código: Windows SmartScreen puede pedir confirmación la primera vez («Más información → Ejecutar de todas formas»). El código fuente es público y puede compilarlo usted mismo (vea «Compilar el ejecutable y el instalador»).

### Requisitos

- Windows 10 u 11 (la app también funciona en Linux/macOS con Python y Tk).
- Python 3.10 o superior si ejecuta desde el código. El instalador para Windows ya incluye todo.

### Dependencias

| Paquete | Obligatorio | Para qué |
|---|:---:|---|
| `reportlab` | Recomendado | Generar recibos, facturas y reportes en PDF |
| `pyzipper` | Opcional | Cifrado AES-256 de respaldos portables `.zip` |
| `Pillow` | Opcional | Mostrar el logo en PDF / iconos |

La aplicación funciona sin ellas: cuando una función necesita un paquete que falta (PDF o cifrado AES), muestra un mensaje claro y el resto sigue disponible. Python, Tkinter y SQLite vienen incluidos en la distribución estándar.

```bat
pip install -r requirements.txt
python main.py
```

En Windows también puede usar `iniciar.bat` (usa el entorno virtual `.venv` si existe y, si no, `python main.py`).

---

## Desarrollo y pruebas

```bat
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
python -m compileall -q contabilidad_pro
python -c "import contabilidad_pro.ui.app"
```

- `pytest` ejecuta la batería de pruebas (162 pruebas): números, fechas, modelos, reportes, presupuestos, recurrentes, perfiles, insights, importadores, demo, monedas, respaldos, validaciones, inventario, facturación, nómina, multi-moneda, PDF de facturas y respaldo cifrado AES-256.
- Las pruebas de PDF y AES se omiten automáticamente si faltan `reportlab` o `pyzipper`; con `requirements.txt` instalado se ejecutan de verdad (generan PDF y verifican el cifrado). `Pillow` sigue siendo opcional.
- El flujo de integración continua está en `.github/workflows/ci.yml` (Windows, `pytest` + `compileall`, Python 3.12 y 3.13).

---

## Compilar el ejecutable y el instalador

```bat
pip install -r requirements.txt -r requirements-dev.txt
pyinstaller "Contabilidad Pro.spec"
```

El ejecutable queda en `dist\Contabilidad Pro.exe`. Después compile `installer\ContabilidadPro.iss` con **Inno Setup 6+** para generar `installer_output\ContabilidadPro_Setup_2.1.1.exe`.

El instalador incluye el ejecutable, el logo, `README.md`, `README_USUARIO.md`, `LICENSE` y `docs\MANUAL.md`, y recuerda al desinstalar que los datos del usuario permanecen en `%LOCALAPPDATA%\ContabilidadPro`.

---

## Estructura del proyecto

```
Contabilidad Pro/
├── main.py                     # Punto de entrada
├── contabilidad_pro/
│   ├── __init__.py             # Versión
│   ├── paths.py                # Rutas de datos (AppData), espacios y migración
│   ├── config.py               # Configuración por espacio
│   ├── profiles.py             # Tipos de contabilidad y espacios
│   ├── db.py                   # SQLite (WAL, esquema, backups)
│   ├── models.py               # Lógica de negocio y validaciones
│   ├── numeros.py              # Montos en español → centavos
│   ├── fechas.py               # Fechas y períodos en español
│   ├── smart.py                # Registro rápido en lenguaje natural
│   ├── insights.py             # Consejos y alertas en lenguaje sencillo
│   ├── reports.py              # Reportes, evolución, impuestos y CSV
│   ├── importers.py            # Importación inteligente de CSV
│   ├── backup.py               # Respaldos, integridad y portable cifrado
│   ├── monedas.py              # Conversor de monedas offline
│   ├── demo.py                 # Datos de ejemplo
│   ├── facturacion.py          # Facturas, ítems, cobro, anulación e inventario
│   ├── inventario.py           # Productos, stock y movimientos
│   ├── nomina.py               # Empleados y pagos vinculados a egresos
│   ├── pdf_docs.py             # Recibos, facturas y reportes PDF (reportlab)
│   ├── logging_setup.py        # Registro de errores
│   └── ui/                     # Interfaz Tkinter (vistas, diálogos, widgets)
├── tests/                      # Pruebas automáticas (pytest)
├── docs/MANUAL.md              # Manual de usuario
├── installer/ContabilidadPro.iss
├── Contabilidad Pro.spec       # Empaquetado PyInstaller
├── README.md                   # Este archivo
├── README_USUARIO.md           # Guía breve para el usuario final
├── CHANGELOG.md
└── LICENSE
```

---

## Documentación y hoja de ruta

- [docs/MANUAL.md](docs/MANUAL.md) — manual de usuario completo.
- [README_USUARIO.md](README_USUARIO.md) — guía breve incluida con el instalador.
- [CHANGELOG.md](CHANGELOG.md) — cambios por versión.
- Guía rápida dentro de la app: `F1`.

**Hoja de ruta** (no incluido en 2.1):

- Sincronización entre equipos (por diseño la app es 100 % local y offline).
- Facturación electrónica con organismos fiscales (requiere internet y certificados; fuera del alcance offline).

---

## Autor y licencia

Desarrollado por **Juan Marcos Bravo Medina — JMarc**.

MIT. Vea [LICENSE](LICENSE).
