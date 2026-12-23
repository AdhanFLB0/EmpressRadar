"""Exporta somente dados próprios do CRM e Place IDs permitidos."""

import csv
import io

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill


COLUNAS = [
    "place_id", "status_prospeccao", "anotacoes", "empresa_informada",
    "contato_informado", "telefone_informado", "whatsapp_informado",
    "email_informado", "site_informado", "cidade_informada", "estado_informado",
    "presenca_digital_verificada",
    "fonte_informacao", "confirmado_independentemente", "autorizado_para_contato",
    "criado_em", "atualizado_em",
]


def _proteger_formula(valor):
    if valor is None:
        return ""
    texto = str(valor)
    if texto.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + texto
    return texto


class Exportador:
    @staticmethod
    def gerar_csv(registros):
        buffer = io.StringIO(newline="")
        writer = csv.DictWriter(buffer, fieldnames=COLUNAS, extrasaction="ignore")
        writer.writeheader()
        for registro in registros:
            writer.writerow({col: _proteger_formula(registro.get(col)) for col in COLUNAS})
        return io.BytesIO(buffer.getvalue().encode("utf-8-sig"))

    @staticmethod
    def gerar_xlsx(registros):
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "CRM EmpressRadar"
        sheet.append(COLUNAS)
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="173B36")
        for registro in registros:
            sheet.append([_proteger_formula(registro.get(col)) for col in COLUNAS])
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for column_cells in sheet.columns:
            letter = column_cells[0].column_letter
            max_length = min(48, max(len(str(cell.value or "")) for cell in column_cells) + 2)
            sheet.column_dimensions[letter].width = max(14, max_length)
        buffer = io.BytesIO()
        workbook.save(buffer)
        buffer.seek(0)
        return buffer
