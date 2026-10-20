import logging
import sys
from PySide6.QtCore import QByteArray, QPoint, QSize, Qt, Signal
from PySide6.QtGui import QAction, QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)
from app_resources import load_logo_pixmap
from screens.formularios import FormulariosPage
from screens.home import DashboardHome
from screens.adotantes import AdotantesPage
from screens.admin import AdminPage
from screens.login import LoginPage
from screens.animais import AnimaisPage
from services.animais_service import listar_animais
from services.funcionarios_service import (
    atualizar_proprio_perfil,
    solicitar_redefinicao_senha,
)
from services.interessados_service import listar_interessados
from services.supabase_client import MOCK_MODE, supabase

# Paleta orgânica e acolhedora: Verde Sálvia Profundo, Terracota Suave e Areia/Linho
COLORS = {
    "primary": "#2F5D50",          # Verde sálvia profundo / pinho
    "primary_hover": "#244A3F",    # Sálvia escuro para hover
    "primary_pressed": "#1B3830",  # Sálvia intenso para clique
    "primary_soft": "#E3EFEA",     # Fundo suave para item ativo / foco
    "primary_muted": "#B8D1C8",    # Borda sutil sálvia
    "accent": "#C86D51",           # Terracota acolhedor
    "accent_soft": "#F6E5DF",      # Terracota suave (avatar e destaques)
    "accent_text": "#8C3F27",      # Terracota escuro para alto contraste
    "background": "#F6F4EF",       # Linho / Alabastro quente (área de trabalho)
    "surface": "#FCFBF8",          # Marfim suave (sidebar, header e cards)
    "surface_elevated": "#FFFFFF", # Branco puro para inputs focados e modais
    "surface_subtle": "#EFECE5",   # Pedra suave para campos de busca e hover neutro
    "text": "#1F2924",             # Carvão orgânico (substitui preto/azul escuro frio)
    "text_secondary": "#4A5750",   # Ardósia quente para textos de apoio
    "muted": "#6E7B73",            # Cinza-sálvia para metadados e legendas
    "border": "#E6E2D8",           # Divisor sutil de areia (sem bordas duras)
    "danger": "#B83B2B",           # Vermelho terroso
    "danger_soft": "#FBECE9",      # Fundo suave de alerta/saída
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

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 28, 20, 24)
        layout.setSpacing(6)

        # Identidade da ONG com hierarquia tipográfica acolhedora
        brand_container = QWidget()
        brand_container.setObjectName("brandContainer")
        brand_layout = QVBoxLayout(brand_container)
        brand_layout.setContentsMargins(10, 0, 10, 18)
        brand_layout.setSpacing(0)

        brand_row = QHBoxLayout()
        brand_row.setContentsMargins(0, 0, 0, 0)
        brand_row.setSpacing(10)

        logo = QLabel()
        logo.setObjectName("organizationLogo")
        logo.setFixedSize(42, 42)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setPixmap(load_logo_pixmap(QSize(42, 42)))

        logo_title = QLabel("Abrace")
        logo_title.setObjectName("sidebarLogo")
        logo_title_font = QFont("Segoe UI", 19, QFont.Weight.Bold)
        logo_title.setFont(logo_title_font)

        logo_subtitle = QLabel("MEADOTAPET · Gestão da ONG")
        logo_subtitle.setObjectName("sidebarSubtitle")
        logo_sub_font = QFont("Segoe UI", 9, QFont.Weight.Medium)
        logo_subtitle.setFont(logo_sub_font)

        brand_text = QVBoxLayout()
        brand_text.setContentsMargins(0, 0, 0, 0)
        brand_text.setSpacing(2)
        brand_text.addWidget(logo_title)
        brand_text.addWidget(logo_subtitle)

        brand_row.addWidget(logo)
        brand_row.addLayout(brand_text, 1)
        brand_layout.addLayout(brand_row)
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
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setIcon(make_svg_icon(key, COLORS["text_secondary"], 18))
            button.setIconSize(QSize(18, 18))
            button.setMinimumHeight(44)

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

    def set_active_page(self, active_key: str):
        """Atualiza o estado ativo e a cor do ícone SVG da navegação."""
        for key, button in self.nav_buttons.items():
            is_active = key == active_key
            button.setChecked(is_active)
            icon_color = COLORS["primary"] if is_active else COLORS["text_secondary"]
            button.setIcon(make_svg_icon(key, icon_color, 18))


class GlobalHeader(QFrame):
    search_requested = Signal(str)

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

        brand = QWidget()
        brand.setObjectName("headerBrand")
        brand_layout = QHBoxLayout(brand)
        brand_layout.setContentsMargins(0, 0, 0, 0)
        brand_layout.setSpacing(10)

        logo = QLabel()
        logo.setObjectName("organizationLogo")
        logo.setFixedSize(36, 36)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setPixmap(load_logo_pixmap(QSize(36, 36)))
        brand_layout.addWidget(logo)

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
        brand_layout.addLayout(title_col)
        row.addWidget(brand)

        # =====================================================
        # BUSCA INTEGRADA COM ÍCONE SVG
        # =====================================================

        self.search_input = QLineEdit()
        self.search_input.setObjectName("globalHeaderSearch")
        self.search_input.setPlaceholderText("Buscar adotante, pet ou protocolo...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setMinimumWidth(200)
        self.search_input.setMaximumWidth(320)
        self.search_input.setMinimumHeight(38)
        self.search_input.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )
        self.search_input.addAction(
            make_svg_icon("search", COLORS["muted"], 16),
            QLineEdit.ActionPosition.LeadingPosition,
        )
        self.search_input.returnPressed.connect(
            lambda: self.search_requested.emit(self.search_input.text())
        )

        row.addWidget(self.search_input, 1)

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


class GlobalSearchDialog(QDialog):
   def __init__(self, results, parent=None):
       super().__init__(parent)
       self.results = results
       self.selected_result = None

       self.setWindowTitle("Resultados da busca")
       self.setMinimumWidth(520)

       layout = QVBoxLayout(self)
       layout.setSpacing(12)

       description = QLabel("Selecione um registro para abrir:")
       layout.addWidget(description)

       self.results_list = QListWidget()
       self.results_list.setSelectionMode(
           QListWidget.SelectionMode.SingleSelection
       )
       for result in results:
           QListWidgetItem(result["label"], self.results_list)
       self.results_list.itemDoubleClicked.connect(self.accept)
       layout.addWidget(self.results_list)

       buttons = QDialogButtonBox(
           QDialogButtonBox.StandardButton.Open
           | QDialogButtonBox.StandardButton.Cancel
       )
       self.open_button = buttons.button(
           QDialogButtonBox.StandardButton.Open
       )
       self.open_button.setText("Abrir")
       self.open_button.setDefault(True)
       self.open_button.clicked.connect(self.accept)
       buttons.rejected.connect(self.reject)
       layout.addWidget(buttons)

       if results:
           self.results_list.setCurrentRow(0)

   def accept(self):
       row = self.results_list.currentRow()
       if row < 0:
           return
       self.selected_result = self.results[row]
       super().accept()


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
        self.setCentralWidget(LoginPage(self._login_success))

    def _login_success(self, usuario):
        self.usuario = usuario
        self._show_panel()

    def _show_panel(self):
        root = QWidget()
        root.setObjectName("appShell")

        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.stack = QStackedWidget()
        self.stack.setObjectName("workspaceStack")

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
            self.stack.addWidget(page)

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

        header = GlobalHeader(self.usuario)
        header.search_requested.connect(self._global_search)
        content_layout.addWidget(header)
        content_layout.addWidget(self.stack, 1)

        layout.addWidget(content, 1)

        self.setCentralWidget(root)
        self._navigate("inicio")

    def _navigate(self, page):
        if page == "formularios" and page in self.pages:
            self.pages[page].load_data()
        elif page == "adotantes" and page in self.pages:
            self.pages[page].load_data()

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
            self.stack.setCurrentWidget(self.pages[page])
            if self.sidebar is not None:
                self.sidebar.set_active_page(page)

    def _global_search(self, raw_query):
        query = str(raw_query or "").strip().casefold()
        if not query:
            return

        try:
            interessados = listar_interessados() or []
            animais = listar_animais() or []
        except Exception:
            logging.exception("Falha ao consultar registros na busca global.")
            QMessageBox.critical(
                self,
                "Falha na busca",
                "Não foi possível consultar os registros. "
                "Verifique a conexão e tente novamente.",
            )
            return

        results = []
        for interessado in interessados:
            nome = str(interessado.get("nome") or "")
            email = str(interessado.get("email") or "")
            if query in nome.casefold() or query in email.casefold():
                results.append(
                    {
                        "page": "adotantes",
                        "record": interessado,
                        "label": f"Adotante · {nome or 'Sem nome'} · {email}",
                    }
                )

            protocolo = str(interessado.get("protocolo") or "")
            if protocolo and query in protocolo.casefold():
                results.append(
                    {
                        "page": "formularios",
                        "record": interessado,
                        "label": (
                            f"Formulário · Protocolo #{protocolo} · "
                            f"{nome or 'Adotante sem nome'}"
                        ),
                    }
                )

        for animal in animais:
            nome = str(animal.get("nome") or "")
            if nome and query in nome.casefold():
                results.append(
                    {
                        "page": "animais",
                        "record": animal,
                        "label": f"Animal · {nome}",
                    }
                )

        if not results:
            QMessageBox.information(
                self,
                "Busca global",
                "Nenhum registro foi encontrado para esta busca.",
            )
            return

        dialog = GlobalSearchDialog(results, self)
        if (
            dialog.exec() != QDialog.DialogCode.Accepted
            or dialog.selected_result is None
        ):
            return

        result = dialog.selected_result
        self._navigate(result["page"])
        if result["page"] == "adotantes":
            self.pages["adotantes"]._view_adopter(result["record"])
        elif result["page"] == "formularios":
            self.pages["formularios"]._view_form(result["record"])
        else:
            self.pages["animais"]._abrir_detalhes(result["record"])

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

    base_font = QFont("Segoe UI", 10)
    base_font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    app.setFont(base_font)
    app.setStyleSheet(STYLESHEET)

    window = MainWindow()
    window.show()

    return app.exec()


STYLESHEET = f"""
/* =========================================================
   BASE & SUPERFÍCIES ORGÂNICAS
   ========================================================= */
QWidget {{
    background: {COLORS['background']};
    color: {COLORS['text']};
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13px;
    selection-background-color: {COLORS['primary_soft']};
    selection-color: {COLORS['primary']};
}}

QMainWindow, #appShell, #workspaceArea, #workspaceStack {{
    background: {COLORS['background']};
}}

QDialog, QMessageBox {{
    background: {COLORS['surface_elevated']};
    color: {COLORS['text']};
}}

QDialog QLabel, QMessageBox QLabel {{
    background: transparent;
    color: {COLORS['text']};
}}

#dialogTitle {{
    color: {COLORS['text']};
    font-size: 19px;
    font-weight: 700;
}}

#dialogSubtitle, #dialogBodyText {{
    color: {COLORS['text_secondary']};
    font-size: 13px;
}}

#dialogSectionTitle {{
    background: transparent;
    color: {COLORS['primary']};
    font-size: 15px;
    font-weight: 700;
}}

#cardAttachmentSection {{
    background: {COLORS['surface']};
    border: 1px solid {COLORS['border']};
    border-radius: 12px;
}}

#cardAttachmentPreview {{
    background: {COLORS['surface_subtle']};
    color: {COLORS['muted']};
    border: 1px solid {COLORS['border']};
    border-radius: 10px;
}}

#fieldLabel {{
    color: {COLORS['text_secondary']};
    font-size: 12px;
    font-weight: 600;
    padding-top: 2px;
}}

/* =========================================================
   CAMPOS DE ENTRADA E COMBOS
   ========================================================= */
QLineEdit, QComboBox {{
    background: {COLORS['surface_elevated']};
    color: {COLORS['text']};
    border: 1px solid {COLORS['border']};
    border-radius: 10px;
    padding: 9px 13px;
    font-size: 13px;
}}

QLineEdit:hover, QComboBox:hover {{
    border: 1px solid {COLORS['primary_muted']};
}}

QLineEdit:focus, QComboBox:focus {{
    background: {COLORS['surface_elevated']};
    border: 1.5px solid {COLORS['primary']};
}}

QLineEdit#readOnlyInput {{
    background: {COLORS['surface_subtle']};
    color: {COLORS['muted']};
    border: 1px solid {COLORS['border']};
}}

/* =========================================================
   BOTÕES GLOBAIS E ESTADOS DE INTERAÇÃO
   ========================================================= */
QPushButton {{
    background: {COLORS['primary']};
    color: #FFFFFF;
    border: none;
    border-radius: 10px;
    padding: 10px 18px;
    font-size: 13px;
    font-weight: 600;
}}

QPushButton:hover {{
    background: {COLORS['primary_hover']};
}}

QPushButton:pressed {{
    background: {COLORS['primary_pressed']};
}}

QPushButton:disabled {{
    background: {COLORS['surface_subtle']};
    color: {COLORS['muted']};
}}

#primaryButton {{
    background: {COLORS['primary']};
    color: #FFFFFF;
    border-radius: 10px;
    padding: 10px 18px;
    font-weight: 600;
}}

#primaryButton:hover {{
    background: {COLORS['primary_hover']};
}}

#primaryButton:pressed {{
    background: {COLORS['primary_pressed']};
}}

#secondaryButton {{
    background: {COLORS['surface_elevated']};
    color: {COLORS['text']};
    border: 1px solid {COLORS['border']};
    border-radius: 10px;
    padding: 10px 16px;
    font-weight: 600;
}}

#secondaryButton:hover {{
    background: {COLORS['surface_subtle']};
    border: 1px solid {COLORS['primary_muted']};
    color: {COLORS['primary']};
}}

#secondaryButton:pressed {{
    background: {COLORS['primary_soft']};
}}

#newButton {{
    background: {COLORS['accent']};
    color: #FFFFFF;
    border-radius: 10px;
    padding: 10px 18px;
    font-weight: 600;
}}

#newButton:hover {{
    background: #B55D42;
}}

/* =========================================================
   SIDEBAR HARMÔNICA E NAVEGAÇÃO
   ========================================================= */
#sidebar {{
    background: {COLORS['surface']};
    border-right: 1px solid {COLORS['border']};
}}

#brandContainer {{
    background: transparent;
}}

#headerBrand {{
    background: transparent;
}}

#organizationLogo {{
    background: transparent;
}}

#sidebarLogo {{
    background: transparent;
    color: {COLORS['primary']};
    font-size: 24px;
    font-weight: 800;
    letter-spacing: -0.4px;
}}

#sidebarSubtitle {{
    background: transparent;
    color: {COLORS['muted']};
    font-size: 11px;
    font-weight: 500;
}}

#sidebarDivider {{
    background: {COLORS['border']};
    border: none;
}}

#navButton {{
    background: transparent;
    color: {COLORS['text_secondary']};
    text-align: left;
    border: none;
    border-radius: 11px;
    padding: 11px 14px;
    font-size: 13px;
    font-weight: 500;
}}

#navButton:hover {{
    background: {COLORS['surface_subtle']};
    color: {COLORS['text']};
}}

#navButton:pressed {{
    background: {COLORS['primary_soft']};
}}

#navButton:checked {{
    background: {COLORS['primary_soft']};
    color: {COLORS['primary']};
    font-weight: 700;
}}

#logoutButton {{
    background: transparent;
    color: {COLORS['danger']};
    text-align: left;
    border: none;
    border-radius: 11px;
    padding: 10px 14px;
    font-size: 13px;
    font-weight: 600;
}}

#logoutButton:hover {{
    background: {COLORS['danger_soft']};
    color: {COLORS['danger']};
}}

#logoutButton:pressed {{
    background: {COLORS['danger_soft']};
}}

/* =========================================================
   GLOBAL HEADER INTEGRADO (SEM CONFLITO DE CORES)
   ========================================================= */
#globalHeader {{
    background: {COLORS['surface']};
    border-bottom: 1px solid {COLORS['border']};
    min-height: 70px;
}}

#globalHeaderTitle {{
    background: transparent;
    color: {COLORS['text']};
    font-size: 17px;
    font-weight: 700;
}}

#globalHeaderSubtitle {{
    background: transparent;
    color: {COLORS['muted']};
    font-size: 11px;
}}

#globalHeaderSearch {{
    background: {COLORS['surface_subtle']};
    color: {COLORS['text']};
    border: 1px solid transparent;
    border-radius: 19px;
    padding: 8px 14px 8px 6px;
    font-size: 13px;
}}

#globalHeaderSearch:hover {{
    background: {COLORS['surface_subtle']};
}}

#globalHeaderSearch:focus {{
    background: {COLORS['surface_elevated']};
    border: 1.5px solid {COLORS['primary']};
}}

#globalHeaderSearch::placeholder {{
    color: {COLORS['muted']};
}}

#headerUserName {{
    background: transparent;
    color: {COLORS['text']};
    font-size: 13px;
    font-weight: 600;
}}

#headerUserRole {{
    background: transparent;
    color: {COLORS['muted']};
    font-size: 11px;
}}

QPushButton#profileAvatar {{
    background: {COLORS['accent_soft']};
    color: {COLORS['accent_text']};
    border: 1px solid #EBD0C6;
    border-radius: 20px;
    padding: 0px;
    font-size: 13px;
    font-weight: 700;
}}

QPushButton#profileAvatar:hover {{
    background: #F0D5CB;
    border: 1px solid {COLORS['accent']};
}}

QPushButton#profileAvatar:pressed {{
    background: #E6C4B8;
}}

/* =========================================================
   MENU DE PERFIL
   ========================================================= */
QMenu#profileMenu {{
    background: {COLORS['surface_elevated']};
    border: 1px solid {COLORS['border']};
    border-radius: 12px;
    padding: 8px;
}}

QMenu#profileMenu::item {{
    color: {COLORS['text']};
    padding: 10px 16px;
    border-radius: 8px;
    font-size: 13px;
    font-weight: 500;
}}

QMenu#profileMenu::item:selected {{
    background: {COLORS['primary_soft']};
    color: {COLORS['primary']};
}}

QMenu#profileMenu::separator {{
    height: 1px;
    background: {COLORS['border']};
    margin: 6px 8px;
}}

#profileMenuHeader {{
    background: transparent;
}}

#profileMenuName {{
    color: {COLORS['text']};
    background: transparent;
    font-size: 14px;
    font-weight: 700;
}}

#profileMenuRole {{
    color: {COLORS['primary']};
    background: transparent;
    font-size: 11px;
    font-weight: 600;
}}

#profileMenuEmail {{
    color: {COLORS['muted']};
    background: transparent;
    font-size: 11px;
}}

/* =========================================================
   COMPONENTES DAS TELAS E LOGIN
   ========================================================= */
#loginCard {{
    background: {COLORS['surface_elevated']};
    border: 1px solid {COLORS['border']};
    border-radius: 18px;
}}

#loginBrand {{
    background: transparent;
    color: {COLORS['primary']};
    font-size: 28px;
    font-weight: 800;
}}

#loginAppName {{
    background: transparent;
    color: {COLORS['accent']};
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1.5px;
}}

#loginTitle {{
    background: transparent;
    color: {COLORS['text']};
    font-size: 21px;
    font-weight: 700;
}}

#loginSubtitle, #loginFooter {{
    background: transparent;
    color: {COLORS['muted']};
    font-size: 12px;
}}

#loginNotice {{
    background: {COLORS['primary_soft']};
    color: {COLORS['primary']};
    border-radius: 10px;
    padding: 10px 12px;
    font-size: 12px;
}}

#loginFieldLabel {{
    background: transparent;
    color: {COLORS['text_secondary']};
    font-size: 12px;
    font-weight: 600;
}}

#loginError {{
    background: {COLORS['danger_soft']};
    color: {COLORS['danger']};
    border-radius: 9px;
    padding: 8px 10px;
    font-size: 12px;
    font-weight: 600;
}}

#pageTitle, #homeTitle, #title {{
    background: transparent;
    color: {COLORS['text']};
    font-size: 25px;
    font-weight: 700;
}}

#muted, #pagination {{
    background: transparent;
    color: {COLORS['muted']};
    font-size: 12px;
}}

#filterTrigger {{
    background: {COLORS['surface']};
    color: {COLORS['text']};
    border: 1px solid {COLORS['border']};
    border-radius: 10px;
}}

#filterTrigger:hover {{
    background: {COLORS['surface_subtle']};
}}

#homeFilters {{
    background: {COLORS['surface']};
    border: 1px solid {COLORS['border']};
    border-radius: 12px;
}}

#homeFilters QLabel {{
    color: {COLORS['muted']};
    background: transparent;
    font-size: 12px;
    font-weight: 600;
}}

#homeFilters QPushButton {{
    background: transparent;
    color: {COLORS['text_secondary']};
    border-radius: 16px;
    padding: 7px 14px;
    font-weight: 500;
}}

#homeFilters QPushButton:hover {{
    background: {COLORS['surface_subtle']};
}}

#homeFilters QPushButton:checked {{
    background: {COLORS['primary_soft']};
    color: {COLORS['primary']};
    font-weight: 700;
}}

#homeKpi {{
    background: {COLORS['surface']};
    border: 1px solid {COLORS['border']};
    border-radius: 14px;
}}

#homeKpiLabel {{
    color: {COLORS['text_secondary']};
    background: transparent;
    font-size: 12px;
    font-weight: 500;
}}

#homeKpiIcon {{
    min-width: 36px;
    max-width: 36px;
    min-height: 36px;
    max-height: 36px;
    border-radius: 10px;
    font-size: 17px;
    font-weight: 700;
    qproperty-alignment: AlignCenter;
}}

#homeKpiChip {{
    background: {COLORS['primary_soft']};
    color: {COLORS['primary']};
    border-radius: 10px;
    padding: 4px 8px;
    font-size: 11px;
    font-weight: 600;
}}

/* =========================================================
   TABELAS E BARRAS DE ROLAGEM SUAVES
   ========================================================= */
QTableWidget, #homeTable {{
    background: {COLORS['surface']};
    alternate-background-color: {COLORS['background']};
    border: 1px solid {COLORS['border']};
    border-radius: 12px;
    gridline-color: {COLORS['border']};
}}

QHeaderView::section {{
    background: {COLORS['surface_subtle']};
    color: {COLORS['text_secondary']};
    border: none;
    padding: 10px 12px;
    font-size: 12px;
    font-weight: 700;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 4px 2px 4px 2px;
}}

QScrollBar::handle:vertical {{
    background: {COLORS['primary_muted']};
    min-height: 28px;
    border-radius: 3px;
}}

QScrollBar::handle:vertical:hover {{
    background: {COLORS['muted']};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}

#notice {{
    background: {COLORS['primary_soft']};
    color: {COLORS['primary']};
    border: 1px solid {COLORS['primary_muted']};
    border-radius: 10px;
    padding: 11px 14px;
}}

#error {{
    color: {COLORS['danger']};
}}

#value {{
    background: transparent;
    color: {COLORS['primary']};
    font-weight: 700;
}}
"""