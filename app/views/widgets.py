"""Componentes visuais pequenos usados pela tela principal."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout

from app.models.dashboard import MonthStatus

from .styles import BEGE_ESCURO, STATUS_COLORS, TEXTO_SUAVE

MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
STATUS_LABEL = {
    "completo": "Completo",
    "parcial": "Parcial",
    "pendente": "Pendente",
    "sem_nfs": "Sem NFs",
}


class StatCard(QFrame):
    def __init__(self, title: str) -> None:
        super().__init__()
        self.setObjectName("statCard")
        self._value = QLabel("—")
        self._value.setObjectName("statValue")
        self._title = QLabel(title)
        self._title.setObjectName("statTitle")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(0)
        lay.addWidget(self._value)
        lay.addWidget(self._title)

    def set_value(self, text: str) -> None:
        self._value.setText(text)


class MonthTile(QFrame):
    """Quadrado de um mês: cor pelo status, 'lançadas/total' embaixo."""

    def __init__(self, month: int) -> None:
        super().__init__()
        self.month = month
        self.setMinimumSize(110, 72)
        self._name = QLabel(MESES[month - 1])
        self._name.setAlignment(Qt.AlignCenter)
        self._info = QLabel("—")
        self._info.setAlignment(Qt.AlignCenter)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(0)
        lay.addWidget(self._name)
        lay.addWidget(self._info)
        self.clear()

    def _paint(self, bg: str, fg: str) -> None:
        self.setStyleSheet(f"MonthTile {{ background: {bg}; border-radius: 10px; }} QLabel {{ color: {fg}; }}")
        self._name.setStyleSheet("font-weight: 700; font-size: 12pt;")
        self._info.setStyleSheet("font-size: 9pt;")

    def clear(self) -> None:
        self._paint(BEGE_ESCURO, TEXTO_SUAVE)
        self._info.setText("—")
        self.setToolTip("Carregue o relatório SAP e a lista do SharePoint")

    def set_status(self, st: MonthStatus) -> None:
        bg, fg = STATUS_COLORS[st.status]
        self._paint(bg, fg)
        if st.status == "sem_nfs":
            self._info.setText("sem NFs")
        else:
            self._info.setText(f"{st.done}/{st.total} lançadas")
        self.setToolTip(
            f"{MESES[st.month - 1]}/{st.year} — {STATUS_LABEL[st.status]}\n"
            f"{st.done} já na planilha base, {st.pending} pendentes"
        )
