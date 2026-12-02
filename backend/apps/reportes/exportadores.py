"""Exportación de reportes a archivos descargables (PDF y Excel).

GRASP:
- Fabricación Pura: ni el Proxy ni el servicio real saben armar archivos;
  esta clase se crea solo para esa responsabilidad (Alta Cohesión).
- Polimorfismo: cada exportador implementa exportar(); la vista elige uno
  del diccionario EXPORTADORES sin if/elif por formato.

Los exportadores reciben el reporte YA AUTORIZADO por el Proxy: la
descarga respeta los mismos permisos, la caché y la auditoría.
"""
from abc import ABC, abstractmethod
from datetime import datetime
from io import BytesIO

from django.utils import timezone

AZUL = "1D4ED8"


def _fecha(iso: str) -> str:
    return timezone.localtime(datetime.fromisoformat(iso)).strftime("%d/%m/%Y %H:%M")


def _soles(valor) -> str:
    return f"S/ {float(valor):,.2f}"


def _tablas(tipo: str, r: dict) -> list[tuple[str, list[str], list[list]]]:
    """Convierte el reporte en tablas (título, encabezados, filas): lo usan PDF y Excel."""
    if tipo == "ventas":
        resumen = [["Total vendido", _soles(r["total_ventas"])],
                   ["Pagos aprobados", r["cantidad_operaciones"]],
                   ["Pagos rechazados", r["rechazadas"]]]
        return [
            ("Resumen", ["Indicador", "Valor"], resumen),
            ("Ventas por pasarela", ["Pasarela", "Operaciones", "Total"],
             [[f["pasarela"], f["cantidad"], _soles(f["total"])] for f in r["por_pasarela"]]),
            ("Ventas por responsable", ["Responsable", "Ventas pagadas", "Total"],
             [[f["responsable"], f["ventas"], _soles(f["total"])] for f in r.get("por_responsable", [])]),
            ("Detalle de pagos", ["Fecha", "Pedido", "Cliente", "DNI", "Responsable", "Pasarela", "Monto",
                                  "Estado", "Referencia"],
             [[_fecha(p["fecha"]), p["pedido"], p.get("cliente", "—"), p.get("cliente_dni") or "—",
               p.get("responsable", "—"), p["pasarela"], _soles(p["monto"]), p["estado"], p["referencia"] or "—"]
              for p in r.get("pagos", [])]),
        ]
    return [
        ("Resumen", ["Indicador", "Valor"],
         [["Valor del inventario", _soles(r["valor_total"])], ["Productos activos", r["total_productos"]]]),
        ("Productos bajo el mínimo", ["Código", "Producto", "Stock", "Mínimo"],
         [[p["codigo"], p["nombre"], p["stock"], p["stock_minimo"]] for p in r["productos_bajo_minimo"]]),
    ]


class Exportador(ABC):
    extension = ""
    tipo_contenido = ""

    @abstractmethod
    def exportar(self, tipo: str, reporte: dict, usuario) -> bytes:
        ...


class ExportadorPDF(Exportador):
    extension = "pdf"
    tipo_contenido = "application/pdf"

    def exportar(self, tipo, reporte, usuario) -> bytes:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import cm
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), leftMargin=1.5 * cm, rightMargin=1.5 * cm,
                                topMargin=1.5 * cm, bottomMargin=1.5 * cm, title=reporte["titulo"])
        estilos = getSampleStyleSheet()
        contenido = [
            Paragraph("<b>TechSolutions</b> · Reporte financiero", estilos["Title"]),
            Paragraph(reporte["titulo"], estilos["Heading2"]),
            Paragraph(f"Generado: {_fecha(reporte['generado'])} · Descargado por: {usuario}", estilos["Normal"]),
            Spacer(1, 0.4 * cm),
        ]
        for titulo, encabezados, filas in _tablas(tipo, reporte):
            contenido.append(Paragraph(titulo, estilos["Heading3"]))
            if not filas:
                contenido += [Paragraph("Sin registros en el periodo.", estilos["Italic"]), Spacer(1, 0.3 * cm)]
                continue
            tabla = Table([encabezados] + [[str(c) for c in f] for f in filas], repeatRows=1, hAlign="LEFT")
            tabla.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(f"#{AZUL}")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]))
            contenido += [tabla, Spacer(1, 0.5 * cm)]
        doc.build(contenido)
        return buffer.getvalue()


class ExportadorExcel(Exportador):
    extension = "xlsx"
    tipo_contenido = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

    def exportar(self, tipo, reporte, usuario) -> bytes:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill

        libro = Workbook()
        libro.remove(libro.active)
        for titulo, encabezados, filas in _tablas(tipo, reporte):
            hoja = libro.create_sheet(titulo[:31])
            hoja.append([f"TechSolutions · {reporte['titulo']}"])
            hoja["A1"].font = Font(bold=True, size=13)
            hoja.append([f"Generado: {_fecha(reporte['generado'])} · Descargado por: {usuario}"])
            hoja.append([])
            hoja.append(encabezados)
            for celda in hoja[4]:
                celda.font = Font(bold=True, color="FFFFFF")
                celda.fill = PatternFill("solid", fgColor=AZUL)
            for fila in filas:
                hoja.append(fila)
            for i, _ in enumerate(encabezados, start=1):
                letra = hoja.cell(row=4, column=i).column_letter
                hoja.column_dimensions[letra].width = max(14, *(len(str(f[i - 1])) + 2 for f in filas)) \
                    if filas else 18
        buffer = BytesIO()
        libro.save(buffer)
        return buffer.getvalue()


EXPORTADORES: dict[str, Exportador] = {"pdf": ExportadorPDF(), "xlsx": ExportadorExcel()}
