"""Boleta de venta en PDF de un pedido pagado.

GRASP Fabricación Pura: el Pedido (Experto) entrega sus datos y totales;
esta función solo se encarga de dibujarlos en un PDF (Alta Cohesión).
"""
from io import BytesIO

from django.utils import timezone

EMPRESA = "TechSolutions S.A.C."
RUC = "20000000001"          # RUC de demostración


def generar_boleta_pdf(pedido) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A5
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A5, leftMargin=1.2 * cm, rightMargin=1.2 * cm,
                            topMargin=1.2 * cm, bottomMargin=1.2 * cm, title=f"Boleta {pedido.comprobante}")
    est = getSampleStyleSheet()
    pequeno = ParagraphStyle("pequeno", parent=est["Normal"], fontSize=8, textColor=colors.HexColor("#475569"))
    azul = colors.HexColor("#1D4ED8")

    cabecera = Table([[
        Paragraph(f"<b><font size=14 color='#1D4ED8'>{EMPRESA}</font></b><br/>"
                  f"<font size=8>Av. Ejemplo 123, Lima · ventas@techsolutions.pe</font>", est["Normal"]),
        Paragraph(f"<para align=center><b>RUC {RUC}</b><br/>BOLETA DE VENTA<br/>ELECTRÓNICA<br/>"
                  f"<b>{pedido.comprobante}</b></para>", est["Normal"]),
    ]], colWidths=[7.4 * cm, 5 * cm])
    cabecera.setStyle(TableStyle([("BOX", (1, 0), (1, 0), 1, azul), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))

    cliente = pedido.cliente
    filas_datos = [
        ["Cliente:", cliente.nombre_visible() if cliente else "—"],
        ["DNI:", (cliente.dni if cliente and cliente.dni else "—")],
        ["Correo:", (cliente.email if cliente and cliente.email else "—")],
        ["Pedido:", pedido.codigo],
        ["Fecha de pago:", timezone.localtime(pedido.pagado_en).strftime("%d/%m/%Y %H:%M")],
        ["Medio de pago:", f"{pedido.pasarela_pago} · Ref. {pedido.referencia_pago}"],
    ]
    if pedido.creado_por_id and pedido.creado_por_id != pedido.cliente_id:
        filas_datos.append(["Atendido por:", pedido.creado_por.nombre_visible()])
    datos = Table(filas_datos, colWidths=[3 * cm, 9.4 * cm])
    datos.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 9), ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))

    filas = [["Cant.", "Descripción", "P. unit.", "Importe"]]
    for i in pedido.items.select_related("producto"):
        filas.append([i.cantidad, Paragraph(i.producto.nombre, est["Normal"]),
                      f"S/ {i.precio_unitario:,.2f}", f"S/ {i.subtotal:,.2f}"])
    filas.append(["", "", "Subtotal", f"S/ {pedido.subtotal():,.2f}"])
    if pedido.descuento_porcentaje > 0:
        filas.append(["", "", f"Desc. {pedido.descuento_porcentaje}%", f"- S/ {pedido.monto_descuento():,.2f}"])
    filas.append(["", "", "TOTAL", f"S/ {pedido.monto_pagado:,.2f}"])
    detalle = Table(filas, colWidths=[1.3 * cm, 6.3 * cm, 2.4 * cm, 2.4 * cm], repeatRows=1)
    n = len(filas)
    detalle.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), azul), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"), ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("LINEBELOW", (0, 0), (-1, -4 if pedido.descuento_porcentaje > 0 else -3), 0.25, colors.HexColor("#CBD5E1")),
        ("FONTNAME", (2, n - 1), (-1, n - 1), "Helvetica-Bold"), ("LINEABOVE", (2, n - 1), (-1, n - 1), 1, azul),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))

    doc.build([
        cabecera, Spacer(1, 0.5 * cm), datos, Spacer(1, 0.5 * cm), detalle, Spacer(1, 0.8 * cm),
        Paragraph("Gracias por su compra.", est["Normal"]),
        Paragraph("Comprobante de demostración generado por el proyecto académico TechSolutions "
                  "(Zegel · Patrones de Diseño de Software). Sin valor tributario.", pequeno),
    ])
    return buffer.getvalue()
