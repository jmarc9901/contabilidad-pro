# Manual de usuario — Contabilidad Pro 2.1

Este manual explica, sin tecnicismos, cómo usar Contabilidad Pro en el día a día. Si prefiere una guía breve, abra la aplicación y pulse `F1`.

---

## 1. Qué es Contabilidad Pro

Es un programa de contabilidad sencilla que funciona **en su computadora, sin internet**. Sirve para llevar las cuentas de un negocio, de su casa, de sus finanzas personales, de sus inversiones o de su cartera de criptomonedas.

Tres ideas guían el diseño:

1. **Anotar debe ser rápido**: una frase como «Almuerzo 12,50 ayer» basta para registrar un gasto.
2. **Los números deben entenderse**: el Dashboard muestra cuánto entró, cuánto salió, cuánto quedó y qué conviene revisar hoy, en lenguaje sencillo.
3. **Sus datos son suyos**: todo se guarda en su equipo, con respaldos fáciles de restaurar y opción de cifrado.

La aplicación no sustituye a un contador ni a un asesor fiscal. La estimación de impuestos es solo orientativa.

---

## 2. Primeros pasos

### 2.1 Crear su espacio

Al abrir por primera vez verá la pantalla de bienvenida:

1. Elija **qué quiere controlar**: Negocio, Personal, Hogar, Inversiones o Cripto.
2. Escriba un **nombre** para su espacio (por ejemplo «Ferretería» o «Mis finanzas»).
3. Elija la **moneda** y los **decimales** (0 a 2).
4. Opcionalmente marque **Cargar datos de ejemplo** para conocer la aplicación con información ficticia (se puede eliminar uno por uno o eliminando el espacio).
5. Pulse **Empezar**.

La aplicación crea automáticamente las categorías y pantallas adecuadas al tipo elegido.

### 2.2 Si venía de una versión anterior

Sus datos se conservan tal cual en el espacio **Mi Negocio**. No tiene que importar ni convertir nada.

### 2.3 La pantalla principal

- **Barra lateral izquierda**: espacio activo, secciones del espacio (desplazables con la rueda del ratón cuando no caben todas), acceso a «Cambiar o crear espacio», calculadora y ayuda.
- **Barra superior**: título de la sección, buscador (cuando aplica), botón **Importar CSV** y botón **+ Nuevo movimiento**.
- **Área central**: la sección seleccionada.
- **Avisos (toasts)**: mensajes breves en una esquina que confirman lo que acaba de ocurrir sin interrumpirle.

---

## 3. Registrar movimientos

### 3.1 Registro rápido con lenguaje natural (`Ctrl+N`)

Escriba lo que pasó, como lo diría en voz alta. La vista previa se actualiza mientras escribe y muestra:

- Tipo: ingreso o gasto.
- Monto.
- Fecha.
- Categoría sugerida.
- Contacto (si lo mencionó).
- Descripción limpia.

Cuando la interpretación es clara verá «¡Listo para guardar!»; si es dudosa, «Revise los campos antes de guardar». Todos los campos de abajo (descripción, monto, fecha, categoría, contacto, notas) son editables: ajuste lo que quiera y pulse **Guardar movimiento**.

**Ejemplos que entiende:**

| Frase | Resultado |
|---|---|
| `Almuerzo 12,50 ayer` | Gasto, Comida, 12,50, ayer |
| `Gasolina 40 ayer` | Gasto, Transporte, 40,00, ayer |
| `Venta 150 efectivo` | Ingreso, Ventas, 150,00, hoy |
| `Sueldo 15000 hoy` | Ingreso, Sueldo, 15.000,00, hoy |
| `Cobro factura 200 a María` | Ingreso, 200,00, contacto María |
| `Pago luz 850 el 5` | Gasto, Servicios, 850,00, día 5 del mes actual |
| `Taxi 5` | Gasto, Transporte, 5,00, hoy |
| `gasté 500 en comida` | Gasto, Comida, 500,00, hoy |
| `me pagaron 2000 del cliente` | Ingreso, 2.000,00, hoy |
| `Anteayer compra mercadería 1200` | Gasto, 1.200,00, hace dos días |

**Formatos de monto:** `12,50` · `1.250,00` · `1,250.00` · `$150` · `150 CUP` · `12.5`.

**Formatos de fecha:** `hoy` · `ayer` · `anteayer` · `hace 3 días` · `12/05` · `12-05-2026` · `12 de mayo` · `el 5` (día 5 del mes actual).

**Palabras que indican tipo:** «gasté, pagué, compré, gasto, pago, salida» → gasto; «cobré, vendí, recibí, ingreso, sueldo, venta, me pagaron» → ingreso. Si no hay pistas, se propone gasto; puede cambiarlo en la vista previa.

**Contacto:** se reconoce después de «a», «de», «para», «del cliente», «a nombre de» (por ejemplo «a María», «del cliente Juan»). Si el contacto no existe en la agenda, la vista previa ofrece marcarlo como «contacto nuevo» para crearlo al guardar.

**Categoría:** se sugiere según palabras clave del texto y las categorías de su espacio. Siempre puede elegir otra en la lista.

Si el texto no contiene un monto, la app se lo indicará para que lo escriba.

### 3.2 Otras formas de registrar

- **Botón + Nuevo movimiento** (barra superior) o `Ctrl+N`: abre el registro rápido en lenguaje natural descrito arriba, con todos los campos editables (incluidos contacto y notas).
- **Formulario express en Ingresos / Egresos**: arriba del listado hay una fila para anotar sin cambiar de pantalla. Escriba la **fecha** (acepta `hoy`, `ayer` o `12/05`), la **descripción**, el **monto** y la **categoría**; pulse **Guardar** o `Enter`. El foco vuelve a la descripción para anotar el siguiente.
- **Editar**: seleccione un movimiento en el listado y pulse **Editar** (o haga doble clic) para abrir el formulario completo con fecha, descripción, monto, categoría, contacto y notas.

### 3.3 Montos y fechas

- Los montos se guardan en **centavos enteros**; nunca verá errores de redondeo.
- Puede escribir `12,50` o `12.50`; la app interpreta coma o punto decimal según el formato.
- Las fechas se muestran según el formato configurado y se validan como fechas reales.
- No se pueden registrar ni editar movimientos en un **mes cerrado** (vea la sección de Reportes).

### 3.4 Buscar, editar y eliminar

- **Buscar** (`Ctrl+F`): filtra el listado de la pantalla actual por descripción, categoría, contacto o monto.
- **Editar**: seleccione un registro y pulse Editar (o haga doble clic si está disponible).
- **Eliminar**: se pide confirmación antes de borrar.
- **Exportar CSV**: guarda el listado en la carpeta de exportaciones.

### 3.5 Movimientos en otra moneda

- En **Ingresos** o **Egresos**, cree o edite un movimiento desde su lista (botón **Editar**). En el formulario encontrará **Moneda** y **Tasa de cambio**.
- Deje **Moneda del espacio** para el comportamiento normal. Para registrar una divisa, elija el código (USD, EUR, MLC, USDT…), escriba el **Monto en esa moneda** y la **tasa de cambio**: unidades de la moneda del espacio por 1 unidad de la divisa. Al elegir la moneda, la app propone la tasa guardada en la calculadora de monedas; puede cambiarla para ese movimiento.
- El movimiento se guarda convertido a la moneda del espacio (así los totales, reportes, presupuestos y el dashboard siguen siendo comparables) y el listado muestra ambos montos: `$40.000,00 (USD 100,00)`.
- Para volver a la moneda del espacio, edite el movimiento, elija **Moneda del espacio** y escriba el monto en la moneda base: los datos de divisa se limpian.
- La tasa acepta coma decimal y punto de miles (`400`, `1.080,5`). Debe ser mayor que cero.
- El registro rápido (`Ctrl+N`) y el formulario express siguen usando la moneda del espacio.

---

## 4. Dashboard o Resumen

Es la primera pantalla y responde a «¿cómo voy este mes?».

- **Tarjetas del mes**: ingresos, egresos/gastos y ahorro o utilidad neta. Cada tarjeta explica brevemente qué significa.
- **Comparación con el mes anterior**: cuánto cambió cada cifra.
- **Evolución mensual**: pequeños gráficos de ingresos y egresos de los últimos meses.
- **Lo que conviene saber hoy**: hasta cinco consejos priorizados, por ejemplo:
  - cobros o pagos vencidos;
  - presupuestos excedidos o cerca del límite;
  - gastó 30 % más que el mes pasado;
  - buen ritmo de ahorro o mes con pérdida;
  - su mayor categoría de gasto;
  - un gasto inusualmente grande;
  - ganancia o pérdida de su cartera;
  - recurrentes próximos a registrarse;
  - impuestos que conviene apartar.
  Cada consejo tiene un botón para ir directamente a la pantalla relacionada.
- **Presupuestos del mes**: barras de avance.
- **Actividad reciente**: últimos movimientos.
- **Navegación entre meses**: flechas para revisar meses anteriores.

Si aún no hay movimientos, el Dashboard le propone empezar: registrar el primero, cargar datos de ejemplo, importar un CSV o abrir la guía rápida.

---

## 5. Ingresos y Egresos / Gastos

- **Formulario express** arriba del listado para anotar en segundos (vea 3.2).
- **Filtros**: búsqueda por texto, **Período** (Todo, Este mes, Mes anterior, Últimos 30 días, Este año) y **Categoría**. El total filtrado y el número de registros se muestran junto a los botones.
- **Listado paginado** (‹ Anterior / Siguiente ›).
- **Editar** (también doble clic) y **Eliminar** (también tecla `Supr`), con confirmación.
- **Exportar CSV** del listado filtrado e **Importar CSV…** directamente desde la sección.
- **Otra moneda**: en el formulario de edición puede elegir una divisa y su tasa de cambio (vea 3.5).
- En espacios de negocio los egresos se llaman «Egresos»; en personal y hogar, «Gastos».

---

## 6. Por Cobrar y Por Pagar (Negocio)

### Por Cobrar

Registre dinero que le deben:

- Cliente/contacto, concepto, monto, fecha de emisión y fecha de vencimiento.
- Estados: pendiente, parcial o cobrado.
- **Recordatorio**: consulte los saldos vencidos y próximos a vencer según los «días de aviso» configurados (7 por defecto).
- **Cobrar**: registre el cobro (total o parcial). Al cobrar se puede generar un recibo y su PDF.
- Editar y eliminar con confirmación.

### Por Pagar

Igual, pero para deudas propias con proveedores o acreedores. Al pagar se registra la salida y se puede generar el comprobante.

### Contactos

Agenda de clientes y proveedores:

- Nombre, teléfono, email, notas, tipo (cliente/proveedor/ambos).
- Saldo pendiente por cobrar y por pagar calculado automáticamente.
- Al eliminar un contacto con saldos pendientes, la app lo advierte.

### Recibos

- Numeración consecutiva configurable (`recibo_next`).
- Datos de su empresa (nombre, dirección, teléfono, email, identificación fiscal, logo) y pie de página configurables.
- **Monto en letras** generado automáticamente en español.
- Botones **Guardar y generar PDF**, **Abrir PDF**, **Regenerar PDF**, **Eliminar** y **Exportar CSV**; el listado está paginado.
- Si `reportlab` no está instalado, el recibo se guarda igualmente y se muestra un aviso claro; al abrir o regenerar el PDF se indica qué instalar. Puede generar el PDF después de instalar la dependencia con **Regenerar PDF**.

Los PDF se guardan en la carpeta `recibos` dentro de la carpeta de datos.

---

## 7. Facturación (Negocio)

Disponible en espacios de tipo **Negocio / Empresa**. Sirve para emitir facturas numeradas y cobrarlas sin salir de la aplicación.

### Crear una factura

1. Pulse **+ Nueva factura**.
2. Indique **Fecha** (con calendario o escribiendo `hoy`, `ayer`, `12/05`…), **Vencimiento** opcional, **Impuesto %** (0 si no aplica) y **Notas**.
3. Elija un **contacto de la agenda** (opcional; rellena el nombre del cliente) o escriba el **Cliente** a mano.
4. Agregue los **ítems**:
   - **Producto (opcional)**: elija un producto del inventario y se rellenan descripción y precio de venta; la cantidad debe ser un número entero y no puede superar el stock disponible si va a descontar inventario.
   - **Ítem libre**: escriba descripción, cantidad (admite decimales) y precio unitario.
   - Pulse **+ Agregar ítem** (o `Enter` en los campos del ítem). Puede quitar el ítem seleccionado con **Quitar ítem seleccionado**.
5. Revise el **Subtotal**, el **Impuesto** y el **TOTAL** que se actualizan en vivo.
6. Deje marcado **Descontar del inventario los productos facturados** si quiere que los productos elegidos resten stock al emitir (desmárquelo si solo lleva el control de la factura).
7. Pulse **Emitir factura**. La app asigna el número consecutivo (`F-0001`, `F-0002`…) y, si algo falla (por ejemplo stock insuficiente), muestra el motivo y **no crea nada**.

### Listado y acciones

- **Buscar** y filtrar por estado (**Todas**, **Emitidas**, **Pagadas**, **Anuladas**).
- Resumen a la derecha: **Por cobrar** (importe y cantidad de facturas emitidas), **Facturado este mes** y **Vencidas**.
- **Abrir PDF** (o doble clic): genera el PDF si aún no existe y lo abre. El PDF incluye logo o monograma y datos fiscales de la empresa, número, fechas, estado, cliente, tabla de ítems (con salto de página automático), subtotal, impuesto, total, monto en letras, notas y pie de página. Se guarda en la carpeta `facturas` dentro de la carpeta de datos; si `reportlab` no está instalado se muestra un aviso claro.
- **Marcar pagada**: pide confirmación y crea automáticamente un **ingreso** con fecha de hoy en la categoría «Ventas» por el total de la factura. Si prefiere otra fecha o categoría, registre el ingreso a mano y no use este botón.
- **Anular**: pide confirmación; si la factura estaba pagada elimina el ingreso vinculado y, si había descontado stock, lo devuelve al inventario (movimiento de entrada «Anulación factura F-####»). La factura queda como **Anulada** y ya no se puede cobrar.
- **Eliminar**: solo para facturas no pagadas (las pagadas deben anularse primero). Si estaba emitida con stock descontado, lo restaura.
- **Exportar CSV**: guarda el listado de facturas en la carpeta de exportaciones.

---

## 8. Inventario (Negocio)

Disponible en espacios de tipo **Negocio / Empresa**. Lleva sus productos y existencias.

### Productos

- **+ Nuevo producto**: nombre (único), categoría, precio de costo, precio de venta, **stock inicial** (si es mayor que cero se registra una entrada «Stock inicial»), **stock mínimo** (aviso de bajo stock) y notas.
- **Editar** (o doble clic): cambia nombre, categoría, precios, stock mínimo y notas. El stock **no** se edita aquí: cambia con entradas, salidas, ajustes o facturas.
- **Eliminar**: si el producto tiene movimientos pide una segunda confirmación para borrar también su historial.
- **Solo bajo stock**: filtro que muestra los productos cuyo stock es menor o igual al mínimo.
- El resumen muestra productos, unidades, valor a venta y cuántos productos están bajo stock.
- **Exportar CSV** guarda el inventario con existencias y valorización.

### Movimientos

Seleccione un producto y pulse:

- **Entrada**: unidades que ingresan (compra, devolución, stock inicial…), con fecha, motivo y notas.
- **Salida**: unidades que salen (venta, consumo, pérdida…). Si no hay stock suficiente la app lo impide y no modifica nada.
- **Ajuste**: escriba la diferencia: positiva suma unidades y negativa las resta (por ejemplo `-2` por una merma). El ajuste tampoco puede dejar el stock en negativo.

Todas las cantidades son **unidades enteras**. Cada movimiento queda en la tabla «Movimientos recientes» con fecha, producto, tipo, cantidad y motivo, y las facturas emitidas con productos aparecen como salidas («Factura F-####»).

---

## 9. Nómina (Negocio)

Disponible en espacios de tipo **Negocio / Empresa**. Registra empleados y sus pagos, integrados con los egresos.

### Empleados

- **+ Nuevo empleado**: nombre (único entre los activos), cargo, salario mensual y notas.
- **Editar** (o doble clic): cambia los datos y marca o desmarca **Empleado activo**.
- **Eliminar empleado**: solo si no tiene pagos registrados; si los tiene, márquelo como inactivo.
- Filtro **Solo activos**.

### Pagos

1. Seleccione un empleado y pulse **Registrar pago**.
2. Indique **Fecha**, **Monto** (se propone el salario del empleado), **Concepto** (por ejemplo «Salario» o «Quincena») y **Notas**.
3. Deje marcado **Crear egreso en la categoría Nómina** para que el gasto aparezca automáticamente en **Egresos**, Reportes y Presupuestos; el pago queda vinculado a ese egreso.
4. Pulse **Guardar**.

El resumen muestra empleados activos, nómina mensual (suma de salarios activos) y lo pagado en el mes. Si elimina un pago desde la tabla **Pagos de nómina**, también se elimina su egreso vinculado (el listado y los reportes se actualizan). **Exportar CSV** guarda empleados (`empleados.csv`) y pagos (`nomina.csv`).

---

## 10. Cartera (Inversiones y Cripto)

Disponible en espacios de tipo Inversiones y Cripto. Registre cada activo con:

- Nombre y tipo (cripto, acción, fondo, inmueble, otro).
- Cantidad (acepta decimales, por ejemplo `0,005`).
- Precio de compra y precio actual.
- Notas opcionales.

La aplicación calcula:

- **Valor actual** = cantidad × precio actual.
- **Invertido** = cantidad × precio de compra.
- **Ganancia / Pérdida** = valor actual − invertido, en dinero y en porcentaje.
- **Peso** de cada activo dentro de la cartera.

Acciones:

- **Actualizar precio**: cambia el precio actual y recalcula al instante; guarda un historial de precios por activo.
- **Historial**: consulte la evolución de precios y el valor del activo.
- **Editar / Eliminar** activos.

---

## 11. Presupuestos

Los presupuestos le ayudan a decidir cuánto puede gastar en cada categoría durante el mes.

### Crear un presupuesto

1. Abra **Presupuestos** (`Ctrl+P`).
2. Con **‹ Anterior** / **Siguiente ›** elija el mes (**Hoy** vuelve al mes actual).
3. En **Crear o actualizar un presupuesto** elija el **Tipo** (egreso para límites de gasto; ingreso para metas de cobro), la **Categoría** y escriba el **Límite mensual**.
4. Pulse **Guardar presupuesto** (o `Enter`). Si repite categoría y mes, se actualiza el monto.

### Entender las barras

- **Verde**: va con margen.
- **Ámbar**: se acerca al límite (desde el 80 %).
- **Rojo**: límite superado.

La barra muestra gastado, presupuesto, porcentaje y cuánto queda.

### Sugerencias y copia

- **Sugerir según últimos 3 meses**: propone límites a partir del promedio de sus gastos por categoría en los últimos tres meses.
- **Copiar del mes anterior**: replica los presupuestos del mes previo en el mes actual (sin duplicar los que ya existan).
- **Navegación entre meses**: revise el cumplimiento de meses pasados.
- El Dashboard y los avisos le recuerdan los presupuestos excedidos o en riesgo.

---

## 12. Recurrentes

Registre los movimientos fijos que se repiten: alquiler, sueldo, internet, electricidad, suscripciones, aportes a inversión.

Cada recurrente tiene:

- Tipo (ingreso o egreso), descripción, monto, categoría, contacto.
- **Frecuencia**: diaria, semanal, quincenal, mensual o anual, y **cada cuántas** (por ejemplo, cada 2 meses).
- Fecha de inicio y **próxima fecha**.
- Estado activo o pausado.

**Funcionamiento:**

- Al abrir la aplicación, los recurrentes activos cuya próxima fecha ya llegó se registran automáticamente como movimientos y su próxima fecha avanza. Verá un aviso con cuántos se registraron.
- Puede **procesar vencidos ahora** manualmente, **activar / pausar** (en pausa no se procesa ni avisa), **editar** o **eliminar**.
- El Dashboard avisa de los recurrentes próximos a registrarse.

---

## 13. Reportes

Abra **Reportes** (`Ctrl+T`).

### 13.1 Período

- **Presets**: este mes, mes anterior, este año, últimos 12 meses, últimos 30 días, hoy.
- O escriba **Desde** y **Hasta** manualmente (`AAAA-MM-DD` o el formato de su preferencia).

### 13.2 Qué incluye

- **Estado de resultados**: total de ingresos, egresos y resultado.
- **Ingresos y egresos por categoría**: tabla con monto y porcentaje; top de categorías.
- **Evolución mensual**: ingresos, egresos y resultado de cada mes.
- **Flujo de caja mensual**.
- **Comparativo mensual**: mes actual contra el anterior.
- **Antigüedad de saldos**: deudas por cobrar o pagar agrupadas por antigüedad (al día / por vencer, 1–30, 31–60, 61–90 y +90 días).
- **Estimación orientativa de impuestos**: elija tasa (%) y base (ingresos o utilidad). Muestra la base, el impuesto estimado y el resultado después de impuestos. Es una ayuda para apartar dinero; no sustituye la asesoría de un contador.
- **Períodos cerrados**: lista de meses cerrados.

### 13.3 Cierre de mes

- **Cerrar mes**: protege el mes contra creación, edición o eliminación de movimientos con fecha en ese mes. Los cobros/pagos y recurrentes tampoco pueden alterar meses cerrados.
- **Reabrir mes**: vuelve a permitir cambios.
- Los reportes siguen funcionando normalmente sobre meses cerrados.

### 13.4 Exportar

- **Exportar CSV**: tabla del reporte seleccionado.
- **Exportar PDF**: reporte formateado (requiere `reportlab`).

---

## 14. Importar desde CSV

### 14.1 Cuándo usarlo

Para cargar extractos del banco, exportaciones de Excel/Google Sheets u otros sistemas. El archivo debe ser de texto separado por comas, punto y coma, tabulador o barra vertical.

### 14.2 Pasos

1. Pulse **Importar CSV** (barra superior, Configuración o paleta `Ctrl+K`).
2. Seleccione el archivo. La aplicación muestra la codificación y el delimitador detectados, y una vista previa.
3. Elija el tipo de movimiento: **Ingreso** o **Egreso/Gasto**. Si el archivo trae una columna «Tipo», marque la opción de usarla para que cada fila decida.
4. Revise el **mapeo de columnas**: la app sugiere qué columna es fecha, descripción, monto, categoría, notas, contacto y tipo. Puede cambiarlo.
5. Opciones:
   - **Crear contactos nuevos que aparezcan**;
   - **Evitar duplicados** (misma fecha, descripción, monto y categoría);
   - **Usar la columna «Tipo» si existe** (ingreso/egreso por fila);
   - descripción, fecha y categoría por defecto para las celdas vacías, y separador decimal.
6. Pulse **Importar**. Al final verá el resumen: filas importadas, omitidas y errores por fila (sin abortar el resto).

### 14.3 Plantilla

El botón **Usar ejemplo (crear plantilla)** del importador genera un CSV de ejemplo con los encabezados esperados en la carpeta de exportaciones y lo carga para que vea el formato. También puede crear plantillas vacías desde Configuración → Datos → **Crear plantillas CSV**.

### 14.4 Formatos reconocidos

- **Fecha**: `AAAA-MM-DD`, `DD/MM/AAAA`, `DD-MM-AAAA`, `DD/MM/AA`, `DD de mes de AAAA`, entre otros.
- **Monto**: `1.250,50`, `1,250.50`, `1250.5`, con o sin símbolo de moneda; también negativos (que se interpretan según el tipo).
- **Codificación**: UTF-8 (con o sin BOM), Windows-1252, Latin-1.

---

## 15. Calculadora de monedas

Herramienta offline para convertir entre **CUP, USD, MLC, EUR, USDT y BTC**.

1. Abra la calculadora desde la barra lateral o la paleta (`Ctrl+K`).
2. En la parte superior, escriba el **monto**, elija la moneda **De** y la moneda **A**; el resultado y la tasa usada (en ambos sentidos) aparecen al instante.
3. En la sección **Tasas de cambio**, escriba cuántos CUP vale 1 unidad de cada moneda (el CUP es la moneda base y vale 1) y guarde. Las tasas son suyas: actualícelas según su realidad (banco, CADECA, mercado informal, etc.).

Notas:

- La app nunca descarga cotizaciones ni inventa tasas. Todas empiezan en 1 hasta que usted las ajuste.
- Las tasas se guardan por espacio contable.
- Los totales, reportes y presupuestos se llevan en la moneda configurada para el espacio (símbolo y decimales en Configuración). Además, los movimientos de **Ingresos** y **Egresos** pueden registrarse en otra divisa con su tasa de cambio (vea 3.5); la calculadora le sirve para consultar equivalencias y las tasas guardadas se proponen al editar un movimiento en divisa.

---

## 16. Configuración

Abra **Configuración** desde la barra lateral. Secciones:

### 16.1 Empresa

- Nombre o razón social, dirección, teléfono, email e identificación fiscal.
- **Logo para PDF** (opcional; imagen PNG/JPG).
- Pie de página de recibos.
- Moneda (símbolo o código) y decimales.

### 16.2 Preferencias

- Moneda y decimales.
- Días de aviso antes de vencimientos (cobros/pagos).
- Respaldos a conservar (retención).
- Tasa de impuestos estimada (%) y base (ingresos o utilidad). `0` desactiva la estimación.
- **Crear copia de seguridad automática al cerrar la aplicación** (activar/desactivar).
- **Mostrar consejos útiles en el resumen** (activar/desactivar).
- Pulse **Guardar cambios** para aplicar.

### 16.3 Apariencia

- **Tema**: botón para cambiar entre modo claro y oscuro.
- **Color de acento**: elija entre la paleta de colores disponibles; al hacer clic se guarda y la aplicación se reinicia para aplicarlo.

### 16.4 Categorías

- Lista de categorías de ingresos y de gastos.
- **+ Agregar**: cree una categoría nueva (o pulse `Enter` en la caja de texto).
- **Renombrar**: los movimientos existentes se actualizan automáticamente.
- **Eliminar**: elija a qué categoría se moverán los movimientos, presupuestos y recurrentes de la categoría eliminada. Debe existir al menos otra categoría.

### 16.5 Respaldos

- **Crear copia ahora**.
- Lista de copias disponibles con fecha, tamaño y botones para **Verificar**, **Restaurar** y **Eliminar**.
- **Exportar respaldo portable (ZIP)** con contraseña opcional (AES-256 con `pyzipper`).
- **Importar respaldo portable (ZIP)**.
- Antes de restaurar o importar se crea automáticamente una copia de seguridad previa.

### 16.6 Datos

- **Abrir carpeta de datos**.
- **Importar desde CSV…**
- **Exportar todas las tablas (CSV)**.
- **Crear plantillas CSV**.
- **Cargar datos de ejemplo**: si el espacio está vacío se cargan directamente; si ya tiene datos, la app pide confirmación porque se sumarán a los existentes (puede eliminarlos uno por uno o eliminar el espacio).
- **Cambiar o crear espacio contable…**
- **Abrir carpeta de datos**.

### 16.7 Ayuda

- Guía rápida, «Acerca de».
- **Ver últimas líneas del registro** de errores.
- Enlaces para abrir la carpeta de logs.

---

## 17. Respaldos y recuperación

### 17.1 Qué se guarda

- El respaldo `.db` es una copia consistente de la base de datos del espacio activo (API de backup de SQLite).
- Junto a él se guarda `config_<fecha>.json` con la configuración del espacio.
- Los respaldos viven en `%LOCALAPPDATA%\ContabilidadPro\backups`.

### 17.2 Cuándo se crean

- **Automático al cerrar** si la opción está activa.
- **Manual** con `Ctrl+B` o desde Configuración.

Se conservan las últimas `N` copias (10 por defecto); las más antiguas se eliminan.

### 17.3 Restaurar una copia

1. Configuración → Respaldos.
2. Localice la copia y pulse **Verificar** si desea comprobar su integridad.
3. Pulse **Restaurar** y confirme.
4. La app guarda una copia previa del estado actual, restaura la base de datos y la configuración, y recarga la aplicación.

### 17.4 Respaldo portable

- **Exportar**: genera un `.zip` con la base de datos, la configuración y un manifiesto con sumas SHA-256 para verificar que no se alteró.
- **Contraseña**: si escribe una, el ZIP se cifra con AES-256 (necesita `pyzipper`). Si el paquete no está instalado, la app se lo indica y no genera un archivo falso.
- **Importar**: pide el archivo y, si tiene contraseña, la clave. Verifica integridad, guarda una copia previa del espacio actual y sustituye los datos del espacio activo.
- Úselo para llevar su contabilidad en un USB o pasarla a otro equipo.

### 17.5 Si algo sale mal

- Revise **Configuración → Ayuda → Ver últimas líneas del registro** o la carpeta `logs`.
- Restaure la copia anterior desde Respaldos.
- Si la app no arranca, copie toda la carpeta `%LOCALAPPDATA%\ContabilidadPro` a un lugar seguro antes de reinstalar; sus datos no se borran al desinstalar.

---

## 18. Espacios contables

- **Cambiar o crear espacio**: enlace en la barra lateral.
- En el gestor de espacios puede:
  - **Nuevo**: cree un espacio con nombre y tipo; puede activarlo al crearlo.
  - **Usar**: cambie el espacio activo (la aplicación se recarga con los datos de ese espacio).
  - **Duplicar**: copia completa de datos y configuración con otro nombre.
  - **Renombrar**: cambia el nombre visible.
  - **Eliminar**: borra el espacio y sus archivos. El espacio principal no se puede eliminar y debe quedar al menos uno.
- Cada espacio tiene su propia base de datos, configuración, categorías, respaldos (los respaldos se guardan en la carpeta común, con el nombre del espacio) y secciones.

---

## 19. Atajos de teclado

| Atajo | Acción |
|---|---|
| `Ctrl+N` | Nuevo movimiento (registro rápido) |
| `Ctrl+K` | Paleta de comandos y búsqueda global |
| `Ctrl+F` | Buscador de la pantalla actual |
| `Ctrl+D` | Dashboard / Resumen |
| `Ctrl+I` | Ingresos |
| `Ctrl+E` | Egresos / Gastos |
| `Ctrl+P` | Presupuestos |
| `Ctrl+R` | Recurrentes |
| `Ctrl+T` | Reportes |
| `Ctrl+B` | Crear copia de seguridad |
| `F5` | Actualizar la vista actual |
| `F1` | Guía rápida |
| `Esc` | Cerrar diálogos / paleta |

### Paleta de comandos (`Ctrl+K`)

Escriba para filtrar. Verá dos grupos:

1. **Acciones**: ir a cualquier sección, nuevo movimiento, importar CSV, calculadora, crear respaldo, cargar datos de ejemplo, cambiar de espacio, guía rápida, «Acerca de».
2. **Resultados**: ingresos, egresos, cuentas por cobrar/pagar, contactos, cartera, recibos, facturas, productos y empleados que coincidan con el texto. Al elegir uno, se abre su sección y se selecciona el registro.

Navegue con flechas `↑` `↓`, confirme con `Enter` y cierre con `Esc`.

---

## 20. Preguntas frecuentes

**¿Necesito internet?**
No. La aplicación funciona 100 % offline, incluso la calculadora de monedas (las tasas las escribe usted).

**¿Dónde están mis datos? ¿Se pierden si desinstalo?**
En `C:\Users\<usuario>\AppData\Local\ContabilidadPro`. Desinstalar no borra esa carpeta. Para respaldo adicional use Configuración → Respaldos o copie la carpeta.

**¿Puedo usar los mismos datos en dos computadoras?**
Sí, de forma manual: use un respaldo portable `.zip` (con contraseña si lo desea) y restáurelo en el otro equipo. No hay sincronización automática.

**¿Los PDF no se generan?**
Instale `reportlab` (`pip install reportlab`). Sin él, los recibos, facturas y reportes se guardan igual, pero no se crea el PDF (la app avisa al intentarlo).

**¿El respaldo portable con contraseña no funciona?**
Instale `pyzipper` (`pip install pyzipper`). Sin él, puede exportar el ZIP sin contraseña.

**¿Puedo cambiar la moneda de un espacio?**
Sí, en Configuración → Empresa/Preferencias (símbolo y decimales). Los montos existentes no se convierten: son números en la moneda de su espacio.

**¿Cómo corrijo un movimiento de un mes cerrado?**
Reabra el mes en Reportes → Períodos cerrados, corrija y vuelva a cerrarlo.

**¿La estimación de impuestos es exacta?**
No. Es orientativa y configurable; consulte a un contador para su caso.

**¿Puedo borrar los datos de ejemplo?**
Los datos de ejemplo se guardan como movimientos normales, sin marca especial. Puede eliminarlos uno por uno desde cada sección o, si prefiere empezar limpio, eliminar el espacio (si no es el principal) o crear un espacio nuevo. Para probar sin ensuciar su contabilidad real, cree un espacio aparte y cargue allí los datos de ejemplo.

**¿Cómo registro un gasto o ingreso en otra moneda?**
Edite o cree el movimiento desde la lista de **Ingresos** o **Egresos**: elija la moneda, escriba el monto en esa moneda y la tasa de cambio. La app guarda el monto convertido a la moneda del espacio y muestra el original en el listado (vea 3.5). La calculadora de monedas sigue disponible para conversiones rápidas.

---

## 21. Glosario sencillo

- **Ingreso**: dinero que entra.
- **Egreso / Gasto**: dinero que sale.
- **Ahorro / Utilidad neta**: ingresos menos egresos del período.
- **Por cobrar**: dinero que le deben.
- **Por pagar**: dinero que usted debe.
- **Presupuesto**: límite de gasto (o meta de ingreso) que usted se pone por categoría y mes.
- **Recurrente**: movimiento fijo que se repite.
- **Cartera**: conjunto de inversiones y su valor.
- **Patrimonio invertido**: lo que pagó por sus activos.
- **Ganancia / Pérdida**: diferencia entre el valor actual y lo invertido.
- **Cierre de mes**: bloqueo de un mes para evitar cambios accidentales.
- **Auditoría**: registro de las acciones importantes realizadas en la app.

---

Desarrollado por **Juan Marcos Bravo Medina — JMarc** · Licencia MIT.
