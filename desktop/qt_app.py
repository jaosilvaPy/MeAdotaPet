import sys

from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from screens.formularios import FormulariosPage
from screens.home import DashboardHome
from screens.adotantes import AdotantesPage
from screens.login import LoginPage
from services.supabase_client import MOCK_MODE, supabase


COLORS = {
    "primary": "#4263EB",
    "background": "#F5F7FA",
    "text": "#172033",
    "muted": "#64748B",
    "border": "#E5E9F0",
    "danger": "#E03131",
}


class Sidebar(QFrame):
    def __init__(self, on_navigate, on_logout):
        super().__init__()
        self.setObjectName("sidebar")
        self.setFixedWidth(256)

        layout = QVBoxLayout(self)

        logo = QLabel("Abrace\nMEADOTAPET")
        logo.setObjectName("sidebarLogo")
        layout.addWidget(logo)

        section = QLabel("NAVEGACAO PRINCIPAL")
        section.setObjectName("sidebarSection")
        layout.addWidget(section)

        entries = [
            ("inicio", "▦  Inicio"),
            ("formularios", "▤  Formularios recebidos"),
            ("adotantes", "♙  Historico de adotantes"),
        ]

        for key, label in entries:
            button = QPushButton(label)
            button.setObjectName("navButton")
            button.clicked.connect(
                lambda checked=False, target=key: on_navigate(target)
            )
            layout.addWidget(button)

        layout.addStretch()

        logout = QPushButton("Sair")
        logout.setObjectName("logoutButton")
        logout.clicked.connect(on_logout)
        layout.addWidget(logout)


class GlobalHeader(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("globalHeader")

        row = QHBoxLayout(self)
        row.setContentsMargins(22, 10, 22, 10)

        title = QLabel("Abrace Gestao")
        title.setObjectName("globalHeaderTitle")
        row.addWidget(title)

        row.addStretch()

        search = QLineEdit()
        search.setObjectName("globalHeaderSearch")
        search.setPlaceholderText("Buscar adotante, pet ou protocolo...")
        search.setFixedWidth(300)
        row.addWidget(search)

        row.addWidget(QLabel("Carla Santos\nAdministradora"))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.usuario = None

        self.setWindowTitle("MeAdotaPet - Painel da ONG")
        self.resize(1368, 800)
        self.setMinimumSize(1100, 720)

        self._show_login()

    def _show_login(self):
        self.setCentralWidget(LoginPage(self._login_success))

    def _login_success(self, usuario):
        self.usuario = usuario
        self._show_panel()

    def _show_panel(self):
        root = QWidget()

        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.stack = QStackedWidget()

        self.pages = {
            "inicio": DashboardHome(),
            "formularios": FormulariosPage(),
            "adotantes": AdotantesPage(),
        }

        for page in self.pages.values():
            self.stack.addWidget(page)

        # Barra lateral
        layout.addWidget(
            Sidebar(
                self._navigate,
                self._logout
            )
        )

        # Conteudo principal
        content = QWidget()

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        content_layout.addWidget(GlobalHeader())
        content_layout.addWidget(self.stack, 1)

        layout.addWidget(content, 1)

        self.setCentralWidget(root)

        self._navigate("inicio")

    def _navigate(self, page):
        if page in self.pages:
            self.stack.setCurrentWidget(self.pages[page])

    def _logout(self):
        if not MOCK_MODE:
            try:
                supabase.auth.sign_out()
            except Exception:
                pass

        self.usuario = None
        self._show_login()


def run():
    app = QApplication.instance() or QApplication(sys.argv)

    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(STYLESHEET)

    window = MainWindow()
    window.show()

    return app.exec()


STYLESHEET = f"""
QWidget {{
    background: {COLORS['background']};
    color: {COLORS['text']};
    font-family: "Segoe UI";
    font-size: 13px;
}}

QMainWindow {{
    background: {COLORS['background']};
}}

QLineEdit, QComboBox {{
    background: white;
    border: 1px solid {COLORS['border']};
    border-radius: 7px;
    padding: 9px;
}}

QPushButton {{
    background: {COLORS['primary']};
    color: white;
    border: none;
    border-radius: 7px;
    padding: 10px 16px;
    font-weight: bold;
}}

QPushButton:hover {{
    background: #3154D6;
}}

#sidebar {{
    background: #FFFFFF;
    border-right: 1px solid #E8EBF2;
}}

#sidebarSection {{
    color: #727782;
    font-size: 10px;
    font-weight: bold;
    padding: 14px 10px 4px;
}}

#globalHeader {{
    background: #1E5AA0;
    min-height: 64px;
}}

#globalHeaderTitle,
#globalHeader QLabel {{
    background: transparent;
    color: white;
}}

#globalHeaderTitle {{
    font-size: 17px;
    font-weight: bold;
}}

#globalHeaderSearch {{
    background: #004280;
    color: white;
    border: none;
    border-radius: 9px;
    padding: 9px 12px;
}}

#sidebarLogo {{
    color: #004280;
    font-size: 18px;
    font-weight: bold;
    padding: 18px 10px;
}}

#navButton,
#logoutButton {{
    background: transparent;
    color: #424751;
    text-align: left;
    border-radius: 9px;
    padding: 9px 12px;
}}

#navButton:hover {{
    background: #EAEDFF;
    color: #131B2E;
}}

#logoutButton {{
    color: #BA1A1A;
}}

#pageTitle {{
    font-size: 25px;
    font-weight: bold;
    padding-top: 18px;
}}

#secondaryButton {{
    background: white;
    color: {COLORS['primary']};
    border: 1px solid #C7D2FE;
}}

#secondaryButton:hover {{
    background: #EEF2FF;
}}

#newButton {{
    background: #0EA5E9;
    color: white;
    border-radius: 7px;
}}

#newButton:hover {{
    background: #0284C7;
}}

#filterTrigger {{
    background: white;
    color: #131B2E;
    border: 1px solid #E2E8F0;
}}

#filterTrigger:hover {{
    background: #F2F3FF;
}}

#pagination {{
    color: #64748B;
    font-size: 11px;
    padding: 4px;
}}

#homeTitle {{
    color: #131B2E;
    font-size: 27px;
    font-weight: 800;
}}

#homeFilters {{
    background: white;
    border: 1px solid #E2E8F0;
    border-radius: 9px;
}}

#homeFilters QLabel {{
    color: #64748B;
    background: transparent;
    font-size: 11px;
}}

#homeFilters QPushButton {{
    background: transparent;
    color: #475569;
    border-radius: 14px;
    padding: 6px 12px;
    font-weight: normal;
}}

#homeFilters QPushButton:checked {{
    background: #E0E7FF;
    color: #1D4ED8;
    font-weight: bold;
}}

#homeKpi {{
    background: white;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
}}

#homeKpiLabel {{
    color: #64748B;
    background: transparent;
    font-size: 11px;
}}

#homeKpiIcon {{
    min-width: 34px;
    max-width: 34px;
    min-height: 34px;
    max-height: 34px;
    border-radius: 9px;
    font-size: 18px;
    font-weight: bold;
    qproperty-alignment: AlignCenter;
}}

#homeKpiChip {{
    background: #E0E7FF;
    color: #174EA6;
    border-radius: 10px;
    padding: 4px 7px;
    font-size: 10px;
}}

#homeTable {{
    background: white;
    alternate-background-color: #FAFBFF;
    border: 1px solid #E2E8F0;
    border-radius: 9px;
    gridline-color: #EEF2F7;
}}

#homeTable::item {{
    padding: 9px;
    color: #334155;
}}

#tableAction {{
    background: transparent;
    color: #174EA6;
    padding: 3px 5px;
    font-size: 14px;
}}

#tableAction:hover {{
    background: #EAEDFF;
}}

#title {{
    font-size: 28px;
    font-weight: bold;
}}

#muted {{
    color: {COLORS['muted']};
}}

#notice {{
    background: #FFF3BF;
    color: #8A5A00;
    border-radius: 8px;
    padding: 10px;
}}

#error {{
    color: {COLORS['danger']};
}}

#value {{
    color: {COLORS['primary']};
    font-weight: bold;
}}

QHeaderView::section {{
    background: #EEF2F7;
    border: none;
    padding: 8px;
    font-weight: bold;
}}

QTableWidget {{
    background: white;
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    gridline-color: #EEF2F7;
}}
"""