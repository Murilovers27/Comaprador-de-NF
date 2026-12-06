"""Comparação SAP x SharePoint para um mês."""
from __future__ import annotations

from dataclasses import dataclass, field

from .sap_report import SapReport


@dataclass
class Result:
    matched: list[tuple[str, str]]  # (NF, Remessa) encontradas no SharePoint e com remessa
    no_remessa: list[str]  # encontradas no SharePoint, mas sem remessa no SAP
    nfs_mes: int  # NFs distintas do mês no SAP
    not_found: int  # NFs do mês no SAP ausentes do SharePoint
    conflicts: list[str]  # NFs com mais de uma remessa (usa a primeira)
    already_in_base: list[str] = field(default_factory=list)  # já na planilha base (não exportadas)
    base_mismatch: list[str] = field(default_factory=list)  # já na base com remessa diferente do SAP


def compare(
    report: SapReport,
    sharepoint_nfs: set[str],
    year: int,
    month: int,
    base: dict[str, set[str]] | None = None,
) -> Result:
    by_nf: dict[str, list[str]] = {}  # NF -> remessas distintas (ordem de aparição)
    for r in report.rows:
        if (r.data.year, r.data.month) != (year, month):
            continue
        lst = by_nf.setdefault(r.nf, [])
        if r.remessa and r.remessa not in lst:
            lst.append(r.remessa)
    matched: list[tuple[str, str]] = []
    no_rem: list[str] = []
    conflicts: list[str] = []
    in_base: list[str] = []
    mismatch: list[str] = []
    for nf, rems in by_nf.items():
        if nf not in sharepoint_nfs:
            continue
        if base is not None and nf in base:
            in_base.append(nf)
            base_rems = base[nf]
            if rems and base_rems and not (set(rems) & base_rems):
                mismatch.append(nf)
            continue
        if not rems:
            no_rem.append(nf)
            continue
        if len(rems) > 1:
            conflicts.append(nf)
        matched.append((nf, rems[0]))
    found = len(matched) + len(no_rem) + len(in_base)
    return Result(matched, no_rem, len(by_nf), len(by_nf) - found, conflicts, in_base, mismatch)
