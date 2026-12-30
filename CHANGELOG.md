# Historial de cambios

Todas las versiones notables de **Contabilidad Pro** se documentan en este archivo.

## [2.1.1] — 2026

Versión de mantenimiento. Conserva todos los datos y la compatibilidad con la 2.1.0.

### Añadido

- La ventana **«Acerca de»** (menú Ayuda, Configuración → Ayuda → «Acerca de…», `F1` → «Acerca de» y paleta `Ctrl+K`) muestra al desarrollador: **Juan Marcos Bravo Medina — JMarc**, con aviso de copyright.

### Cambiado

- Versión `2.1.1` en la aplicación, el instalador y los ejecutables publicados.
- El instalador muestra al autor completo en sus propiedades y en el desinstalador (`Juan Marcos Bravo Medina (JMarc)`), y el copyright del ejecutable incluye el nombre completo.
- `LICENSE` y la documentación (`README.md`, `README_USUARIO.md`) acreditan a **Juan Marcos Bravo Medina — JMarc**.

## [2.1.0] — 2026

Versión «operaciones completas». Resuelve los límites funcionales de la versión 2.0 sin perder el enfoque 100 % offline, en español y compatible con los datos existentes (esquema de base de datos v5, migración automática).

### Añadido

- **Facturación** (`facturacion.py`, `ui/facturacion.py`):
  - Facturas con numeración consecutiva automática (`F-0001`, `F-0002`…), fecha, vencimiento opcional, cliente (de la agenda o escrito a mano), ítems libres o vinculados a productos, impuesto en porcentaje y notas.
  - Emisión atómica en una sola transacción: si un producto no tiene stock suficiente, la factura no se crea y el inventario queda intacto.
  - Descuento de inventario al emitir (opcional) y restauración del stock al anular o eliminar una factura emitida.
  - **Marcar pagada** crea el ingreso vinculado en la categoría «Ventas»; **Anular** elimina ese ingreso y restaura el stock. Una factura pagada debe anularse antes de eliminarse.
  - Listado con búsqueda, filtro por estado (emitidas, pagadas, anuladas), resumen (por cobrar, facturado del mes, vencidas), exportación CSV y PDF de factura.
- **PDF de facturas** (`pdf_docs.generar_pdf_factura`): encabezado con logo o monograma y datos fiscales de la empresa, número, fechas, estado (sello «PAGADA»/«ANULADA»), cliente, tabla de ítems con salto de página automático, subtotal, impuesto, total, monto en letras, notas y pie configurable. Se guarda en `facturas/` dentro de la carpeta de datos.
- **Inventario** (`inventario.py`, `ui/inventario.py`):
  - Productos con nombre único, categoría, precio de costo, precio de venta, stock mínimo y notas.
  - Stock inicial como movimiento de entrada «Stock inicial».
  - Movimientos de **entrada**, **salida** (con validación de stock suficiente) y **ajuste** (diferencia positiva o negativa), con fecha, motivo, notas e historial.
  - Filtro de productos con **bajo stock**, valorización a costo y a venta, resumen y exportación CSV.
- **Nómina** (`nomina.py`, `ui/nomina.py`):
  - Empleados con nombre, cargo, salario mensual, estado activo/inactivo y notas.
  - Pagos de nómina con fecha, monto (sugerido del salario), concepto y notas que **crean automáticamente un egreso** en la categoría «Nómina» y quedan vinculados; al eliminar el pago se elimina su egreso.
  - No se puede eliminar un empleado con pagos registrados (se marca como inactivo).
  - Resumen mensual (empleados activos, nómina mensual, pagado en el mes) y exportación CSV de empleados y pagos.
- **Multi-moneda por movimiento** (`models.normalizar_moneda_movimiento`, diálogo de movimientos):
  - Ingresos y egresos pueden registrarse en USD, EUR, MLC, USDT… con monto original y tasa de cambio; se guarda el monto convertido a la moneda del espacio (columnas `moneda`, `monto_original`, `tasa_cambio`) y el listado muestra ambos montos.
  - El diálogo propone la tasa guardada en la calculadora de monedas; al volver a la moneda del espacio se limpian los metadatos de divisa.
- **Navegación**: barra lateral desplazable con rueda del ratón para los catorce apartados de negocio, con desplazamiento automático a la sección activa.
- **Búsqueda global** ampliada a facturas, productos y empleados (la paleta abre la sección y selecciona el registro).
- **Datos de ejemplo** con productos, dos facturas (una pagada y una pendiente) y empleados con un pago de nómina del mes anterior.
- **Pruebas**: 43 pruebas nuevas (162 en total) para inventario, facturación, nómina, multi-moneda, PDF real de factura/recibo y respaldo portable cifrado AES-256 de ida y vuelta.

### Cambiado

- Esquema de base de datos **v5**: nuevas tablas `facturas` y `factura_items`; columnas `moneda`, `monto_original`, `tasa_cambio` en `ingresos` y `egresos`; `stock_minimo` en `productos`; `factura_id` en `inventario_movimientos`; `egreso_id` en `nomina_pagos`; nuevos índices. Las bases de datos anteriores se migran automáticamente al abrir la app.
- Los ítems con producto asociado exigen cantidad entera (el inventario se mide en unidades); los ítems libres admiten decimales.
- El importe de cada ítem se calcula en centavos (`round(cantidad × precio)`), y el impuesto sobre el subtotal, para evitar derivas de redondeo.
- La barra lateral admite muchas más secciones sin recortes.
- Documentación (`README.md`, `docs/MANUAL.md`, `README_USUARIO.md`, ayuda `F1`, «Acerca de»), versión `2.1.0`, instalador Inno Setup y empaquetado actualizados.

### Corregido

- La tasa de cambio acepta el formato hispano (`1.080,5`) igual que el resto de montos.
- Los diálogos nuevos (`FormDialog` con fecha, factura) calculan su tamaño tras construir el contenido para no recortar botones.
- Los respaldos internos y portables incluyen siempre la configuración efectiva, aunque el usuario todavía no la haya guardado (se generan los valores por defecto); el manifiesto portable registra la versión real del esquema (`db.SCHEMA_VERSION`).
- El instalador usa un icono `.ico` válido generado desde el logo (`installer/logo.ico`) y muestra icono de desinstalación; Inno Setup ya no rechaza el PNG.

### Infraestructura, pruebas y comunidad

- CI en GitHub Actions (Windows, Python 3.12 y 3.13) con `permissions: contents: read`, cancelación de ejecuciones obsoletas y versiones actuales de `actions/checkout` y `actions/setup-python`.
- Rama `main` protegida: PR obligatorio, verificaciones de CI obligatorias, conversaciones resueltas, historial lineal, sin *force push* ni borrado (también para administradores).
- Alertas de vulnerabilidades, actualizaciones automáticas de seguridad y análisis de secretos con protección de inserción habilitados.
- **Dependabot** semanal para `pip` y `github-actions`; mínimos actualizados a `reportlab>=5.2.0`, `pyzipper>=0.4.0`, `Pillow>=12.3.0`, `pytest>=9.2.0` y `pyinstaller>=6.22.3`. Las versiones de Pillow 13+ se ignoran en Dependabot porque exigen Python >= 3.11 y la app declara soporte desde Python 3.10 (Pillow 12.3.0 es compatible con 3.10+).
- `SECURITY.md`, `CONTRIBUTING.md`, plantilla de pull request, plantillas de issues, `.gitattributes` y `README.md` con insignias y enlaces de descarga.

### Notas de compatibilidad

- Los datos de 1.x y 2.0 se conservan; la migración de esquema es automática y no requiere pasos manuales.
- `reportlab`, `pyzipper` y `Pillow` siguen siendo opcionales: la app funciona sin ellos y muestra mensajes claros cuando se necesitan; las pruebas de PDF/AES se omiten si faltan.

## [2.0.0] — 2026

Versión «sin esfuerzo e inteligente». Se conserva la compatibilidad con los datos y la configuración de versiones anteriores.

### Añadido

- **Registro rápido en lenguaje natural** (`smart.py`, `ui/quick_add.py`): interpreta frases como «Almuerzo 12,50 ayer», «Venta 150 efectivo», «Cobro factura 200 a María» o «Pago luz 850 el 5»; extrae tipo, monto, fecha, categoría, contacto y descripción; muestra vista previa editable antes de guardar.
- **Autocategorización** con diccionarios en español por tipo de espacio.
- **Paleta de comandos y búsqueda global (`Ctrl+K`)**: acciones de navegación y búsqueda en ingresos, egresos, cuentas por cobrar/pagar, contactos, cartera y recibos.
- **Dashboard renovado**: comparación con el mes anterior, evolución mensual, gráficos, consejos priorizados, presupuestos del mes, actividad reciente, navegación entre meses y estado vacío amigable.
- **Insights en lenguaje sencillo** (`insights.py`): alertas de cobros/pagos vencidos, presupuestos excedidos o cerca del límite, comparación de gastos, ritmo de ahorro, mayor categoría, gasto inusual, cartera, recurrentes próximos e impuestos estimados. Sin inteligencia artificial ni internet.
- **Presupuestos mensuales por categoría** (`ui/presupuestos.py`): límites, barras de avance, sugerencias basadas en el histórico, copia entre meses y navegación mensual.
- **Movimientos recurrentes** (`ui/recurrentes.py`): frecuencia configurable, procesamiento automático al abrir la app, pausa/edición/eliminación y procesamiento manual.
- **Reportes ampliados** (`reports.py`, `ui/reportes.py`): evolución mensual, flujo de caja, comparativo mensual, desglose y top de categorías, antigüedad de saldos, resumen de período, estimación orientativa de impuestos, cierre y reapertura de meses, exportación a CSV y PDF.
- **Importador CSV inteligente** (`importers.py`, `ui/importar.py`): detección de codificación, delimitador y encabezados; mapeo sugerido de columnas; vista previa; creación opcional de categorías y contactos; prevención de duplicados; informe de errores por fila; plantilla CSV descargable.
- **Calculadora de monedas offline** (`monedas.py`, `ui/calculadora.py`): CUP, USD, MLC, EUR, USDT y BTC con tasas manuales guardadas por espacio y tasa cruzada.
- **Respaldos reforzados** (`backup.py`): copia con la API de SQLite, verificación de integridad, retención configurable, respaldo/restauración portable `.zip` con manifiesto y SHA-256, cifrado AES-256 opcional con `pyzipper`, copia de seguridad previa a restaurar/importar y limpieza de archivos `-wal`/`-shm`.
- **Recibos con monto en letras** y datos fiscales de la empresa; exportación a PDF.
- **Gestión de categorías** (crear, renombrar y eliminar reasignando movimientos, presupuestos y recurrentes a otra categoría) desde Configuración.
- **Datos de ejemplo** (`demo.py`) para probar la aplicación sin riesgo: unos 4 meses de movimientos, contactos, cuentas pendientes, presupuestos y recurrentes adaptados al tipo de espacio; se añaden al espacio activo (con confirmación si ya tiene datos) y pueden eliminarse uno por uno o eliminando el espacio.
- **Espacios contables mejorados**: crear, usar, duplicar (datos + configuración), renombrar y eliminar; protección del espacio principal.
- **Onboarding** con elección de tipo, moneda, decimales y carga opcional de datos de ejemplo.
- **Experiencia de usuario**: toasts no intrusivos, tema claro/oscuro, color de acento configurable, tipografía y tarjetas redondeadas, tamaños de ventana adaptables, foco automático en búsquedas y estados vacíos con acciones sugeridas.
- **Registro de auditoría** de acciones importantes y **registro de errores** en `logs/`.
- **Protección de meses cerrados**: no se pueden crear ni editar movimientos en meses cerrados.
- **Pruebas automáticas** nuevas: números, fechas, smart, presupuestos, recurrentes, reportes v2, insights, importadores, demo/monedas, respaldos v2 y perfiles (119 pruebas en total).
- **Documentación y empaquetado**: `README.md`, `docs/MANUAL.md`, `CHANGELOG.md`, `LICENSE` (MIT), `requirements-dev.txt`, flujo de CI en GitHub Actions, spec de PyInstaller e instalador Inno Setup actualizados a 2.0.0, `iniciar.bat`.

### Cambiado

- La base de datos usa **WAL** e índices para consultas más rápidas.
- La barra lateral muestra el espacio activo y el acceso directo a la paleta de comandos y la calculadora.
- Los atajos `Ctrl+R` (recurrentes) y `Ctrl+T` (reportes) se añaden a los existentes; consulte la tabla de atajos.
- El arranque procesa los movimientos recurrentes vencidos y avisa con un mensaje no intrusivo.
- Al cerrar se guarda la geometría de la ventana y se crea el respaldo automático (si está activado).
- Los diálogos calculan su tamaño después de construir su contenido para evitar botones cortados.

### Corregido

- Diálogos con botones recortados o fuera de pantalla (`FormDialog` y ventanas con contenido dinámico).
- Paneles redondeados que no crecían al añadir filas (presupuestos, recurrentes, cartera).
- Errores de acceso a columnas opcionales en filas de SQLite en reportes, recibos y cartera.
- Restauración de respaldos: se eliminan archivos `-wal`/`-shm` para evitar bases de datos inconsistentes.
- La generación de PDF sin `reportlab` ya no bloquea el cobro/pago ni el guardado del recibo: se avisa con un mensaje claro.

### Notas de compatibilidad

- Los datos de la versión 1.x se conservan en el espacio «Mi Negocio»; no se requiere migración manual.
- `reportlab` (PDF), `pyzipper` (AES-256) y `Pillow` (logo) son opcionales; la app funciona sin ellos y muestra mensajes claros cuando se necesitan.

## [1.2.0] — anterior

- Espacios contables (perfiles) con tipos Negocio, Personal, Hogar, Inversiones y Cripto.
- Cartera de inversiones y cripto.
- Cuentas por cobrar y por pagar, contactos y recibos.
- Respaldos manuales y automáticos, backup portable `.zip`.
- Tema claro/oscuro, búsqueda en listados y exportación CSV.

## [1.0.0] — inicial

- Primera versión: ingresos, egresos, contactos, cuentas por cobrar/pagar, recibos, reportes, configuración y respaldos, 100 % offline con SQLite.
