"""Cara-crachá: confere se todo documento do .txt (confirmado como expedido) está na planilha base."""
from __future__ import annotations

from dataclasses import dataclass, field

from .sap_report import SapReport

# Situação de uma NF do .txt que NÃO está na planilha base
PODE_LANCAR = "No SAP com remessa — falta lançar"
SEM_REMESSA = "No SAP, mas sem remessa"
FORA_DO_SAP = "Não encontrada no relatório SAP"


@dataclass
class AuditRow:
    nf: str
    situacao: str
    remessa: str = ""
    mes: str = ""  # MM/AAAA pela Data do Documento (quando está no SAP)


@dataclass
class AuditResult:
    total_txt: int
    na_base: int
    faltantes: list[AuditRow] = field(default_factory=list)


def audit_txt_in_base(
    sharepoint_nfs: set[str],
    base: dict[str, set[str]],
    report: SapReport | None = None,
) -> AuditResult:
    index: dict[str, tuple[str, str]] = {}  # NF -> (mês, remessa)
    if report is not None:
        for r in report.rows:
            mes, rem = index.get(r.nf, (f"{r.data.month:02d}/{r.data.year}", ""))
            index[r.nf] = (mes, rem or r.remessa)
    faltantes: list[AuditRow] = []
    for nf in sorted(sharepoint_nfs, key=int):
        if nf in base:
            continue
        if nf not in index:
            faltantes.append(AuditRow(nf, FORA_DO_SAP))
            continue
        mes, rem = index[nf]
        faltantes.append(AuditRow(nf, PODE_LANCAR if rem else SEM_REMESSA, rem, mes))
    return AuditResult(len(sharepoint_nfs), len(sharepoint_nfs) - len(faltantes), faltantes)
