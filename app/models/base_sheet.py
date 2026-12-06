"""Leitura da planilha base (já preenchida): colunas NF, Remessa e Data (esta é ignorada)."""
from __future__ import annotations

import re

import openpyxl

from .errors import ReportError
from .nf import strip_zeros

_NF_HEADERS = {"nf", "número nf", "numero nf", "nº nf", "n nf"}
_REM_HEADERS = {"remessa", "número remessa", "numero remessa", "nº remessa"}
_SCAN_ROWS = 20  # procura o cabeçalho nas primeiras linhas de cada aba


def _norm(s) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip().lower()


def _first_number(value) -> str:
    """Primeiro bloco de dígitos, sem zeros ('51441-1' -> '51441', 51441.0 -> '51441')."""
    s = str(value if value is not None else "").strip()
    if re.fullmatch(r"\d+\.0+", s):  # número do Excel lido como float
        s = s.split(".")[0]
    m = re.search(r"\d+", s)
    return strip_zeros(m.group(0)) if m else ""


def read_base(path: str) -> dict[str, set[str]]:
    """Retorna {NF sem zeros: {remessas sem zeros}} somando todas as abas que tenham cabeçalho 'NF'."""
    try:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    except Exception as e:
        raise ReportError(f"Não consegui abrir a planilha base: {e}") from e
    base: dict[str, set[str]] = {}
    found_header = False
    try:
        for ws in wb.worksheets:
            rows = ws.iter_rows(values_only=True)
            i_nf = i_rem = None
            for n, row in enumerate(rows):
                if n >= _SCAN_ROWS:
                    break
                norm = [_norm(c) for c in row]
                nf_idx = next((i for i, c in enumerate(norm) if c in _NF_HEADERS), None)
                if nf_idx is not None:
                    i_nf = nf_idx
                    i_rem = next((i for i, c in enumerate(norm) if c in _REM_HEADERS), None)
                    break
            if i_nf is None:
                continue
            found_header = True
            for row in rows:  # continua de onde o cabeçalho parou
                if row is None or len(row) <= i_nf:
                    continue
                nf = _first_number(row[i_nf])
                if not nf:
                    continue
                rems = base.setdefault(nf, set())
                if i_rem is not None and len(row) > i_rem:
                    rem = _first_number(row[i_rem])
                    if rem:
                        rems.add(rem)
    finally:
        wb.close()
    if not found_header:
        raise ReportError("Não encontrei uma coluna 'NF' na planilha base (cabeçalho nas primeiras 20 linhas).")
    return base
