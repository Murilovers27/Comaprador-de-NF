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
    total: int  # documentos conferidos (os do .txt, ou os da planilha base)
    ok: int  # os que passaram na conferência
    faltantes: list[AuditRow] = field(default_factory=list)


# Situação de uma NF da planilha base que NÃO tem arquivo no SharePoint
SEM_ARQUIVO = "Na planilha, sem arquivo no SharePoint"
SEM_ARQUIVO_FORA_SAP = "Na planilha, sem arquivo no SharePoint e fora do SAP (conferir digitação)"


def _sap_index(report: SapReport | None) -> dict[str, tuple[str, str]]:
    """NF -> (mês MM/AAAA, remessa) pelo relatório SAP."""
    index: dict[str, tuple[str, str]] = {}
    if report is not None:
        for r in report.rows:
            mes, rem = index.get(r.nf, (f"{r.data.month:02d}/{r.data.year}", ""))
            index[r.nf] = (mes, rem or r.remessa)
    return index


def audit_base_in_txt(
    sharepoint_nfs: set[str],
    base: dict[str, set[str]],
    report: SapReport | None = None,
) -> AuditResult:
    """Caminho inverso: NFs lançadas na planilha base que não têm arquivo no SharePoint."""
    index = _sap_index(report)
    faltantes: list[AuditRow] = []
    for nf in sorted(base, key=int):
        if nf in sharepoint_nfs:
            continue
        mes = index.get(nf, ("", ""))[0]
        situacao = SEM_ARQUIVO if mes else SEM_ARQUIVO_FORA_SAP
        faltantes.append(AuditRow(nf, situacao, ", ".join(sorted(base[nf])), mes))
    return AuditResult(len(base), len(base) - len(faltantes), faltantes)


def audit_txt_in_base(
    sharepoint_nfs: set[str],
    base: dict[str, set[str]],
    report: SapReport | None = None,
) -> AuditResult:
    index = _sap_index(report)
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
