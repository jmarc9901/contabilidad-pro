"""Datos de ejemplo realistas para probar la aplicación sin riesgo.

Genera unos 4 meses de movimientos, contactos, cuentas pendientes,
presupuestos y movimientos recurrentes según el tipo de espacio contable
(negocio, personal, hogar, inversiones o cripto). Todo se guarda en la base
de datos local del espacio activo; nunca sale del equipo.
"""

from __future__ import annotations

import calendar
import datetime as dt
import random
from typing import Any

from . import models


def _meses_recientes(n: int = 4, hoy: dt.date | None = None) -> list[tuple[int, int]]:
    hoy = hoy or dt.date.today()
    total = hoy.year * 12 + (hoy.month - 1)
    out: list[tuple[int, int]] = []
    for k in range(n - 1, -1, -1):
        t = total - k
        y, m = divmod(t, 12)
        out.append((y, m + 1))
    return out


def _fecha(y: int, m: int, dia: int, hoy: dt.date) -> str:
    ultimo = calendar.monthrange(y, m)[1]
    if (y, m) == (hoy.year, hoy.month):
        ultimo = max(1, min(ultimo, hoy.day))
    d = max(1, min(int(dia), ultimo))
    return dt.date(y, m, d).strftime("%Y-%m-%d")


def _monto(rng: random.Random, minimo: int, maximo: int, medio: bool = True) -> float:
    entero = rng.randint(minimo, maximo)
    return entero + (0.5 if medio and rng.random() < 0.35 else 0.0)


def hay_datos() -> bool:
    """True si el espacio activo ya tiene información contable."""
    for tabla in (
        "ingresos", "egresos", "cuentas_por_cobrar", "cuentas_por_pagar", "activos",
        "presupuestos", "recurrentes", "facturas", "productos", "empleados",
    ):
        row = models.db.fetchone(f"SELECT 1 AS x FROM {tabla} LIMIT 1")
        if row:
            return True
    return False


def _resumen(conteos: dict[str, int]) -> dict[str, int]:
    return conteos


def _presupuestos_actuales(conteos: dict[str, int], plan: dict[str, float]) -> None:
    """Crea presupuestos del mes actual dimensionados según el gasto real."""
    from . import fechas, reports

    mes = fechas.mes_actual()
    fi, ff = fechas.rango_mes(mes)
    reales = dict(reports.por_categoria("egresos", fi, ff))
    for categoria, factor in plan.items():
        real = int(reales.get(categoria, 0))
        if real <= 0:
            continue
        # ``guardar_presupuesto`` recibe el monto en unidades monetarias.
        real_unid = real / 100.0
        monto = round(real_unid * factor, 2)
        if abs(monto - real_unid) < 0.02 and factor != 1.0:
            monto = round(real_unid + (0.5 if factor > 1 else -0.5), 2)
        if monto <= 0:
            continue
        try:
            models.guardar_presupuesto(mes, "egreso", categoria, monto)
            conteos["presupuestos"] = conteos.get("presupuestos", 0) + 1
        except ValueError:
            pass


def _recurrente(conteos: dict[str, int], tipo: str, descripcion: str, monto: float, categoria: str,
                frecuencia: str = "mensual", dias: int = 10, notas: str = "") -> None:
    prox = (dt.date.today() + dt.timedelta(days=dias)).strftime("%Y-%m-%d")
    try:
        models.crear_recurrente(tipo, descripcion, monto, categoria, frecuencia, 1, prox, notas)
        conteos["recurrentes"] = conteos.get("recurrentes", 0) + 1
    except ValueError:
        pass


def _contacto(nombre: str, tipo: str, telefono: str = "", email: str = "", notas: str = "") -> int:
    for c in models.listar_contactos():
        if c["nombre"].lower() == nombre.lower():
            return int(c["id"])
    return models.crear_contacto(nombre, tipo, telefono, notas, email)


def _demo_negocio(hoy: dt.date, conteos: dict[str, int]) -> None:
    c_maria = _contacto("María López", "cliente", "555-0101", "maria@example.com", "Clienta frecuente")
    c_carlos = _contacto("Carlos Pérez", "cliente", "555-0102", "", "Compra al por mayor")
    _contacto("Distribuidora El Sol", "proveedor", "555-0201", "ventas@elsol.example", "Proveedor principal")
    p_elec = _contacto("Servicios Eléctricos Rápidos", "proveedor", "555-0202", "", "Reparaciones")

    for idx, (y, m) in enumerate(_meses_recientes(4, hoy)):
        rng = random.Random(1000 + y * 12 + m)
        for _ in range(rng.randint(5, 8)):
            dia = rng.randint(1, 28)
            if rng.random() < 0.65:
                desc, cat, contacto = "Venta de mercancía", "Ventas", rng.choice([None, c_maria, c_carlos])
                monto = _monto(rng, 40, 260)
            else:
                desc, cat, contacto = rng.choice(["Servicio de instalación", "Reparación a domicilio", "Mantenimiento"]), "Servicios", c_carlos
                monto = _monto(rng, 25, 120)
            models.crear_ingreso(_fecha(y, m, dia, hoy), desc, monto, cat, contacto_id=contacto)

        gastos = [
            ("Compra de mercancía", "Operativos", rng.randint(2, 3), 60, 220, None),
            ("Alquiler del local", "Operativos", 1, 150, 150, None),
            ("Electricidad", "Servicios", 1, 18, 45, None),
            ("Internet y teléfono", "Servicios", 1, 15, 30, None),
            ("Transporte de carga", "Operativos", rng.randint(1, 2), 10, 35, None),
            ("Salario ayudante", "Nómina", 1, 180, 220, None),
            ("Materiales de reparación", "Operativos", rng.randint(0, 1), 15, 60, p_elec),
        ]
        for desc, cat, veces, mn, mx, contacto in gastos:
            for _ in range(veces):
                dia = rng.randint(1, 28)
                if desc == "Alquiler del local":
                    dia = 3
                if desc == "Salario ayudante":
                    dia = 28
                models.crear_egreso(_fecha(y, m, dia, hoy), desc, _monto(rng, mn, mx), cat, contacto_id=contacto)

    # Cuentas pendientes: una vencida y una por vencer (para ver alertas).
    vencida = (hoy - dt.timedelta(days=10)).strftime("%Y-%m-%d")
    proxima = (hoy + dt.timedelta(days=5)).strftime("%Y-%m-%d")
    try:
        models.crear_cuenta_cobrar(vencida, "Factura #1042 — mercancía", 250, vencida, "María López", contacto_id=c_maria)
        conteos["cuentas_por_cobrar"] = conteos.get("cuentas_por_cobrar", 0) + 1
    except ValueError:
        pass
    try:
        models.crear_cuenta_cobrar(hoy.strftime("%Y-%m-%d"), "Servicio de instalación", 180, proxima, "Carlos Pérez", contacto_id=c_carlos)
        conteos["cuentas_por_cobrar"] = conteos.get("cuentas_por_cobrar", 0) + 1
    except ValueError:
        pass
    hace_15 = (hoy - dt.timedelta(days=15)).strftime("%Y-%m-%d")
    try:
        models.crear_cuenta_pagar(hace_15, "Reparación del sistema eléctrico", 75, hace_15, "Servicios Eléctricos Rápidos", contacto_id=p_elec)
        conteos["cuentas_por_pagar"] = conteos.get("cuentas_por_pagar", 0) + 1
    except ValueError:
        pass
    try:
        models.crear_cuenta_pagar(hoy.strftime("%Y-%m-%d"), "Factura de mercancía", 320, proxima, "Distribuidora El Sol")
        conteos["cuentas_por_pagar"] = conteos.get("cuentas_por_pagar", 0) + 1
    except ValueError:
        pass

    # Presupuestos: Operativos con holgura, Servicios excedido y Nómina justo.
    _presupuestos_actuales(conteos, {"Operativos": 1.18, "Nómina": 1.04, "Servicios": 0.9})
    _recurrente(conteos, "egreso", "Alquiler del local", 150, "Operativos", dias=10, notas="Pago mensual del local")
    _recurrente(conteos, "egreso", "Internet y teléfono", 25, "Servicios", dias=15)

    # Inventario, facturación y nómina de ejemplo (integrados entre sí).
    try:
        from . import facturacion, inventario, nomina

        if not inventario.listar_productos():
            p1 = inventario.crear_producto(
                "Café molido 250 g", "Bebidas", 2.5, 4.0, stock_inicial=24, stock_minimo=6, notas="Producto estrella"
            )
            p2 = inventario.crear_producto("Pan artesanal", "Alimentos", 0.8, 1.5, stock_inicial=15, stock_minimo=5)
            p3 = inventario.crear_producto("Taza térmica", "Accesorios", 3.5, 7.0, stock_inicial=4, stock_minimo=5)
            conteos["productos"] = 3
        else:
            prods = inventario.listar_productos()
            p1 = prods[0]["id"]
            p2 = prods[min(1, len(prods) - 1)]["id"]
            p3 = prods[min(2, len(prods) - 1)]["id"]

        if not facturacion.listar_facturas():
            f1 = facturacion.crear_factura(
                (hoy - dt.timedelta(days=2)).strftime("%Y-%m-%d"),
                "María López",
                [
                    {"descripcion": "Café molido 250 g", "cantidad": 3, "precio_unitario": "4,00", "producto_id": p1},
                    {"descripcion": "Pan artesanal", "cantidad": 4, "precio_unitario": "1,50", "producto_id": p2},
                ],
                contacto_id=c_maria,
                fecha_vencimiento=(hoy + dt.timedelta(days=15)).strftime("%Y-%m-%d"),
                notas="Pedido semanal",
            )
            facturacion.marcar_factura_pagada(f1["id"], fecha=hoy.strftime("%Y-%m-%d"))
            facturacion.crear_factura(
                (hoy - dt.timedelta(days=1)).strftime("%Y-%m-%d"),
                "Carlos Pérez",
                [
                    {"descripcion": "Taza térmica", "cantidad": 2, "precio_unitario": "7,00", "producto_id": p3},
                    {"descripcion": "Servicio de entrega", "cantidad": 1, "precio_unitario": 3},
                ],
                contacto_id=c_carlos,
                fecha_vencimiento=(hoy + dt.timedelta(days=10)).strftime("%Y-%m-%d"),
                notas="Entrega pendiente de cobro",
            )
            conteos["facturas"] = 2

        if not nomina.listar_empleados():
            e1 = nomina.crear_empleado("Luis Ramírez", "Ayudante de tienda", 200, notas="Contrato mensual")
            nomina.crear_empleado("Ana Torres", "Atención al cliente", 260)
            # Pago del mes anterior para no alterar los presupuestos del mes en curso.
            anterior = (hoy.replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m-%d")
            nomina.registrar_pago_nomina(e1, anterior, concepto="Salario mensual")
            conteos["empleados"] = 2
    except Exception:
        pass


def _demo_personal(hoy: dt.date, conteos: dict[str, int]) -> None:
    for idx, (y, m) in enumerate(_meses_recientes(4, hoy)):
        rng = random.Random(2000 + y * 12 + m)
        models.crear_ingreso(_fecha(y, m, 25 if idx % 2 else 1, hoy), "Sueldo mensual", 850, "Sueldo")
        if rng.random() < 0.4:
            models.crear_ingreso(_fecha(y, m, rng.randint(5, 20), hoy), "Bono de productividad", _monto(rng, 40, 90), "Bonos")
        for _ in range(rng.randint(6, 9)):
            desc, cat, mn, mx = rng.choice([
                ("Mercado semanal", "Comida", 18, 45),
                ("Almuerzo en el trabajo", "Comida", 4, 10),
                ("Guagua / transporte", "Transporte", 1, 4),
                ("Taxi", "Transporte", 5, 12),
                ("Cine", "Ocio", 6, 14),
                ("Suscripción streaming", "Ocio", 8, 12),
                ("Farmacia", "Salud", 5, 25),
                ("Artículos de limpieza", "Otros", 4, 15),
            ])
            models.crear_egreso(_fecha(y, m, rng.randint(1, 28), hoy), desc, _monto(rng, mn, mx), cat)
        models.crear_egreso(_fecha(y, m, 5, hoy), "Alquiler de la vivienda", 220, "Vivienda")

    _presupuestos_actuales(conteos, {"Comida": 1.15, "Transporte": 1.1, "Ocio": 0.85})
    _recurrente(conteos, "ingreso", "Sueldo mensual", 850, "Sueldo", dias=7)
    _recurrente(conteos, "egreso", "Alquiler de la vivienda", 220, "Vivienda", dias=4)
    _recurrente(conteos, "egreso", "Suscripción streaming", 10, "Ocio", dias=12)


def _demo_hogar(hoy: dt.date, conteos: dict[str, int]) -> None:
    for idx, (y, m) in enumerate(_meses_recientes(4, hoy)):
        rng = random.Random(3000 + y * 12 + m)
        models.crear_ingreso(_fecha(y, m, 1, hoy), "Aporte de Ana", 300, "Aporte")
        models.crear_ingreso(_fecha(y, m, 15, hoy), "Aporte de Luis", 260, "Aporte")
        gastos = [
            ("Mercado del mes", "Comida", 3, 35, 70),
            ("Electricidad", "Servicios", 1, 20, 40),
            ("Agua y gas", "Servicios", 1, 8, 15),
            ("Internet del hogar", "Servicios", 1, 20, 25),
            ("Artículos de la casa", "Casa", 2, 8, 25),
            ("Colegio de los niños", "Educación", 1, 25, 40),
            ("Farmacia", "Salud", 1, 6, 20),
            ("Salida familiar", "Ocio", 1, 12, 30),
        ]
        for desc, cat, veces, mn, mx in gastos:
            for _ in range(veces):
                models.crear_egreso(_fecha(y, m, rng.randint(1, 28), hoy), desc, _monto(rng, mn, mx), cat)

    _presupuestos_actuales(conteos, {"Comida": 1.1, "Servicios": 0.95, "Casa": 1.2})
    _recurrente(conteos, "egreso", "Internet del hogar", 22, "Servicios", dias=6)
    _recurrente(conteos, "egreso", "Alquiler / vivienda", 180, "Casa", dias=3)


def _demo_inversiones(hoy: dt.date, conteos: dict[str, int]) -> None:
    if not models.listar_activos():
        models.crear_activo("Apple Inc.", tipo="accion", simbolo="AAPL", cantidad=5, precio_compra=150, precio_actual=195,
                            notas="Acciones compradas a través del bróker")
        models.crear_activo("Fondo indexado S&P 500", tipo="fondo", simbolo="SPX", cantidad=12, precio_compra=100,
                            precio_actual=118.5, notas="Aporte mensual automatizado")
        models.crear_activo("Bono del Estado", tipo="otro", simbolo="BONO", cantidad=20, precio_compra=50, precio_actual=51.25)
        conteos["activos"] = 3
    for y, m in _meses_recientes(4, hoy):
        rng = random.Random(4000 + y * 12 + m)
        models.crear_ingreso(_fecha(y, m, 15, hoy), "Dividendos Apple", _monto(rng, 8, 16), "Dividendos")
        if rng.random() < 0.6:
            models.crear_ingreso(_fecha(y, m, 20, hoy), "Intereses del bono", _monto(rng, 5, 12), "Intereses")
        models.crear_egreso(_fecha(y, m, 2, hoy), "Comisión del bróker", _monto(rng, 2, 6), "Comisiones")
        models.crear_egreso(_fecha(y, m, 10, hoy), "Aporte al fondo", 100, "Otros")
    _presupuestos_actuales(conteos, {"Comisiones": 1.1})
    _recurrente(conteos, "egreso", "Aporte mensual al fondo", 100, "Otros", dias=8)


def _demo_cripto(hoy: dt.date, conteos: dict[str, int]) -> None:
    if not models.listar_activos():
        btc = models.crear_activo("Bitcoin", tipo="cripto", simbolo="BTC", cantidad=0.05, precio_compra=60000,
                                  precio_actual=64500, notas="Guardado en monedero personal")
        eth = models.crear_activo("Ethereum", tipo="cripto", simbolo="ETH", cantidad=0.8, precio_compra=2800,
                                  precio_actual=3050)
        models.crear_activo("Tether", tipo="cripto", simbolo="USDT", cantidad=250, precio_compra=1, precio_actual=1)
        # Movimientos de precio para que el histórico de la cartera tenga datos.
        try:
            models.actualizar_precio_activo(btc, 66800)
            models.actualizar_precio_activo(eth, 3180)
            models.actualizar_precio_activo(eth, 3050)
        except ValueError:
            pass
        conteos["activos"] = 3
    for y, m in _meses_recientes(4, hoy):
        rng = random.Random(5000 + y * 12 + m)
        models.crear_ingreso(_fecha(y, m, 12, hoy), "Recompensas de staking ETH", _monto(rng, 4, 12), "Staking")
        if rng.random() < 0.5:
            models.crear_ingreso(_fecha(y, m, 22, hoy), "Recompensas de referidos", _monto(rng, 2, 8), "Recompensas")
        models.crear_egreso(_fecha(y, m, 6, hoy), "Comisión de compra", _monto(rng, 1, 5), "Comisiones")
    _presupuestos_actuales(conteos, {"Comisiones": 1.1})
    _recurrente(conteos, "ingreso", "Recompensas de staking ETH", 8, "Staking", dias=9)


def cargar_datos_ejemplo(kind_id: str = "negocio", forzar: bool = False) -> dict[str, Any]:
    """Carga datos de demostración. Lanza ValueError si ya hay datos y no se fuerza."""
    if not forzar and hay_datos():
        raise ValueError(
            "Este espacio ya tiene datos. Los datos de ejemplo solo se pueden cargar en un espacio vacío "
            "(o confirma que deseas agregarlos de todos modos)."
        )
    hoy = dt.date.today()
    conteos: dict[str, int] = {}

    def _contar_antes() -> dict[str, int]:
        return {
            "ingresos": models.contar_ingresos(),
            "egresos": models.contar_egresos(),
        }

    antes = _contar_antes()
    generadores = {
        "negocio": _demo_negocio,
        "personal": _demo_personal,
        "hogar": _demo_hogar,
        "inversiones": _demo_inversiones,
        "cripto": _demo_cripto,
    }
    fn = generadores.get(kind_id, _demo_negocio)
    fn(hoy, conteos)
    despues = _contar_antes()
    conteos["ingresos"] = despues["ingresos"] - antes["ingresos"]
    conteos["egresos"] = despues["egresos"] - antes["egresos"]
    return conteos
