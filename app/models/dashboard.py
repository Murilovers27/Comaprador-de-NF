"""Andamento do ano: quais dos 12 meses já estão preenchidos na planilha base."""
from __future__ import annotations

from dataclasses import dataclass

from .comparison import compare
from .sap_report import SapReport

COMPLETO = "completo"  # tudo que foi expedido no mês já está na base
PARCIAL = "parcial"  # parte já lançada, parte pendente
PENDENTE = "pendente"  # há NFs expedidas, nenhuma lançada
SEM_NFS = "sem_nfs"  # nenhuma NF do mês confirmada no SharePoint (com remessa)


@dataclass
class MonthStatus:
    year: int
    month: int
    status: str
    done: int  # NFs já na base
    pending: int  # NFs confirmadas ainda não lançadas (as que seriam exportadas)

    @property
    def total(self) -> int:
        return self.done + self.pending


def years(report: SapReport) -> list[int]:
    return sorted({y for y, _ in report.months()})


def year_progress(
    report: SapReport,
    sharepoint_nfs: set[str],
    base: dict[str, set[str]] | None,
    year: int,
) -> list[MonthStatus]:
    """Sempre devolve 12 itens (jan..dez) do ano pedido."""
    out: list[MonthStatus] = []
    for month in range(1, 13):
        res = compare(report, sharepoint_nfs, year, month, base)
        done, pending = len(res.already_in_base), len(res.matched)
        if done + pending == 0:
            status = SEM_NFS
        elif pending == 0:
            status = COMPLETO
        elif done == 0:
            status = PENDENTE
        else:
            status = PARCIAL
        out.append(MonthStatus(year, month, status, done, pending))
    return out


def missing_months(progress: list[MonthStatus]) -> int:
    """Quantos dos 12 meses ainda não estão completos."""
    return sum(1 for m in progress if m.status != COMPLETO)
