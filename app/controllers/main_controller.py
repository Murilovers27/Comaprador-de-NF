"""Controller: conecta a view aos models e guarda o estado da sessão."""
from __future__ import annotations

import os

from app.models.audit import PODE_LANCAR, audit_txt_in_base
from app.models.base_sheet import read_base
from app.models.comparison import Result, compare
from app.models.dashboard import missing_months, year_progress, years
from app.models.errors import ReportError
from app.models.exporter import export_xlsx
from app.models.sap_report import SapReport, read_sap
from app.models.sharepoint_list import read_txt_nfs
from app.views.main_window import MainWindow


class MainController:
    def __init__(self, view: MainWindow) -> None:
        self.view = view
        self.report: SapReport | None = None
        self.sharepoint_nfs: set[str] | None = None
        self.base: dict[str, set[str]] | None = None
        self.result: Result | None = None

        view.sap_selected.connect(self.on_sap_selected)
        view.txt_selected.connect(self.on_txt_selected)
        view.base_selected.connect(self.on_base_selected)
        view.base_cleared.connect(self.on_base_cleared)
        view.sap_cleared.connect(self.on_sap_cleared)
        view.txt_cleared.connect(self.on_txt_cleared)
        view.compare_requested.connect(self.on_compare)
        view.export_requested.connect(self.on_export)
        view.year_changed.connect(lambda _y: self._refresh_dashboard())
        view.audit_requested.connect(self.on_audit)
        self._refresh()

    # ------------------------------------------------------------- estado/UI
    def _refresh(self) -> None:
        self._refresh_buttons()
        self._refresh_dashboard()

    def _refresh_buttons(self) -> None:
        self.view.set_compare_enabled(self.report is not None and self.sharepoint_nfs is not None)
        self.view.set_export_enabled(bool(self.result and self.result.matched))
        self.view.set_audit_enabled(self.sharepoint_nfs is not None and self.base is not None)

    def _refresh_dashboard(self) -> None:
        year = self.view.current_year()
        if self.report is None or self.sharepoint_nfs is None or year is None:
            self.view.set_dashboard(None, "Carregue o relatório SAP e a lista do SharePoint para ver o andamento do ano.")
            return
        progress = year_progress(self.report, self.sharepoint_nfs, self.base, year)
        hint = ""
        if self.base is None:
            hint = "Sem planilha base carregada: todos os meses aparecem como pendentes."
        elif missing_months(progress) == 0:
            hint = f"Os 12 meses de {year} estão completos na planilha base."
        self.view.set_dashboard(progress, hint)

    def _clear_result(self) -> None:
        self.result = None
        self.view.set_table([])
        self.view.set_summary("")
        self.view.set_audit_result("", [])

    # -------------------------------------------------------------- arquivos
    def on_sap_selected(self, path: str) -> None:
        try:
            report = read_sap(path)
        except ReportError as e:
            self.view.show_error(str(e))
            return
        self.report = report
        self._clear_result()
        self.view.set_sap_info(f"{os.path.basename(path)} — {len(report.rows)} linhas com NF")
        self.view.set_months(report.months())
        self.view.set_years(years(report))
        self._refresh()

    def on_txt_selected(self, path: str) -> None:
        try:
            nfs = read_txt_nfs(path)
        except ReportError as e:
            self.view.show_error(str(e))
            return
        self.sharepoint_nfs = nfs
        self._clear_result()
        self.view.set_txt_info(f"{os.path.basename(path)} — {len(nfs)} NFs distintas")
        self._refresh()

    def on_base_selected(self, path: str) -> None:
        try:
            base = read_base(path)
        except ReportError as e:
            self.view.show_error(str(e))
            return
        self.base = base
        self._clear_result()
        self.view.set_base_info(f"{os.path.basename(path)} — {len(base)} NFs já lançadas", True)
        self._refresh()

    def on_sap_cleared(self) -> None:
        self.report = None
        self._clear_result()
        self.view.set_sap_info("Nenhum arquivo carregado", False)
        self.view.set_months([])
        self.view.set_years([])
        self._refresh()

    def on_txt_cleared(self) -> None:
        self.sharepoint_nfs = None
        self._clear_result()
        self.view.set_txt_info("Nenhum arquivo carregado", False)
        self._refresh()

    def on_base_cleared(self) -> None:
        self.base = None
        self._clear_result()
        self.view.set_base_info("Opcional — sem ela nada é descartado", False)
        self._refresh()

    # ---------------------------------------------------------------- ações
    def on_compare(self, year: int, month: int) -> None:
        if self.report is None or self.sharepoint_nfs is None:
            return
        res = compare(self.report, self.sharepoint_nfs, year, month, self.base)
        self.result = res
        self.view.set_table(res.matched)
        lines = [
            f"{month:02d}/{year}: {res.nfs_mes} NFs no SAP — "
            f"{len(res.matched)} novas para exportar, "
            f"{res.not_found} não encontradas no SharePoint."
        ]
        if self.base is not None:
            lines.append(f"{len(res.already_in_base)} já estavam na planilha base (não exportadas).")
        if res.base_mismatch:
            lines.append(f"Atenção: {len(res.base_mismatch)} NF(s) já na base com remessa diferente do SAP "
                         "(conferir): " + ", ".join(res.base_mismatch[:10])
                         + ("…" if len(res.base_mismatch) > 10 else ""))
        if res.no_remessa:
            lines.append(f"{len(res.no_remessa)} NF(s) no SharePoint estão sem remessa no SAP: "
                         + ", ".join(res.no_remessa[:10]) + ("…" if len(res.no_remessa) > 10 else ""))
        if res.conflicts:
            lines.append(f"Atenção: {len(res.conflicts)} NF(s) com mais de uma remessa "
                         "(usada a primeira): " + ", ".join(res.conflicts[:10]))
        self.view.set_summary("\n".join(lines))
        self._refresh_buttons()

    def on_audit(self) -> None:
        if self.sharepoint_nfs is None or self.base is None:
            return
        res = audit_txt_in_base(self.sharepoint_nfs, self.base, self.report)
        if res.faltantes:
            summary = (f"{res.na_base} de {res.total_txt} documentos do .txt estão na planilha base. "
                       f"Faltam {len(res.faltantes)}.")
        else:
            summary = f"Tudo certo: os {res.total_txt} documentos do .txt estão na planilha base."
        rows = [(r.nf, r.situacao, r.remessa, r.mes) for r in res.faltantes]
        self.view.set_audit_result(summary, rows, highlight=PODE_LANCAR)

    def on_export(self, path: str) -> None:
        if not self.result:
            return
        try:
            export_xlsx(path, self.result.matched)
        except ReportError as e:
            self.view.show_error(str(e))
            return
        self.view.show_info(f"Planilha salva em:\n{path}")
