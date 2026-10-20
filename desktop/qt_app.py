import sys
from PySide6.QtCore import QSignalBlocker, Qt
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
from services.funcionarios_service import (
    atualizar_proprio_perfil,
    solicitar_redefinicao_senha,
)
from services.supabase_client import MOCK_MODE, supabase
from ui_styles import APP_STYLESHEET

class Sidebar(QFrame):
    def __init__(self, on_navigate, on_logout, usuario=None):
        super().__init__()
        self.setObjectName("sidebar")
        self.setFixedWidth(256)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 14)
        layout.setSpacing(5)
        self.nav_buttons = {}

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
            button.setCheckable(True)
            button.setAccessibleName(label.strip())
            button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            self.nav_buttons[key] = button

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

    def set_active_page(self, page):
        for key, button in self.nav_buttons.items():
            button.setChecked(key == page)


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
        self.search = search
        search.setObjectName("globalHeaderSearch")

        search.setPlaceholderText(
            "Buscar adotante, pet ou protocolo..."
        )
        search.setAccessibleName("Buscar nesta tela")
        search.setClearButtonEnabled(True)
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

        if not name or not email or "@" not in email:

            QMessageBox.warning(
                dialog,
                "Perfil",
                "Informe um nome e um e-mail válidos.",
            )

            return

        try:
            atualizar_proprio_perfil(
                name,
                email,
                self.usuario.get("id") if isinstance(self.usuario, dict) else None,
            )
        except Exception as error:
            QMessageBox.critical(
                dialog,
                "Erro ao atualizar perfil",
                str(error),
            )
            return

        self.nome_usuario = name
        self.email_usuario = email
        if isinstance(self.usuario, dict):
            self.usuario["nome"] = name
            self.usuario["email"] = email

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
    # TROCAR SENHA (SOLICITAÇÃO À ADMINISTRAÇÃO)
    # =====================================================

    def _change_password(self):
        dialog = QDialog(self.window())
        dialog.setWindowTitle("Solicitar troca de senha")
        dialog.setFixedWidth(440)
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
            """
        )

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        title = QLabel("Solicitar redefinição de senha")
        title.setStyleSheet("color: #172033; font-size: 18px; font-weight: 800;")
        layout.addWidget(title)

        msg = QLabel(
            "A redefinição direta de senha só ocorre no primeiro acesso.\n\n"
            "Deseja confirmar o envio de uma solicitação para a Administração? "
            "Assim que o Administrador autorizar no painel, você poderá definir "
            "sua nova senha no próximo login."
        )
        msg.setWordWrap(True)
        msg.setStyleSheet("color: #334155; font-size: 13px; line-height: 1.4;")
        layout.addWidget(msg)

        buttons = QHBoxLayout()
        buttons.addStretch()

        cancel = QPushButton("Cancelar")
        cancel.setStyleSheet(
            "QPushButton { background: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; "
            "border-radius: 7px; padding: 9px 16px; font-weight: 700; }"
            "QPushButton:hover { background: #E2E8F0; }"
        )
        cancel.clicked.connect(dialog.reject)

        confirm = QPushButton("Confirmar solicitação")
        confirm.setStyleSheet(
            "QPushButton { background: #4263EB; color: #FFFFFF; border: none; "
            "border-radius: 7px; padding: 9px 16px; font-weight: 700; }"
            "QPushButton:hover { background: #3154D6; }"
        )
        confirm.clicked.connect(dialog.accept)

        buttons.addWidget(cancel)
        buttons.addWidget(confirm)
        layout.addLayout(buttons)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        try:
            solicitar_redefinicao_senha(self.email_usuario)
            self.usuario["solicitou_redefinicao_senha"] = True
            aviso = QMessageBox(self.window())
            aviso.setIcon(QMessageBox.Icon.Information)
            aviso.setWindowTitle("Solicitação enviada")
            aviso.setText(
                "Sua solicitação de troca de senha foi registrada com sucesso!\n\n"
                "Ela já aparece para a Administração autorizar. Após a liberação, "
                "você redefinirá a senha no próximo login."
            )
            aviso.exec()
        except Exception as error:
            erro = QMessageBox(self.window())
            erro.setIcon(QMessageBox.Icon.Critical)
            erro.setWindowTitle("Erro ao solicitar troca de senha")
            erro.setText(str(error))
            erro.exec()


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

        login_page = LoginPage(self._login_success)
        login_page.setObjectName("loginPage")
        self.setCentralWidget(login_page)

    def _login_success(
        self,
        usuario,
    ):

        self.usuario = usuario

        self._show_panel()

    def _show_panel(self):

        root = QWidget()
        root.setObjectName("appContent")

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
            "formularios": FormulariosPage(self.usuario),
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
            page_search = getattr(page, "search", None)
            if isinstance(page_search, QLineEdit):
                page_search.textChanged.connect(
                    lambda text, target=page:
                    self._page_search_changed(target, text)
                )

        # =================================================
        # BARRA LATERAL
        # =================================================

        self.sidebar = Sidebar(
            self._navigate,
            self._logout,
            self.usuario,
        )
        layout.addWidget(self.sidebar)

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

        self.global_header = GlobalHeader(self.usuario)
        self.global_header.search.textChanged.connect(
            self._header_search_changed
        )
        content_layout.addWidget(self.global_header)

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
            if "admin" in self.pages:
                self.pages["admin"].carregar_funcionarios()

        if page in self.pages:
            self.sidebar.set_active_page(page)
            page_widget = self.pages[page]
            self.stack.setCurrentWidget(page_widget)
            self._sync_header_search(page_widget)

    def _header_search_changed(self, text):
        page = self.stack.currentWidget()
        page_search = getattr(page, "search", None)
        if isinstance(page_search, QLineEdit):
            if page_search.text() != text:
                page_search.setText(text)
            return

        set_global_search = getattr(page, "set_global_search", None)
        if callable(set_global_search):
            set_global_search(text)

    def _page_search_changed(self, page, text):
        if (
            page is self.stack.currentWidget()
            and self.global_header.search.text() != text
        ):
            self.global_header.search.setText(text)

    def _sync_header_search(self, page):
        page_search = getattr(page, "search", None)
        if isinstance(page_search, QLineEdit):
            value = page_search.text()
            placeholder = page_search.placeholderText()
        else:
            value = getattr(page, "global_search_text", "")
            placeholder = "Buscar animal por nome, espécie ou informação..."

        with QSignalBlocker(self.global_header.search):
            self.global_header.search.setText(value)
            self.global_header.search.setPlaceholderText(
                placeholder or "Buscar nesta tela..."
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

    app.setStyleSheet(APP_STYLESHEET)

    window = MainWindow()

    window.show()

    return app.exec()
