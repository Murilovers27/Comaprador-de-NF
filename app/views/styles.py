"""Paleta (vermelho, bege e bordô) e folha de estilo da aplicação."""

BORDO = "#6B1423"
BORDO_ESCURO = "#4A0E18"
VERMELHO = "#B3262E"
VERMELHO_HOVER = "#C9343C"
BEGE = "#F4EBDD"
BEGE_CLARO = "#FBF7F0"
BEGE_ESCURO = "#E6D8C0"
TERRACOTA = "#D9A066"
TEXTO = "#3B1A1F"
TEXTO_SUAVE = "#8A6A6D"
VERDE = "#2E7D3B"  # cor do ícone; usada para "completo"

# status do dashboard -> (fundo, texto)
STATUS_COLORS = {
    "completo": (VERDE, "#FFFFFF"),
    "parcial": (TERRACOTA, TEXTO),
    "pendente": (VERMELHO, "#FFFFFF"),
    "sem_nfs": (BEGE_ESCURO, TEXTO_SUAVE),
}

QSS = f"""
QMainWindow, QWidget#root {{ background: {BEGE}; }}
QWidget {{ color: {TEXTO}; font-family: "Segoe UI"; font-size: 10pt; }}

QFrame#header {{ background: {BORDO}; }}
QLabel#logo {{ background: {BEGE_CLARO}; border-radius: 14px; }}
QLabel#appTitle {{ color: {BEGE_CLARO}; font-size: 18pt; font-weight: 700; }}
QLabel#appSubtitle {{ color: {BEGE_ESCURO}; font-size: 10pt; }}

QFrame#card {{ background: {BEGE_CLARO}; border: 1px solid {BEGE_ESCURO}; border-radius: 10px; }}
QLabel#cardTitle {{ color: {BORDO}; font-weight: 700; }}
QLabel#fileInfo {{ color: {TEXTO_SUAVE}; }}
QLabel#hint {{ color: {TEXTO_SUAVE}; }}
QLabel#summary {{ background: {BEGE_CLARO}; border: 1px solid {BEGE_ESCURO}; border-radius: 8px; padding: 8px; }}

QPushButton {{ background: {VERMELHO}; color: white; border: none; border-radius: 8px;
              padding: 8px 14px; font-weight: 600; }}
QPushButton:hover {{ background: {VERMELHO_HOVER}; }}
QPushButton:pressed {{ background: {BORDO}; }}
QPushButton:disabled {{ background: {BEGE_ESCURO}; color: {TEXTO_SUAVE}; }}
QPushButton#secondary {{ background: transparent; color: {BORDO}; border: 1px solid {BORDO}; }}
QPushButton#secondary:hover {{ background: {BEGE_ESCURO}; }}
QPushButton#secondary:disabled {{ color: {TEXTO_SUAVE}; border-color: {BEGE_ESCURO}; background: transparent; }}

QComboBox {{ background: {BEGE_CLARO}; border: 1px solid {BEGE_ESCURO}; border-radius: 6px; padding: 5px 8px; }}
QComboBox:disabled {{ color: {TEXTO_SUAVE}; }}
QComboBox QAbstractItemView {{ background: {BEGE_CLARO}; selection-background-color: {VERMELHO};
                              selection-color: white; }}

QTabWidget::pane {{ border: 1px solid {BEGE_ESCURO}; border-radius: 10px; background: {BEGE_CLARO}; top: -1px; }}
QTabBar::tab {{ background: {BEGE_ESCURO}; color: {BORDO}; padding: 8px 18px; margin-right: 3px;
               border-top-left-radius: 8px; border-top-right-radius: 8px; font-weight: 600; }}
QTabBar::tab:selected {{ background: {BORDO}; color: {BEGE_CLARO}; }}
QTabBar::tab:hover:!selected {{ background: {TERRACOTA}; }}

QTableWidget {{ background: white; alternate-background-color: {BEGE_CLARO}; gridline-color: {BEGE_ESCURO};
               border: 1px solid {BEGE_ESCURO}; border-radius: 6px; }}
QTableWidget::item:selected {{ background: {VERMELHO}; color: white; }}
QHeaderView::section {{ background: {BORDO}; color: {BEGE_CLARO}; padding: 6px; border: none; font-weight: 600; }}

QProgressBar {{ background: {BEGE_ESCURO}; border: none; border-radius: 6px; height: 12px; text-align: center;
               color: transparent; }}
QProgressBar::chunk {{ background: {VERDE}; border-radius: 6px; }}

QFrame#statCard {{ background: {BEGE}; border: 1px solid {BEGE_ESCURO}; border-radius: 10px; }}
QLabel#statValue {{ color: {BORDO}; font-size: 22pt; font-weight: 700; }}
QLabel#statTitle {{ color: {TEXTO_SUAVE}; }}

QStatusBar {{ background: {BEGE_ESCURO}; color: {BORDO}; }}
QToolTip {{ background: {BORDO_ESCURO}; color: {BEGE_CLARO}; border: none; padding: 4px; }}
"""
