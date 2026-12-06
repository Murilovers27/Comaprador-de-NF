"""View: apenas widgets e sinais. Nenhuma regra de negócio aqui."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.models.dashboard import COMPLETO, MonthStatus

from .styles import BORDO, QSS, VERMELHO
from .widgets import MonthTile, StatCard

ICON_PATH = Path(__file__).resolve().parents[2] / "assets" / "icon.png"


def _card(
    title: str,
    button: QPushButton,
    info: QLabel,
    extra: QPushButton | None = None,
    second_row: list[QPushButton] | None = None,
) -> QFrame:
    frame = QFrame()
    frame.setObjectName("card")
    lay = QVBoxLayout(frame)
    lay.setContentsMargins(12, 10, 12, 10)
    lay.setSpacing(6)
    t = QLabel(title)
    t.setObjectName("cardTitle")
    info.setObjectName("fileInfo")
    info.setWordWrap(True)
    row = QHBoxLayout()
    row.addWidget(button, 1)
    if extra is not None:
        row.addWidget(extra)
    lay.addWidget(t)
    lay.addLayout(row)
    if second_row:
        row2 = QHBoxLayout()
        for b in second_row:
            row2.addWidget(b, 1)
        lay.addLayout(row2)
    lay.addWidget(info)
    return frame


def _table(headers: list[str]) -> QTableWidget:
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.setEditTriggers(QTableWidget.NoEditTriggers)
    t.setAlternatingRowColors(True)
    t.verticalHeader().setVisible(False)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    return t


class MainWindow(QMainWindow):
    sap_selected = Signal(str)  # caminho do .xlsx
    txt_selected = Signal(str)  # caminho do .txt
    base_selected = Signal(str)  # caminho da planilha base
    base_cleared = Signal()
    sap_cleared = Signal()
    txt_cleared = Signal()
    folder_selected = Signal(str)  # pasta do SharePoint (sincronizada/rede)
    folder_refresh_requested = Signal()
    start_dir = ""  # última pasta usada; o controller preenche
    compare_requested = Signal(int, int)  # ano, mês
    export_requested = Signal(str)  # caminho de saída
    year_changed = Signal(int)
    audit_requested = Signal()  # SharePoint -> planilha base
    audit_inverse_requested = Signal()  # planilha base -> SharePoint
    copy_requested = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("NF x Remessa")
        self.resize(1040, 700)
        self.setMinimumSize(900, 620)
        if ICON_PATH.exists():
            self.setWindowIcon(QIcon(str(ICON_PATH)))
        self.setStyleSheet(QSS)

        root = QWidget()
        root.setObjectName("root")
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self._build_header())

        body = QHBoxLayout()
        body.setContentsMargins(16, 16, 16, 16)
        body.setSpacing(16)
        body.addWidget(self._build_files_panel())
        body.addWidget(self._build_tabs(), 1)
        outer.addLayout(body, 1)
        self.setCentralWidget(root)

    # ------------------------------------------------------------ construção
    def _build_header(self) -> QFrame:
        header = QFrame()
        header.setObjectName("header")
        lay = QHBoxLayout(header)
        lay.setContentsMargins(20, 12, 20, 12)
        logo = QLabel()
        logo.setObjectName("logo")  # selo bege para o ícone verde ter contraste sobre o bordô
        logo.setAlignment(Qt.AlignCenter)
        if ICON_PATH.exists():
            logo.setPixmap(QPixmap(str(ICON_PATH)).scaled(44, 44, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        logo.setFixedSize(60, 60)
        title = QLabel("NF x Remessa")
        title.setObjectName("appTitle")
        sub = QLabel("Conferência de NFs expedidas — SAP × SharePoint × planilha base")
        sub.setObjectName("appSubtitle")
        texts = QVBoxLayout()
        texts.setSpacing(0)
        texts.addWidget(title)
        texts.addWidget(sub)
        lay.addWidget(logo)
        lay.addSpacing(8)
        lay.addLayout(texts)
        lay.addStretch(1)
        return header

    def _build_files_panel(self) -> QWidget:
        self.btn_sap = QPushButton("SAP")
        self.btn_sap_clear = QPushButton("Remover")
        self.btn_sap_clear.setObjectName("secondary")
        self.btn_sap_clear.setEnabled(False)
        self.lbl_sap = QLabel("Nenhum arquivo carregado")
        self.btn_txt = QPushButton("Lista .txt")
        self.btn_folder = QPushButton("SharePoint")
        self.btn_folder_refresh = QPushButton("Atualizar")
        self.btn_folder_refresh.setObjectName("secondary")
        self.btn_folder_refresh.setEnabled(False)
        self.btn_folder_refresh.setToolTip("Lê a pasta de novo (use depois que novas NFs forem digitalizadas)")
        self.btn_txt_clear = QPushButton("Remover")
        self.btn_txt_clear.setObjectName("secondary")
        self.btn_txt_clear.setEnabled(False)
        self.lbl_txt = QLabel("Nenhum arquivo carregado")
        self.btn_base = QPushButton("Planilha base")
        self.btn_base_clear = QPushButton("Remover")
        self.btn_base_clear.setObjectName("secondary")
        self.btn_base_clear.setEnabled(False)
        self.lbl_base = QLabel("Opcional — sem ela nada é descartado")

        panel = QWidget()
        panel.setFixedWidth(300)
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)
        lay.addWidget(_card("1 · Relatório SAP", self.btn_sap, self.lbl_sap, self.btn_sap_clear))
        lay.addWidget(_card("2 · NFs expedidas", self.btn_folder, self.lbl_txt, self.btn_txt_clear,
                            [self.btn_txt, self.btn_folder_refresh]))
        lay.addWidget(_card("3 · Planilha mãe", self.btn_base, self.lbl_base, self.btn_base_clear))
        lay.addStretch(1)

        self.btn_sap.clicked.connect(self._pick_sap)
        self.btn_txt.clicked.connect(self._pick_txt)
        self.btn_base.clicked.connect(self._pick_base)
        self.btn_base_clear.clicked.connect(self.base_cleared.emit)
        self.btn_folder.clicked.connect(self._pick_folder)
        self.btn_folder_refresh.clicked.connect(self.folder_refresh_requested.emit)
        self.btn_sap_clear.clicked.connect(self.sap_cleared.emit)
        self.btn_txt_clear.clicked.connect(self.txt_cleared.emit)
        return panel

    def _build_tabs(self) -> QTabWidget:
        tabs = QTabWidget()
        tabs.addTab(self._build_overview_tab(), "Visão geral")
        tabs.addTab(self._build_compare_tab(), "Comparar e exportar")
        tabs.addTab(self._build_audit_tab(), "Cara-crachá")
        return tabs

    def _build_overview_tab(self) -> QWidget:
        self.cmb_year = QComboBox()
        self.cmb_year.setEnabled(False)
        self.card_done = StatCard("meses completos")
        self.card_missing = StatCard("meses faltando")
        self.card_pending = StatCard("NFs pendentes de lançar")
        self.progress = QProgressBar()
        self.progress.setRange(0, 12)
        self.progress.setValue(0)
        self.lbl_overview_hint = QLabel("")
        self.lbl_overview_hint.setObjectName("hint")
        self.lbl_overview_hint.setWordWrap(True)

        top = QHBoxLayout()
        top.addWidget(QLabel("Ano:"))
        top.addWidget(self.cmb_year)
        top.addStretch(1)

        cards = QHBoxLayout()
        cards.setSpacing(12)
        for c in (self.card_done, self.card_missing, self.card_pending):
            cards.addWidget(c, 1)

        grid = QGridLayout()
        grid.setSpacing(10)
        self.tiles = [MonthTile(m) for m in range(1, 13)]
        for i, tile in enumerate(self.tiles):
            grid.addWidget(tile, i // 4, i % 4)

        legend = QLabel("Verde = completo · Terracota = parcial · Vermelho = pendente · Bege = sem NFs no mês")
        legend.setObjectName("hint")

        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(12)
        lay.addLayout(top)
        lay.addLayout(cards)
        lay.addWidget(self.progress)
        lay.addLayout(grid)
        lay.addWidget(legend)
        lay.addWidget(self.lbl_overview_hint)
        lay.addStretch(1)

        self.cmb_year.currentIndexChanged.connect(self._emit_year)
        return w

    def _build_compare_tab(self) -> QWidget:
        self.cmb_month = QComboBox()
        self.cmb_month.setEnabled(False)
        self.btn_compare = QPushButton("Comparar")
        self.btn_compare.setEnabled(False)
        self.lbl_summary = QLabel("")
        self.lbl_summary.setObjectName("summary")
        self.lbl_summary.setWordWrap(True)
        self.lbl_summary.setVisible(False)
        self.table = _table(["NF", "Remessa"])
        self.btn_export = QPushButton("Exportar")
        self.btn_export.setEnabled(False)
        self.btn_copy = QPushButton("Copiar")
        self.btn_copy.setObjectName("secondary")
        self.btn_copy.setEnabled(False)
        self.btn_copy.setToolTip("Copia NF e Remessa (sem cabeçalho) para colar direto na planilha mãe")
        actions = QHBoxLayout()
        actions.addWidget(self.btn_copy, 1)
        actions.addWidget(self.btn_export, 1)

        row = QHBoxLayout()
        row.addWidget(QLabel("Mês:"))
        row.addWidget(self.cmb_month, 1)
        row.addWidget(self.btn_compare)

        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(10)
        lay.addLayout(row)
        lay.addWidget(self.lbl_summary)
        lay.addWidget(self.table, 1)
        lay.addLayout(actions)

        self.btn_copy.clicked.connect(self.copy_requested.emit)
        self.btn_compare.clicked.connect(self._emit_compare)
        self.btn_export.clicked.connect(self._pick_export)
        return w

    def _build_audit_tab(self) -> QWidget:
        info = QLabel(
            "SharePoint → Planilha: todo documento expedido (SharePoint) já foi lançado na planilha mãe?\n"
            "Planilha → SharePoint: toda NF lançada na planilha mãe tem arquivo no SharePoint? "
            "(pega NF digitada errada ou lançada sem ter sido expedida)"
        )
        info.setObjectName("hint")
        info.setWordWrap(True)
        self.btn_audit = QPushButton("SharePoint → Planilha")
        self.btn_audit.setEnabled(False)
        self.btn_audit_inv = QPushButton("Planilha → SharePoint")
        self.btn_audit_inv.setEnabled(False)
        audit_row = QHBoxLayout()
        audit_row.addWidget(self.btn_audit, 1)
        audit_row.addWidget(self.btn_audit_inv, 1)
        self.lbl_audit = QLabel("")
        self.lbl_audit.setObjectName("summary")
        self.lbl_audit.setWordWrap(True)
        self.lbl_audit.setVisible(False)
        self.table_audit = _table(["NF", "Situação", "Remessa", "Mês (SAP)"])
        hh = self.table_audit.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)  # texto longo da situação
        hh.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(3, QHeaderView.ResizeToContents)

        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(10)
        lay.addWidget(info)
        lay.addLayout(audit_row)
        lay.addWidget(self.lbl_audit)
        lay.addWidget(self.table_audit, 1)

        self.btn_audit.clicked.connect(self.audit_requested.emit)
        self.btn_audit_inv.clicked.connect(self.audit_inverse_requested.emit)
        return w

    # --------------------------------------------------- eventos UI -> sinais
    def _pick_sap(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Relatório SAP", "", "Excel (*.xlsx *.XLSX)")
        if path:
            self.sap_selected.emit(path)

    def _pick_txt(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Lista do SharePoint", "", "Texto (*.txt)")
        if path:
            self.txt_selected.emit(path)

    def _pick_folder(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Pasta do SharePoint com as NFs", self.start_dir)
        if path:
            self.folder_selected.emit(path)

    def _pick_base(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Planilha base", "", "Excel (*.xlsx *.xlsm *.XLSX *.XLSM)"
        )
        if path:
            self.base_selected.emit(path)

    def _emit_year(self) -> None:
        year = self.cmb_year.currentData()
        if year:
            self.year_changed.emit(year)

    def _emit_compare(self) -> None:
        data = self.cmb_month.currentData()
        if data:
            self.compare_requested.emit(*data)

    def _pick_export(self) -> None:
        data = self.cmb_month.currentData()
        default = f"NF_Remessa_{data[0]}-{data[1]:02d}.xlsx" if data else "NF_Remessa.xlsx"
        path, _ = QFileDialog.getSaveFileName(self, "Salvar planilha", default, "Excel (*.xlsx)")
        if path:
            self.export_requested.emit(path)

    # ------------------------------------------------- API usada pelo controller
    def set_sap_info(self, text: str, loaded: bool = True) -> None:
        self.lbl_sap.setText(text)
        self.btn_sap_clear.setEnabled(loaded)

    def set_txt_info(self, text: str, loaded: bool = True, can_refresh: bool = False) -> None:
        self.lbl_txt.setText(text)
        self.btn_txt_clear.setEnabled(loaded)
        self.btn_folder_refresh.setEnabled(can_refresh)

    def set_base_info(self, text: str, loaded: bool) -> None:
        self.lbl_base.setText(text)
        self.btn_base_clear.setEnabled(loaded)

    def set_months(self, months: list[tuple[int, int]]) -> None:
        self.cmb_month.clear()
        for y, m in months:
            self.cmb_month.addItem(f"{m:02d}/{y}", (y, m))
        self.cmb_month.setCurrentIndex(self.cmb_month.count() - 1)  # mês mais recente
        self.cmb_month.setEnabled(bool(months))

    def set_years(self, years: list[int]) -> None:
        self.cmb_year.blockSignals(True)
        self.cmb_year.clear()
        for y in years:
            self.cmb_year.addItem(str(y), y)
        self.cmb_year.setCurrentIndex(self.cmb_year.count() - 1)
        self.cmb_year.setEnabled(bool(years))
        self.cmb_year.blockSignals(False)

    def current_year(self) -> int | None:
        return self.cmb_year.currentData()

    def set_dashboard(self, progress: list[MonthStatus] | None, hint: str = "") -> None:
        self.lbl_overview_hint.setText(hint)
        if progress is None:
            for t in self.tiles:
                t.clear()
            for c in (self.card_done, self.card_missing, self.card_pending):
                c.set_value("—")
            self.progress.setValue(0)
            return
        for tile, st in zip(self.tiles, progress):
            tile.set_status(st)
        done = sum(1 for s in progress if s.status == COMPLETO)
        self.card_done.set_value(f"{done} / 12")
        self.card_missing.set_value(str(12 - done))
        self.card_pending.set_value(str(sum(s.pending for s in progress)))
        self.progress.setValue(done)

    def set_compare_enabled(self, enabled: bool) -> None:
        self.btn_compare.setEnabled(enabled)

    def set_export_enabled(self, enabled: bool) -> None:
        self.btn_export.setEnabled(enabled)
        self.btn_copy.setEnabled(enabled)

    def set_audit_enabled(self, enabled: bool) -> None:
        self.btn_audit.setEnabled(enabled)
        self.btn_audit_inv.setEnabled(enabled)

    def copy_to_clipboard(self, text: str) -> None:
        QApplication.clipboard().setText(text)

    def show_status(self, msg: str) -> None:
        self.statusBar().showMessage(msg, 6000)

    def set_summary(self, text: str) -> None:
        self.lbl_summary.setText(text)
        self.lbl_summary.setVisible(bool(text))

    def set_table(self, rows: list[tuple[str, str]]) -> None:
        self.table.setRowCount(len(rows))
        for i, (nf, rem) in enumerate(rows):
            for j, v in enumerate((nf, rem)):
                item = QTableWidgetItem(v)
                item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(i, j, item)

    def set_audit_result(self, summary: str, rows: list[tuple[str, str, str, str]], highlight: str = "") -> None:
        self.lbl_audit.setText(summary)
        self.lbl_audit.setVisible(bool(summary))
        self.table_audit.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, v in enumerate(row):
                item = QTableWidgetItem(v)
                item.setTextAlignment(Qt.AlignCenter if j != 1 else Qt.AlignVCenter | Qt.AlignLeft)
                if highlight and row[1] == highlight:
                    item.setForeground(QColor(VERMELHO))
                else:
                    item.setForeground(QColor(BORDO))
                self.table_audit.setItem(i, j, item)

    def show_error(self, msg: str) -> None:
        QMessageBox.warning(self, "Atenção", msg)

    def show_info(self, msg: str) -> None:
        QMessageBox.information(self, "Pronto", msg)
