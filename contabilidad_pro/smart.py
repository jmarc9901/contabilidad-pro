"""Entrada inteligente de movimientos.

Convierte una frase cotidiana en un movimiento contable:

    "Almuerzo 12,50 ayer"        -> gasto, Comida, 12.50, ayer
    "Venta 100 cliente Juan"     -> ingreso, Ventas, 100.00, hoy
    "Taxi 5"                      -> gasto, Transporte, 5.00, hoy

Sin internet, sin modelos pesados: reglas claras y diccionarios en español.
"""

from __future__ import annotations

import datetime as dt
import re
import unicodedata
from typing import Any, Iterable, Optional

from . import fechas
from .numeros import parse_numero

# ---------------------------------------------------------------------------
# Normalización
# ---------------------------------------------------------------------------

def normalizar(texto: Any) -> str:
    """Minúsculas, sin acentos y con espacios simples."""
    s = unicodedata.normalize("NFKD", str(texto or ""))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s.lower()).strip()


def _contiene_frase(texto_norm: str, frase: str) -> bool:
    return bool(re.search(rf"(?<![\w]){re.escape(frase)}(?![\w])", texto_norm))


# ---------------------------------------------------------------------------
# Palabras clave para detectar tipo de movimiento
# ---------------------------------------------------------------------------

INGRESO_PALABRAS = [
    "me pagaron", "me pago", "me pagó", "cobro", "cobré", "cobre", "venta",
    "ventas", "vendí", "vendi", "ingreso", "ingresos", "recibí", "recibi",
    "sueldo", "salario", "quincena", "bono", "bonus", "aguinaldo",
    "dividendo", "dividendos", "interés", "interes", "intereses", "staking",
    "recompensa", "recompensas", "depósito", "deposito", "abono", "ganancia",
    "ganancias", "devolución", "devolucion", "reembolso", "regalo", "comisión",
    "comision", "alquiler cobrado", "renta cobrada", "cobro de", "pago recibido",
    "transferencia recibida", "venta de", "plusvalía", "plusvalia", "airdrop",
    "cashback", "premio", "herencia", "subsidio", "pensión", "pension",
]

EGRESO_PALABRAS = [
    "gasté", "gaste", "gasto", "gastos", "compré", "compre", "compra",
    "compras", "pagué", "pague", "pago", "pagos", "factura", "recibo de",
    "salida", "pérdida", "perdida", "invertí", "inverti", "inversión",
    "inversion", "retiro", "multa", "impuesto", "impuestos", "cuota",
    "mensualidad", "colegiatura", "matrícula", "matricula", "alquiler",
    "renta", "arriendo", "hipoteca", "préstamo", "prestamo", "deuda",
]

# Palabras que, aunque aparezcan en una descripción, no deben confundir el tipo.
_PALABRAS_NEUTRAS = {"pago", "pagos"}  # se decide por contexto/categoría

# ---------------------------------------------------------------------------
# Categorías por tipo de contabilidad
# ---------------------------------------------------------------------------

_CATEGORIAS_BASE: dict[tuple[str, str], dict[str, list[str]]] = {
    ("negocio", "ingreso"): {
        "Ventas": [
            "venta", "ventas", "vendi", "cliente", "clientes", "mostrador",
            "pedido", "factura", "mercancia", "producto", "productos", "tienda",
            "caja", "contado", "mayorista", "minorista", "cobro", "cobre",
        ],
        "Servicios": [
            "servicio", "servicios", "consultoria", "asesoria", "reparacion",
            "instalacion", "mantenimiento", "mano de obra", "honorario",
            "diseno", "proyecto", "obra", "capacitacion", "clase", "curso",
            "instalacion", "soporte", "transportacion", "flete", "alquiler",
        ],
        "Otros": [],
    },
    ("negocio", "egreso"): {
        "Operativos": [
            "compra", "compre", "material", "materiales", "inventario",
            "mercancia", "insumo", "insumos", "suministro", "transporte",
            "combustible", "gasolina", "diesel", "aceite", "renta", "alquiler",
            "luz", "electricidad", "agua", "gas", "internet", "telefono",
            "movil", "celular", "mantenimiento", "reparacion", "publicidad",
            "marketing", "bolsa", "empaque", "envio", "flete", "limpieza",
            "herramienta", "equipo", "utiles", "papeleria", "viatico",
            "alimentacion", "comida", "almuerzo", "café", "cafe", "taxi",
            "bus", "guagua", "omnibus", "pasaje", "peaje", "parqueo",
            "estacionamiento", "mensajeria", "domicilio",
        ],
        "Nómina": [
            "nomina", "salario", "sueldo", "empleado", "empleados",
            "trabajador", "trabajadores", "quincena", "pago de nomina",
            "anticipo", "vacaciones", "seguridad social", "prestacion",
        ],
        "Servicios": [
            "servicio", "honorario", "contador", "contabilidad", "abogado",
            "gestoria", "gestoria", "banco", "comision", "comisiones",
            "mensajeria", "telefonia", "hosting", "dominio", "software",
            "suscripcion", "seguro", "auditoria", "consultoria",
        ],
        "Otros": [
            "impuesto", "impuestos", "multa", "prestamo", "interes",
            "donacion", "regalo", "retiro", "perdida",
        ],
    },
    ("personal", "ingreso"): {
        "Sueldo": ["sueldo", "salario", "nomina", "quincena", "pago de sueldo", "trabajo"],
        "Bonos": ["bono", "bonus", "comision", "aguinaldo", "extra", "incentivo", "prima", "regalo"],
        "Otros": ["dividendo", "interes", "venta", "reembolso", "devolucion", "prestamo", "ayuda"],
    },
    ("personal", "egreso"): {
        "Comida": [
            "comida", "almuerzo", "desayuno", "cena", "merienda", "mercado",
            "supermercado", "super", "restaurante", "cafeteria", "cafe", "pan",
            "leche", "huevo", "carne", "pollo", "pescado", "arroz", "frijoles",
            "frijol", "habichuela", "vegetal", "vegetales", "fruta", "frutas",
            "vianda", "viandas", "aceite", "azucar", "sal", "snack", "pizza",
            "hamburguesa", "refresco", "agua", "cerveza", "bebida",
        ],
        "Transporte": [
            "taxi", "bus", "guagua", "omnibus", "gasolina", "diesel",
            "combustible", "pasaje", "transporte", "estacionamiento", "parqueo",
            "peaje", "bici", "mototaxi", "bicitaxi", "carro", "auto",
            "mantenimiento", "reparacion", "aceite", "neumatico", "llanta",
        ],
        "Vivienda": [
            "renta", "alquiler", "arriendo", "luz", "electricidad", "agua",
            "gas", "internet", "telefono", "movil", "celular", "recarga",
            "comunidad", "condominio", "hipoteca", "reparacion casa",
            "mueble", "muebles", "electrodomestico", "fregar", "basura",
        ],
        "Ocio": [
            "cine", "juego", "juegos", "streaming", "netflix", "spotify",
            "salida", "bar", "cerveza", "ron", "fiesta", "viaje", "hotel",
            "concierto", "teatro", "museo", "gimnasio", "gym", "hobby",
            "libro", "revista", "suscripcion", "parque",
        ],
        "Salud": [
            "medicina", "medicamento", "medicamentos", "farmacia", "medico",
            "consulta", "hospital", "clinica", "dentista", "odontologo",
            "analisis", "laboratorio", "seguro medico", "terapia", "psicologo",
            "gafas", "lentes", "vitamina", "vitaminas",
        ],
        "Otros": [
            "ropa", "zapatos", "regalo", "educacion", "escuela", "colegio",
            "matricula", "uniforme", "utiles", "impuesto", "multa", "banco",
            "comision", "prestamo", "deuda", "tarjeta", "donacion",
        ],
    },
    ("hogar", "ingreso"): {
        "Aporte": ["aporte", "aporte casa", "ayuda", "colaboracion", "familia"],
        "Sueldo": ["sueldo", "salario", "nomina", "quincena"],
        "Otros": ["venta", "devolucion", "reembolso", "interes", "alquiler"],
    },
    ("hogar", "egreso"): {
        "Casa": [
            "mueble", "muebles", "electrodomestico", "reparacion", "pintura",
            "limpieza", "utensilio", "cortina", "colchon", "sabana", "toalla",
            "foco", "bombillo", "candado", "herramienta", "jardin", "planta",
            "decoracion", "organizador", "closet", "puerta", "ventana",
        ],
        "Comida": [
            "comida", "almuerzo", "desayuno", "cena", "mercado", "supermercado",
            "super", "restaurante", "cafe", "pan", "leche", "huevo", "carne",
            "pollo", "pescado", "arroz", "frijoles", "habichuela", "vegetales",
            "frutas", "vianda", "aceite", "azucar", "snack", "refresco",
        ],
        "Servicios": [
            "luz", "electricidad", "agua", "gas", "internet", "telefono",
            "movil", "celular", "recarga", "basura", "comunidad", "condominio",
            "mantenimiento", "jardineria", "fumigacion",
        ],
        "Educación": [
            "escuela", "colegio", "matricula", "uniforme", "utiles", "libros",
            "cuaderno", "lapiz", "mochila", "curso", "clase", "universidad",
            "guarderia", "circulo infantil", "actividad escolar",
        ],
        "Salud": [
            "medicina", "medicamento", "farmacia", "medico", "consulta",
            "hospital", "dentista", "analisis", "seguro medico", "vitaminas",
        ],
        "Ocio": [
            "cine", "streaming", "netflix", "spotify", "salida", "bar",
            "fiesta", "viaje", "hotel", "parque", "juguete", "juguetes",
            "cumpleanos", "gimnasio", "gym",
        ],
        "Otros": [
            "ropa", "zapatos", "regalo", "impuesto", "multa", "prestamo",
            "deuda", "tarjeta", "donacion", "mascota", "perro", "gato",
        ],
    },
    ("inversiones", "ingreso"): {
        "Dividendos": ["dividendo", "dividendos", "reparto"],
        "Intereses": ["interes", "intereses", "cupon", "rendimiento", "renta fija"],
        "Ganancias": ["ganancia", "ganancias", "venta", "vendi", "plusvalia", "realizado"],
        "Otros": ["bono", "regalo", "devolucion"],
    },
    ("inversiones", "egreso"): {
        "Comisiones": ["comision", "comisiones", "corretaje", "broker", "fee", "custodia", "gestion"],
        "Impuestos": ["impuesto", "impuestos", "retencion", "tasa"],
        "Otros": ["compra", "aporte", "inversion", "deposito", "suscripcion"],
    },
    ("cripto", "ingreso"): {
        "Ganancias": ["ganancia", "ganancias", "venta", "vendi", "plusvalia", "trade", "profit"],
        "Staking": ["staking", "stake", "recompensa", "recompensas", "reward", "rendimiento", "interes"],
        "Recompensas": ["airdrop", "bono", "bonus", "cashback", "comision", "referido", "mineria"],
        "Otros": ["deposito", "transferencia", "regalo"],
    },
    ("cripto", "egreso"): {
        "Comisiones": ["comision", "comisiones", "fee", "gas", "network", "red", "retiro", "binance", "exchange"],
        "Compras": ["compra", "compre", "swap", "intercambio", "exchange", "usdt", "btc", "bitcoin", "eth", "ethereum", "inverti"],
        "Otros": ["impuesto", "perdida", "error", "envio"],
    },
}

# Categorías por defecto si el tipo de contabilidad no está en el mapa.
_CATEGORIAS_POR_DEFECTO = {
    ("negocio", "ingreso"): _CATEGORIAS_BASE[("negocio", "ingreso")],
    ("negocio", "egreso"): _CATEGORIAS_BASE[("negocio", "egreso")],
    ("personal", "ingreso"): _CATEGORIAS_BASE[("personal", "ingreso")],
    ("personal", "egreso"): _CATEGORIAS_BASE[("personal", "egreso")],
    ("hogar", "ingreso"): _CATEGORIAS_BASE[("hogar", "ingreso")],
    ("hogar", "egreso"): _CATEGORIAS_BASE[("hogar", "egreso")],
    ("inversiones", "ingreso"): _CATEGORIAS_BASE[("inversiones", "ingreso")],
    ("inversiones", "egreso"): _CATEGORIAS_BASE[("inversiones", "egreso")],
    ("cripto", "ingreso"): _CATEGORIAS_BASE[("cripto", "ingreso")],
    ("cripto", "egreso"): _CATEGORIAS_BASE[("cripto", "egreso")],
}


def _mapa_categorias(kind_id: str, tipo: str) -> dict[str, list[str]]:
    return _CATEGORIAS_BASE.get((kind_id, tipo), _CATEGORIAS_BASE.get(("negocio", tipo), {}))


def sugerir_categoria(
    texto: str,
    tipo: str,
    kind_id: str = "negocio",
    disponibles: Optional[Iterable[str]] = None,
    *,
    permitir_otros: bool = True,
) -> tuple[str, float]:
    """Devuelve ``(categoría, puntuación)`` según palabras clave."""
    norm = normalizar(texto)
    mapa = _mapa_categorias(kind_id, tipo)
    if not mapa:
        return ("Otros", 0.0)

    disponibles_lista = [str(c) for c in disponibles] if disponibles else []
    por_norm = {normalizar(c): c for c in disponibles_lista}

    mejor_cat = ""
    mejor_score = 0.0
    for categoria, palabras in mapa.items():
        if categoria == "Otros":
            continue
        score = 0.0
        for palabra in palabras:
            p = normalizar(palabra)
            if not p:
                continue
            if _contiene_frase(norm, p):
                score += max(1.0, len(p) / 4.0)
        if score > mejor_score:
            mejor_score = score
            mejor_cat = categoria

    if mejor_cat and mejor_score > 0:
        if disponibles_lista:
            if normalizar(mejor_cat) in por_norm:
                return por_norm[normalizar(mejor_cat)], mejor_score
            # Categoría conocida pero no existe en este espacio: usar la
            # disponible más parecida o "Otros".
            for disp in disponibles_lista:
                if normalizar(disp) in normalizar(mejor_cat) or normalizar(mejor_cat) in normalizar(disp):
                    return disp, mejor_score
        else:
            return mejor_cat, mejor_score

    if disponibles_lista:
        for disp in disponibles_lista:
            if normalizar(disp) == "otros":
                return disp, 0.0
        return disponibles_lista[0], 0.0
    return ("Otros" if permitir_otros else (next(iter(mapa)) or "Otros")), 0.0


# ---------------------------------------------------------------------------
# Extracción de partes
# ---------------------------------------------------------------------------

_MONEDAS_RE = r"(?:\$|usdt|usd|cup|mlc|euros|euro|eur|btc|soles|pesos)"
_NUM_RE = r"(?:\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?)"

_FECHA_PATRONES: list[tuple[str, re.Pattern[str]]] = [
    ("iso", re.compile(r"\b\d{4}[-/]\d{1,2}[-/]\d{1,2}\b")),
    ("dmy", re.compile(r"\b\d{1,2}\s?[/\-]\s?\d{1,2}(?:\s?[/\-]\s?\d{2,4})?\b")),
    ("texto", re.compile(
        r"\b\d{1,2}\s+de\s+(?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|"
        r"septiembre|setiembre|octubre|noviembre|diciembre)(?:\s+de\s+\d{2,4})?\b",
        re.IGNORECASE,
    )),
    ("relativa", re.compile(
        r"\b(?:hoy|ayer|anteayer|mañana|pasado mañana)\b", re.IGNORECASE
    )),
    ("hace", re.compile(
        r"\bhace\s+\d+\s+(?:días?|dias?|semanas?|meses?|años?|anos?)\b", re.IGNORECASE
    )),
    ("dia_semana", re.compile(
        r"\b(?:lunes|martes|miércoles|miercoles|jueves|viernes|sábado|sabado|domingo)\b",
        re.IGNORECASE,
    )),
]

_CONTACTO_RE = re.compile(
    r"(?:\b(?:a|para|de|cliente|proveedor)\s+)([A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?:\s+[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+){0,2})"
)

_NOMBRES_QUE_NO_SON_CONTACTO = {
    "hoy", "ayer", "anteayer", "manana", "mañana", "enero", "febrero", "marzo",
    "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
    "noviembre", "diciembre", "lunes", "martes", "miercoles", "jueves",
    "viernes", "sabado", "domingo", "casa", "personal", "negocio", "cripto",
    "inversiones", "comida", "transporte", "vivienda", "ocio", "salud",
    "ventas", "servicios", "operativos", "nomina", "otros", "pesos", "dolares",
}


def extraer_fecha(texto: str, base: Optional[dt.date] = None) -> tuple[Optional[str], Optional[str], str]:
    """Devuelve ``(fecha_iso, texto_fecha, texto_sin_fecha)``."""
    base = base or fechas.hoy()
    restante = texto
    for _nombre, patron in _FECHA_PATRONES:
        m = patron.search(restante)
        if not m:
            continue
        crudo = m.group(0)
        try:
            iso = fechas.parse_fecha(crudo, base)
        except ValueError:
            continue
        restante = (restante[: m.start()] + " " + restante[m.end():]).strip()
        return iso, crudo, restante
    return None, None, texto


def extraer_contacto(texto: str) -> tuple[Optional[str], str]:
    """Extrae un nombre propio tras ``a/para/de/cliente/proveedor``."""
    for m in _CONTACTO_RE.finditer(texto):
        nombre = m.group(1).strip()
        if normalizar(nombre) in _NOMBRES_QUE_NO_SON_CONTACTO:
            continue
        if len(nombre) < 2:
            continue
        restante = (texto[: m.start()] + " " + texto[m.end():]).strip()
        return nombre, restante
    return None, texto


def extraer_monto(texto: str) -> tuple[Optional[float], Optional[str], str]:
    """Extrae el monto más probable y devuelve ``(monto, token, texto_sin_monto)``.

    Si hay varios números, prefiere el que lleva símbolo de moneda o decimales;
    en empate, el último (lo habitual al escribir "2 almuerzos 25").
    """
    # Primero: moneda explícita ($, USD, CUP...) antes o después del número.
    con_moneda = re.compile(
        rf"(?P<pre>{_MONEDAS_RE})\s*(?P<num>{_NUM_RE})|(?P<num2>{_NUM_RE})\s*(?P<post>{_MONEDAS_RE})",
        re.IGNORECASE,
    )
    candidatos: list[tuple[int, int, str, float, bool]] = []
    for m in con_moneda.finditer(texto):
        token = m.group("num") or m.group("num2")
        try:
            valor = parse_numero(token)
        except ValueError:
            continue
        candidatos.append((m.start(), m.end(), m.group(0), valor, True))

    # Si ya hay candidatos con moneda, nos quedamos con el último.
    if candidatos:
        inicio, fin, token, valor, _ = candidatos[-1]
        restante = (texto[:inicio] + " " + texto[fin:]).strip()
        return valor, token, restante

    # Números sueltos: evitar los que forman parte de fechas (ya se quitaron
    # antes) o de horas (12:30).
    patron = re.compile(rf"(?<![\w:])({_NUM_RE})(?![\w:])")
    sueltos: list[tuple[int, int, str, float, bool]] = []
    for m in patron.finditer(texto):
        token = m.group(1)
        try:
            valor = parse_numero(token)
        except ValueError:
            continue
        tiene_decimal = bool(re.search(r"[.,]\d{1,2}$", token))
        sueltos.append((m.start(), m.end(), token, valor, tiene_decimal))
    if not sueltos:
        return None, None, texto

    con_decimal = [c for c in sueltos if c[4]]
    elegido = con_decimal[-1] if con_decimal else sueltos[-1]
    inicio, fin, token, valor, _ = elegido
    restante = (texto[:inicio] + " " + texto[fin:]).strip()
    return valor, token, restante


def detectar_tipo(texto: str, por_defecto: str = "egreso") -> tuple[str, float]:
    """Detecta si la frase habla de un ingreso o de un egreso."""
    norm = normalizar(texto)
    score_ing = sum(max(1.0, len(normalizar(p)) / 5.0) for p in INGRESO_PALABRAS if _contiene_frase(norm, p))
    score_eg = 0.0
    for p in EGRESO_PALABRAS:
        if normalizar(p) in _PALABRAS_NEUTRAS:
            continue
        if _contiene_frase(norm, p):
            score_eg += max(1.0, len(normalizar(p)) / 5.0)

    # "pago de cliente" / "pago de venta" suele ser un ingreso.
    if re.search(r"\bpago (?:de|del) (?:cliente|venta|servicio|factura)", norm):
        score_ing += 2.0
    # Empezar con un verbo de cobro/venta define el tipo aunque luego aparezca
    # "factura" u otra palabra asociada a gastos ("Cobro factura 200 a María").
    if re.match(r"^(?:cobro|cobre|cobré|me pagaron|me pag[oó]|recib[ií]|venta|vend[ií]|ingreso|dep[oó]sito|abono)\b", norm):
        score_ing += 2.5
    if re.match(r"^(?:pagu[eé]|pago|gast[eé]|gasto|compr[eé]|compra|egreso|retiro|invert[ií])\b", norm):
        score_eg += 2.0
    # "pago a proveedor" / "pago de luz" es egreso.
    if re.search(r"\bpago (?:a|de|del) (?:proveedor|luz|agua|internet|renta|alquiler|servicio)", norm):
        score_eg += 2.0

    if score_ing > score_eg:
        return "ingreso", min(1.0, 0.5 + score_ing / 10)
    if score_eg > score_ing:
        return "egreso", min(1.0, 0.5 + score_eg / 10)
    return (por_defecto if por_defecto in ("ingreso", "egreso") else "egreso"), 0.0


_VERBOS_INICIALES = (
    "gaste", "gasté", "pague", "pagué", "compre", "compré", "vendi", "vendí",
    "recibi", "recibí", "cobre", "cobré", "ingreso", "egreso", "gasto", "compra",
    "venta", "pago", "abono", "deposito", "depósito",
)
_PALABRAS_RELLENO = {"en", "para", "a", "de", "del", "por", "la", "el", "los", "las", "un", "una", "unos", "unas", "mi", "mis", "al"}


def limpiar_descripcion(texto: str) -> str:
    """Quita relleno y signos para dejar una descripción corta y legible."""
    original = re.sub(r"\s+", " ", texto or "").strip(" .,;:-")
    s = original
    # Quitar verbo inicial (con o sin tilde) si quedan más palabras.
    s = re.sub(
        r"^(?:gast[eé]|gasto|pagu[eé]|pago|compr[eé]|compra|vend[ií]|venta|"
        r"recib[ií]|recibo|cobr[eé]|cobro|anot[eé]|registr[eé]|abono|"
        r"dep[oó]sito|ingreso|egreso)\s+",
        "",
        s,
        flags=re.IGNORECASE,
    )
    palabras = s.split()
    # Quitar relleno al inicio/final.
    while len(palabras) > 1 and normalizar(palabras[0]) in _PALABRAS_RELLENO:
        palabras = palabras[1:]
    while len(palabras) > 1 and normalizar(palabras[-1]) in _PALABRAS_RELLENO:
        palabras = palabras[:-1]
    s = " ".join(palabras).strip(" .,;:-")
    if not s:
        # Si todo era relleno, conservar una versión mínima del original.
        s = original
    if not s:
        return ""
    return s[0].upper() + s[1:]


# ---------------------------------------------------------------------------
# Parser principal
# ---------------------------------------------------------------------------

def parse_movimiento(
    texto: str,
    *,
    tipo_default: str = "egreso",
    kind_id: str = "negocio",
    categorias: Optional[dict[str, Iterable[str]]] = None,
    base: Optional[dt.date] = None,
) -> dict[str, Any]:
    """Interpreta una frase y devuelve un movimiento sugerido.

    Claves del resultado: ``tipo``, ``monto``, ``monto_centavos``,
    ``descripcion``, ``categoria``, ``fecha``, ``contacto``, ``confianza``,
    ``texto`` y ``valido``.
    """
    original = str(texto or "").strip()
    base = base or fechas.hoy()
    fecha_iso = base.strftime("%Y-%m-%d")
    fecha_explicita = False

    # 1) Fecha explícita (se quita antes de buscar montos).
    iso, _crudo_fecha, sin_fecha = extraer_fecha(original, base)
    if iso:
        fecha_iso = iso
        fecha_explicita = True
    trabajo = sin_fecha

    # 2) Contacto (se quita para que no confunda al monto).
    contacto, trabajo = extraer_contacto(trabajo)

    # 3) Tipo de movimiento.
    tipo, conf_tipo = detectar_tipo(trabajo, tipo_default)
    if conf_tipo == 0.0:
        # Si no hay pista textual, el tipo por defecto manda.
        tipo = tipo_default if tipo_default in ("ingreso", "egreso") else "egreso"

    # 4) Monto.
    monto, token_monto, sin_monto = extraer_monto(trabajo)
    if token_monto:
        # Quitar también la moneda que acompañaba al token.
        trabajo = sin_monto

    # 5) Categoría.
    cats_tipo = None
    if categorias:
        cats_tipo = categorias.get(tipo)
    cat_sugerida, score_cat = sugerir_categoria(trabajo, tipo, kind_id, cats_tipo)
    if score_cat == 0.0:
        # Probar con el texto completo (incluye palabras de tipo como "venta").
        cat_sugerida, score_cat = sugerir_categoria(original, tipo, kind_id, cats_tipo)

    # 6) Descripción.
    descripcion = limpiar_descripcion(trabajo)
    if not descripcion:
        descripcion = cat_sugerida if cat_sugerida and normalizar(cat_sugerida) != "otros" else ""
    if not descripcion:
        descripcion = "Ingreso" if tipo == "ingreso" else "Gasto"

    monto_valido = monto is not None and monto > 0
    confianza = 0.35
    if monto_valido:
        confianza += 0.30
    if score_cat > 0:
        confianza += 0.15
    if conf_tipo > 0:
        confianza += 0.10
    if fecha_explicita:
        confianza += 0.05
    if contacto:
        confianza += 0.05
    confianza = round(min(1.0, confianza), 2)

    return {
        "tipo": tipo,
        "monto": round(float(monto), 2) if monto_valido else None,
        "monto_centavos": int(round(float(monto) * 100)) if monto_valido else None,
        "descripcion": descripcion,
        "categoria": cat_sugerida,
        "fecha": fecha_iso,
        "contacto": contacto,
        "confianza": confianza,
        "texto": original,
        "valido": bool(monto_valido and descripcion),
        "categoria_reconocida": score_cat > 0,
    }


def resumen_parse(resultado: dict[str, Any], currency: str = "$", dec: int = 2) -> str:
    """Frase legible para la vista previa de la entrada rápida."""
    tipo = "Ingreso" if resultado.get("tipo") == "ingreso" else "Gasto"
    monto = resultado.get("monto")
    fecha = fechas.formatear_fecha(resultado.get("fecha"), "%d/%m/%Y")
    if monto is None:
        return "Escriba una descripción y un monto, por ejemplo: Almuerzo 12,50"
    from .numeros import formatear_moneda

    partes = [
        tipo,
        formatear_moneda(monto, currency, dec),
        resultado.get("categoria") or "Otros",
        fecha,
    ]
    if resultado.get("contacto"):
        partes.append(f"con {resultado['contacto']}")
    return " · ".join(partes)
