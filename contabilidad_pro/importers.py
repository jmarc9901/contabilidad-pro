"""Importación inteligente de movimientos desde CSV.

Pensado para extractos bancarios y hojas de cálculo exportadas por el usuario:

* Detecta automáticamente codificación (UTF-8, Windows-1252, Latin-1),
  delimitador (coma, punto y coma, tabulador, barra vertical) y si hay fila
  de encabezados.
* Sugiere qué columna corresponde a fecha, descripción, monto, categoría,
  notas y contacto.
* Informa fila por fila de los errores, sin abortar toda la importación.
* Evita duplicados evidentes y puede crear contactos nuevos.
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import re
from pathlib import Path
from typing import Any, Optional

from . import fechas, models, numeros

# ---------------------------------------------------------------------------
# Detección de formato
# ---------------------------------------------------------------------------

ENCODINGS = ("utf-8-sig", "utf-8", "cp1252", "latin-1")
DELIMITADORES = (",", ";", "\t", "|")


def detectar_encoding(raw: bytes) -> str:
    if raw.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"
    for enc in ("utf-8", "cp1252", "latin-1"):
        try:
            raw.decode(enc)
            return enc
        except UnicodeDecodeError:
            continue
    return "latin-1"


def _leer_texto(path: Any, encoding: Optional[str] = None) -> tuple[str, str]:
    raw = Path(path).read_bytes()
    enc = encoding or detectar_encoding(raw)
    try:
        return raw.decode(enc), enc
    except (UnicodeDecodeError, LookupError):
        return raw.decode("latin-1", errors="replace"), "latin-1"


def detectar_delimitador(muestra: str) -> str:
    """Elige el delimitador que produce columnas más consistentes."""
    lineas = [ln for ln in muestra.splitlines() if ln.strip()][:25]
    if not lineas:
        return ","
    mejor = ","
    mejor_puntaje = -1.0
    for delim in DELIMITADORES:
        try:
            filas = list(csv.reader(io.StringIO("\n".join(lineas)), delimiter=delim))
        except csv.Error:
            continue
        filas = [f for f in filas if f]
        if not filas:
            continue
        conteos = [len(f) for f in filas]
        columnas = max(conteos)
        if columnas <= 1:
            puntaje = 0.0
        else:
            moda = max(set(conteos), key=conteos.count)
            consistencia = conteos.count(moda) / len(conteos)
            puntaje = columnas * consistencia
            if delim == "\t" and columnas > 1:
                puntaje += 0.25  # el tabulador es una señal fuerte
        if puntaje > mejor_puntaje:
            mejor_puntaje = puntaje
            mejor = delim
    return mejor


_RE_FECHA = re.compile(
    r"^\s*(?:\d{4}[-/.]\d{1,2}[-/.]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4})"
    r"(?:\s+\d{1,2}:\d{2}(?::\d{2})?)?\s*$"
)
_RE_NUM = re.compile(r"^\s*[(\-+]?[\s$€£¥]*\d[\d.,\s]*[)\-]?\s*[%]?\s*$")


def _parece_fecha(valor: str) -> bool:
    v = (valor or "").strip()
    if not v:
        return False
    if _RE_FECHA.match(v):
        solo = re.split(r"\s+", v)[0]
        formato = "ymd" if re.match(r"^\d{4}", solo) else "dmy"
        try:
            parse_fecha_celda(solo, formato)
        except ValueError:
            return False
        return True
    low = v.lower()
    if any(m in low for m in fechas.MESES) and any(ch.isdigit() for ch in low):
        return True
    return False


def _parece_numero(valor: str) -> bool:
    v = (valor or "").strip()
    if not v or _parece_fecha(v):
        return False
    if not _RE_NUM.match(v):
        return False
    try:
        numeros.parse_numero(v)
        return True
    except ValueError:
        return False


_SINONIMOS: dict[str, set[str]] = {
    "fecha": {"fecha", "date", "dia", "f", "fecha movimiento", "fecha de movimiento", "fecha operacion", "fecha valor"},
    "descripcion": {
        "descripcion", "concepto", "detalle", "descripcion del movimiento", "motivo",
        "movimiento", "operacion", "referencia", "nombre", "item", "producto",
    },
    "monto": {"monto", "importe", "valor", "total", "precio", "monto total", "cantidad", "debe", "haber", "importe total"},
    "categoria": {"categoria", "rubro", "category", "tipo categoria", "clasificacion"},
    "notas": {"notas", "nota", "observaciones", "observacion", "comentario", "comentarios", "nota adicional"},
    "contacto": {"contacto", "cliente", "proveedor", "tercero", "persona", "beneficiario", "entidad", "contraparte"},
    "tipo": {"tipo", "tipo movimiento", "clase", "naturaleza"},
}

_PALABRAS_ENCABEZADO = {
    "fecha", "date", "descripcion", "concepto", "detalle", "monto", "importe", "valor",
    "total", "categoria", "notas", "contacto", "cliente", "proveedor", "tipo",
}


def _norm(s: str) -> str:
    s = (s or "").strip().lower()
    for a, b in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u"), ("ü", "u"), ("ñ", "n")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s)


def _es_encabezado(filas: list[list[str]]) -> bool:
    if not filas:
        return False
    primera = list(filas[0])
    otras = filas[1:6]
    celdas = [c.strip() for c in primera if c.strip()]
    if not celdas:
        return False
    # 1) Nombres de columna conocidos.
    if any(_norm(c) in _PALABRAS_ENCABEZADO for c in celdas):
        return True
    # 2) Una sola fila: será encabezado si la mayoría son textos (no fecha/número).
    if not otras:
        sin_dato = sum(1 for c in celdas if not _parece_fecha(c) and not _parece_numero(c))
        return sin_dato >= max(1, (len(celdas) + 1) // 2)
    # 3) Alguna columna con título de texto y debajo datos de fecha o número.
    for col, titulo in enumerate(primera):
        titulo = (titulo or "").strip()
        if not titulo or _parece_fecha(titulo) or _parece_numero(titulo):
            continue
        valores = [(f[col] or "").strip() for f in otras if col < len(f) and (f[col] or "").strip()]
        if not valores:
            continue
        datos_ok = sum(1 for v in valores if _parece_fecha(v) or _parece_numero(v))
        if datos_ok / len(valores) >= 0.6:
            return True
    return False


def leer_csv(
    path: Any,
    *,
    encoding: Optional[str] = None,
    delimiter: Optional[str] = None,
    max_filas: Optional[int] = None,
) -> dict[str, Any]:
    """Lee un CSV y devuelve encabezados, filas y metadatos detectados."""
    texto, enc = _leer_texto(path, encoding)
    delim = delimiter or detectar_delimitador(texto)
    lector = csv.reader(io.StringIO(texto), delimiter=delim)
    filas = [list(f) for f in lector]
    filas = [f for f in filas if any((c or "").strip() for c in f)]
    if not filas:
        return {"headers": [], "rows": [], "encoding": enc, "delimiter": delim, "has_header": True, "total_filas": 0}

    tiene_encabezado = _es_encabezado(filas)
    ancho = max(len(f) for f in filas)
    if tiene_encabezado:
        headers = [(c or "").strip() or f"Columna {i + 1}" for i, c in enumerate(filas[0])]
        # Completar encabezados cortos y desambiguar duplicados.
        while len(headers) < ancho:
            headers.append(f"Columna {len(headers) + 1}")
        vistos: dict[str, int] = {}
        for i, h in enumerate(headers):
            base = h
            n = vistos.get(base, 0) + 1
            vistos[base] = n
            if n > 1:
                headers[i] = f"{base} ({n})"
        datos = filas[1:]
    else:
        headers = [f"Columna {i + 1}" for i in range(ancho)]
        datos = filas

    datos = [(f + [""] * ancho)[:ancho] for f in datos]
    total = len(datos)
    if max_filas is not None:
        datos = datos[: max(0, int(max_filas))]
    return {
        "headers": headers,
        "rows": datos,
        "encoding": enc,
        "delimiter": delim,
        "has_header": tiene_encabezado,
        "total_filas": total,
    }


def previsualizar_csv(path: Any, max_filas: int = 15, **kwargs: Any) -> dict[str, Any]:
    return leer_csv(path, max_filas=max_filas, **kwargs)


# ---------------------------------------------------------------------------
# Mapeo de columnas
# ---------------------------------------------------------------------------

def mapear_columnas(headers: list[str], filas: Optional[list[list[str]]] = None) -> dict[str, Optional[str]]:
    """Sugiere qué columna usar para cada campo."""
    mapping: dict[str, Optional[str]] = {
        "fecha": None, "descripcion": None, "monto": None,
        "categoria": None, "notas": None, "contacto": None, "tipo": None,
    }
    usados: set[str] = set()
    normalizados = [(h, _norm(h)) for h in headers]

    for campo, sinonimos in _SINONIMOS.items():
        for h, hn in normalizados:
            if h in usados:
                continue
            if hn in sinonimos:
                mapping[campo] = h
                usados.add(h)
                break
        if mapping[campo] is None:
            # Coincidencia parcial (p. ej. "Fecha de pago", "Importe (CUP)").
            for h, hn in normalizados:
                if h in usados:
                    continue
                if any(re.search(rf"\b{re.escape(s)}\b", hn) for s in sinonimos if len(s) > 2):
                    mapping[campo] = h
                    usados.add(h)
                    break

    # Si los encabezados son genéricos (CSV sin fila de títulos), inferir por datos.
    genericos = all(_norm(h).startswith("columna") for h in headers)
    if filas and (genericos or not any(mapping[k] for k in ("fecha", "monto", "descripcion"))):
        muestra = filas[:20]
        for col, h in enumerate(headers):
            if h in usados:
                continue
            valores = [f[col] for f in muestra if col < len(f) and (f[col] or "").strip()]
            if not valores:
                continue
            f_d = sum(1 for v in valores if _parece_fecha(v)) / len(valores)
            f_n = sum(1 for v in valores if _parece_numero(v)) / len(valores)
            if mapping["fecha"] is None and f_d >= 0.6:
                mapping["fecha"] = h
                usados.add(h)
            elif mapping["monto"] is None and f_n >= 0.6:
                mapping["monto"] = h
                usados.add(h)
        for col, h in enumerate(headers):
            if h in usados:
                continue
            if mapping["descripcion"] is None:
                mapping["descripcion"] = h
                usados.add(h)
                break
    return mapping


# ---------------------------------------------------------------------------
# Parseo de celdas
# ---------------------------------------------------------------------------

def parse_fecha_celda(valor: Any, formato: str = "auto", base: Optional[dt.date] = None) -> str:
    """Convierte una celda de fecha a ISO ``AAAA-MM-DD``.

    ``formato``: ``auto`` (dd/mm + formatos ISO), ``dmy``, ``mdy`` o ``ymd``.
    """
    if isinstance(valor, dt.datetime):
        return valor.date().strftime("%Y-%m-%d")
    if isinstance(valor, dt.date):
        return valor.strftime("%Y-%m-%d")
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        # Fecha serial de Excel/Sheets (1899-12-30 como origen).
        n = float(valor)
        if 1 <= n <= 2958465:
            d = dt.date(1899, 12, 30) + dt.timedelta(days=int(n))
            return d.strftime("%Y-%m-%d")
        raise ValueError(f"Fecha inválida: {valor!r}")
    s = str(valor or "").strip()
    if not s:
        raise ValueError("Fecha vacía")
    # Quitar hora si viene como "2024-01-05 10:30:00" o "2024-01-05T10:30".
    s = re.split(r"[T ]+", s)[0] if re.match(r"^\d{4}-\d{2}-\d{2}[T ]", s) else s
    if formato == "auto":
        m = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", s)
        if m:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))).strftime("%Y-%m-%d")
        return fechas.parse_fecha(s, base=base)
    partes = re.split(r"[-/.]", s)
    if len(partes) != 3:
        if formato == "ymd" and re.fullmatch(r"\d{8}", s):
            return dt.date(int(s[:4]), int(s[4:6]), int(s[6:8])).strftime("%Y-%m-%d")
        raise ValueError(f"Fecha inválida: {valor!r}")
    a, b, c = (int(p) for p in partes)
    if formato == "dmy":
        dia, mes, anio = a, b, c
    elif formato == "mdy":
        mes, dia, anio = a, b, c
    elif formato == "ymd":
        anio, mes, dia = a, b, c
    else:
        raise ValueError("Formato de fecha inválido")
    if anio < 100:
        anio += 2000 if anio < 70 else 1900
    return dt.date(anio, mes, dia).strftime("%Y-%m-%d")


def parse_monto_celda(valor: Any, decimal: str = "auto") -> float:
    """Convierte una celda de importe en número (tolera símbolos y separadores)."""
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return float(valor)
    s = str(valor or "").strip()
    if not s:
        raise ValueError("Monto vacío")
    if decimal in (",", "."):
        limpio = re.sub(r"[^\d.,()\-+]", "", s)
        negativo = limpio.startswith("(") and limpio.endswith(")")
        limpio = limpio.strip("()")
        if decimal == ",":
            limpio = limpio.replace(".", "").replace(",", ".")
        else:
            limpio = limpio.replace(",", "")
        try:
            n = float(limpio)
        except ValueError as exc:
            raise ValueError(f"«{valor}» no es un número válido") from exc
        return -abs(n) if negativo else n
    return numeros.parse_numero(s)


# ---------------------------------------------------------------------------
# Importación
# ---------------------------------------------------------------------------

CAMPOS_IMPORTABLES = ("fecha", "descripcion", "monto", "categoria", "notas", "contacto", "tipo")


def _resolver_tipo_celda(valor: str, tipo_por_defecto: str, usar_columna_tipo: bool) -> str:
    if not usar_columna_tipo:
        return tipo_por_defecto
    v = _norm(valor)
    if not v:
        return tipo_por_defecto
    if any(p in v for p in ("ingreso", "venta", "cobro", "abono", "entrada", "deposito", "credito")):
        return "ingreso"
    if any(p in v for p in ("egreso", "gasto", "compra", "pago", "cargo", "salida", "retiro", "debito")):
        return "egreso"
    return tipo_por_defecto


def importar_movimientos(
    tipo: str,
    headers: list[str],
    filas: list[list[str]],
    mapping: dict[str, Optional[str]],
    *,
    dry_run: bool = False,
    base: Optional[dt.date] = None,
    fecha_formato: str = "auto",
    decimal: str = "auto",
    categoria_default: Optional[str] = None,
    fecha_default: Optional[str] = None,
    descripcion_default: str = "Movimiento importado",
    crear_contactos: bool = False,
    evitar_duplicados: bool = True,
    usar_columna_tipo: bool = False,
    valor_absoluto: Optional[bool] = None,
    limite_errores: int = 200,
) -> dict[str, Any]:
    """Importa filas ya leídas de un CSV como ingresos o egresos.

    Devuelve un diccionario con contadores, errores por fila y una vista previa
    de las filas válidas. Con ``dry_run=True`` no guarda nada.
    """
    if tipo not in ("ingreso", "egreso"):
        raise ValueError("Tipo de movimiento inválido")
    if valor_absoluto is None:
        valor_absoluto = tipo == "egreso"

    idx = {h: i for i, h in enumerate(headers)}

    def celda(fila: list[str], campo: str) -> str:
        col = mapping.get(campo)
        if not col or col not in idx:
            return ""
        i = idx[col]
        return (fila[i] if i < len(fila) else "") or ""

    if not mapping.get("fecha") and not fecha_default:
        raise ValueError("Debe indicar qué columna contiene la fecha (o una fecha por defecto)")
    if not mapping.get("monto"):
        raise ValueError("Debe indicar qué columna contiene el monto")
    if not mapping.get("descripcion") and not descripcion_default:
        raise ValueError("Debe indicar qué columna contiene la descripción")

    categorias_cache: dict[str, set[str]] = {
        "ingreso": set(models.nombres_categorias("ingreso")),
        "egreso": set(models.nombres_categorias("egreso")),
    }
    default_cat = (categoria_default or "").strip() or "Otros"
    contactos_cache: dict[str, int] = {}
    if not dry_run:
        for c in models.listar_contactos():
            contactos_cache.setdefault(_norm(c["nombre"]), int(c["id"]))

    resumen: dict[str, Any] = {
        "tipo": tipo,
        "total": len(filas),
        "importados": 0,
        "duplicados": 0,
        "errores": [],
        "vista_previa": [],
        "dry_run": dry_run,
    }

    for n, fila in enumerate(filas, start=1):
        try:
            tipo_fila = _resolver_tipo_celda(celda(fila, "tipo"), tipo, usar_columna_tipo)

            # --- Fecha ---
            fecha_txt = celda(fila, "fecha").strip()
            if fecha_txt:
                try:
                    fecha = parse_fecha_celda(fecha_txt, fecha_formato, base=base)
                except ValueError as exc:
                    raise ValueError(f"Fecha inválida «{fecha_txt}»") from exc
            elif fecha_default:
                fecha = parse_fecha_celda(fecha_default, "auto", base=base)
            else:
                raise ValueError("Fecha vacía")

            # --- Descripción ---
            descripcion = celda(fila, "descripcion").strip() or descripcion_default
            if not descripcion:
                raise ValueError("Descripción vacía")

            # --- Monto ---
            monto_txt = celda(fila, "monto").strip()
            if not monto_txt:
                raise ValueError("Monto vacío")
            try:
                valor = parse_monto_celda(monto_txt, decimal)
            except ValueError as exc:
                raise ValueError(f"Monto inválido «{monto_txt}»") from exc
            if valor < 0:
                if valor_absoluto or tipo_fila == "egreso":
                    valor = abs(valor)
                else:
                    raise ValueError("Monto negativo no permitido en ingresos")
            if valor <= 0:
                raise ValueError("El monto debe ser mayor a cero")
            monto_cent = int(round(valor * 100))
            monto_f = monto_cent / 100.0

            # --- Categoría ---
            categoria = celda(fila, "categoria").strip() or default_cat
            if not dry_run and categoria not in categorias_cache[tipo_fila]:
                if tipo_fila == "ingreso":
                    models.agregar_categoria_ingreso(categoria)
                else:
                    models.agregar_categoria_egreso(categoria)
                categorias_cache[tipo_fila].add(categoria)

            notas = celda(fila, "notas").strip()
            contacto_nombre = celda(fila, "contacto").strip()
            if contacto_nombre and not mapping.get("contacto"):
                contacto_nombre = ""

            # --- Duplicados ---
            duplicado = False
            if evitar_duplicados:
                tabla = "ingresos" if tipo_fila == "ingreso" else "egresos"
                existe = models.db.fetchone(
                    f"SELECT 1 FROM {tabla} WHERE fecha=? AND descripcion=? AND monto=? AND COALESCE(categoria,'Otros')=? LIMIT 1",
                    (fecha, descripcion, monto_cent, categoria),
                )
                duplicado = existe is not None

            if len(resumen["vista_previa"]) < 25:
                resumen["vista_previa"].append(
                    {
                        "fila": n,
                        "tipo": tipo_fila,
                        "fecha": fecha,
                        "descripcion": descripcion,
                        "monto": monto_cent,
                        "categoria": categoria,
                        "contacto": contacto_nombre,
                        "duplicado": duplicado,
                    }
                )

            if duplicado:
                resumen["duplicados"] += 1
                continue

            if dry_run:
                resumen["importados"] += 1
                continue

            # --- Contacto ---
            contacto_id: Optional[int] = None
            if contacto_nombre:
                clave = _norm(contacto_nombre)
                if clave in contactos_cache:
                    contacto_id = contactos_cache[clave]
                elif crear_contactos:
                    cid = models.crear_contacto(
                        contacto_nombre,
                        tipo="cliente" if tipo_fila == "ingreso" else "proveedor",
                    )
                    contactos_cache[clave] = cid
                    contacto_id = cid

            try:
                if tipo_fila == "ingreso":
                    models.crear_ingreso(fecha, descripcion, monto_f, categoria, notas, contacto_id)
                else:
                    models.crear_egreso(fecha, descripcion, monto_f, categoria, notas, contacto_id)
            except ValueError as exc:
                raise ValueError(str(exc)) from exc

            resumen["importados"] += 1
        except ValueError as exc:
            if len(resumen["errores"]) < limite_errores:
                resumen["errores"].append(
                    {"fila": n, "error": str(exc), "datos": [str(c) for c in fila[:8]]}
                )

    resumen["omitidos"] = len(resumen["errores"]) + resumen["duplicados"]
    resumen["ok"] = not resumen["errores"]
    return resumen


def exportar_plantilla(tipo: str = "ingreso", destino: Optional[Any] = None) -> Path:
    """Crea un CSV de ejemplo que el usuario puede llenar en Excel."""
    from .paths import data_dir

    tipo = "ingreso" if tipo == "ingreso" else "egreso"
    out = Path(destino) if destino else data_dir() / "exportaciones" / f"plantilla_{tipo}s.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.is_dir():
        out = out / f"plantilla_{tipo}s.csv"
    ejemplo_cat = "Ventas" if tipo == "ingreso" else "Operativos"
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["fecha", "descripcion", "monto", "categoria", "notas", "contacto"])
        w.writerow(["05/01/2026", "Ejemplo: venta de mostrador" if tipo == "ingreso" else "Ejemplo: compra de materiales",
                    "150,00", ejemplo_cat, "", "Cliente ejemplo"])
        w.writerow(["2026-01-12", "Ejemplo: servicio" if tipo == "ingreso" else "Ejemplo: transporte",
                    "45.50", ejemplo_cat, "Nota opcional", ""])
    return out
