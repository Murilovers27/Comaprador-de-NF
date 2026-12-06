"""Exportação do resultado para .xlsx (colunas: NF, Remessa)."""
from __future__ import annotations

import openpyxl

from .errors import ReportError


def export_xlsx(path: str, matched: list[tuple[str, str]]) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "NF x Remessa"
    ws.append(["NF", "Remessa"])
    for nf, rem in matched:
        ws.append([int(nf), int(rem)])  # números, sem zeros à esquerda
    ws.column_dimensions["A"].width = 14
    ws.column_dimensions["B"].width = 16
    try:
        wb.save(path)
    except OSError as e:  # ex.: arquivo aberto no Excel
        raise ReportError(f"Não consegui salvar a planilha: {e}") from e
