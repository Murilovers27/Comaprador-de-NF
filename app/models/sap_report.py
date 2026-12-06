"""Leitura do relatório SAP (.xlsx)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime

import openpyxl

from .errors import ReportError
from .nf import strip_zeros

COL_DATA = "Data do Documento"
COL_NF = "Número NF"
COL_REMESSA = "Número Remessa"


@dataclass
class SapRow:
    data: date
    nf: str  # sem zeros
    remessa: str  # sem zeros ('' se não tem)


@dataclass
class SapReport:
    rows: list[SapRow] = field(default_factory=list)

    def months(self) -> list[tuple[int, int]]:
        return sorted({(r.data.year, r.data.month) for r in self.rows})


def _norm(s) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip().lower()


def _to_date(v) -> date | None:
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    s = str(v or "").strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    return None


def read_sap(path: str) -> SapReport:
    """Lê o relatório, localizando as colunas pelo nome do cabeçalho."""
    try:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    except Exception as e:
        raise ReportError(f"Não consegui abrir o relatório SAP: {e}") from e
    try:
        it = wb.worksheets[0].iter_rows(values_only=True)
        header = next(it, None)
        if not header:
            raise ReportError("O relatório SAP está vazio.")
        idx = {_norm(h): i for i, h in enumerate(header) if h is not None}
        missing = [c for c in (COL_DATA, COL_NF, COL_REMESSA) if _norm(c) not in idx]
        if missing:
            raise ReportError("Colunas não encontradas no relatório: " + ", ".join(missing))
        i_d, i_n, i_r = idx[_norm(COL_DATA)], idx[_norm(COL_NF)], idx[_norm(COL_REMESSA)]
        need = max(i_d, i_n, i_r)
        rep = SapReport()
        for r in it:
            if r is None or len(r) <= need:
                continue
            nf = strip_zeros(r[i_n])
            d = _to_date(r[i_d])
            if not nf or d is None:
                continue
            rep.rows.append(SapRow(d, nf, strip_zeros(r[i_r])))
        return rep
    finally:
        wb.close()
