from datetime import datetime
import logging

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGraphicsDropShadowEffect,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from services.interessados_service import listar_interessados
from components.home_dialogs import show_edit_record_dialog
from ui_styles import configure_table, create_action_button

logger = logging.getLogger(__name__)


class AdotantesPage(QWidget):
    def __init__(self):
        super().__init__()

        self.data = []
        self.selected_status = "todos"

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(24, 22, 24, 24)
        self.layout.setSpacing(14)

        self._build_heading()
        self._build_error_message()
        self._build_kpis()
        self._build_filters()
        self._build_table()

        self.load_data()

    # =========================================================
    # CABEÇALHO
    # =========================================================

    def _build_heading(self):
        heading = QHBoxLayout()

        title_box = QVBoxLayout()
        title_box.setSpacing(3)

        title = QLabel("Lista de adotantes")
        title.setObjectName("pageTitle")
        title_box.addWidget(title)

        subtitle = QLabel(
            "Consulte e gerencie os adotantes cadastrados pela ONG."
        )
        subtitle.setObjectName("muted")
        title_box.addWidget(subtitle)

        heading.addLayout(title_box)
        heading.addStretch()

        refresh = QPushButton("Atualizar")
        refresh.setObjectName("secondaryButton")
        refresh.setAccessibleName("Atualizar lista de adotantes")
        refresh.clicked.connect(self.load_data)
        heading.addWidget(refresh)

        new_button = QPushButton("Novo adotante")
        new_button.setObjectName("primaryButton")
        new_button.setAccessibleName("Cadastrar novo adotante")
        new_button.clicked.connect(self._new_adopter)
        heading.addWidget(new_button)

        self.layout.addLayout(heading)

    def _build_error_message(self):
        self.error_message = QLabel()
        self.error_message.setObjectName("error")
        self.error_message.setWordWrap(True)
        self.error_message.hide()
        self.layout.addWidget(self.error_message)

    # =========================================================
    # INDICADORES
    # =========================================================

    def _build_kpis(self):
        container = QHBoxLayout()
        container.setSpacing(12)

        self.kpi_total = self._create_kpi(
            "Total de adotantes",
            "0",
            "Cadastros",
        )

        self.kpi_analise = self._create_kpi(
            "Em análise",
            "0",
            "Aguardando avaliação",
        )

        self.kpi_aprovados = self._create_kpi(
            "Aprovados",
            "0",
            "Cadastros aprovados",
        )

        self.kpi_recusados = self._create_kpi(
            "Recusados",
            "0",
            "Cadastros encerrados",
        )

        container.addWidget(self.kpi_total)
        container.addWidget(self.kpi_analise)
        container.addWidget(self.kpi_aprovados)
        container.addWidget(self.kpi_recusados)

        self.layout.addLayout(container)

    @staticmethod
    def _create_kpi(label, value, badge):
        card = QWidget()
        card.setObjectName("homeKpi")
        card.setStyleSheet(
            "QWidget#homeKpi {"
            "background: #FFFFFF;"
            "border: 1px solid #E2E8F0;"
            "border-radius: 10px;"
            "}"
        )

        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(14)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(15, 23, 42, 18))
        card.setGraphicsEffect(shadow)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(5)

        top = QHBoxLayout()

        title = QLabel(label)
        title.setObjectName("homeKpiLabel")

        top.addWidget(title)
        top.addStretch()

        chip = QLabel(badge)
        chip.setStyleSheet(
            "color: #64748B; background: #F1F5F9; "
            "border-radius: 9px; padding: 4px 8px; font-size: 10px;"
        )
        top.addWidget(chip)

        layout.addLayout(top)

        value_label = QLabel(value)
        value_label.setObjectName("value")
        value_label.setStyleSheet(
            "color: #1D4ED8; font-size: 30px; font-weight: 700;"
        )
        layout.addWidget(value_label)

        return card

    # =========================================================
    # FILTROS
    # =========================================================

    def _build_filters(self):
        filters = QWidget()
        filters.setObjectName("homeFilters")

        layout = QHBoxLayout(filters)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(8)

        label = QLabel("Status:")
        layout.addWidget(label)

        self.status_buttons = {}

        statuses = [
            ("todos", "Todos"),
            ("em_analise", "Em análise"),
            ("aprovado", "Aprovados"),
            ("recusado", "Recusados"),
        ]

        for value, text in statuses:
            button = QPushButton(text)
            button.setCheckable(True)
            button.setAccessibleName(f"Filtrar adotantes: {text}")
            button.setStyleSheet(
                """
                QPushButton {
                    color: #475569;
                    background: transparent;
                    border: 1px solid transparent;
                    border-radius: 7px;
                    padding: 7px 11px;
                    font-weight: 500;
                }
                QPushButton:hover {
                    background: #F1F5F9;
                }
                QPushButton:checked {
                    color: #1D4ED8;
                    background: #EFF6FF;
                    border-color: #DBEAFE;
                    font-weight: 600;
                }
                QPushButton:focus {
                    border: 1px solid #60A5FA;
                }
                """
            )
            button.clicked.connect(
                lambda checked=False, target=value:
                self._set_status(target)
            )

            self.status_buttons[value] = button
            layout.addWidget(button)

        layout.addStretch()

        self.search = QLineEdit()
        self.search.setPlaceholderText(
            "Buscar por nome, e-mail ou telefone..."
        )
        self.search.setMinimumWidth(220)
        self.search.setAccessibleName("Buscar adotantes por nome, e-mail ou telefone")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._filter)

        layout.addWidget(self.search)

        self.layout.addWidget(filters)

        self.status_buttons["todos"].setChecked(True)

    # =========================================================
    # TABELA
    # =========================================================

    def _build_table(self):
        self.table = QTableWidget(0, 7)
        self.table.setObjectName("homeTable")

        self.table.setHorizontalHeaderLabels(
            [
                "",
                "Adotante",
                "Contato",
                "Status",
                "Data de cadastro",
                "Última atualização",
                "Ações",
            ]
        )

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.Fixed)
        header.setStretchLastSection(False)
        configure_table(self.table, row_height=72)
        self.table.setColumnWidth(0, 44)
        self.table.setColumnWidth(3, 125)
        self.table.setColumnWidth(4, 135)
        self.table.setColumnWidth(5, 150)
        self.table.setColumnWidth(6, 112)
        header.setAccessibleName("Colunas da lista de adotantes")
        self.layout.addWidget(self.table, 1)

        self.pagination = QLabel(
            "Mostrando 0 de 0 adotantes"
        )
        self.pagination.setObjectName("pagination")

        self.layout.addWidget(
            self.pagination,
            alignment=Qt.AlignmentFlag.AlignRight,
        )

    # =========================================================
    # DADOS
    # =========================================================

    def load_data(self):
        try:
            self.data = listar_interessados() or []
        except Exception:
            logger.exception("Falha ao carregar a lista de adotantes.")
            self.error_message.setText(
                "Não foi possível carregar os adotantes. "
                "Verifique a conexão e as permissões e tente novamente."
            )
            self.error_message.show()
            return

        self.error_message.hide()
        self._render_kpis()
        self._render_table()

    # =========================================================
    # KPIs
    # =========================================================

    def _render_kpis(self):
        total = len(self.data)

        analise = sum(
            item.get("status") == "em_analise"
            for item in self.data
        )

        aprovados = sum(
            item.get("status") == "aprovado"
            for item in self.data
        )

        recusados = sum(
            item.get("status") == "recusado"
            for item in self.data
        )

        self.kpi_total.findChild(QLabel, "value").setText(
            str(total)
        )

        self.kpi_analise.findChild(QLabel, "value").setText(
            str(analise)
        )

        self.kpi_aprovados.findChild(QLabel, "value").setText(
            str(aprovados)
        )

        self.kpi_recusados.findChild(QLabel, "value").setText(
            str(recusados)
        )

    # =========================================================
    # RENDERIZAÇÃO DA TABELA
    # =========================================================

    def _render_table(self):
        self.table.setRowCount(len(self.data))

        for row, item in enumerate(self.data):
            checkbox_cell = QWidget()
            checkbox_cell.setStyleSheet("background: transparent;")
            checkbox_layout = QHBoxLayout(checkbox_cell)
            checkbox_layout.setContentsMargins(0, 0, 0, 0)
            checkbox_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

            checkbox = QCheckBox()
            checkbox.setAccessibleName(
                f"Selecionar adotante {self._display_value(item.get('nome'))}"
            )
            checkbox.setStyleSheet("background: transparent;")
            checkbox_layout.addWidget(checkbox)
            self.table.setCellWidget(row, 0, checkbox_cell)

            self.table.setCellWidget(
                row,
                1,
                self._person_cell(item),
            )

            self.table.setCellWidget(row, 2, self._contact_cell(item))

            self.table.setCellWidget(
                row,
                3,
                self._status_badge(item.get("status")),
            )

            updated_at = (
                item.get("updated_at")
                or item.get("created_at")
            )

            created_item = QTableWidgetItem(
                self._format_date(item.get("created_at"))
            )
            updated_item = QTableWidgetItem(self._format_date(updated_at))
            for date_item in (created_item, updated_item):
                date_item.setTextAlignment(
                    Qt.AlignmentFlag.AlignCenter
                    | Qt.AlignmentFlag.AlignVCenter
                )
            self.table.setItem(row, 4, created_item)
            self.table.setItem(row, 5, updated_item)

            self.table.setCellWidget(
                row,
                6,
                self._actions_cell(item),
            )

        self._filter()

    # =========================================================
    # CÉLULAS
    # =========================================================

    @staticmethod
    def _person_cell(item):
        cell = QWidget()
        cell.setStyleSheet("background: transparent;")

        layout = QHBoxLayout(cell)
        layout.setContentsMargins(8, 3, 8, 3)
        layout.setSpacing(9)

        name = AdotantesPage._display_value(item.get("nome"))

        avatar = QLabel(
            name[:1].upper() if name != "Não informado" else "—"
        )
        avatar.setFixedSize(34, 34)
        avatar.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        avatar.setStyleSheet(
            """
            color: #1D4ED8;
            background: #EFF6FF;
            border-radius: 17px;
            font-size: 14px;
            font-weight: 700;
            """
        )

        layout.addWidget(avatar)

        details = QVBoxLayout()
        details.setSpacing(3)

        person = QLabel(name)
        person.setToolTip(name)
        person.setStyleSheet(
            "background: transparent; color: #172033; font-weight: 600;"
        )

        cpf = QLabel(
            f"CPF: {AdotantesPage._display_value(item.get('cpf'))}"
        )

        cpf.setStyleSheet(
            "background: transparent; color: #64748B; font-size: 11px;"
        )

        details.addWidget(person)
        details.addWidget(cpf)

        layout.addLayout(details)

        return cell

    @staticmethod
    def _contact_cell(item):
        cell = QWidget()
        cell.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(cell)
        layout.setContentsMargins(8, 3, 8, 3)
        layout.setSpacing(3)

        email = QLabel(
            AdotantesPage._display_value(item.get("email"))
        )
        email.setToolTip(email.text())
        email.setStyleSheet(
            "background: transparent; color: #334155; font-size: 12px;"
        )

        phone = QLabel(
            f"Telefone: {AdotantesPage._display_value(item.get('telefone'))}"
        )
        phone.setToolTip(phone.text())
        phone.setStyleSheet(
            "background: transparent; color: #64748B; font-size: 11px;"
        )

        layout.addWidget(email)
        layout.addWidget(phone)
        return cell

    @staticmethod
    def _status_badge(status):
        status = str(status or "não informado").strip().lower()

        status_text = {
            "aprovado": "Aprovado",
            "em_analise": "Em análise",
            "recusado": "Recusado",
        }.get(
            status,
            status.replace("_", " ").title(),
        )

        colors = {
            "aprovado": (
                "#166534",
                "#DCFCE7",
            ),
            "em_analise": (
                "#1D4ED8",
                "#DBEAFE",
            ),
            "recusado": (
                "#B91C1C",
                "#FEE2E2",
            ),
        }

        foreground, background = colors.get(
            status,
            ("#424751", "#EAEDFF"),
        )

        badge = QLabel(status_text)
        badge.setStyleSheet("border: none;")
        badge.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        badge.setStyleSheet(
            f"""
            color: {foreground};
            background: {background};
            border-radius: 9px;
            padding: 5px 10px;
            font-weight: 600;
            """
        )

        return badge

    # =========================================================
    # AÇÕES
    # =========================================================

    def _actions_cell(self, item):
        cell = QWidget()
        cell.setStyleSheet("background: transparent;")

        layout = QHBoxLayout(cell)
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        actions = [
            (
                "view",
                "Visualizar adotante",
                lambda checked=False, target=item:
                self._view_adopter(target),
            ),
            (
                "edit",
                "Editar adotante",
                lambda checked=False, target=item:
                self._edit_adopter(target),
            ),
        ]

        for icon, tooltip, callback in actions:
            button = create_action_button(
                cell,
                icon,
                tooltip,
                callback,
                description=(
                    f"{tooltip}: {self._display_value(item.get('nome'))}"
                ),
            )
            layout.addWidget(button)

        return cell

    def _view_adopter(self, item):
        dialog = QDialog(self)
        nome = self._display_value(item.get("nome"))
        dialog.setWindowTitle(f"Visualizar adotante — {nome}")
        dialog.setMinimumWidth(480)
        dialog.setModal(True)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 24, 24, 20)
        layout.setSpacing(16)

        title = QLabel(nome)
        title.setStyleSheet(
            "background: transparent; color: #172033; "
            "font-size: 20px; font-weight: 700;"
        )
        layout.addWidget(title)

        subtitle = QLabel("Dados cadastrados do adotante")
        subtitle.setStyleSheet("color: #64748B; font-size: 12px;")
        layout.addWidget(subtitle)

        form = QFormLayout()
        form.setVerticalSpacing(12)
        form.setHorizontalSpacing(20)
        form.setFieldGrowthPolicy(
            QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow
        )

        fields = (
            ("CPF", self._display_value(item.get("cpf"))),
            ("E-mail", self._display_value(item.get("email"))),
            ("Telefone", self._display_value(item.get("telefone"))),
            ("Status", self._status_text(item.get("status"))),
            ("Etapa da triagem", self._status_text(item.get("status_triagem"))),
            ("Animal de interesse", self._display_value(item.get("animal_interesse"))),
            ("Detalhes do animal", self._display_value(item.get("animal_detalhes"))),
            ("Data de cadastro", self._format_date(item.get("created_at"))),
            (
                "Última atualização",
                self._format_date(item.get("updated_at") or item.get("created_at")),
            ),
        )
        for label_text, value in fields:
            value_label = QLabel(value)
            value_label.setWordWrap(True)
            value_label.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
            )
            form.addRow(label_text, value_label)

        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText("Fechar")
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        dialog.exec()

    def _edit_adopter(self, item):
        show_edit_record_dialog(
            self,
            item,
            on_success_callback=self.load_data,
        )

    @staticmethod
    def _status_text(value):
        if not value:
            return "Não informado"
        return str(value).replace("_", " ").replace("-", " ").title()

    @staticmethod
    def _more_options(item):
        QMessageBox.information(
            None,
            "Mais opções",
            f"Mais opções para {item.get('nome', 'adotante')}.",
        )

    @staticmethod
    def _new_adopter():
        QMessageBox.information(
            None,
            "Novo adotante",
            "Cadastro de novo adotante.",
        )

    # =========================================================
    # FILTROS
    # =========================================================

    def _set_status(self, value):
        for key, button in self.status_buttons.items():
            button.setChecked(key == value)

        self.selected_status = value
        self._filter()

    def _filter(self):
        query = self.search.text().strip().lower()

        visible = 0

        for row, item in enumerate(self.data):
            status_match = (
                self.selected_status == "todos"
                or str(item.get("status") or "").strip().lower()
                == self.selected_status
            )

            searchable = " ".join(
                str(item.get(field) or "")
                for field in ("nome", "email", "telefone")
            ).casefold()

            text_match = (
                not query
                or query.casefold() in searchable
            )

            show = status_match and text_match

            self.table.setRowHidden(
                row,
                not show,
            )

            if show:
                visible += 1

        self.pagination.setText(
            f"Mostrando {visible} de "
            f"{len(self.data)} adotantes"
        )

    # =========================================================
    # UTILITÁRIOS
    # =========================================================

    @staticmethod
    def _display_value(value):
        if value is None or not str(value).strip():
            return "Não informado"
        return str(value).strip()

    @staticmethod
    def _format_date(value):
        if not value:
            return "-"

        try:
            date = datetime.fromisoformat(
                str(value).replace("Z", "+00:00")
            )

            return date.strftime("%d/%m/%Y")

        except (ValueError, TypeError):
            return str(value)[:10].replace("-", "/")


# Compatibilidade com possíveis imports antigos
AdotantesPage = AdotantesPage