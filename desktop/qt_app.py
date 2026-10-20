import sys
from PySide6.QtCore import QByteArray, QPoint, QSignalBlocker, QSize, Qt
from PySide6.QtGui import QAction, QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QGraphicsDropShadowEffect,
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
from ui_styles import APP_STYLESHEET, COLORS as STYLE_COLORS

COLORS = {
    **STYLE_COLORS,
    "text_secondary": "#475569",
}

_SVG_PATHS = {
    "inicio": (
        '<rect x="3" y="3" width="7" height="7" rx="1.8"/>'
        '<rect x="14" y="3" width="7" height="7" rx="1.8"/>'
        '<rect x="14" y="14" width="7" height="7" rx="1.8"/>'
        '<rect x="3" y="14" width="7" height="7" rx="1.8"/>'
    ),
    "formularios": (
        '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>'
        '<polyline points="14 2 14 8 20 8"/>'
        '<line x1="8" y1="13" x2="16" y2="13"/>'
        '<line x1="8" y1="17" x2="13" y2="17"/>'
    ),
    "adotantes": (
        '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>'
        '<circle cx="9" cy="7" r="4"/>'
        '<path d="M23 21v-2a4 4 0 0 0-3-3.87"/>'
        '<path d="M16 3.13a4 4 0 0 1 0 7.75"/>'
    ),
    "animais": (
        '<path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78'
        'l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/>'
    ),
    "admin": (
        '<circle cx="12" cy="12" r="3"/>'
        '<path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1-2.83 2.83l-.06-.06'
        'a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09'
        'A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83-2.83l.06-.06'
        'a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09'
        'A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 2.83-2.83l.06.06'
        'a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09'
        'a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 2.83l-.06.06'
        'a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09'
        'a1.65 1.65 0 0 0-1.51 1z"/>'
    ),
    "logout": (
        '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/>'
        '<polyline points="16 17 21 12 16 7"/>'
        '<line x1="21" y1="12" x2="9" y2="12"/>'
    ),
    "search": (
        '<circle cx="11" cy="11" r="7"/>'
        '<line x1="20" y1="20" x2="16.2" y2="16.2"/>'
    ),
    "user": (
        '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>'
        '<circle cx="12" cy="7" r="4"/>'
    ),
    "key": (
        '<path d="M21 2l-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.778 7.778 5.5 5.5 0 0 1 7.777-7.777'
        'zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3m-3.5 3.5L19 4"/>'
    ),
}


def make_svg_icon(name: str, color: str = COLORS["text_secondary"], size: int = 18) -> QIcon:
    """Renderiza um QIcon vetorial nítido a partir de paths SVG padronizados."""
    inner = _SVG_PATHS.get(name, _SVG_PATHS["inicio"])
    svg_xml = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="1.85" '
        f'stroke-linecap="round" stroke-linejoin="round">{inner}</svg>'
    )
    dpr = 2
    pixmap = QPixmap(size * dpr, size * dpr)
    pixmap.fill(Qt.GlobalColor.transparent)
    renderer = QSvgRenderer(QByteArray(svg_xml.encode("utf-8")))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter)
    painter.end()
    pixmap.setDevicePixelRatio(dpr)
    return QIcon(pixmap)


def apply_soft_shadow(widget: QWidget, blur: int = 24, y_offset: int = 4, alpha: int = 16):
    """Aplica sombra difusa e orgânica com deslocamento vertical sutil."""
    shadow = QGraphicsDropShadowEffect(widget)
    shadow.setBlurRadius(blur)
    shadow.setOffset(0, y_offset)
    shadow.setColor(QColor(31, 41, 36, alpha))
    widget.setGraphicsEffect(shadow)


class Sidebar(QFrame):
    def __init__(self, on_navigate, on_logout, usuario=None):
        super().__init__()
        self.setObjectName("sidebar")
        self.setFixedWidth(268)
        self.nav_buttons = {}
        self.nav_icon_keys = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 14)
        layout.setSpacing(5)
        self.nav_buttons = {}

        # Identidade da ONG com hierarquia tipográfica acolhedora
        brand_container = QWidget()
        brand_container.setObjectName("brandContainer")
        brand_layout = QVBoxLayout(brand_container)
        brand_layout.setContentsMargins(10, 0, 10, 18)
        brand_layout.setSpacing(3)

        logo_title = QLabel("Abrace")
        logo_title.setObjectName("sidebarLogo")
        logo_title_font = QFont("Segoe UI", 19, QFont.Weight.Bold)
        logo_title.setFont(logo_title_font)

        logo_subtitle = QLabel("MeAdotaPet · Gestão da ONG")
        logo_subtitle.setObjectName("sidebarSubtitle")
        logo_sub_font = QFont("Segoe UI", 9, QFont.Weight.Medium)
        logo_subtitle.setFont(logo_sub_font)

        brand_layout.addWidget(logo_title)
        brand_layout.addWidget(logo_subtitle)
        layout.addWidget(brand_container)

        entries = [
            ("inicio", "Início"),
            ("formularios", "Formulários recebidos"),
            ("adotantes", "Histórico de adotantes"),
            ("animais", "Catálogo de animais"),
        ]
        is_admin = (
            isinstance(usuario, dict)
            and str(usuario.get("role") or "").strip().lower() == "admin"
        )
        if is_admin:
            entries.append(("admin", "Administração"))

        for key, label in entries:
            button = QPushButton(label)
            button.setObjectName("navButton")
            button.setCheckable(True)
            button.setAccessibleName(label.strip())
            button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            button.setIcon(make_svg_icon(key, COLORS["muted"], 18))
            button.setIconSize(QSize(18, 18))
            self.nav_icon_keys[key] = key
            self.nav_buttons[key] = button

            button.clicked.connect(
                lambda checked=False, target=key: on_navigate(target)
            )

            self.nav_buttons[key] = button
            layout.addWidget(button)

        layout.addStretch()

        divider = QFrame()
        divider.setObjectName("sidebarDivider")
        divider.setFixedHeight(1)
        layout.addWidget(divider)
        layout.addSpacing(6)

        logout = QPushButton("Encerrar sessão")
        logout.setObjectName("logoutButton")
        logout.setCursor(Qt.CursorShape.PointingHandCursor)
        logout.setIcon(make_svg_icon("logout", COLORS["danger"], 17))
        logout.setIconSize(QSize(17, 17))
        logout.setMinimumHeight(42)
        logout.clicked.connect(on_logout)

        layout.addWidget(logout)

    def set_active_page(self, page):
        for key, button in self.nav_buttons.items():
            is_active = key == page
            button.setChecked(is_active)
            icon_color = (
                COLORS["primary"] if is_active else COLORS["muted"]
            )
            button.setIcon(
                make_svg_icon(self.nav_icon_keys[key], icon_color, 18)
            )


class GlobalHeader(QFrame):
    def __init__(self, usuario=None):
        super().__init__()

        self.setObjectName("globalHeader")
        self.usuario = usuario or {}

        self.nome_usuario = self._get_user_name()
        self.funcao_usuario = self._get_user_role()
        self.email_usuario = self._get_user_email()

        row = QHBoxLayout(self)
        row.setContentsMargins(28, 14, 28, 14)
        row.setSpacing(18)

        # =====================================================
        # TÍTULO E CONTEXTO DA SESSÃO
        # =====================================================

        title_col = QVBoxLayout()
        title_col.setContentsMargins(0, 0, 0, 0)
        title_col.setSpacing(2)

        title = QLabel("Abrace Gestão")
        title.setObjectName("globalHeaderTitle")
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.DemiBold))

        subtitle = QLabel("Painel de adoção responsável e acolhimento")
        subtitle.setObjectName("globalHeaderSubtitle")
        subtitle.setFont(QFont("Segoe UI", 9, QFont.Weight.Normal))

        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        row.addLayout(title_col)

        row.addStretch()

        # =====================================================
        # BUSCA INTEGRADA COM ÍCONE SVG
        # =====================================================

        search = QLineEdit()
        self.search = search
        search.setObjectName("globalHeaderSearch")
        search.setPlaceholderText("Buscar adotante, pet ou protocolo...")
        search.setClearButtonEnabled(True)
        search.setFixedWidth(320)
        search.setMinimumHeight(38)
        search.addAction(
            make_svg_icon("search", COLORS["muted"], 16),
            QLineEdit.ActionPosition.LeadingPosition,
        )
        search.setAccessibleName("Buscar nesta tela")
        search.setClearButtonEnabled(True)
        search.setFixedWidth(300)

        row.addWidget(search)

        # =====================================================
        # IDENTIFICAÇÃO E AVATAR LIMPO
        # =====================================================

        user_Summary = QVBoxLayout()
        user_Summary.setContentsMargins(6, 0, 2, 0)
        user_Summary.setSpacing(1)
        user_Summary.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        self.header_name_label = QLabel(self.nome_usuario)
        self.header_name_label.setObjectName("headerUserName")
        self.header_name_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.header_name_label.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))

        self.header_role_label = QLabel(self.funcao_usuario)
        self.header_role_label.setObjectName("headerUserRole")
        self.header_role_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.header_role_label.setFont(QFont("Segoe UI", 8, QFont.Weight.Normal))

        user_Summary.addWidget(self.header_name_label)
        user_Summary.addWidget(self.header_role_label)
        row.addLayout(user_Summary)

        iniciais = self._get_initials(self.nome_usuario)

        self.avatar_button = QPushButton(iniciais)
        self.avatar_button.setObjectName("profileAvatar")
        self.avatar_button.setFixedSize(40, 40)
        self.avatar_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.avatar_button.setToolTip("Abrir menu de perfil e conta")
        self.avatar_button.clicked.connect(self._open_profile_menu)

        row.addWidget(self.avatar_button)

    # =====================================================
    # DADOS DO USUÁRIO
    # =====================================================

    def _get_user_name(self):
        if not isinstance(self.usuario, dict):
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
        if not isinstance(self.usuario, dict):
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
        if not isinstance(self.usuario, dict):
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

        return (parts[0][0] + parts[-1][0]).upper()

    # =====================================================
    # MENU DO PERFIL
    # =====================================================

    def _open_profile_menu(self):
        menu = QMenu(self)
        menu.setObjectName("profileMenu")

        # =================================================
        # CABEÇALHO DO USUÁRIO
        # =================================================

        user_action = QWidgetAction(menu)
        user_widget = QWidget()
        user_widget.setObjectName("profileMenuHeader")

        user_layout = QVBoxLayout(user_widget)
        user_layout.setContentsMargins(14, 12, 14, 10)
        user_layout.setSpacing(3)

        name = QLabel(self.nome_usuario)
        name.setObjectName("profileMenuName")
        name.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))

        role = QLabel(self.funcao_usuario)
        role.setObjectName("profileMenuRole")
        role.setFont(QFont("Segoe UI", 9, QFont.Weight.Medium))

        user_layout.addWidget(name)
        user_layout.addWidget(role)

        if self.email_usuario:
            email = QLabel(self.email_usuario)
            email.setObjectName("profileMenuEmail")
            email.setFont(QFont("Segoe UI", 9, QFont.Weight.Normal))
            user_layout.addWidget(email)

        user_action.setDefaultWidget(user_widget)
        menu.addAction(user_action)
        menu.addSeparator()

        # =================================================
        # PERFIL (COM QICON SVG)
        # =================================================

        profile_action = QAction(
            make_svg_icon("user", COLORS["text_secondary"], 16),
            "Meu perfil",
            menu,
        )
        profile_action.triggered.connect(self._open_profile)
        menu.addAction(profile_action)

        # =================================================
        # TROCAR SENHA (COM QICON SVG)
        # =================================================

        password_action = QAction(
            make_svg_icon("key", COLORS["text_secondary"], 16),
            "Trocar senha",
            menu,
        )
        password_action.triggered.connect(self._change_password)
        menu.addAction(password_action)

        # =================================================
        # ABRIR MENU ALINHADO À DIREITA DO AVATAR
        # =================================================

        menu_width = max(menu.sizeHint().width(), 220)
        bottom_right = self.avatar_button.mapToGlobal(
            self.avatar_button.rect().bottomRight()
        )
        position = QPoint(bottom_right.x() - menu_width, bottom_right.y() + 6)
        menu.exec(position)

    # =====================================================
    # PERFIL
    # =====================================================

    def _open_profile(self):
        dialog = QDialog(self)
        dialog.setObjectName("profileDialog")
        dialog.setWindowTitle("Meu perfil")
        dialog.setFixedWidth(440)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(28, 28, 28, 26)
        layout.setSpacing(14)

        title = QLabel("Meu perfil")
        title.setObjectName("dialogTitle")
        title.setFont(QFont("Segoe UI", 17, QFont.Weight.Bold))
        layout.addWidget(title)

        subtitle = QLabel("Atualize seus dados de identificação na equipe da ONG.")
        subtitle.setObjectName("dialogSubtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        layout.addSpacing(4)

        # NOME
        lbl_nome = QLabel("Nome completo")
        lbl_nome.setObjectName("fieldLabel")
        layout.addWidget(lbl_nome)

        name_input = QLineEdit(self.nome_usuario)
        name_input.setMinimumHeight(40)
        layout.addWidget(name_input)

        # FUNÇÃO
        lbl_role = QLabel("Função na ONG")
        lbl_role.setObjectName("fieldLabel")
        layout.addWidget(lbl_role)

        role_input = QLineEdit(self.funcao_usuario)
        role_input.setObjectName("readOnlyInput")
        role_input.setReadOnly(True)
        role_input.setMinimumHeight(40)
        layout.addWidget(role_input)

        # E-MAIL
        lbl_email = QLabel("E-mail de acesso")
        lbl_email.setObjectName("fieldLabel")
        layout.addWidget(lbl_email)

        email_input = QLineEdit(self.email_usuario)
        email_input.setPlaceholderText("Digite seu e-mail")
        email_input.setMinimumHeight(40)
        layout.addWidget(email_input)

        layout.addSpacing(8)

        # BOTÕES
        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        buttons.addStretch()

        cancel = QPushButton("Cancelar")
        cancel.setObjectName("secondaryButton")
        cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel.setMinimumHeight(40)
        cancel.clicked.connect(dialog.reject)

        save = QPushButton("Salvar alterações")
        save.setObjectName("primaryButton")
        save.setCursor(Qt.CursorShape.PointingHandCursor)
        save.setMinimumHeight(40)
        save.clicked.connect(
            lambda: self._save_profile(dialog, name_input, email_input)
        )

        buttons.addWidget(cancel)
        buttons.addWidget(save)
        layout.addLayout(buttons)

        dialog.exec()

    # =====================================================
    # SALVAR PERFIL
    # =====================================================

    def _save_profile(self, dialog, name_input, email_input):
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

        self.header_name_label.setText(self.nome_usuario)
        self.avatar_button.setText(self._get_initials(self.nome_usuario))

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
        dialog.setObjectName("passwordRequestDialog")
        dialog.setWindowTitle("Solicitar troca de senha")
        dialog.setFixedWidth(450)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(28, 28, 28, 26)
        layout.setSpacing(14)

        title = QLabel("Solicitar redefinição de senha")
        title.setObjectName("dialogTitle")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        layout.addWidget(title)

        msg = QLabel(
            "A redefinição direta de senha só ocorre no primeiro acesso.\n\n"
            "Deseja confirmar o envio de uma solicitação para a Administração? "
            "Assim que o Administrador autorizar no painel, você poderá definir "
            "sua nova senha no próximo login."
        )
        msg.setObjectName("dialogBodyText")
        msg.setWordWrap(True)
        layout.addWidget(msg)

        layout.addSpacing(6)

        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        buttons.addStretch()

        cancel = QPushButton("Cancelar")
        cancel.setObjectName("secondaryButton")
        cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel.setMinimumHeight(40)
        cancel.clicked.connect(dialog.reject)

        confirm = QPushButton("Confirmar solicitação")
        confirm.setObjectName("primaryButton")
        confirm.setCursor(Qt.CursorShape.PointingHandCursor)
        confirm.setMinimumHeight(40)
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
        self.sidebar = None

        self.setWindowTitle("MeAdotaPet — Painel da ONG Abrace")
        self.resize(1380, 820)
        self.setMinimumSize(1120, 720)

        self._show_login()

    def _show_login(self):
        self.sidebar = None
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
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.stack = QStackedWidget()
        self.stack.setObjectName("workspaceStack")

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
        # BARRA LATERAL ORGÂNICA
        # =================================================

        self.sidebar = Sidebar(
            self._navigate,
            self._logout,
            self.usuario,
        )
        layout.addWidget(self.sidebar)

        # =================================================
        # CONTEÚDO PRINCIPAL E HEADER INTEGRADO
        # =================================================

        content = QWidget()
        content.setObjectName("workspaceArea")

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        self.global_header = GlobalHeader(self.usuario)
        self.global_header.search.textChanged.connect(
            self._header_search_changed
        )
        content_layout.addWidget(self.global_header)
        content_layout.addWidget(self.stack, 1)

        layout.addWidget(content, 1)

        self.setCentralWidget(root)
        self._navigate("inicio")

    def _navigate(self, page):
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
    app = QApplication.instance() or QApplication(sys.argv)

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
