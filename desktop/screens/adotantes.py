from datetime import datetime, timezone
import html
import json
import logging

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from components.home_dialogs import show_edit_record_dialog
from services.interessados_service import listar_interessados


class AdotantesPage(QWidget):
    def __init__(self):
        super().__init__()

        self.data = []
        self.selected_status = "todos"

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(24, 22, 24, 24)
        self.layout.setSpacing(14)

        self._build_heading()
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
        refresh.clicked.connect(self.load_data)
        heading.addWidget(refresh)

        new_button = QPushButton("+  Novo adotante")
        new_button.setObjectName("newButton")
        new_button.clicked.connect(self._new_adopter)
        heading.addWidget(new_button)

        self.layout.addLayout(heading)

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

        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(5)

        top = QHBoxLayout()

        title = QLabel(label)
        title.setObjectName("homeKpiLabel")

        top.addWidget(title)
        top.addStretch()

        chip = QLabel(badge)
        chip.setObjectName("homeKpiChip")
        top.addWidget(chip)

        layout.addLayout(top)

        value_label = QLabel(value)
        value_label.setObjectName("value")
        layout.addWidget(value_label)

        return card

    # =========================================================
    # FILTROS
    # =========================================================

    def _build_filters(self):
        filters = QWidget()
        filters.setObjectName("homeFilters")

        layout = QHBoxLayout(filters)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        label = QLabel("Status:")
        layout.addWidget(label)

        self.status_buttons = {}

        statuses = [
            ("todos", "Todos"),
            ("em_analise", "🟡 Em análise"),
            ("aprovado", "🟢 Aprovados"),
            ("recusado", "🔴 Recusados"),
        ]


        for value, text in statuses:
            button = QPushButton(text)
            button.setCheckable(True)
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
        self.search.setFixedWidth(300)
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

        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)

        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        self.table.setWordWrap(True)
        self.table.verticalHeader().setDefaultSectionSize(58)

        widths = [
            34,
            220,
            230,
            125,
            140,
            160,
            150,
        ]

        for column, width in enumerate(widths):
            self.table.setColumnWidth(column, width)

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
            self.data = []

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
            # Checkbox
            checkbox = QCheckBox()
            self.table.setCellWidget(row, 0, checkbox)

            # Adotante
            self.table.setCellWidget(
                row,
                1,
                self._person_cell(item),
            )

            # Contato
            contact = QLabel(
                f"{item.get('email', 'E-mail não informado')}\n"
                f"{item.get('telefone', 'Telefone não informado')}"
            )
            contact.setObjectName("muted")
            self.table.setCellWidget(row, 2, contact)

            # Status
            self.table.setCellWidget(
                row,
                3,
                self._status_badge(item.get("status")),
            )

            # Data cadastro
            self.table.setItem(
                row,
                4,
                QTableWidgetItem(
                    self._format_date(item.get("created_at"))
                ),
            )

            # Atualização
            updated_at = (
                item.get("updated_at")
                or item.get("created_at")
            )

            self.table.setItem(
                row,
                5,
                QTableWidgetItem(
                    self._format_date(updated_at)
                ),
            )

            # Ações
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

        layout = QHBoxLayout(cell)
        layout.setContentsMargins(6, 3, 6, 3)
        layout.setSpacing(10)

        name = str(
            item.get("nome", "Adotante")
        )

        avatar = QLabel(
            name[:1].upper()
        )
        avatar.setFixedSize(36, 36)
        avatar.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        avatar.setStyleSheet(
            """
            color: #2F5D50;
            background: #E3EFEA;
            border-radius: 18px;
            font-size: 15px;
            font-weight: 700;
            """
        )

        layout.addWidget(avatar)

        details = QVBoxLayout()
        details.setSpacing(1)

        person = QLabel(name)
        person.setStyleSheet(
            "color: #1F2924; font-weight: 700;"
        )

        cpf = QLabel(
            str(
                item.get(
                    "cpf",
                    "CPF não informado"
                )
            )
        )

        cpf.setStyleSheet(
            "color: #6E7B73; font-size: 10px;"
        )

        details.addWidget(person)
        details.addWidget(cpf)

        layout.addLayout(details)

        return cell

    @staticmethod
    def _status_badge(status):
        status = str(
            status or "não informado"
        )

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
                "#2F5D50",
                "#E3EFEA",
            ),
            "em_analise": (
                "#2F5D50",
                "#E3EFEA",
            ),
            "recusado": (
                "#B83B2B",
                "#FBECE9",
            ),
        }

        foreground, background = colors.get(
            status,
            ("#4A5750", "#EFECE5"),
        )

        badge = QLabel(status_text)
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

        layout = QHBoxLayout(cell)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(3)

        actions = [
            (
                "👁️",
                "Visualizar cadastro",
                lambda checked=False, target=item:
                self._view_adopter(target),
            ),
            (
                "✏️",
                "Editar cadastro",
                lambda checked=False, target=item:
                self._edit_adopter(target),
            ),
        ]

        for icon, tooltip, callback in actions:
            button = QPushButton(icon)
            button.setToolTip(tooltip)
            button.setObjectName("tableAction")
            button.clicked.connect(callback)

            layout.addWidget(button)

        return cell

    def _view_adopter(self, item):
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Cadastro do adotante — {item.get('nome', 'Adotante')}")
        dialog.resize(900, 700)
        dialog.setMinimumSize(640, 480)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        title = QLabel(str(item.get("nome") or "Adotante"))
        title.setObjectName("dialogTitle")
        title.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(title)

        protocol = item.get("protocolo") or item.get("id") or "-"
        subtitle = QLabel(
            f"Protocolo: #{protocol} · "
            f"Status: {str(item.get('status') or 'não informado').replace('_', ' ').title()}"
        )
        subtitle.setObjectName("dialogSubtitle")
        subtitle.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(subtitle)

        details = QTextBrowser()
        details.setOpenExternalLinks(False)
        details.setStyleSheet(
            "QTextBrowser { background: #FFFFFF; border: 1px solid #E6E2D8; "
            "border-radius: 10px; padding: 18px; color: #1F2924; }"
        )
        rows = []
        for key, value in item.items():
            if isinstance(value, (dict, list)):
                value_text = json.dumps(
                    value,
                    ensure_ascii=False,
                    indent=2,
                    default=str,
                )
            elif value is None or value == "":
                value_text = "Não informado"
            else:
                value_text = str(value)
            rows.append(
                "<tr>"
                f"<th>{html.escape(str(key).replace('_', ' ').title())}</th>"
                f"<td>{html.escape(value_text).replace(chr(10), '<br>')}</td>"
                "</tr>"
            )
        details.setHtml(
            "<style>"
            "body { font-family: 'Segoe UI', sans-serif; color: #1F2924; }"
            "table { border-collapse: collapse; width: 100%; }"
            "th, td { border-bottom: 1px solid #E6E2D8; padding: 10px; "
            "text-align: left; vertical-align: top; }"
            "th { color: #2F5D50; width: 28%; }"
            "</style><table>"
            + "".join(rows)
            + "</table>"
        )
        layout.addWidget(details, 1)

        close_button = QPushButton("Fechar")
        close_button.setObjectName("secondaryButton")
        close_button.clicked.connect(dialog.accept)
        layout.addWidget(close_button, alignment=Qt.AlignmentFlag.AlignRight)
        dialog.exec()

    def _edit_adopter(self, item):
        show_edit_record_dialog(self, item, self.load_data)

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
                or item.get("status") == self.selected_status
            )

            searchable = " ".join(
                str(value)
                for value in item.values()
            ).lower()

            text_match = (
                not query
                or query in searchable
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
    def _format_date(value):
        if not value:
            return "-"

        try:
            dt = datetime.fromisoformat(
                str(value).replace("Z", "+00:00")
            )
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            local_dt = dt.astimezone()
            return local_dt.strftime("%d/%m/%Y")

        except (ValueError, TypeError):
            return str(value)[:10].replace("-", "/")


# Compatibilidade com possíveis imports antigos
AdotantesPage = AdotantesPage