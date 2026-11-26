import logging
import sys
import unicodedata
from PySide6.QtCore import QByteArray, QEvent, QPoint, QSize, Qt, QTimer, Signal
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
from app_resources import load_logo_pixmap, resource_path
from screens.formularios import FormulariosPage
from screens.home import DashboardHome
from screens.adotantes import AdotantesPage
from screens.admin import AdminPage
from screens.loading import DataLoaderThread, LoadingPage, LoginLoaderThread
from screens.login import LoginPage
from screens.animais import AnimaisPage
from services.animais_service import listar_animais
from services.funcionarios_service import (
    atualizar_proprio_perfil,
    solicitar_redefinicao_senha,
)
from services.interessados_service import listar_interessados
from services.supabase_client import MOCK_MODE, marca_ong_ativa, supabase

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

        logo_title = QLabel(marca_ong_ativa("Abrace"))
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


class SearchSuggestionRow(QFrame):
    clicked = Signal(dict)
    hovered = Signal(int)

    _PAGE_META = {
        "animais": ("animais", "Catálogo de animais →", COLORS["accent_soft"], COLORS["accent_text"]),
        "adotantes": ("adotantes", "Histórico de adotantes →", COLORS["primary_soft"], COLORS["primary"]),
        "formularios": ("formularios", "Formulários recebidos →", COLORS["primary_soft"], COLORS["primary"]),
    }

    def __init__(self, index: int, result: dict, parent=None):
        super().__init__(parent)
        self.index = index
        self.result = result
        self.is_active = False

        self.setObjectName("searchSuggestionRow")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        page = str(result.get("page") or "inicio")
        icon_key, badge_text, icon_bg, icon_fg = self._PAGE_META.get(
            page,
            ("inicio", "Abrir tela →", COLORS["primary_soft"], COLORS["primary"]),
        )
        self._icon_key = icon_key
        self._icon_bg = icon_bg
        self._icon_fg = icon_fg

        row = QHBoxLayout(self)
        row.setContentsMargins(12, 9, 12, 9)
        row.setSpacing(12)

        self.icon_badge = QLabel()
        self.icon_badge.setFixedSize(34, 34)
        self.icon_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_badge.setPixmap(make_svg_icon(icon_key, icon_fg, 17).pixmap(17, 17))
        self.icon_badge.setStyleSheet(
            f"background: {icon_bg}; border-radius: 9px; border: none;"
        )
        self.icon_badge.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        row.addWidget(self.icon_badge)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(2)

        title_text = str(result.get("title") or result.get("label") or "Registro")
        subtitle_text = str(result.get("subtitle") or "")

        self.title_lbl = QLabel(title_text)
        self.title_lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        self.title_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        text_col.addWidget(self.title_lbl)

        if subtitle_text:
            self.sub_lbl = QLabel(subtitle_text)
            self.sub_lbl.setFont(QFont("Segoe UI", 9, QFont.Weight.Normal))
            self.sub_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            text_col.addWidget(self.sub_lbl)
        else:
            self.sub_lbl = None

        row.addLayout(text_col, 1)

        self.dest_chip = QLabel(badge_text)
        self.dest_chip.setFont(QFont("Segoe UI", 8, QFont.Weight.DemiBold))
        self.dest_chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.dest_chip.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        row.addWidget(self.dest_chip)

        self.set_active(False)

    def set_active(self, active: bool):
        self.is_active = active
        if active:
            self.setStyleSheet(
                f"""
                QFrame#searchSuggestionRow {{
                    background: {COLORS['primary_soft']};
                    border: 1px solid {COLORS['primary_muted']};
                    border-radius: 10px;
                }}
                """
            )
            self.title_lbl.setStyleSheet(f"color: {COLORS['primary']}; background: transparent; border: none;")
            if self.sub_lbl:
                self.sub_lbl.setStyleSheet(f"color: {COLORS['text_secondary']}; background: transparent; border: none;")
            self.dest_chip.setStyleSheet(
                f"""
                background: {COLORS['surface_elevated']};
                color: {COLORS['primary']};
                border-radius: 7px;
                padding: 4px 9px;
                border: none;
                """
            )
        else:
            self.setStyleSheet(
                """
                QFrame#searchSuggestionRow {
                    background: transparent;
                    border: 1px solid transparent;
                    border-radius: 10px;
                }
                """
            )
            self.title_lbl.setStyleSheet(f"color: {COLORS['text']}; background: transparent; border: none;")
            if self.sub_lbl:
                self.sub_lbl.setStyleSheet(f"color: {COLORS['muted']}; background: transparent; border: none;")
            self.dest_chip.setStyleSheet(
                f"""
                background: {COLORS['surface_subtle']};
                color: {COLORS['text_secondary']};
                border-radius: 7px;
                padding: 4px 9px;
                border: none;
                """
            )

    def enterEvent(self, event):
        self.hovered.emit(self.index)
        super().enterEvent(event)

    def mouseReleaseEvent(self, event):
        if (
            event.button() == Qt.MouseButton.LeftButton
            and self.rect().contains(event.position().toPoint())
        ):
            self.clicked.emit(self.result)
        super().mouseReleaseEvent(event)


class SearchSuggestionPopup(QFrame):
    suggestion_chosen = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(
            parent,
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowDoesNotAcceptFocus,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self.results = []
        self.rows = []
        self.active_index = -1
        self.last_query = ""

        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 6, 10, 14)

        self.card = QFrame()
        self.card.setObjectName("searchSuggestionCard")
        self.card.setStyleSheet(
            f"""
            QFrame#searchSuggestionCard {{
                background: {COLORS['surface_elevated']};
                border: 1px solid {COLORS['primary_muted']};
                border-radius: 14px;
            }}
            """
        )
        apply_soft_shadow(self.card, blur=26, y_offset=6, alpha=28)

        self.card_layout = QVBoxLayout(self.card)
        self.card_layout.setContentsMargins(10, 10, 10, 10)
        self.card_layout.setSpacing(4)

        header_row = QHBoxLayout()
        header_row.setContentsMargins(6, 2, 6, 4)

        self.header_lbl = QLabel("SUGESTÕES ENCONTRADAS")
        self.header_lbl.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        self.header_lbl.setStyleSheet(
            f"color: {COLORS['muted']}; background: transparent; letter-spacing: 0.6px;"
        )

        self.hint_lbl = QLabel("↑↓ navegar · Enter ir à tela")
        self.hint_lbl.setFont(QFont("Segoe UI", 8, QFont.Weight.Normal))
        self.hint_lbl.setStyleSheet(f"color: {COLORS['muted']}; background: transparent;")

        header_row.addWidget(self.header_lbl)
        header_row.addStretch()
        header_row.addWidget(self.hint_lbl)
        self.card_layout.addLayout(header_row)

        self.items_container = QWidget()
        self.items_container.setStyleSheet("background: transparent;")
        self.items_layout = QVBoxLayout(self.items_container)
        self.items_layout.setContentsMargins(0, 0, 0, 0)
        self.items_layout.setSpacing(3)
        self.card_layout.addWidget(self.items_container)

        outer.addWidget(self.card)

    def update_suggestions(self, query: str, results: list, anchor_widget: QWidget):
        while self.items_layout.count():
            child = self.items_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        self.results = list(results[:6])
        self.rows = []
        self.active_index = -1
        self.last_query = query.strip()

        if not query.strip():
            self.hide()
            return

        if not self.results:
            self.header_lbl.setText("BUSCA RÁPIDA")
            self.hint_lbl.setText("Pressione Enter para confirmar")

            empty_box = QFrame()
            empty_box.setStyleSheet(
                f"""
                QFrame {{
                    background: {COLORS['surface']};
                    border: 1px dashed {COLORS['border']};
                    border-radius: 10px;
                }}
                """
            )
            empty_layout = QVBoxLayout(empty_box)
            empty_layout.setContentsMargins(14, 12, 14, 12)
            empty_layout.setSpacing(3)

            empty_title = QLabel(f"Nenhuma sugestão para «{query.strip()}»")
            empty_title.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
            empty_title.setStyleSheet(f"color: {COLORS['text_secondary']}; border: none; background: transparent;")

            empty_sub = QLabel("Tente buscar por outro nome de pet, adotante, e-mail ou protocolo.")
            empty_sub.setFont(QFont("Segoe UI", 9, QFont.Weight.Normal))
            empty_sub.setStyleSheet(f"color: {COLORS['muted']}; border: none; background: transparent;")
            empty_sub.setWordWrap(True)

            empty_layout.addWidget(empty_title)
            empty_layout.addWidget(empty_sub)
            self.items_layout.addWidget(empty_box)
        else:
            total = len(results)
            self.header_lbl.setText(
                f"SUGESTÕES ({total} {'ENCONTRADA' if total == 1 else 'ENCONTRADAS'})"
            )
            self.hint_lbl.setText("↑↓ navegar · Enter abrir tela")

            for idx, item in enumerate(self.results):
                row_widget = SearchSuggestionRow(idx, item, self.items_container)
                row_widget.clicked.connect(self.suggestion_chosen.emit)
                row_widget.hovered.connect(self._set_active_index)
                self.items_layout.addWidget(row_widget)
                self.rows.append(row_widget)

            self._set_active_index(0)

        target_width = max(anchor_widget.width() + 120, 420)
        self.setFixedWidth(target_width + 20)
        self.adjustSize()

        global_pos = anchor_widget.mapToGlobal(QPoint(-10, anchor_widget.height() + 2))
        self.move(global_pos)
        if not self.isVisible():
            self.show()
        self.raise_()

    def _set_active_index(self, index: int):
        if not self.rows:
            self.active_index = -1
            return
        self.active_index = max(0, min(index, len(self.rows) - 1))
        for i, row in enumerate(self.rows):
            row.set_active(i == self.active_index)

    def move_selection(self, delta: int):
        if not self.rows:
            return
        next_idx = (self.active_index + delta) % len(self.rows)
        self._set_active_index(next_idx)

    def current_result(self):
        if 0 <= self.active_index < len(self.results):
            return self.results[self.active_index]
        return None


class GlobalHeader(QFrame):
    search_requested = Signal(str)
    suggestion_selected = Signal(dict)
    typing_query_changed = Signal(str)
    usuario_modificado = Signal(dict)

    def __init__(self, usuario=None):
        super().__init__()

        self.setObjectName("globalHeader")
        self.usuario = usuario or {}

        self.nome_usuario = self._get_user_name()
        self.funcao_usuario = self._get_user_role()
        self.email_usuario = self._get_user_email()

        self._typing_timer = QTimer(self)
        self._typing_timer.setSingleShot(True)
        self._typing_timer.setInterval(110)
        self._typing_timer.timeout.connect(self._emit_typing_query)

        self.suggestion_popup = SearchSuggestionPopup(self)
        self.suggestion_popup.suggestion_chosen.connect(self._on_suggestion_clicked)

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

        title = QLabel(f"{marca_ong_ativa('Abrace')} Gestão")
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
        # BUSCA INTEGRADA COM ÍCONE SVG E SUGESTÕES EM TEMPO REAL
        # =====================================================

        self.search_input = QLineEdit()
        self.search_input.setObjectName("globalHeaderSearch")
        self.search_input.setPlaceholderText("Buscar adotante, pet ou protocolo...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setMinimumWidth(240)
        self.search_input.setMaximumWidth(380)
        self.search_input.setMinimumHeight(38)
        self.search_input.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )
        self.search_input.addAction(
            make_svg_icon("search", COLORS["muted"], 16),
            QLineEdit.ActionPosition.LeadingPosition,
        )
        self.search_input.textChanged.connect(self._on_search_text_changed)
        self.search_input.returnPressed.connect(self._on_return_pressed)
        self.search_input.installEventFilter(self)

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
    # SUGESTÕES E INTERAÇÃO DA BUSCA GLOBAL
    # =====================================================

    def _on_search_text_changed(self, text: str):
        if not text.strip():
            self._typing_timer.stop()
            self.hide_suggestions()
            return
        self._typing_timer.start()

    def _emit_typing_query(self):
        text = self.search_input.text().strip()
        if not text:
            self.hide_suggestions()
            return
        self.typing_query_changed.emit(text)

    def _on_return_pressed(self):
        self._typing_timer.stop()
        query = self.search_input.text().strip()
        if not query:
            self.hide_suggestions()
            return

        if (
            self.suggestion_popup.isVisible()
            and self.suggestion_popup.last_query == query
        ):
            chosen = self.suggestion_popup.current_result()
            self.hide_suggestions()
            if chosen is not None:
                self.suggestion_selected.emit(chosen)
                return

        self.hide_suggestions()
        self.search_requested.emit(query)

    def _on_suggestion_clicked(self, result: dict):
        self._typing_timer.stop()
        self.hide_suggestions()
        self.suggestion_selected.emit(result)

    def show_suggestions(self, query: str, results: list):
        if not self.search_input.hasFocus():
            return
        self.suggestion_popup.update_suggestions(query, results, self.search_input)

    def hide_suggestions(self):
        if hasattr(self, "suggestion_popup") and self.suggestion_popup.isVisible():
            self.suggestion_popup.hide()

    def eventFilter(self, watched, event):
        if watched is self.search_input:
            if event.type() == QEvent.Type.KeyPress:
                key = event.key()
                if key == Qt.Key.Key_Down and self.suggestion_popup.isVisible():
                    self.suggestion_popup.move_selection(1)
                    return True
                if key == Qt.Key.Key_Up and self.suggestion_popup.isVisible():
                    self.suggestion_popup.move_selection(-1)
                    return True
                if key == Qt.Key.Key_Escape and self.suggestion_popup.isVisible():
                    self.hide_suggestions()
                    return True
            elif event.type() == QEvent.Type.FocusOut:
                QTimer.singleShot(150, self._hide_if_unfocused)
        return super().eventFilter(watched, event)

    def _hide_if_unfocused(self):
        if not self.search_input.hasFocus():
            self.hide_suggestions()


    # =====================================================
    # DADOS DO USUÁRIO
    # =====================================================

    def atualizar_usuario(self, usuario=None):
        """Atualiza a exibição das informações do usuário autenticado no cabeçalho."""
        if isinstance(usuario, dict):
            if not isinstance(self.usuario, dict):
                self.usuario = {}
            self.usuario.update(usuario)

        self.nome_usuario = self._get_user_name()
        self.funcao_usuario = self._get_user_role()
        self.email_usuario = self._get_user_email()

        if hasattr(self, "header_name_label") and self.header_name_label:
            self.header_name_label.setText(self.nome_usuario)
        if hasattr(self, "header_role_label") and self.header_role_label:
            self.header_role_label.setText(self.funcao_usuario)
        if hasattr(self, "avatar_button") and self.avatar_button:
            self.avatar_button.setText(self._get_initials(self.nome_usuario))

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

        cargo = str(self.usuario.get("cargo") or "").strip()
        if cargo:
            return cargo

        role = str(self.usuario.get("role") or "").strip().lower()
        if role == "admin":
            return "Administrador(a)"
        elif role == "atendente":
            return "Atendente"
        elif role == "voluntario":
            return "Voluntário(a)"

        return (
            self.usuario.get("funcao")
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

        self.atualizar_usuario(self.usuario)
        self.usuario_modificado.emit(self.usuario)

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
        self.header = None
        self.loader_thread = None
        self.pages = {}
        self.panel_widget = None

        self._atualizar_titulo_janela()
        self.resize(1380, 820)
        self.setMinimumSize(1120, 720)

        self.root_stack = QStackedWidget()
        self.root_stack.setObjectName("rootStack")
        self.setCentralWidget(self.root_stack)

        self.login_page = LoginPage(
            self._login_success,
            on_start_login=self._iniciar_fluxo_login,
            on_ong_changed=self._atualizar_titulo_janela,
        )
        self.loading_page = LoadingPage()

        self.root_stack.addWidget(self.login_page)
        self.root_stack.addWidget(self.loading_page)

        self._show_login()

    def _atualizar_titulo_janela(self):
        """Mostra no título a ONG cujo banco está ativo."""
        self.setWindowTitle(f"MeAdotaPet — Painel da ONG {marca_ong_ativa('Abrace')}")

    def _stop_loader_thread(self):
        """Interrompe com segurança a thread de carregamento caso esteja ativa."""
        if self.loader_thread is not None:
            for sig_name in (
                "dados_carregados",
                "carregamento_concluido",
                "erro_carregamento",
                "etapa_alterada",
                "redefinicao_necessaria",
                "erro_autenticacao",
                "login_concluido",
            ):
                sig = getattr(self.loader_thread, sig_name, None)
                if sig is not None:
                    try:
                        sig.disconnect()
                    except Exception:
                        pass
            if self.loader_thread.isRunning():
                self.loader_thread.quit()
                self.loader_thread.wait(1000)
            self.loader_thread = None

    def _remover_painel_anterior(self):
        if self.panel_widget is not None:
            self.root_stack.removeWidget(self.panel_widget)
            self.panel_widget.deleteLater()
            self.panel_widget = None
        self.sidebar = None
        self.header = None
        self.pages = {}

    def _show_login(self):
        self._stop_loader_thread()
        self.loading_page.stop_animation()
        self._remover_painel_anterior()

        # Recria LoginPage limpa ao encerrar sessão ou inicializar
        self.root_stack.removeWidget(self.login_page)
        self.login_page.deleteLater()
        self.login_page = LoginPage(
            self._login_success,
            on_start_login=self._iniciar_fluxo_login,
            on_ong_changed=self._atualizar_titulo_janela,
        )
        self.root_stack.insertWidget(0, self.login_page)
        self.root_stack.setCurrentWidget(self.login_page)
        self.login_page.email.setFocus()

    def _iniciar_fluxo_login(self, email: str, password: str):
        """Troca imediatamente do Login para a tela de carregamento ao apertar Enter/Entrar."""
        self._stop_loader_thread()

        self.loading_page.set_messages(
            "Carregando o sistema...",
            "Validando suas credenciais e preparando a tela inicial.",
        )
        self.loading_page.start_animation()
        self.root_stack.setCurrentWidget(self.loading_page)
        self.loading_page.repaint()
        QApplication.processEvents()

        self.loader_thread = LoginLoaderThread(email, password, self)
        self.loader_thread.etapa_alterada.connect(self.loading_page.set_messages)
        self.loader_thread.redefinicao_necessaria.connect(
            self._on_redefinicao_necessaria
        )
        self.loader_thread.erro_autenticacao.connect(
            self._on_erro_autenticacao
        )
        self.loader_thread.erro_carregamento.connect(
            self._on_erro_carregamento_inicial
        )
        self.loader_thread.login_concluido.connect(
            self._on_login_e_dados_concluidos
        )
        self.loader_thread.start()

    def _on_redefinicao_necessaria(self, email: str):
        """Retorna ao login e abre o diálogo de criação de senha no 1º acesso."""
        self.loading_page.stop_animation()
        self.root_stack.setCurrentWidget(self.login_page)
        QApplication.processEvents()
        self.login_page._executar_fluxo_redefinicao(email)

    def _on_erro_autenticacao(self, mensagem: str):
        """Retorna ao login preservando o e-mail informado e exibe o erro."""
        self.loading_page.stop_animation()
        self.root_stack.setCurrentWidget(self.login_page)
        self.login_page.exibir_erro_autenticacao(mensagem)

    def _on_login_e_dados_concluidos(self, usuario: dict, registros: list):
        """Monta e hidrata toda a tela inicial enquanto a LoadingPage segue visível."""
        self.usuario = usuario
        self._montar_painel_principal(registros_iniciais=registros)

    def _login_success(self, usuario):
        """Fallback caso o login seja disparado diretamente com o objeto do usuário."""
        self.usuario = usuario
        self._show_panel()

    def _montar_painel_principal(self, registros_iniciais=None):
        """Constrói o painel e hidrata a Home antes de remover a tela de carregamento."""
        self._remover_painel_anterior()

        root = QWidget()
        root.setObjectName("appShell")

        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.stack = QStackedWidget()
        self.stack.setObjectName("workspaceStack")

        self.pages = {
            "loading": LoadingPage(),
            "inicio": DashboardHome(auto_load=False),
            "formularios": FormulariosPage(auto_load=False),
            "adotantes": AdotantesPage(auto_load=False),
            "animais": AnimaisPage(auto_load=False),
        }
        is_admin = (
            isinstance(self.usuario, dict)
            and str(self.usuario.get("role") or "").strip().lower() == "admin"
        )
        if is_admin:
            self.pages["admin"] = AdminPage(self.usuario)
            self.pages["admin"].usuario_atualizado.connect(
                self._on_usuario_atualizado
            )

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

        self.header = GlobalHeader(self.usuario)
        self.header.search_requested.connect(self._global_search)
        self.header.suggestion_selected.connect(self._abrir_resultado_busca)
        self.header.typing_query_changed.connect(self._on_typing_search)
        self.header.usuario_modificado.connect(self._on_usuario_atualizado)
        content_layout.addWidget(self.header)
        content_layout.addWidget(self.stack, 1)

        layout.addWidget(content, 1)

        self.panel_widget = root
        self.root_stack.addWidget(self.panel_widget)

        if isinstance(registros_iniciais, list):
            # Hidrata a tela inicial enquanto a tela de carregamento ainda está visível
            self._on_dados_iniciais_carregados(registros_iniciais)
            self.sidebar.setEnabled(True)
            self.sidebar.set_active_page("inicio")
            self.stack.setCurrentWidget(self.pages["inicio"])
            self.panel_widget.ensurePolished()
            self.pages["inicio"].ensurePolished()
            QApplication.processEvents()

            # Só sai da tela de carregamento quando a tela inicial está pronta para exibição
            self.root_stack.setCurrentWidget(self.panel_widget)
            self.loading_page.stop_animation()
        else:
            self._iniciar_transicao_home()

    def _show_panel(self):
        self._montar_painel_principal(registros_iniciais=None)

    def _iniciar_transicao_home(self):
        """Exibe a tela de transição (loading) e dispara a QThread em segundo plano."""
        self._stop_loader_thread()

        self.loading_page.set_messages(
            "Carregando o sistema...",
            "Buscando informações dos adotantes e preparando o painel de triagem.",
        )
        self.loading_page.start_animation()
        self.root_stack.setCurrentWidget(self.loading_page)
        QApplication.processEvents()

        if self.sidebar is not None:
            self.sidebar.set_active_page("inicio")
            self.sidebar.setEnabled(False)

        self.loader_thread = DataLoaderThread(self)
        self.loader_thread.dados_carregados.connect(
            self._on_dados_iniciais_carregados
        )
        self.loader_thread.carregamento_concluido.connect(
            self._ir_para_home_apos_carregamento
        )
        self.loader_thread.erro_carregamento.connect(
            self._on_erro_carregamento_inicial
        )
        self.loader_thread.start()

    def _on_dados_iniciais_carregados(self, registros):
        """Recebe os dados da QThread e hidrata as telas sem travar a interface."""
        self._cached_interessados = list(registros or [])
        if "inicio" in self.pages:
            self.pages["inicio"].load_data(registros)
        QApplication.processEvents()
        if "formularios" in self.pages:
            self.pages["formularios"].load_data(registros)
        if "adotantes" in self.pages:
            self.pages["adotantes"].load_data(registros)

    def _ir_para_home_apos_carregamento(self):
        """Troca da tela de loading para o painel principal somente com a Home pronta."""
        if "loading" in self.pages:
            self.pages["loading"].stop_animation()

        if self.sidebar is not None:
            self.sidebar.setEnabled(True)
            self.sidebar.set_active_page("inicio")

        if "inicio" in self.pages:
            self.stack.setCurrentWidget(self.pages["inicio"])
            self.pages["inicio"].ensurePolished()

        if self.panel_widget is not None:
            self.panel_widget.ensurePolished()
            self.root_stack.setCurrentWidget(self.panel_widget)

        self.loading_page.stop_animation()

    def _on_erro_carregamento_inicial(self, mensagem):
        """Exibe um aviso amigável caso a busca inicial em segundo plano falhe."""
        logging.warning("Aviso durante o carregamento inicial: %s", mensagem)

    def _on_usuario_atualizado(self, dados_usuario):
        """Sincroniza os dados do usuário autenticado no app e no cabeçalho global."""
        if not isinstance(dados_usuario, dict):
            return
        if isinstance(self.usuario, dict):
            self.usuario.update(dados_usuario)
        if hasattr(self, "header") and self.header:
            self.header.atualizar_usuario(self.usuario)

    def _navigate(self, page):
        if hasattr(self, "header") and self.header:
            self.header.hide_suggestions()

        if page == "inicio" and page in self.pages:
            self.pages[page].load_data()
            self._cached_interessados = list(getattr(self.pages[page], "data", []) or [])
        elif page == "formularios" and page in self.pages:
            self.pages[page].load_data()
            self._cached_interessados = list(getattr(self.pages[page], "data", []) or [])
        elif page == "adotantes" and page in self.pages:
            self.pages[page].load_data()
            self._cached_interessados = list(getattr(self.pages[page], "data", []) or [])
        elif page == "animais" and page in self.pages:
            self.pages[page]._carregar_animais()
            self._cached_animais = [
                pet for pet, _ in getattr(self.pages[page], "cards_animais", [])
            ]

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

    @staticmethod
    def _normalizar_busca(texto: str) -> str:
        if not texto:
            return ""
        sem_acentos = (
            unicodedata.normalize("NFKD", str(texto))
            .encode("ascii", "ignore")
            .decode("ascii")
        )
        return sem_acentos.strip().casefold()

    def _obter_dados_busca(self, forcar_atualizacao: bool = False):
        interessados = getattr(self, "_cached_interessados", None)
        animais = getattr(self, "_cached_animais", None)

        if not interessados and "inicio" in self.pages:
            interessados = list(getattr(self.pages["inicio"], "data", []) or [])

        if forcar_atualizacao or interessados is None:
            interessados = listar_interessados() or []
            self._cached_interessados = list(interessados)

        if forcar_atualizacao or animais is None:
            animais = listar_animais() or []
            self._cached_animais = list(animais)

        return interessados, animais

    def _coletar_resultados_busca(self, raw_query: str, forcar_atualizacao: bool = False) -> list:
        query_norm = self._normalizar_busca(raw_query).lstrip("#")
        if not query_norm:
            return []

        interessados, animais = self._obter_dados_busca(forcar_atualizacao=forcar_atualizacao)
        results = []

        for animal in animais:
            nome = str(animal.get("nome") or "").strip()
            especie = str(animal.get("especie") or "Animal").strip()
            disponivel = bool(animal.get("status_disponibilidade", True))
            status_txt = "Disponível para adoção" if disponivel else "Já adotado"

            nome_norm = self._normalizar_busca(nome)
            especie_norm = self._normalizar_busca(especie)

            if nome_norm and (query_norm in nome_norm or query_norm in especie_norm):
                prioridade = 0 if nome_norm.startswith(query_norm) else 1
                results.append(
                    {
                        "priority": prioridade,
                        "page": "animais",
                        "record": animal,
                        "title": nome,
                        "subtitle": f"{especie} · {status_txt}",
                        "label": f"Animal · {nome}",
                    }
                )

        for interessado in interessados:
            nome = str(interessado.get("nome") or "").strip()
            email = str(interessado.get("email") or "").strip()
            protocolo = str(interessado.get("protocolo") or "").strip()
            animal_interesse = str(interessado.get("animal_interesse") or "").strip()
            animal_detalhes = str(interessado.get("animal_detalhes") or "").strip()
            status_raw = str(interessado.get("status") or "em_analise").replace("_", " ").title()

            nome_norm = self._normalizar_busca(nome)
            email_norm = self._normalizar_busca(email)
            proto_norm = self._normalizar_busca(protocolo).lstrip("#")
            animal_norm = self._normalizar_busca(f"{animal_interesse} {animal_detalhes}")

            if protocolo and query_norm in proto_norm:
                prioridade = 0 if proto_norm.startswith(query_norm) else 1
                results.append(
                    {
                        "priority": prioridade,
                        "page": "formularios",
                        "record": interessado,
                        "title": f"Protocolo #{protocolo}",
                        "subtitle": f"{nome or 'Adotante sem nome'} · {status_raw}",
                        "label": f"Formulário · Protocolo #{protocolo} · {nome or 'Adotante sem nome'}",
                    }
                )

            if query_norm in nome_norm or query_norm in email_norm:
                prioridade = 0 if nome_norm.startswith(query_norm) else 2
                detalhe_contato = email if email else "E-mail não informado"
                results.append(
                    {
                        "priority": prioridade,
                        "page": "adotantes",
                        "record": interessado,
                        "title": nome or "Adotante sem nome",
                        "subtitle": f"{detalhe_contato} · {status_raw}",
                        "label": f"Adotante · {nome or 'Sem nome'} · {email}",
                    }
                )
                if protocolo and query_norm not in proto_norm:
                    results.append(
                        {
                            "priority": prioridade + 1,
                            "page": "formularios",
                            "record": interessado,
                            "title": f"Formulário #{protocolo} — {nome or 'Adotante'}",
                            "subtitle": f"Triagem e respostas · {status_raw}",
                            "label": f"Formulário · Protocolo #{protocolo} · {nome or 'Adotante sem nome'}",
                        }
                    )
            elif query_norm in animal_norm:
                prioridade = 1 if self._normalizar_busca(animal_interesse).startswith(query_norm) else 3
                pet_label = animal_interesse or animal_detalhes or "Pet"
                results.append(
                    {
                        "priority": prioridade,
                        "page": "formularios",
                        "record": interessado,
                        "title": f"Formulário #{protocolo or '-'} — {nome or 'Adotante'}",
                        "subtitle": f"Interesse em: {pet_label} · {status_raw}",
                        "label": f"Formulário · Pet {pet_label} · {nome or 'Adotante sem nome'}",
                    }
                )

        results.sort(key=lambda r: r.get("priority", 5))
        return results

    def _on_typing_search(self, raw_query: str):
        query = str(raw_query or "").strip()
        if not query or not hasattr(self, "header") or not self.header:
            return
        try:
            results = self._coletar_resultados_busca(query, forcar_atualizacao=False)
        except Exception:
            logging.debug("Falha silenciosa ao atualizar sugestões de busca.")
            return
        self.header.show_suggestions(query, results)

    def _abrir_resultado_busca(self, result: dict):
        if not isinstance(result, dict):
            return
        if hasattr(self, "header") and self.header:
            self.header.hide_suggestions()

        page = result.get("page")
        record = result.get("record") or {}

        self._navigate(page)
        if page == "adotantes" and "adotantes" in self.pages:
            self.pages["adotantes"].focar_adotante(record)
        elif page == "formularios" and "formularios" in self.pages:
            self.pages["formularios"].focar_formulario(record)
        elif page == "animais" and "animais" in self.pages:
            self.pages["animais"].destacar_animal(record)

    def _exibir_aviso_sem_resultados(self, raw_query: str):
        termo = str(raw_query or "").strip()
        dialog = QDialog(self)
        dialog.setObjectName("emptySearchDialog")
        dialog.setWindowTitle("Busca sem resultados")
        dialog.setFixedWidth(430)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(26, 24, 26, 22)
        layout.setSpacing(12)

        top_row = QHBoxLayout()
        top_row.setSpacing(12)

        icon_lbl = QLabel()
        icon_lbl.setFixedSize(42, 42)
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setPixmap(make_svg_icon("search", COLORS["accent_text"], 20).pixmap(20, 20))
        icon_lbl.setStyleSheet(
            f"background: {COLORS['accent_soft']}; border-radius: 21px; border: none;"
        )
        top_row.addWidget(icon_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title = QLabel("Nenhum resultado encontrado")
        title.setObjectName("dialogTitle")
        title.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))

        subtitle = QLabel(f"Busca por «{termo}»")
        subtitle.setObjectName("dialogSubtitle")
        subtitle.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))

        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        top_row.addLayout(title_col, 1)
        layout.addLayout(top_row)

        body = QLabel(
            "Não houve resultados para a busca em questão no catálogo de animais, "
            "histórico de adotantes ou formulários recebidos."
        )
        body.setObjectName("dialogBodyText")
        body.setWordWrap(True)
        layout.addWidget(body)

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        ok_btn = QPushButton("Entendi")
        ok_btn.setObjectName("primaryButton")
        ok_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        ok_btn.setMinimumHeight(38)
        ok_btn.setMinimumWidth(110)
        ok_btn.setDefault(True)
        ok_btn.clicked.connect(dialog.accept)
        btn_row.addWidget(ok_btn)

        layout.addLayout(btn_row)
        dialog.exec()

    def _global_search(self, raw_query):
        query = str(raw_query or "").strip()
        if not query:
            return

        if hasattr(self, "header") and self.header:
            self.header.hide_suggestions()

        try:
            results = self._coletar_resultados_busca(query, forcar_atualizacao=True)
        except Exception:
            logging.exception("Falha ao consultar registros na busca global.")
            QMessageBox.critical(
                self,
                "Falha na busca",
                "Não foi possível consultar os registros. "
                "Verifique a conexão e tente novamente.",
            )
            return

        if not results:
            self._exibir_aviso_sem_resultados(query)
            return

        self._abrir_resultado_busca(results[0])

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

    ico_path = resource_path("meadotapet.ico")
    if ico_path.is_file():
        app.setWindowIcon(QIcon(str(ico_path)))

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

QMainWindow, #rootStack, #appShell, #workspaceArea, #workspaceStack {{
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
#loadingPage {{
    background: {COLORS['background']};
}}

#loadingCard {{
    background: {COLORS['surface_elevated']};
    border: 1px solid {COLORS['border']};
    border-radius: 18px;
}}

#loadingTitle {{
    background: transparent;
    color: {COLORS['text']};
    font-size: 20px;
    font-weight: 700;
}}

#loadingSubtitle {{
    background: transparent;
    color: {COLORS['text_secondary']};
    font-size: 13px;
}}

QProgressBar#loadingProgressBar {{
    background: {COLORS['primary_soft']};
    border: none;
    border-radius: 3px;
}}

QProgressBar#loadingProgressBar::chunk {{
    background: {COLORS['primary']};
    border-radius: 3px;
}}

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

/* Botões de ação dentro das células das tabelas */
QTableWidget QPushButton {{
    min-width: 28px;
    max-width: 32px;
    min-height: 28px;
    max-height: 32px;
    padding: 0px;
    margin: 0px;
    font-size: 13px;
    border-radius: 8px;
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