"""Documentos PDF: recibos profesionales y reportes del período.

``reportlab`` se importa de forma diferida: el resto de la aplicación
funciona sin él y solo se muestra un mensaje claro si se intenta generar un
PDF sin tenerlo instalado (``pip install reportlab``).
"""

from __future__ import annotations

import datetime as dt
import os
import textwrap
from pathlib import Path
from typing import Any, Optional
from xml.sax.saxutils import escape

from . import models, numeros
from .config import load_config
from .paths import data_dir, logo_path, recibos_dir

_NO_REPORTLAB = "Para generar PDF instale «reportlab»:  pip install reportlab"


def _requerir_reportlab():
    try:
        import reportlab  # noqa: F401
    except ImportError as exc:  # pragma: no cover - depende del entorno
        raise RuntimeError(_NO_REPORTLAB) from exc


def _limpiar(texto: Any) -> str:
    """Normaliza texto para las fuentes estándar de PDF (WinAnsi)."""
    s = "" if texto is None else str(texto)
    reemplazos = {
        "₿": "BTC", "\u2011": "-", "\u2010": "-", "\u2013": "-", "\u2212": "-",
        "\u00a0": " ", "\u202f": " ", "\t": "    ",
    }
    for a, b in reemplazos.items():
        s = s.replace(a, b)
    return s


def _envolver(texto: str, ancho_max: int = 80, max_lineas: int = 4) -> list[str]:
    lineas: list[str] = []
    for parrafo in _limpiar(texto).splitlines() or [""]:
        lineas.extend(textwrap.wrap(parrafo, width=ancho_max) or [""])
    if len(lineas) > max_lineas:
        lineas = lineas[:max_lineas]
        lineas[-1] = lineas[-1][: max(0, ancho_max - 1)] + "…"
    return lineas


# ---------------------------------------------------------------------------
# Recibo
# ---------------------------------------------------------------------------

def generar_pdf_recibo(recibo_id: int) -> Path:
    _requerir_reportlab()
    from reportlab.lib.colors import HexColor, white
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.units import cm
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.pdfgen import canvas

    rec = models.get_recibo(recibo_id)
    if not rec:
        raise ValueError("Recibo no encontrado")

    cfg = load_config()
    currency = str(cfg.get("currency", "$"))
    dec = int(cfg.get("decimal_places", 2))
    primary = HexColor(str(cfg.get("primary_color", "#4F46E5")))
    gris = HexColor("#64748B")
    gris_claro = HexColor("#F1F5F9")
    borde = HexColor("#CBD5E1")
    texto = HexColor("#0F172A")

    out = recibos_dir() / f"{rec['numero']}.pdf"
    c = canvas.Canvas(str(out), pagesize=letter)
    width, height = letter
    c.setTitle(f"{'Recibo' if rec['tipo'] == 'cobro' else 'Comprobante de pago'} {rec['numero']}")
    c.setAuthor(_limpiar(cfg.get("company_name", "Contabilidad Pro")))
    c.setSubject(_limpiar(rec["concepto"]))
    c.setCreator("Contabilidad Pro")

    margen = 2 * cm
    y = height - 1.8 * cm

    # ----- Encabezado: logo / monograma + datos de la empresa -----
    logo = logo_path()
    if cfg.get("company_logo"):
        ruta_cfg = Path(str(cfg["company_logo"]))
        if ruta_cfg.exists():
            logo = ruta_cfg
    logo_dibujado = False
    if logo and logo.exists():
        try:
            from PIL import Image  # type: ignore

            with Image.open(logo) as im:
                w_px, h_px = im.size
            alto = 2.1 * cm
            ancho = alto * (w_px / max(1, h_px))
            ancho = min(ancho, 5.5 * cm)
            c.drawImage(str(logo), margen, y - alto, width=ancho, height=alto, mask="auto", preserveAspectRatio=True)
            logo_dibujado = True
        except Exception:
            try:
                c.drawImage(str(logo), margen, y - 2.0 * cm, width=2.0 * cm, height=2.0 * cm, mask="auto",
                            preserveAspectRatio=True)
                logo_dibujado = True
            except Exception:
                logo_dibujado = False
    if not logo_dibujado:
        c.setFillColor(primary)
        c.roundRect(margen, y - 1.7 * cm, 1.7 * cm, 1.7 * cm, 0.3 * cm, fill=1, stroke=0)
        nombre_emp = str(cfg.get("company_name", "Mi Negocio")).strip() or "MN"
        iniciales = "".join(p[0] for p in nombre_emp.split()[:2]).upper() or "MN"
        c.setFillColor(white)
        c.setFont("Helvetica-Bold", 20)
        c.drawCentredString(margen + 0.85 * cm, y - 1.15 * cm, _limpiar(iniciales))

    x_emp = margen + 4.3 * cm
    c.setFillColor(texto)
    c.setFont("Helvetica-Bold", 15)
    c.drawString(x_emp, y - 0.25 * cm, _limpiar(cfg.get("company_name", "Mi Negocio"))[:45])
    c.setFont("Helvetica", 8.5)
    c.setFillColor(gris)
    y_emp = y - 0.72 * cm
    lineas_emp = []
    if cfg.get("company_tax_id"):
        lineas_emp.append(f"NIT / RUC / ID: {cfg['company_tax_id']}")
    if cfg.get("company_address"):
        lineas_emp.append(str(cfg["company_address"]))
    contacto_emp = []
    if cfg.get("company_phone"):
        contacto_emp.append(f"Tel: {cfg['company_phone']}")
    if cfg.get("company_email"):
        contacto_emp.append(str(cfg["company_email"]))
    if contacto_emp:
        lineas_emp.append("  ·  ".join(contacto_emp))
    for linea in lineas_emp[:3]:
        c.drawString(x_emp, y_emp, _limpiar(linea)[:70])
        y_emp -= 0.38 * cm

    # ----- Bloque derecho: tipo de documento, número y fecha -----
    titulo = "RECIBO DE COBRO" if rec["tipo"] == "cobro" else "COMPROBANTE DE PAGO"
    c.setFillColor(primary)
    c.setFont("Helvetica-Bold", 12.5)
    c.drawRightString(width - margen, y - 0.2 * cm, titulo)
    c.setFillColor(texto)
    c.setFont("Helvetica-Bold", 11)
    c.drawRightString(width - margen, y - 0.75 * cm, f"N.º {rec['numero']}")
    c.setFont("Helvetica", 9)
    c.setFillColor(gris)
    c.drawRightString(width - margen, y - 1.15 * cm, f"Fecha: {rec['fecha']}")
    if rec["metodo_pago"]:
        c.drawRightString(width - margen, y - 1.5 * cm, f"Método de pago: {_limpiar(rec['metodo_pago'])}")

    # ----- Línea divisoria -----
    y = min(y_emp, y - 1.95 * cm) - 0.25 * cm
    c.setStrokeColor(primary)
    c.setLineWidth(1.4)
    c.line(margen, y, width - margen, y)

    # ----- Datos del contacto -----
    y -= 1.0 * cm
    etiqueta = "RECIBIDO DE" if rec["tipo"] == "cobro" else "PAGADO A"
    c.setFillColor(gris)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(margen, y, etiqueta)
    c.setFillColor(texto)
    c.setFont("Helvetica-Bold", 12)
    nombre = rec["contacto_nombre"] or "—"
    c.drawString(margen, y - 0.55 * cm, _limpiar(nombre)[:60])
    linea_contacto = ""
    if rec["contacto_id"]:
        contacto = models.get_contacto(rec["contacto_id"])
        if contacto:
            partes = []
            if contacto["telefono"]:
                partes.append(f"Tel: {contacto['telefono']}")
            if contacto["email"]:
                partes.append(str(contacto["email"]))
            linea_contacto = "  ·  ".join(partes)
    if linea_contacto:
        c.setFont("Helvetica", 8.5)
        c.setFillColor(gris)
        c.drawString(margen, y - 0.95 * cm, _limpiar(linea_contacto)[:80])

    # ----- Caja de concepto -----
    y -= 1.75 * cm
    lineas_concepto = _envolver(rec["concepto"], 82, max_lineas=5)
    alto_caja = max(1.7 * cm, 0.95 * cm + 0.45 * cm * len(lineas_concepto))
    c.setFillColor(gris_claro)
    c.setStrokeColor(borde)
    c.setLineWidth(0.6)
    c.roundRect(margen, y - alto_caja, width - 2 * margen, alto_caja, 0.15 * cm, fill=1, stroke=1)
    c.setFillColor(gris)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(margen + 0.4 * cm, y - 0.5 * cm, "CONCEPTO")
    c.setFillColor(texto)
    c.setFont("Helvetica", 10.5)
    yy = y - 0.98 * cm
    for linea in lineas_concepto:
        c.drawString(margen + 0.4 * cm, yy, _limpiar(linea))
        yy -= 0.45 * cm
    y -= alto_caja + 0.6 * cm

    # ----- Panel de monto -----
    monto_cents = int(rec["monto"] or 0)
    monto_txt = numeros.formatear_moneda(monto_cents, currency, dec, centavos_entrada=True)
    letras = numeros.monto_en_letras(monto_cents, currency)
    letras = letras[:1].upper() + letras[1:]
    lineas_letras = _envolver(f"Son: {letras}.", 95, max_lineas=2)
    alto_monto = 1.45 * cm + (0.38 * cm * (len(lineas_letras) - 1))
    c.setFillColor(primary)
    c.roundRect(margen, y - alto_monto, width - 2 * margen, alto_monto, 0.2 * cm, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(margen + 0.5 * cm, y - 0.5 * cm, "MONTO TOTAL")
    c.setFont("Helvetica-Bold", 18)
    c.drawRightString(width - margen - 0.5 * cm, y - 0.95 * cm, _limpiar(monto_txt))
    c.setFont("Helvetica-Oblique", 8.5)
    yy = y - 1.3 * cm
    for linea in lineas_letras:
        c.drawString(margen + 0.5 * cm, yy, _limpiar(linea))
        yy -= 0.38 * cm
    y -= alto_monto + 0.7 * cm

    # ----- Notas -----
    if rec["notas"]:
        c.setFillColor(gris)
        c.setFont("Helvetica-Bold", 8)
        c.drawString(margen, y, "NOTAS")
        c.setFillColor(texto)
        c.setFont("Helvetica", 9.5)
        y -= 0.45 * cm
        for linea in _envolver(rec["notas"], 100, max_lineas=5):
            c.drawString(margen, y, _limpiar(linea))
            y -= 0.42 * cm
        y -= 0.3 * cm

    # ----- Firmas -----
    y_firma = max(4.2 * cm, y - 2.4 * cm)
    c.setStrokeColor(HexColor("#94A3B8"))
    c.setLineWidth(0.8)
    c.line(margen, y_firma, margen + 6.2 * cm, y_firma)
    c.line(width - margen - 6.2 * cm, y_firma, width - margen, y_firma)
    c.setFillColor(gris)
    c.setFont("Helvetica", 8.5)
    c.drawString(margen, y_firma - 0.45 * cm, "Firma / Recibí conforme")
    c.drawRightString(width - margen, y_firma - 0.45 * cm, "Entregado por")

    # ----- Pie de página -----
    c.setStrokeColor(borde)
    c.setLineWidth(0.5)
    c.line(margen, 2.15 * cm, width - margen, 2.15 * cm)
    pie = str(cfg.get("receipt_footer") or "Documento interno generado con Contabilidad Pro")
    c.setFont("Helvetica", 8)
    c.setFillColor(gris)
    c.drawCentredString(width / 2, 1.7 * cm, _limpiar(pie)[:110])
    generado = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    c.setFont("Helvetica", 7)
    c.drawCentredString(width / 2, 1.35 * cm, f"Generado el {generado} · Contabilidad Pro")
    c.save()

    models.set_recibo_pdf(recibo_id, str(out))
    return out


# ---------------------------------------------------------------------------
# Facturas
# ---------------------------------------------------------------------------

def _encabezado_documento(c, cfg: dict, titulo: str, numero: str, lineas_derecha: list[str], margen: float, width: float, height: float):
    """Dibuja logo/monograma + datos de la empresa + bloque derecho. Devuelve la coordenada y."""
    from reportlab.lib.colors import HexColor, white
    from reportlab.lib.units import cm

    primary = HexColor(str(cfg.get("primary_color", "#4F46E5")))
    gris = HexColor("#64748B")
    texto = HexColor("#0F172A")
    y = height - 1.8 * cm

    logo = logo_path()
    if cfg.get("company_logo"):
        ruta_cfg = Path(str(cfg["company_logo"]))
        if ruta_cfg.exists():
            logo = ruta_cfg
    logo_dibujado = False
    if logo and logo.exists():
        try:
            from PIL import Image  # type: ignore

            with Image.open(logo) as im:
                w_px, h_px = im.size
            alto = 2.1 * cm
            ancho = min(alto * (w_px / max(1, h_px)), 5.5 * cm)
            c.drawImage(str(logo), margen, y - alto, width=ancho, height=alto, mask="auto", preserveAspectRatio=True)
            logo_dibujado = True
        except Exception:
            try:
                c.drawImage(str(logo), margen, y - 2.0 * cm, width=2.0 * cm, height=2.0 * cm, mask="auto",
                            preserveAspectRatio=True)
                logo_dibujado = True
            except Exception:
                logo_dibujado = False
    if not logo_dibujado:
        c.setFillColor(primary)
        c.roundRect(margen, y - 1.7 * cm, 1.7 * cm, 1.7 * cm, 0.3 * cm, fill=1, stroke=0)
        nombre_emp = str(cfg.get("company_name", "Mi Negocio")).strip() or "MN"
        iniciales = "".join(p[0] for p in nombre_emp.split()[:2]).upper() or "MN"
        c.setFillColor(white)
        c.setFont("Helvetica-Bold", 20)
        c.drawCentredString(margen + 0.85 * cm, y - 1.15 * cm, _limpiar(iniciales))

    x_emp = margen + 4.3 * cm
    c.setFillColor(texto)
    c.setFont("Helvetica-Bold", 15)
    c.drawString(x_emp, y - 0.25 * cm, _limpiar(cfg.get("company_name", "Mi Negocio"))[:45])
    c.setFont("Helvetica", 8.5)
    c.setFillColor(gris)
    y_emp = y - 0.72 * cm
    lineas_emp = []
    if cfg.get("company_tax_id"):
        lineas_emp.append(f"NIT / RUC / ID: {cfg['company_tax_id']}")
    if cfg.get("company_address"):
        lineas_emp.append(str(cfg["company_address"]))
    contacto_emp = []
    if cfg.get("company_phone"):
        contacto_emp.append(f"Tel: {cfg['company_phone']}")
    if cfg.get("company_email"):
        contacto_emp.append(str(cfg["company_email"]))
    if contacto_emp:
        lineas_emp.append("  ·  ".join(contacto_emp))
    for linea in lineas_emp[:3]:
        c.drawString(x_emp, y_emp, _limpiar(linea)[:70])
        y_emp -= 0.38 * cm

    c.setFillColor(primary)
    c.setFont("Helvetica-Bold", 13)
    c.drawRightString(width - margen, y - 0.2 * cm, titulo)
    c.setFillColor(texto)
    c.setFont("Helvetica-Bold", 11)
    c.drawRightString(width - margen, y - 0.75 * cm, f"N.º {numero}")
    c.setFont("Helvetica", 9)
    c.setFillColor(gris)
    yy = y - 1.15 * cm
    for linea in lineas_derecha[:4]:
        c.drawRightString(width - margen, yy, _limpiar(linea))
        yy -= 0.36 * cm

    y = min(y_emp, yy) - 0.1 * cm
    c.setStrokeColor(primary)
    c.setLineWidth(1.4)
    c.line(margen, y, width - margen, y)
    return y


def generar_pdf_factura(factura_id: int) -> Path:
    """Genera (o regenera) el PDF de una factura y guarda su ruta."""
    _requerir_reportlab()
    from reportlab.lib.colors import HexColor, white
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.units import cm
    from reportlab.pdfgen import canvas

    from . import facturacion
    from .paths import facturas_dir

    fact = facturacion.get_factura(factura_id)
    if not fact:
        raise ValueError("Factura no encontrada")
    items = facturacion.items_factura(factura_id)

    cfg = load_config()
    currency = str(cfg.get("currency", "$"))
    dec = int(cfg.get("decimal_places", 2))
    primary = HexColor(str(cfg.get("primary_color", "#4F46E5")))
    gris = HexColor("#64748B")
    gris_claro = HexColor("#F1F5F9")
    borde = HexColor("#CBD5E1")
    texto = HexColor("#0F172A")
    verde = HexColor("#059669")
    rojo = HexColor("#DC2626")

    out = facturas_dir() / f"{fact['numero']}.pdf"
    c = canvas.Canvas(str(out), pagesize=letter)
    width, height = letter
    c.setTitle(f"Factura {fact['numero']}")
    c.setAuthor(_limpiar(cfg.get("company_name", "Contabilidad Pro")))
    c.setSubject(_limpiar(f"Factura de {fact['cliente']}"))
    c.setCreator("Contabilidad Pro")

    margen = 2 * cm
    estado_txt = facturacion.ESTADO_LABEL.get(fact["estado"], fact["estado"])
    lineas_der = [f"Fecha: {fact['fecha']}"]
    if fact["fecha_vencimiento"]:
        lineas_der.append(f"Vence: {fact['fecha_vencimiento']}")
    lineas_der.append(f"Estado: {estado_txt}")
    y = _encabezado_documento(c, cfg, "FACTURA", fact["numero"], lineas_der, margen, width, height)

    # ----- Cliente -----
    y -= 0.85 * cm
    c.setFillColor(gris)
    c.setFont("Helvetica-Bold", 8)
    c.drawString(margen, y, "FACTURAR A")
    c.setFillColor(texto)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(margen, y - 0.52 * cm, _limpiar(fact["cliente"])[:70])
    linea_cli = ""
    if fact["contacto_id"]:
        contacto = models.get_contacto(fact["contacto_id"])
        if contacto:
            partes = []
            if contacto["telefono"]:
                partes.append(f"Tel: {contacto['telefono']}")
            if "email" in contacto.keys() and contacto["email"]:
                partes.append(str(contacto["email"]))
            linea_cli = "  ·  ".join(partes)
    if linea_cli:
        c.setFont("Helvetica", 8.5)
        c.setFillColor(gris)
        c.drawString(margen, y - 0.9 * cm, _limpiar(linea_cli)[:90])
        y -= 0.3 * cm

    def _dibujar_pie(numero_pagina: int) -> None:
        c.setStrokeColor(borde)
        c.setLineWidth(0.5)
        c.line(margen, 2.15 * cm, width - margen, 2.15 * cm)
        pie = str(cfg.get("receipt_footer") or "Documento interno generado con Contabilidad Pro")
        c.setFont("Helvetica", 8)
        c.setFillColor(gris)
        c.drawCentredString(width / 2, 1.7 * cm, _limpiar(pie)[:110])
        generado = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
        c.setFont("Helvetica", 7)
        c.drawCentredString(
            width / 2, 1.35 * cm, f"Generado el {generado} · Contabilidad Pro · Página {numero_pagina}"
        )

    def _cabecera_tabla(yy: float) -> float:
        c.setFillColor(primary)
        c.rect(margen, yy - 0.62 * cm, width - 2 * margen, 0.62 * cm, fill=1, stroke=0)
        c.setFillColor(white)
        c.setFont("Helvetica-Bold", 8.5)
        c.drawString(margen + 0.25 * cm, yy - 0.42 * cm, "DESCRIPCIÓN")
        c.drawRightString(width - margen - 8.6 * cm, yy - 0.42 * cm, "CANT.")
        c.drawRightString(width - margen - 3.6 * cm, yy - 0.42 * cm, "PRECIO UNIT.")
        c.drawRightString(width - margen - 0.25 * cm, yy - 0.42 * cm, "IMPORTE")
        return yy - 0.82 * cm

    y -= 1.45 * cm
    y = _cabecera_tabla(y)
    pagina = 1

    for item in items:
        lineas_desc = _envolver(str(item["descripcion"]), 46, max_lineas=3)
        alto = max(0.55 * cm, 0.42 * cm * len(lineas_desc) + 0.15 * cm)
        if y - alto < 4.4 * cm:
            _dibujar_pie(pagina)
            c.showPage()
            pagina += 1
            y = _encabezado_documento(
                c, cfg, "FACTURA", fact["numero"], [f"{fact['cliente']} (continuación)"], margen, width, height
            )
            y -= 0.7 * cm
            y = _cabecera_tabla(y)
        c.setFillColor(texto)
        c.setFont("Helvetica", 9)
        yy = y
        for linea in lineas_desc:
            c.drawString(margen + 0.25 * cm, yy, _limpiar(linea))
            yy -= 0.4 * cm
        cant = float(item["cantidad"])
        cant_txt = f"{cant:g}"
        c.drawRightString(width - margen - 8.6 * cm, y, cant_txt)
        c.drawRightString(
            width - margen - 3.6 * cm,
            y,
            _limpiar(numeros.formatear_moneda(item["precio_unitario"], currency, dec, centavos_entrada=True)),
        )
        c.setFont("Helvetica-Bold", 9)
        c.drawRightString(
            width - margen - 0.25 * cm,
            y,
            _limpiar(numeros.formatear_moneda(item["importe"], currency, dec, centavos_entrada=True)),
        )
        y -= alto
        c.setStrokeColor(borde)
        c.setLineWidth(0.4)
        c.line(margen, y + 0.12 * cm, width - margen, y + 0.12 * cm)

    # ----- Totales -----
    y -= 0.35 * cm
    x_etq = width - margen - 8.5 * cm
    x_val = width - margen - 0.25 * cm

    def _fila_total(etiqueta: str, valor: str, negrita: bool = False, color=None):
        nonlocal y
        c.setFont("Helvetica-Bold" if negrita else "Helvetica", 10 if negrita else 9.5)
        c.setFillColor(color or texto)
        c.drawString(x_etq, y, etiqueta)
        c.drawRightString(x_val, y, _limpiar(valor))
        y -= 0.5 * cm

    _fila_total("Subtotal", numeros.formatear_moneda(fact["subtotal"], currency, dec, centavos_entrada=True))
    if float(fact["impuesto_pct"] or 0) > 0 or int(fact["impuesto"] or 0) > 0:
        _fila_total(
            f"Impuesto ({float(fact['impuesto_pct'] or 0):g} %)",
            numeros.formatear_moneda(fact["impuesto"], currency, dec, centavos_entrada=True),
        )
    c.setStrokeColor(primary)
    c.setLineWidth(1.0)
    c.line(x_etq, y + 0.32 * cm, x_val, y + 0.32 * cm)
    c.setFillColor(primary)
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(x_etq, y - 0.05 * cm, "TOTAL")
    c.setFont("Helvetica-Bold", 15)
    c.drawRightString(
        x_val, y - 0.08 * cm, _limpiar(numeros.formatear_moneda(fact["total"], currency, dec, centavos_entrada=True))
    )
    y -= 0.75 * cm

    letras = numeros.monto_en_letras(int(fact["total"] or 0), currency)
    letras = letras[:1].upper() + letras[1:]
    c.setFillColor(gris)
    c.setFont("Helvetica-Oblique", 8.5)
    for linea in _envolver(f"Son: {letras}.", 105, max_lineas=2):
        c.drawString(margen, y, _limpiar(linea))
        y -= 0.38 * cm

    if fact["notas"]:
        y -= 0.25 * cm
        c.setFillColor(gris)
        c.setFont("Helvetica-Bold", 8)
        c.drawString(margen, y, "NOTAS")
        y -= 0.42 * cm
        c.setFillColor(texto)
        c.setFont("Helvetica", 9)
        for linea in _envolver(fact["notas"], 100, max_lineas=5):
            c.drawString(margen, y, _limpiar(linea))
            y -= 0.4 * cm
        y -= 0.2 * cm

    # Sello de estado (anulada / pagada) arriba a la derecha del bloque de cliente
    sello_color = None
    if fact["estado"] == "anulada":
        sello_color = rojo
    elif fact["estado"] == "pagada":
        sello_color = verde
    if sello_color is not None:
        c.saveState()
        c.setFillColor(sello_color)
        c.setStrokeColor(sello_color)
        c.setLineWidth(1.2)
        c.roundRect(width - margen - 4.6 * cm, height - 4.9 * cm, 4.6 * cm, 1.0 * cm, 0.15 * cm, fill=0, stroke=1)
        c.setFont("Helvetica-Bold", 15)
        c.drawCentredString(width - margen - 2.3 * cm, height - 4.62 * cm, estado_txt.upper())
        c.restoreState()

    _dibujar_pie(pagina)
    c.save()
    facturacion.set_factura_pdf(factura_id, str(out))
    return out


# ---------------------------------------------------------------------------
# Reporte del período
# ---------------------------------------------------------------------------

def generar_pdf_reporte(
    fecha_inicio: str,
    fecha_fin: str,
    destino: Optional[Any] = None,
    titulo: Optional[str] = None,
) -> Path:
    """Genera un reporte PDF del período con totales, categorías y comparativo."""
    _requerir_reportlab()
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    from . import fechas, reports

    cfg = load_config()
    currency = str(cfg.get("currency", "$"))
    dec = int(cfg.get("decimal_places", 2))
    primary = colors.HexColor(str(cfg.get("primary_color", "#4F46E5")))
    gris = colors.HexColor("#64748B")
    claro = colors.HexColor("#F1F5F9")

    def money(cents: Any, signo: bool = False) -> str:
        return numeros.formatear_moneda(float(cents or 0), currency, dec, centavos_entrada=True, signo=signo)

    resumen = reports.resumen_periodo(fecha_inicio, fecha_fin)
    cats_ing = reports.por_categoria("ingresos", fecha_inicio, fecha_fin)
    cats_egr = reports.por_categoria("egresos", fecha_inicio, fecha_fin)
    impuestos = reports.estimacion_impuestos(
        fecha_inicio, fecha_fin, float(cfg.get("tax_rate", 0) or 0), str(cfg.get("tax_base", "ingresos"))
    )

    if destino is None:
        out_dir = data_dir() / "exportaciones"
        out_dir.mkdir(parents=True, exist_ok=True)
        out = out_dir / f"reporte_{fecha_inicio}_{fecha_fin}.pdf"
    else:
        out = Path(destino)
        if out.exists() and out.is_dir():
            out = out / f"reporte_{fecha_inicio}_{fecha_fin}.pdf"
        elif str(out).lower().endswith((".pdf", ".PDF")):
            pass
        else:
            out = out.with_suffix(".pdf")
        out.parent.mkdir(parents=True, exist_ok=True)

    styles = getSampleStyleSheet()
    st_titulo = ParagraphStyle("titulo", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=18,
                               textColor=primary, spaceAfter=2, alignment=0)
    st_sub = ParagraphStyle("sub", parent=styles["Normal"], fontName="Helvetica", fontSize=9.5,
                            textColor=gris, spaceAfter=10)
    st_h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11.5,
                           textColor=colors.HexColor("#0F172A"), spaceBefore=10, spaceAfter=5)
    st_cell = ParagraphStyle("cell", parent=styles["Normal"], fontName="Helvetica", fontSize=8.5, leading=11)
    st_cell_b = ParagraphStyle("cellb", parent=st_cell, fontName="Helvetica-Bold")
    st_nota = ParagraphStyle("nota", parent=styles["Normal"], fontName="Helvetica-Oblique", fontSize=7.5,
                             textColor=gris, spaceBefore=10)

    empresa = _limpiar(cfg.get("company_name", "Mi Negocio"))
    elementos: list[Any] = []
    elementos.append(Paragraph(escape(empresa), st_titulo))
    elementos.append(Paragraph(escape(titulo or "Reporte de ingresos y gastos"), st_sub))
    elementos.append(
        Paragraph(
            f"Período: <b>{escape(fechas.formatear_fecha(fecha_inicio))}</b> al "
            f"<b>{escape(fechas.formatear_fecha(fecha_fin))}</b> · {resumen['dias']} días · "
            f"Generado el {dt.datetime.now().strftime('%Y-%m-%d %H:%M')}",
            st_sub,
        )
    )

    # --- Resumen ---
    kpi_data = [
        ["Ingresos", "Gastos", "Utilidad del período", "Margen"],
        [money(resumen["total_ingresos"]), money(resumen["total_egresos"]),
         money(resumen["utilidad"]), f"{resumen['margen_pct']} %"],
    ]
    kpi = Table(kpi_data, colWidths=[4.1 * cm, 4.1 * cm, 4.6 * cm, 3.2 * cm])
    kpi.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), primary),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 1), (-1, 1), 11),
        ("BACKGROUND", (0, 1), (-1, 1), claro),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.white),
    ]))
    elementos.append(kpi)
    elementos.append(Spacer(1, 6))
    elementos.append(
        Paragraph(
            f"Movimientos: <b>{resumen['n_ingresos']}</b> ingresos y <b>{resumen['n_egresos']}</b> gastos · "
            f"Gasto promedio diario: <b>{money(resumen['promedio_diario_egresos'])}</b>",
            st_sub,
        )
    )

    # --- Tablas de categorías ---
    def tabla_categorias(titulo_tabla: str, filas_cat: list[tuple], total: float) -> None:
        elementos.append(Paragraph(titulo_tabla, st_h2))
        if not filas_cat:
            elementos.append(Paragraph("Sin movimientos en el período.", st_cell))
            return
        datos = [["Categoría", "Monto", "% del total"]]
        for cat, monto in filas_cat:
            pct = numeros.porcentaje(float(monto), total, 1) if total else 0.0
            datos.append([Paragraph(escape(str(cat)), st_cell), money(monto), f"{pct} %"])
        datos.append([Paragraph("Total", st_cell_b), Paragraph(money(total), st_cell_b), "100 %"])
        t = Table(datos, colWidths=[8.2 * cm, 4.0 * cm, 3.8 * cm], repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), claro),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
            ("LINEBELOW", (0, 0), (-1, 0), 0.8, primary),
            ("LINEABOVE", (0, -1), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#F8FAFC")]),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        elementos.append(t)

    tabla_categorias("Ingresos por categoría", cats_ing, resumen["total_ingresos"])
    tabla_categorias("Gastos por categoría", cats_egr, resumen["total_egresos"])

    # --- Estimación de impuestos (solo si hay tasa configurada) ---
    if impuestos["tasa"] > 0:
        base_txt = "de los ingresos" if impuestos["base"] != "utilidad" else "de la utilidad"
        elementos.append(Paragraph("Estimación orientativa de impuestos", st_h2))
        datos = [
            ["Base de cálculo", "Tasa", "Base imponible", "Impuesto estimado", "Utilidad después de impuesto"],
            [base_txt, f"{impuestos['tasa']:g} %", money(impuestos["base_valor"]),
             money(impuestos["impuesto"]), money(impuestos["neto"])],
        ]
        t = Table(datos, colWidths=[3.2 * cm, 1.8 * cm, 3.6 * cm, 3.8 * cm, 3.6 * cm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), claro),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        elementos.append(t)

    elementos.append(
        Paragraph(
            "La estimación de impuestos es solo orientativa y no sustituye la asesoría de un especialista. "
            "Reporte generado localmente por Contabilidad Pro; los datos nunca salieron de este equipo.",
            st_nota,
        )
    )

    # --- Pie de página con numeración ---
    def _pie(canvas_, doc_) -> None:  # noqa: ANN001
        canvas_.saveState()
        canvas_.setFont("Helvetica", 7.5)
        canvas_.setFillColor(gris)
        canvas_.drawString(2 * cm, 1.25 * cm, _limpiar(empresa)[:70])
        canvas_.drawRightString(letter[0] - 2 * cm, 1.25 * cm, f"Página {doc_.page} · Contabilidad Pro")
        canvas_.setStrokeColor(colors.HexColor("#CBD5E1"))
        canvas_.setLineWidth(0.5)
        canvas_.line(2 * cm, 1.6 * cm, letter[0] - 2 * cm, 1.6 * cm)
        canvas_.restoreState()

    doc = SimpleDocTemplate(
        str(out), pagesize=letter,
        leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.7 * cm, bottomMargin=2 * cm,
        title=f"Reporte {fecha_inicio} a {fecha_fin}", author=empresa, creator="Contabilidad Pro",
    )
    doc.build(elementos, onFirstPage=_pie, onLaterPages=_pie)
    return out


def abrir_pdf(path: Path | str) -> None:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError("El archivo PDF no existe")
    if os.name == "nt":
        os.startfile(path)  # noqa: S606
    else:
        import subprocess
        import sys

        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(path)])
