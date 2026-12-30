"""Fechas naturales y formatos hispanos.

Permite escribir fechas como una persona: ``hoy``, ``ayer``, ``hace 3 días``,
``12/05``, ``12 de mayo`` o ``2026-05-12``. Todo se normaliza a ``YYYY-MM-DD``
(ISO), que es el formato que guarda la base de datos.
"""

from __future__ import annotations

import calendar
import datetime as dt
import re
import unicodedata
from typing import Optional

MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]
MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
DIAS_CORTOS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]

_MES_INDEX = {m: i + 1 for i, m in enumerate(MESES)}
_MES_INDEX.update({m: i + 1 for i, m in enumerate(MESES_CORTOS)})
_MES_INDEX.update({"setiembre": 9, "sept": 9})


def _norm(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", str(texto or ""))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return texto.lower().strip()


def hoy() -> dt.date:
    return dt.date.today()


def _a_iso(d: dt.date) -> str:
    return d.strftime("%Y-%m-%d")


def _fecha_valida(anio: int, mes: int, dia: int) -> dt.date:
    return dt.date(int(anio), int(mes), int(dia))


def _mes_por_nombre(nombre: str) -> Optional[int]:
    return _MES_INDEX.get(_norm(nombre).rstrip("."))


def parse_fecha(texto, base: Optional[dt.date] = None) -> str:
    """Convierte una fecha escrita por una persona a ``YYYY-MM-DD``.

    Si ``texto`` está vacío devuelve la fecha base (hoy por defecto).
    Lanza ``ValueError`` con un mensaje claro si no se entiende.
    """
    base = base or hoy()
    if isinstance(texto, dt.datetime):
        return _a_iso(texto.date())
    if isinstance(texto, dt.date):
        return _a_iso(texto)

    original = "" if texto is None else str(texto).strip()
    if not original:
        return _a_iso(base)

    s = _norm(original)
    s = s.replace("de ", " ").replace("del ", " ")
    s = re.sub(r"\s+", " ", s).strip()

    # Palabras simples
    if s in ("hoy", "ahora", "ahorita"):
        return _a_iso(base)
    if s in ("ayer",):
        return _a_iso(base - dt.timedelta(days=1))
    if s in ("anteayer", "antes de ayer", "antier"):
        return _a_iso(base - dt.timedelta(days=2))
    if s in ("mañana", "manana"):
        return _a_iso(base + dt.timedelta(days=1))
    if s in ("pasado mañana", "pasado manana"):
        return _a_iso(base + dt.timedelta(days=2))

    # hace N días / semanas / meses / años
    m = re.fullmatch(r"hace (\d+) ?(dia|dias|semana|semanas|mes|meses|ano|anos|año|años)", s)
    if m:
        n = int(m.group(1))
        unidad = m.group(2)
        if unidad.startswith("dia"):
            return _a_iso(base - dt.timedelta(days=n))
        if unidad.startswith("semana"):
            return _a_iso(base - dt.timedelta(weeks=n))
        if unidad.startswith("mes"):
            return _a_iso(sumar_meses(base, -n))
        return _a_iso(_sumar_anios(base, -n))

    # dentro de N días
    m = re.fullmatch(r"dentro de (\d+) ?(dia|dias|semana|semanas|mes|meses)", s)
    if m:
        n = int(m.group(1))
        unidad = m.group(2)
        if unidad.startswith("dia"):
            return _a_iso(base + dt.timedelta(days=n))
        if unidad.startswith("semana"):
            return _a_iso(base + dt.timedelta(weeks=n))
        return _a_iso(sumar_meses(base, n))

    # ISO y variantes numéricas
    for patron in (
        r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})",
        r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})",
        r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{2})",
    ):
        m = re.fullmatch(patron, s)
        if m:
            a, b, c = (int(x) for x in m.groups())
            if len(m.group(1)) == 4:
                anio, mes, dia = a, b, c
            elif len(m.group(3)) == 4:
                dia, mes, anio = a, b, c
            else:
                dia, mes, anio = a, b, c
                anio += 2000 if anio < 70 else 1900
            try:
                return _a_iso(_fecha_valida(anio, mes, dia))
            except ValueError as exc:
                raise ValueError(f"La fecha «{original}» no existe") from exc

    # "12/05" o "12-05" (año actual)
    m = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})", s)
    if m:
        dia, mes = int(m.group(1)), int(m.group(2))
        try:
            return _a_iso(_fecha_valida(base.year, mes, dia))
        except ValueError as exc:
            raise ValueError(f"La fecha «{original}» no existe") from exc

    # "12 de mayo" / "12 mayo 2024" / "mayo 12"
    m = re.fullmatch(r"(\d{1,2}) ([a-z]+)(?: (\d{2,4}))?", s)
    if m:
        dia = int(m.group(1))
        mes = _mes_por_nombre(m.group(2))
        if mes:
            anio = int(m.group(3)) if m.group(3) else base.year
            if anio < 100:
                anio += 2000
            try:
                return _a_iso(_fecha_valida(anio, mes, dia))
            except ValueError as exc:
                raise ValueError(f"La fecha «{original}» no existe") from exc

    m = re.fullmatch(r"([a-z]+) (\d{1,2})(?: (\d{2,4}))?", s)
    if m:
        mes = _mes_por_nombre(m.group(1))
        if mes:
            dia = int(m.group(2))
            anio = int(m.group(3)) if m.group(3) else base.year
            if anio < 100:
                anio += 2000
            try:
                return _a_iso(_fecha_valida(anio, mes, dia))
            except ValueError as exc:
                raise ValueError(f"La fecha «{original}» no existe") from exc

    # "mayo" / "mayo 2024" => primer día del mes
    m = re.fullmatch(r"([a-z]+)(?: (\d{4}))?", s)
    if m:
        mes = _mes_por_nombre(m.group(1))
        if mes:
            anio = int(m.group(2)) if m.group(2) else base.year
            return _a_iso(dt.date(anio, mes, 1))

    # Solo el día del mes actual: "12"
    m = re.fullmatch(r"(\d{1,2})", s)
    if m:
        dia = int(m.group(1))
        try:
            return _a_iso(_fecha_valida(base.year, base.month, dia))
        except ValueError as exc:
            raise ValueError(f"El día «{original}» no existe en este mes") from exc

    # Día de la semana => ocurrencia más reciente (incluido hoy)
    if s in DIAS or s in DIAS_CORTOS:
        objetivo = DIAS.index(s) if s in DIAS else DIAS_CORTOS.index(s)
        delta = (base.weekday() - objetivo) % 7
        return _a_iso(base - dt.timedelta(days=delta))

    raise ValueError(
        f"No entendí la fecha «{original}». Use por ejemplo: hoy, ayer, 12/05, "
        "12 de mayo o 2026-05-12."
    )


def parse_fecha_opcional(texto, base: Optional[dt.date] = None) -> Optional[str]:
    if texto is None or not str(texto).strip():
        return None
    return parse_fecha(texto, base)


# ---------------------------------------------------------------------------
# Utilidades de mes / rangos
# ---------------------------------------------------------------------------

def sumar_meses(fecha: Any, meses: int) -> Any:
    """Suma (o resta) meses respetando el fin de mes.

    Acepta ``datetime.date`` (devuelve ``date``) o texto ISO ``AAAA-MM-DD``
    (devuelve texto ISO).
    """
    es_texto = isinstance(fecha, str)
    if es_texto:
        fecha_d = dt.date.fromisoformat(fecha[:10])
    elif isinstance(fecha, dt.datetime):
        fecha_d = fecha.date()
    else:
        fecha_d = fecha
    total = fecha_d.year * 12 + (fecha_d.month - 1) + int(meses)
    anio, mes = divmod(total, 12)
    mes += 1
    dia = min(fecha_d.day, calendar.monthrange(anio, mes)[1])
    resultado = dt.date(anio, mes, dia)
    return resultado.strftime("%Y-%m-%d") if es_texto else resultado


def _sumar_anios(fecha: dt.date, anios: int) -> dt.date:
    anio = fecha.year + int(anios)
    dia = min(fecha.day, calendar.monthrange(anio, fecha.month)[1])
    return dt.date(anio, fecha.month, dia)


def mes_actual(base: Optional[dt.date] = None) -> str:
    base = base or hoy()
    return f"{base.year:04d}-{base.month:02d}"


def rango_mes(anio_mes: str) -> tuple[str, str]:
    """Devuelve (primer_día, último_día) de un ``YYYY-MM``."""
    anio, mes = (int(x) for x in str(anio_mes).split("-")[:2])
    ultimo = calendar.monthrange(anio, mes)[1]
    return f"{anio:04d}-{mes:02d}-01", f"{anio:04d}-{mes:02d}-{ultimo:02d}"


def sumar_meses_texto(anio_mes: str, n: int) -> str:
    anio, mes = (int(x) for x in str(anio_mes).split("-")[:2])
    d = sumar_meses(dt.date(anio, mes, 1), n)
    return f"{d.year:04d}-{d.month:02d}"


def nombre_mes(anio_mes: str, corto: bool = False, capitalizar: bool = True) -> str:
    try:
        anio, mes = (int(x) for x in str(anio_mes).split("-")[:2])
    except (ValueError, AttributeError):
        return str(anio_mes)
    nombre = (MESES_CORTOS if corto else MESES)[mes - 1]
    if capitalizar:
        nombre = nombre.capitalize()
    return f"{nombre} {anio}" if not corto else f"{nombre} {str(anio)[2:]}"


def etiqueta_mes(anio_mes: str) -> str:
    """Etiqueta compacta para gráficos: ``ene 26``."""
    return nombre_mes(anio_mes, corto=True)


def ultimos_meses(n: int = 6, base: Optional[dt.date] = None) -> list[str]:
    actual = mes_actual(base)
    return [sumar_meses_texto(actual, -i) for i in range(int(n) - 1, -1, -1)]


def rango_periodo(preset: str, base: Optional[dt.date] = None) -> tuple[str, str]:
    """Rangos rápidos: ``mes``, ``mes_anterior``, ``anio``, ``12m``, ``30d``."""
    base = base or hoy()
    if preset == "mes":
        return rango_mes(mes_actual(base))
    if preset == "mes_anterior":
        return rango_mes(sumar_meses_texto(mes_actual(base), -1))
    if preset == "anio":
        return f"{base.year:04d}-01-01", f"{base.year:04d}-12-31"
    if preset == "12m":
        inicio = sumar_meses(base.replace(day=1), -11)
        return _a_iso(inicio), _a_iso(base)
    if preset == "30d":
        return _a_iso(base - dt.timedelta(days=29)), _a_iso(base)
    if preset == "hoy":
        return _a_iso(base), _a_iso(base)
    raise ValueError("Período no válido")


def dias_entre(desde: str, hasta: str) -> int:
    try:
        d1 = dt.date.fromisoformat(str(desde)[:10])
        d2 = dt.date.fromisoformat(str(hasta)[:10])
    except (ValueError, TypeError):
        return 0
    return (d2 - d1).days


def formatear_fecha(fecha, fmt: str = "%d/%m/%Y") -> str:
    if not fecha:
        return ""
    try:
        return dt.date.fromisoformat(str(fecha)[:10]).strftime(fmt)
    except (ValueError, TypeError):
        return str(fecha)
