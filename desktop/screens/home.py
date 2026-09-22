from datetime import datetime, timedelta

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QCheckBox, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from services.interessados_service import listar_interessados


class DashboardHome(QWidget):
    def __init__(self):
        super().__init__()
        self.data = []
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(18, 18, 18, 18)
        self.layout.setSpacing(14)
        self._build_heading()
        self._build_kpis()
        self._build_filters()
        self._build_table()
        self.load_data()

    def _build_heading(self):
        heading = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("Todos os adotantes")
        title.setObjectName("homeTitle")
        title_box.addWidget(title)
        subtitle = QLabel("Gestao e triagem automatizada com inteligencia artificial para processos de adocao responsavel.")
        subtitle.setObjectName("muted")
        title_box.addWidget(subtitle)
        heading.addLayout(title_box)
        heading.addStretch()
        filter_button = QPushButton("☷  Filtrar os adotantes ⌄")
        filter_button.setObjectName("filterTrigger")
        heading.addWidget(filter_button)
        refresh = QPushButton("Atualizar")
        refresh.setObjectName("secondaryButton")
        refresh.clicked.connect(self.load_data)
        heading.addWidget(refresh)
        new_button = QPushButton("+  Novo cadastro")
        new_button.setObjectName("newButton")
        new_button.clicked.connect(self._focus_search)
        heading.addWidget(new_button)
        self.layout.addLayout(heading)

    def _build_kpis(self):
        self.kpis = QGridLayout()
        self.kpis.setHorizontalSpacing(12)
        self.layout.addLayout(self.kpis)

    def _build_filters(self):
        filters = QWidget()
        filters.setObjectName("homeFilters")
        outer = QVBoxLayout(filters)
        outer.setContentsMargins(12, 10, 12, 10)
        status_row = QHBoxLayout()
        status_row.addWidget(QLabel("Status:"))
        self.status_buttons = {}
        for value, label in [("todos", "Todos"), ("aprovado", "Aprovado"), ("em_analise", "Em analise"), ("recusado", "Recusado")]:
            button = QPushButton(label)
            button.setCheckable(True)
            button.clicked.connect(lambda checked, target=value: self._set_status(target))
            self.status_buttons[value] = button
            status_row.addWidget(button)
        status_row.addStretch()
        outer.addLayout(status_row)
        risk_row = QHBoxLayout()
        risk_row.addWidget(QLabel("Risco IA:"))
        self.risk_buttons = {}
        for value, label in [("todos", "Todos os riscos"), ("baixo", "●  Baixo (Compativel)"), ("medio", "●  Medio"), ("alto", "●  Alto")]:
            button = QPushButton(label)
            button.setCheckable(True)
            button.clicked.connect(lambda checked, target=value: self._set_risk(target))
            self.risk_buttons[value] = button
            risk_row.addWidget(button)
        risk_row.addStretch()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar por Nome, E-mail ou Pet...")
        self.search.setFixedWidth(280)
        self.search.textChanged.connect(self._filter)
        risk_row.addWidget(self.search)
        outer.addLayout(risk_row)
        self.layout.addWidget(filters)
        self.selected_status = "todos"
        self.status_buttons["todos"].setChecked(True)
        self.selected_risk = "todos"
        self.risk_buttons["todos"].setChecked(True)

    def _build_table(self):
        self.table = QTableWidget(0, 8)
        self.table.setObjectName("homeTable")
        self.table.setHorizontalHeaderLabels(["", "Adotante", "Status atual", "Analise de risco IA", "Animal de interesse", "Data cadastro", "Status triagem", "Acoes"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setWordWrap(True)
        self.table.verticalHeader().setDefaultSectionSize(48)
        widths = [34, 190, 120, 170, 180, 105, 130, 150]
        for column, width in enumerate(widths):
            self.table.setColumnWidth(column, width)
        self.table.setMinimumHeight(300)
        self.table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.layout.addWidget(self.table, 1)
        self.pagination = QLabel("Mostrando 0 de 0 adotantes   ‹   1   2   3   ...   19   ›")
        self.pagination.setObjectName("pagination")
        self.layout.addWidget(self.pagination, alignment=Qt.AlignmentFlag.AlignRight)

    def load_data(self):
        try:
            self.data = listar_interessados() or []
        except Exception:
            self.data = []
        self._render_kpis()
        self._render_table()

    def _render_kpis(self):
        while self.kpis.count():
            item = self.kpis.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        week_ago = datetime.now() - timedelta(days=7)
        cards = [
            ("Novos cadastros (7 dias)", sum(self._parse_date(i.get("created_at")) >= week_ago for i in self.data), "+14%", "♙", "#DCE8FF", "#174EA6"),
            ("Em analise de IA", sum(i.get("status_triagem") == "iniciada" for i in self.data), "Tempo real", "✧", "#D5E3FF", "#174EA6"),
            ("Aguardando entrevista", sum(i.get("status_triagem") == "completa" and i.get("status") == "em_analise" for i in self.data), "3 hoje", "▣", "#E2E7FF", "#315FEA"),
            ("Aprovacoes no mes", self._count("aprovado"), "meta 12", "✓", "#89F5E7", "#00665C"),
        ]
        for column, (label, value, badge, icon, icon_bg, color) in enumerate(cards):
            card = QWidget()
            card.setObjectName("homeKpi")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(14, 12, 14, 12)
            top = QHBoxLayout()
            icon_label = QLabel(icon)
            icon_label.setObjectName("homeKpiIcon")
            icon_label.setStyleSheet(f"background: {icon_bg}; color: {color};")
            top.addWidget(icon_label)
            caption = QLabel(label)
            caption.setObjectName("homeKpiLabel")
            top.addWidget(caption)
            top.addStretch()
            chip = QLabel(badge)
            chip.setObjectName("homeKpiChip")
            top.addWidget(chip)
            card_layout.addLayout(top)
            value_label = QLabel(str(value))
            value_label.setStyleSheet(f"color: {color}; font-size: 24px; font-weight: 800;")
            card_layout.addWidget(value_label)
            self.kpis.addWidget(card, 0, column)

    def _render_table(self):
        self.table.setRowCount(len(self.data))
        for row, item in enumerate(self.data):
            checkbox = QCheckBox()
            self.table.setCellWidget(row, 0, checkbox)
            self.table.setCellWidget(row, 1, self._person_cell(item))
            status = item.get("status", "").replace("_", " ").title()
            badge_colors = {
                "Aprovado": ("#00665C", "#89F5E7"),
                "Em Analise": ("#174EA6", "#D5E3FF"),
                "Recusado": ("#BA1A1A", "#FFDAD6"),
            }
            foreground, background = badge_colors.get(status, ("#424751", "#EAEDFF"))
            status_badge = QLabel(status)
            status_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            status_badge.setStyleSheet(f"color: {foreground}; background: {background}; border-radius: 10px; padding: 4px 9px; font-weight: 600;")
            self.table.setCellWidget(row, 2, status_badge)

            risk = item.get("nivel_risco_ia", "-")
            risk_cell = self._risk_cell(item.get("score_risco_ia", "-"), risk)
            self.table.setCellWidget(row, 3, risk_cell)
            risk_colors = {"baixo": "#00665C", "medio": "#315FEA", "alto": "#BA1A1A"}
            del risk_colors
            self.table.setItem(row, 4, QTableWidgetItem(f"{item.get('animal_interesse', 'Nao informado')}\n{item.get('animal_detalhes', 'Perfil cadastrado')}"))
            self.table.setItem(row, 5, QTableWidgetItem(self._format_date(item.get("created_at"))))

            triage = item.get("status_triagem", "Nao informada").replace("_", " ").title()
            triage_badge = QLabel(triage)
            triage_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            triage_badge.setStyleSheet("color: #424751; background: #EAEDFF; border-radius: 8px; padding: 3px 7px;")
            self.table.setCellWidget(row, 6, triage_badge)
            self.table.setCellWidget(row, 7, self._actions_cell(item))
        self._filter()

    @staticmethod
    def _risk_cell(score, risk):
        cell = QWidget()
        row = QHBoxLayout(cell)
        row.setContentsMargins(4, 3, 4, 3)
        row.setSpacing(7)
        bar = QWidget()
        bar.setFixedSize(70, 7)
        bar.setObjectName("riskBar")
        bar.setStyleSheet("background: qlineargradient(x1:0, x2:1, stop:0 #D99AA8, stop:0.34 #A9BDE8, stop:0.67 #326BF2, stop:1 #00665C); border-radius: 3px;")
        row.addWidget(bar)
        label = QLabel(f"{score}/100")
        label.setStyleSheet("font-weight: 700; color: #174EA6;")
        row.addWidget(label)
        return cell

    def _actions_cell(self, item):
        cell = QWidget()
        row = QHBoxLayout(cell)
        row.setContentsMargins(2, 2, 2, 2)
        row.setSpacing(2)
        actions = [
            ("◉", "Ver prontuario", lambda checked=False, target=item: self._view_record(target)),
            ("➤", "Enviar mensagem", lambda checked=False, target=item: self._send_message(target)),
            ("✎", "Editar ficha", lambda checked=False, target=item: self._edit_record(target)),
            ("▣", "Agendar entrevista", lambda checked=False, target=item: self._schedule_interview(target)),
        ]
        for icon, tooltip, callback in actions:
            button = QPushButton(icon)
            button.setToolTip(tooltip)
            button.setObjectName("tableAction")
            button.clicked.connect(callback)
            row.addWidget(button)
        return cell

    @staticmethod
    def _view_record(item):
        QMessageBox.information(
            None,
            "Prontuario do adotante",
            f"{item.get('nome')}\n{item.get('email')}\n\nAnimal: {item.get('animal_interesse', 'Nao informado')}",
        )

    @staticmethod
    def _send_message(item):
        QMessageBox.information(None, "Enviar mensagem", f"Mensagem preparada para {item.get('email')}.")

    @staticmethod
    def _edit_record(item):
        QMessageBox.information(None, "Editar ficha", f"Ficha de {item.get('nome')} pronta para edicao.")

    @staticmethod
    def _schedule_interview(item):
        QMessageBox.information(None, "Agendar entrevista", f"Agendamento iniciado para {item.get('nome')}.")

    @staticmethod
    def _person_cell(item):
        cell = QWidget()
        row = QHBoxLayout(cell)
        row.setContentsMargins(6, 3, 6, 3)
        row.setSpacing(9)
        name = str(item.get("nome", "Adotante"))
        avatar = QLabel(name[:1].upper())
        avatar.setFixedSize(34, 34)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setStyleSheet(
            "color: #174EA6; background: #DCE8FF; border-radius: 17px; "
            "font-size: 15px; font-weight: 700;"
        )
        row.addWidget(avatar)
        details = QVBoxLayout()
        details.setSpacing(0)
        person = QLabel(name)
        person.setStyleSheet("color: #131B2E; font-weight: 700;")
        email = QLabel(str(item.get("email", "E-mail nao informado")))
        email.setStyleSheet("color: #64748B; font-size: 10px;")
        details.addWidget(person)
        details.addWidget(email)
        row.addLayout(details)
        return cell

    def _set_status(self, value):
        for key, button in self.status_buttons.items():
            button.setChecked(key == value)
        self.selected_status = value
        if hasattr(self, "table"):
            self._filter()

    def _filter(self):
        query = self.search.text().strip().lower()
        visible = 0
        for row, item in enumerate(self.data):
            status_match = self.selected_status == "todos" or item.get("status") == self.selected_status
            risk_match = self.selected_risk == "todos" or item.get("nivel_risco_ia") == self.selected_risk
            text_match = not query or query in " ".join(str(value) for value in item.values()).lower()
            hidden = not (status_match and risk_match and text_match)
            self.table.setRowHidden(row, hidden)
            visible += not hidden
        self.pagination.setText(f"Mostrando 1-{visible} de {len(self.data)} adotantes   ‹   1   2   3   ...   19   ›")

    def _set_risk(self, value):
        for key, button in self.risk_buttons.items():
            button.setChecked(key == value)
        self.selected_risk = value
        self._filter()

    def _focus_search(self):
        self.search.setFocus()

    def _count(self, status):
        return sum(item.get("status") == status for item in self.data)

    @staticmethod
    def _parse_date(value):
        try:
            return datetime.fromisoformat(str(value))
        except ValueError:
            return datetime.min

    @staticmethod
    def _format_date(value):
        return str(value or "-")[:10].replace("-", "/")


HomePage = DashboardHome
