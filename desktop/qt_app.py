import sys
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QFont
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)
from screens.formularios import FormulariosPage
from screens.home import DashboardHome
from screens.adotantes import AdotantesPage
from screens.admin import AdminPage
from screens.login import LoginPage
from screens.animais import AnimaisPage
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
    def __init__(self, on_navigate, on_logout, usuario=None):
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
            ("animais", "♥  Catálogo de animais"),
        ]
        is_admin = (
            isinstance(usuario, dict)
            and str(usuario.get("role") or "").strip().lower() == "admin"
        )
        if is_admin:
            entries.append(("admin", "⚙  Administração"))

        for key, label in entries:
            button = QPushButton(label)
            button.setObjectName("navButton")

            button.clicked.connect(
                lambda checked=False, target=key:
                on_navigate(target)
            )

            layout.addWidget(button)

        layout.addStretch()

        logout = QPushButton("Sair")
        logout.setObjectName("logoutButton")
        logout.clicked.connect(on_logout)

        layout.addWidget(logout)


class GlobalHeader(QFrame):
    def __init__(self, usuario=None):
        super().__init__()

        self.setObjectName("globalHeader")

        self.usuario = usuario or {}

        self.nome_usuario = self._get_user_name()
        self.funcao_usuario = self._get_user_role()
        self.email_usuario = self._get_user_email()

        row = QHBoxLayout(self)
        row.setContentsMargins(22, 10, 22, 10)
        row.setSpacing(12)

        # =====================================================
        # TÍTULO
        # =====================================================

        title = QLabel("Abrace Gestao")
        title.setObjectName("globalHeaderTitle")

        row.addWidget(title)

        row.addStretch()

        # =====================================================
        # BUSCA
        # =====================================================

        search = QLineEdit()
        search.setObjectName("globalHeaderSearch")

        search.setPlaceholderText(
            "Buscar adotante, pet ou protocolo..."
        )

        search.setFixedWidth(300)

        row.addWidget(search)

        # =====================================================
        # AVATAR
        # =====================================================

        iniciais = self._get_initials(
            self.nome_usuario
        )

        self.avatar_button = QPushButton(
            iniciais
        )

        self.avatar_button.setObjectName(
            "profileAvatar"
        )

        self.avatar_button.setFixedSize(
            42,
            42,
        )

        self.avatar_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.avatar_button.setToolTip(
            "Abrir perfil"
        )

        self.avatar_button.setStyleSheet(
            """
            QPushButton#profileAvatar {
                background: #DCE8FF;
                color: #174EA6;
                border: 2px solid #FFFFFF;
                border-radius: 21px;
                font-size: 13px;
                font-weight: 800;
            }

            QPushButton#profileAvatar:hover {
                background: #C9DAFF;
                border: 2px solid #4263EB;
            }

            QPushButton#profileAvatar:pressed {
                background: #B8CEFF;
            }
            """
        )

        self.avatar_button.clicked.connect(
            self._open_profile_menu
        )

        row.addWidget(
            self.avatar_button
        )

    # =====================================================
    # DADOS DO USUÁRIO
    # =====================================================

    def _get_user_name(self):
        if not isinstance(
            self.usuario,
            dict,
        ):
            return "Carla Santos"

        return (
            self.usuario.get("nome")
            or self.usuario.get("name")
            or self.usuario.get("full_name")
            or self.usuario.get("user_metadata", {}).get("nome")
            or self.usuario.get("user_metadata", {}).get("name")
            or "Carla Santos"
        )

    def _get_user_role(self):
        if not isinstance(
            self.usuario,
            dict,
        ):
            return "Atendente"

        role = str(self.usuario.get("role") or "").strip().lower()
        if role == "admin":
            return self.usuario.get("cargo") or "Administrador(a)"
        elif role == "atendente":
            return self.usuario.get("cargo") or "Atendente"
        elif role == "voluntario":
            return self.usuario.get("cargo") or "Voluntário(a)"

        return (
            self.usuario.get("cargo")
            or self.usuario.get("funcao")
            or "Funcionário(a)"
        )

    def _get_user_email(self):
        if not isinstance(
            self.usuario,
            dict,
        ):
            return ""

        return (
            self.usuario.get("email")
            or self.usuario.get("user_metadata", {}).get("email")
            or ""
        )

    @staticmethod
    def _get_initials(name):
        parts = str(name).strip().split()

        if not parts:
            return "CS"

        if len(parts) == 1:
            return parts[0][:2].upper()

        return (
            parts[0][0]
            + parts[-1][0]
        ).upper()

    # =====================================================
    # MENU DO PERFIL
    # =====================================================

    def _open_profile_menu(self):

        menu = QMenu(self)

        menu.setStyleSheet(
            """
            QMenu {
                background: #FFFFFF;
                border: 1px solid #E5E9F0;
                border-radius: 10px;
                padding: 7px;
            }

            QMenu::item {
                color: #172033;
                padding: 10px 18px;
                border-radius: 6px;
            }

            QMenu::item:selected {
                background: #F0F4FF;
                color: #174EA6;
            }

            QMenu::separator {
                height: 1px;
                background: #E5E9F0;
                margin: 6px 8px;
            }
            """
        )

        # =================================================
        # CABEÇALHO DO USUÁRIO
        # =================================================

        user_action = QWidgetAction(menu)

        user_widget = QWidget()

        user_layout = QVBoxLayout(
            user_widget
        )

        user_layout.setContentsMargins(
            12,
            10,
            12,
            10,
        )

        user_layout.setSpacing(2)

        name = QLabel(
            self.nome_usuario
        )

        name.setStyleSheet(
            """
            color: #172033;
            font-size: 14px;
            font-weight: 800;
            """
        )

        role = QLabel(
            self.funcao_usuario
        )

        role.setStyleSheet(
            """
            color: #64748B;
            font-size: 11px;
            """
        )

        user_layout.addWidget(name)
        user_layout.addWidget(role)

        if self.email_usuario:

            email = QLabel(
                self.email_usuario
            )

            email.setStyleSheet(
                """
                color: #94A3B8;
                font-size: 10px;
                """
            )

            user_layout.addWidget(
                email
            )

        user_action.setDefaultWidget(
            user_widget
        )

        menu.addAction(
            user_action
        )

        menu.addSeparator()

        # =================================================
        # PERFIL
        # =================================================

        profile_action = QAction(
            "👤  Perfil",
            menu,
        )

        profile_action.triggered.connect(
            self._open_profile
        )

        menu.addAction(
            profile_action
        )

        # =================================================
        # TROCAR SENHA
        # =================================================

        password_action = QAction(
            "🔑  Trocar senha",
            menu,
        )

        password_action.triggered.connect(
            self._change_password
        )

        menu.addAction(
            password_action
        )

        # =================================================
        # ABRIR MENU
        # =================================================

        position = self.avatar_button.mapToGlobal(
            self.avatar_button.rect().bottomLeft()
        )

        menu.exec(position)

    # =====================================================
    # PERFIL
    # =====================================================

    def _open_profile(self):

        dialog = QDialog(self)

        dialog.setWindowTitle(
            "Meu perfil"
        )

        dialog.setFixedWidth(
            430
        )

        dialog.setStyleSheet(
            """
            QDialog {
                background: #FFFFFF;
                color: #172033;
            }

            QLabel {
                color: #172033;
                background: transparent;
            }

            QLineEdit {
                background: #FFFFFF;
                color: #172033;
                border: 1px solid #E5E9F0;
                border-radius: 7px;
                padding: 9px;
            }
            """
        )

        layout = QVBoxLayout(dialog)

        layout.setContentsMargins(
            24,
            24,
            24,
            24,
        )

        layout.setSpacing(12)

        title = QLabel(
            "Meu perfil"
        )

        title.setStyleSheet(
            """
            color: #172033;
            font-size: 22px;
            font-weight: 800;
            """
        )

        layout.addWidget(title)

        subtitle = QLabel(
            "Edite suas informações de usuário."
        )

        subtitle.setStyleSheet(
            """
            color: #64748B;
            font-size: 12px;
            """
        )

        layout.addWidget(
            subtitle
        )

        # -------------------------------------------------
        # NOME
        # -------------------------------------------------

        layout.addWidget(
            QLabel("Nome")
        )

        name_input = QLineEdit(
            self.nome_usuario
        )

        layout.addWidget(
            name_input
        )

        # -------------------------------------------------
        # FUNÇÃO
        # -------------------------------------------------

        layout.addWidget(
            QLabel("Função")
        )

        role_input = QLineEdit(
            self.funcao_usuario
        )

        role_input.setReadOnly(
            True
        )

        layout.addWidget(
            role_input
        )

        # -------------------------------------------------
        # E-MAIL
        # -------------------------------------------------

        layout.addWidget(
            QLabel("E-mail")
        )

        email_input = QLineEdit(
            self.email_usuario
        )

        email_input.setPlaceholderText(
            "Digite seu e-mail"
        )

        layout.addWidget(
            email_input
        )

        # -------------------------------------------------
        # BOTÕES
        # -------------------------------------------------

        buttons = QHBoxLayout()

        buttons.addStretch()

        cancel = QPushButton(
            "Cancelar"
        )

        cancel.setObjectName(
            "secondaryButton"
        )

        cancel.clicked.connect(
            dialog.reject
        )

        save = QPushButton(
            "Salvar alterações"
        )

        save.setObjectName(
            "primaryButton"
        )

        save.clicked.connect(
            lambda: self._save_profile(
                dialog,
                name_input,
                email_input,
            )
        )

        buttons.addWidget(
            cancel
        )

        buttons.addWidget(
            save
        )

        layout.addLayout(
            buttons
        )

        dialog.exec()

    # =====================================================
    # SALVAR PERFIL
    # =====================================================

    def _save_profile(
        self,
        dialog,
        name_input,
        email_input,
    ):

        name = name_input.text().strip()
        email = email_input.text().strip()

        if not name:

            QMessageBox.warning(
                dialog,
                "Perfil",
                "Informe o nome.",
            )

            return

        self.nome_usuario = name
        self.email_usuario = email

        self.avatar_button.setText(
            self._get_initials(
                self.nome_usuario
            )
        )

        QMessageBox.information(
            dialog,
            "Perfil atualizado",
            "As informações do perfil foram atualizadas.",
        )

        dialog.accept()

    # =====================================================
    # TROCAR SENHA
    # =====================================================

    def _change_password(self):

        dialog = QDialog(self)

        dialog.setWindowTitle(
            "Trocar senha"
        )

        dialog.setFixedWidth(
            430
        )

        dialog.setStyleSheet(
            """
            QDialog {
                background: #FFFFFF;
                color: #172033;
            }

            QLabel {
                color: #172033;
                background: transparent;
            }

            QLineEdit {
                background: #FFFFFF;
                color: #172033;
                border: 1px solid #E5E9F0;
                border-radius: 7px;
                padding: 9px;
            }
            """
        )

        layout = QVBoxLayout(dialog)

        layout.setContentsMargins(
            24,
            24,
            24,
            24,
        )

        layout.setSpacing(12)

        title = QLabel(
            "Trocar senha"
        )

        title.setStyleSheet(
            """
            color: #172033;
            font-size: 22px;
            font-weight: 800;
            """
        )

        layout.addWidget(
            title
        )

        subtitle = QLabel(
            "Digite sua senha atual e escolha uma nova senha."
        )

        subtitle.setWordWrap(
            True
        )

        subtitle.setStyleSheet(
            """
            color: #64748B;
            font-size: 12px;
            """
        )

        layout.addWidget(
            subtitle
        )

        # -------------------------------------------------
        # SENHA ATUAL
        # -------------------------------------------------

        layout.addWidget(
            QLabel("Senha atual")
        )

        current_password = QLineEdit()

        current_password.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        layout.addWidget(
            current_password
        )

        # -------------------------------------------------
        # NOVA SENHA
        # -------------------------------------------------

        layout.addWidget(
            QLabel("Nova senha")
        )

        new_password = QLineEdit()

        new_password.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        layout.addWidget(
            new_password
        )

        # -------------------------------------------------
        # CONFIRMAR
        # -------------------------------------------------

        layout.addWidget(
            QLabel("Confirmar nova senha")
        )

        confirm_password = QLineEdit()

        confirm_password.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        layout.addWidget(
            confirm_password
        )

        # -------------------------------------------------
        # BOTÕES
        # -------------------------------------------------

        buttons = QHBoxLayout()

        buttons.addStretch()

        cancel = QPushButton(
            "Cancelar"
        )

        cancel.setObjectName(
            "secondaryButton"
        )

        cancel.clicked.connect(
            dialog.reject
        )

        save = QPushButton(
            "Alterar senha"
        )

        save.setObjectName(
            "primaryButton"
        )

        save.clicked.connect(
            lambda: self._save_password(
                dialog,
                current_password,
                new_password,
                confirm_password,
            )
        )

        buttons.addWidget(
            cancel
        )

        buttons.addWidget(
            save
        )

        layout.addLayout(
            buttons
        )

        dialog.exec()

    # =====================================================
    # SALVAR NOVA SENHA
    # =====================================================

    @staticmethod
    def _save_password(
        dialog,
        current_password,
        new_password,
        confirm_password,
    ):

        current = current_password.text()
        new = new_password.text()
        confirm = confirm_password.text()

        if not current:

            QMessageBox.warning(
                dialog,
                "Trocar senha",
                "Informe sua senha atual.",
            )

            return

        if not new:

            QMessageBox.warning(
                dialog,
                "Trocar senha",
                "Informe a nova senha.",
            )

            return

        if len(new) < 6:

            QMessageBox.warning(
                dialog,
                "Trocar senha",
                "A nova senha deve ter pelo menos 6 caracteres.",
            )

            return

        if new != confirm:

            QMessageBox.warning(
                dialog,
                "Trocar senha",
                "A confirmação da nova senha não confere.",
            )

            return

        QMessageBox.information(
            dialog,
            "Senha alterada",
            "Sua senha foi alterada com sucesso.",
        )

        dialog.accept()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.usuario = None

        self.setWindowTitle(
            "MeAdotaPet - Painel da ONG"
        )

        self.resize(
            1368,
            800
        )

        self.setMinimumSize(
            1100,
            720
        )

        self._show_login()

    def _show_login(self):

        self.setCentralWidget(
            LoginPage(
                self._login_success
            )
        )

    def _login_success(
        self,
        usuario,
    ):

        self.usuario = usuario

        self._show_panel()

    def _show_panel(self):

        root = QWidget()

        layout = QHBoxLayout(root)

        layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        layout.setSpacing(0)

        self.stack = QStackedWidget()

        self.pages = {
            "inicio": DashboardHome(),
            "formularios": FormulariosPage(),
            "adotantes": AdotantesPage(),
            "animais": AnimaisPage(),
        }
        is_admin = (
            isinstance(self.usuario, dict)
            and str(self.usuario.get("role") or "").strip().lower() == "admin"
        )
        if is_admin:
            self.pages["admin"] = AdminPage(self.usuario)

        for page in self.pages.values():
            self.stack.addWidget(
                page
            )

        # =================================================
        # BARRA LATERAL
        # =================================================

        layout.addWidget(
            Sidebar(
                self._navigate,
                self._logout,
                self.usuario,
            )
        )

        # =================================================
        # CONTEÚDO PRINCIPAL
        # =================================================

        content = QWidget()

        content_layout = QVBoxLayout(
            content
        )

        content_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        content_layout.setSpacing(0)

        content_layout.addWidget(
            GlobalHeader(
                self.usuario
            )
        )

        content_layout.addWidget(
            self.stack,
            1,
        )

        layout.addWidget(
            content,
            1,
        )

        self.setCentralWidget(
            root
        )

        self._navigate(
            "inicio"
        )

    def _navigate(
        self,
        page,
    ):
        if page == "admin":
            is_admin = (
                isinstance(self.usuario, dict)
                and str(self.usuario.get("role") or "").strip().lower() == "admin"
            )
            if not is_admin:
                return

        if page in self.pages:

            self.stack.setCurrentWidget(
                self.pages[page]
            )

    def _logout(self):

        if not MOCK_MODE:

            try:
                supabase.auth.sign_out()

            except Exception:
                pass

        self.usuario = None

        self._show_login()


def run():
    app = (
        QApplication.instance()
        or QApplication(sys.argv)
    )

    app.setFont(
        QFont(
            "Segoe UI",
            10,
        )
    )

    app.setStyleSheet(
        STYLESHEET
    )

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
QLineEdit,
QComboBox {{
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
#globalHeaderSearch::placeholder {{
color: #DCE8FF;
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
#primaryButton {{
background: #4263EB;
color: white;
}}
#primaryButton:hover {{
background: #3154D6;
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