from collections.abc import Callable

from PySide6.QtCore import QPointF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QTableWidget,
    QToolButton,
    QWidget,
)

COLORS = {
    "primary": "#4263EB",
    "primary_dark": "#3154D6",
    "background": "#F5F7FA",
    "surface": "#FFFFFF",
    "text": "#172033",
    "muted": "#64748B",
    "border": "#E2E8F0",
    "row_alternate": "#F8FAFC",
    "selection": "#EAF2FF",
    "success": "#15803D",
    "danger": "#B91C1C",
    "warning": "#B45309",
}

APP_STYLESHEET = f"""
QWidget {{
    color: {COLORS["text"]};
    font-family: "Segoe UI";
    font-size: 13px;
}}
QMainWindow,
QWidget#appContent {{
    background: {COLORS["background"]};
}}
QWidget#loginPage {{
    background: {COLORS["background"]};
}}
QFrame#loginCard {{
    background: {COLORS["surface"]};
    border: 1px solid {COLORS["border"]};
    border-radius: 14px;
}}
#loginBrand {{
    background: transparent;
    color: #1E5AA0;
    font-size: 26px;
    font-weight: 800;
}}
#loginAppName {{
    background: transparent;
    color: #4263EB;
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 2px;
}}
#loginTitle {{
    background: transparent;
    color: {COLORS["text"]};
    font-size: 21px;
    font-weight: 700;
    padding-top: 10px;
}}
#loginSubtitle,
#loginFooter {{
    background: transparent;
    color: {COLORS["muted"]};
}}
#loginNotice {{
    background: #EFF6FF;
    color: #1E3A8A;
    border: 1px solid #BFDBFE;
    border-radius: 8px;
    padding: 10px;
}}
#loginFieldLabel {{
    background: transparent;
    color: {COLORS["text"]};
    font-weight: 600;
}}
QLineEdit#loginInput {{
    min-height: 24px;
    background: {COLORS["surface"]};
    border: 1px solid {COLORS["border"]};
    border-radius: 8px;
    padding: 9px 11px;
}}
QPushButton#loginButton {{
    min-height: 26px;
    background: {COLORS["primary"]};
    color: {COLORS["surface"]};
    border-radius: 8px;
    font-size: 14px;
    font-weight: 700;
}}
QPushButton#loginButton:hover {{
    background: {COLORS["primary_dark"]};
}}
#loginError {{
    background: transparent;
    color: {COLORS["danger"]};
    font-weight: 600;
}}
QDialog,
QMessageBox {{
    background: {COLORS["surface"]};
    color: {COLORS["text"]};
}}
QDialog QLabel,
QMessageBox QLabel {{
    background: transparent;
    color: {COLORS["text"]};
}}
QLineEdit,
QComboBox,
QDateEdit,
QTimeEdit {{
    min-height: 20px;
    background: {COLORS["surface"]};
    color: {COLORS["text"]};
    border: 1px solid {COLORS["border"]};
    border-radius: 7px;
    padding: 8px 10px;
    selection-background-color: {COLORS["selection"]};
}}
QLineEdit:focus,
QComboBox:focus,
QDateEdit:focus,
QTimeEdit:focus {{
    border: 1px solid #60A5FA;
}}
QLineEdit:disabled,
QComboBox:disabled,
QDateEdit:disabled,
QTimeEdit:disabled {{
    background: #F1F5F9;
    color: #94A3B8;
}}
QPushButton {{
    min-height: 20px;
    background: {COLORS["primary"]};
    color: {COLORS["surface"]};
    border: 1px solid transparent;
    border-radius: 7px;
    padding: 8px 14px;
    font-weight: 600;
}}
QPushButton:hover {{
    background: {COLORS["primary_dark"]};
}}
QPushButton:pressed {{
    background: #2647C8;
}}
QPushButton:focus {{
    border: 1px solid #93C5FD;
}}
QPushButton:disabled {{
    background: #E2E8F0;
    color: #94A3B8;
}}
QPushButton#secondaryButton {{
    background: {COLORS["surface"]};
    color: {COLORS["primary"]};
    border: 1px solid #CBD5E1;
}}
QPushButton#secondaryButton:hover {{
    background: #EFF6FF;
    border-color: #BFDBFE;
}}
QPushButton#primaryButton {{
    background: {COLORS["primary"]};
    color: {COLORS["surface"]};
}}
QPushButton#primaryButton:hover {{
    background: {COLORS["primary_dark"]};
}}
QPushButton#newButton {{
    background: {COLORS["primary"]};
    color: {COLORS["surface"]};
}}
QPushButton#newButton:hover {{
    background: {COLORS["primary_dark"]};
}}
QFrame#sidebar,
QWidget#sidebar {{
    background: {COLORS["surface"]};
    border-right: 1px solid #E8EBF2;
}}
QFrame#globalHeader {{
    background: #1E5AA0;
    min-height: 64px;
}}
#globalHeaderTitle,
#globalHeader > QLabel {{
    background: transparent;
    color: white;
}}
#globalHeaderTitle {{
    font-size: 17px;
    font-weight: 700;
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
    background: transparent;
    color: #004280;
    font-size: 18px;
    font-weight: 700;
    padding: 18px 10px;
}}
#sidebarSection {{
    background: transparent;
    color: #727782;
    font-size: 10px;
    font-weight: 700;
    padding: 14px 10px 4px;
}}
#navButton,
#logoutButton {{
    background: transparent;
    color: #424751;
    text-align: left;
    border-radius: 8px;
    padding: 9px 12px;
}}
#navButton:hover {{
    background: #F1F5F9;
    color: #131B2E;
}}
#navButton:checked {{
    background: #EFF6FF;
    color: #1D4ED8;
    font-weight: 700;
    border-left: 3px solid #4263EB;
}}
#navButton:focus,
#logoutButton:focus {{
    border: 1px solid #93C5FD;
}}
#logoutButton {{
    color: #BA1A1A;
}}
#pageTitle {{
    background: transparent;
    color: #172033;
    font-size: 25px;
    font-weight: 700;
    padding-top: 8px;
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
    background: transparent;
    color: #64748B;
    font-size: 11px;
    padding: 4px;
}}
#homeTitle {{
    background: transparent;
    color: #131B2E;
    font-size: 27px;
    font-weight: 700;
}}
#homeFilters {{
    background: {COLORS["surface"]};
    border: 1px solid {COLORS["border"]};
    border-radius: 9px;
}}
#homeFilters QLabel {{
    background: transparent;
    color: #64748B;
    font-size: 11px;
}}
#homeFilters QPushButton {{
    background: transparent;
    color: #475569;
    border: 1px solid transparent;
    border-radius: 7px;
    padding: 6px 12px;
    font-weight: 500;
}}
#homeFilters QPushButton:hover {{
    background: #F1F5F9;
}}
#homeFilters QPushButton:checked {{
    background: #EFF6FF;
    color: #1D4ED8;
    border-color: #DBEAFE;
    font-weight: 600;
}}
#homeKpi {{
    background: {COLORS["surface"]};
    border: 1px solid {COLORS["border"]};
    border-radius: 10px;
}}
#homeKpiLabel {{
    background: transparent;
    color: #64748B;
    font-size: 11px;
}}
#homeKpiIcon {{
    min-width: 34px;
    max-width: 34px;
    min-height: 34px;
    max-height: 34px;
    border-radius: 9px;
    font-size: 18px;
    font-weight: 700;
    qproperty-alignment: AlignCenter;
}}
#homeKpiChip {{
    background: #EFF6FF;
    color: #1D4ED8;
    border-radius: 9px;
    padding: 4px 8px;
    font-size: 10px;
}}
#title {{
    background: transparent;
    color: #172033;
    font-size: 26px;
    font-weight: 700;
}}
#muted {{
    background: transparent;
    color: {COLORS["muted"]};
}}
#notice {{
    background: #FFF7DB;
    color: #8A5A00;
    border: 1px solid #FDE68A;
    border-radius: 8px;
    padding: 10px;
}}
#error {{
    background: transparent;
    color: {COLORS["danger"]};
}}
#value {{
    background: transparent;
    color: {COLORS["primary"]};
    font-weight: 700;
}}
QToolButton#tableAction {{
    color: {COLORS["primary"]};
    background: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
}}
QToolButton#tableAction:hover {{
    background: #EFF6FF;
    border-color: #DBEAFE;
}}
QToolButton#tableAction:focus {{
    border: 2px solid #60A5FA;
}}
QToolButton#tableAction:disabled {{
    color: #94A3B8;
    background: #F8FAFC;
}}
QScrollBar:vertical {{
    width: 9px;
    background: transparent;
    margin: 2px;
}}
QScrollBar:horizontal {{
    height: 9px;
    background: transparent;
    margin: 2px;
}}
QScrollBar::handle:vertical,
QScrollBar::handle:horizontal {{
    background: #CBD5E1;
    border-radius: 4px;
    min-height: 24px;
    min-width: 24px;
}}
QScrollBar::handle:vertical:hover,
QScrollBar::handle:horizontal:hover {{
    background: #94A3B8;
}}
QScrollBar::add-line,
QScrollBar::sub-line {{
    width: 0;
    height: 0;
    border: none;
}}
"""

TABLE_STYLESHEET = f"""
QTableWidget {{
    background: {COLORS["surface"]};
    alternate-background-color: {COLORS["row_alternate"]};
    color: #334155;
    border: 1px solid {COLORS["border"]};
    border-radius: 9px;
    gridline-color: transparent;
    outline: none;
    selection-background-color: {COLORS["selection"]};
    selection-color: {COLORS["text"]};
}}
QTableWidget::item {{
    border: none;
    padding: 8px 10px;
}}
QTableWidget::item:selected {{
    background: {COLORS["selection"]};
    color: {COLORS["text"]};
}}
QTableWidget QWidget {{
    background: transparent;
    border: none;
}}
QTableWidget QHeaderView::section {{
    background: #F8FAFC;
    color: #64748B;
    border: none;
    border-bottom: 1px solid {COLORS["border"]};
    padding: 11px 10px;
    font-size: 11px;
    font-weight: 600;
}}
"""


def configure_table(table: QTableWidget, row_height: int = 64) -> None:
    table.setAlternatingRowColors(True)
    table.setShowGrid(False)
    table.setWordWrap(False)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
    table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    table.verticalHeader().setVisible(False)
    table.verticalHeader().setDefaultSectionSize(row_height)
    table.horizontalHeader().setDefaultAlignment(
        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
    )
    table.setStyleSheet(TABLE_STYLESHEET)


def create_action_button(
    parent: QWidget,
    action: str,
    tooltip: str,
    callback: Callable[..., None],
    *,
    description: str = "",
    accent: str | None = None,
    enabled: bool = True,
    size: int = 36,
) -> QToolButton:
    icon_pixmap = QPixmap(24, 24)
    icon_pixmap.fill(Qt.GlobalColor.transparent)

    icon_color = QColor(accent or COLORS["primary"])
    pen = QPen(
        icon_color,
        1.8,
        Qt.PenStyle.SolidLine,
        Qt.PenCapStyle.RoundCap,
        Qt.PenJoinStyle.RoundJoin,
    )
    painter = QPainter(icon_pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    if action == "view":
        eye = QPainterPath()
        eye.moveTo(2.5, 12)
        eye.cubicTo(7, 5.5, 17, 5.5, 21.5, 12)
        eye.cubicTo(17, 18.5, 7, 18.5, 2.5, 12)
        painter.drawPath(eye)
        painter.drawEllipse(QPointF(12, 12), 3.1, 3.1)
        painter.setBrush(icon_color)
        painter.drawEllipse(QPointF(12, 12), 1.1, 1.1)
    elif action == "edit":
        pencil = QPainterPath()
        pencil.moveTo(4.5, 19.5)
        pencil.lineTo(5.7, 15.3)
        pencil.lineTo(15.3, 5.7)
        pencil.lineTo(18.3, 8.7)
        pencil.lineTo(8.7, 18.3)
        pencil.closeSubpath()
        painter.drawPath(pencil)
        painter.drawLine(15.3, 5.7, 18.3, 8.7)
        painter.drawLine(4.5, 19.5, 8.7, 18.3)
    elif action in {"approve", "reject", "delete"}:
        if action == "approve":
            painter.drawLine(5, 12, 10, 17)
            painter.drawLine(10, 17, 20, 7)
        elif action == "reject":
            painter.drawLine(6, 6, 18, 18)
            painter.drawLine(18, 6, 6, 18)
        else:
            painter.drawRoundedRect(6, 7, 12, 14, 2, 2)
            painter.drawLine(4, 5, 20, 5)
            painter.drawLine(9, 3, 15, 3)
    elif action == "whatsapp":
        bubble = QPainterPath()
        bubble.moveTo(5, 18)
        bubble.lineTo(3.5, 21)
        bubble.lineTo(9, 19.5)
        bubble.cubicTo(17, 21, 22, 16, 21, 11)
        bubble.cubicTo(20, 4, 12, 2, 7, 5)
        bubble.cubicTo(2, 8, 2, 14, 5, 18)
        painter.drawPath(bubble)
        painter.drawArc(8, 7, 9, 10, 35 * 16, 200 * 16)
    elif action == "calendar":
        painter.drawRoundedRect(4, 5, 16, 16, 2, 2)
        painter.drawLine(4, 9, 20, 9)
        painter.drawLine(8, 3, 8, 7)
        painter.drawLine(16, 3, 16, 7)
        painter.drawLine(8, 12, 8, 12)
        painter.drawLine(12, 12, 12, 12)
        painter.drawLine(16, 12, 16, 12)
        painter.drawLine(8, 16, 8, 16)
        painter.drawLine(12, 16, 12, 16)
    else:
        painter.end()
        raise ValueError(f"Ação de ícone não suportada: {action}")

    painter.end()

    button = QToolButton(parent)
    button.setIcon(QIcon(icon_pixmap))
    button.setIconSize(QSize(20, 20))
    button.setFixedSize(size, size)
    button.setToolTip(tooltip)
    button.setAccessibleName(tooltip)
    button.setAccessibleDescription(description or tooltip)
    button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    button.setObjectName("tableAction")
    button.setEnabled(enabled)
    button.clicked.connect(callback)
    return button
