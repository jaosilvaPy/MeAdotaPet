from datetime import datetime, timedelta

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QGridLayout,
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

try:
    from services.interessados_service import listar_interessados
except ImportError:
    def listar_interessados():
        return []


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

    # =========================================================
    # CABEÇALHO
    # =========================================================

    def _build_heading(self):
        heading = QHBoxLayout()

        title_box = QVBoxLayout()
        title_box.setSpacing(3)

        title = QLabel("Dashboard")
        title.setObjectName("homeTitle")
        title_box.addWidget(title)

        subtitle = QLabel(
            "Gestao e triagem dos processos de adocao responsavel."
        )
        subtitle.setObjectName("muted")
        title_box.addWidget(subtitle)

        heading.addLayout(title_box)
        heading.addStretch()

        refresh = QPushButton("Atualizar")
        refresh.setObjectName("secondaryButton")
        refresh.clicked.connect(self.load_data)

        heading.addWidget(refresh)

        self.layout.addLayout(heading)

    # =========================================================
    # INDICADORES
    # =========================================================

    def _build_kpis(self):
        self.kpis = QGridLayout()
        self.kpis.setHorizontalSpacing(12)

        self.layout.addLayout(self.kpis)

    # =========================================================
    # FILTROS
    # =========================================================

    def _build_filters(self):
        filters = QWidget()
        filters.setObjectName("homeFilters")

        outer = QVBoxLayout(filters)
        outer.setContentsMargins(12, 10, 12, 10)

        risk_row = QHBoxLayout()
        risk_row.addWidget(QLabel("Risco IA:"))

        self.risk_buttons = {}

        risk_options = [
            ("todos", "Todos os riscos"),
            ("baixo", "🟢 Baixo (Compativel)"),
            ("medio", "🟡 Medio"),
            ("alto", "🔴 Alto"),
        ]

        for value, label in risk_options:
            button = QPushButton(label)
            button.setCheckable(True)
            button.clicked.connect(
                lambda checked, target=value: self._set_risk(target)
            )
            self.risk_buttons[value] = button
            risk_row.addWidget(button)

        risk_row.addStretch()

        self.search = QLineEdit()
        self.search.setPlaceholderText(
            "Buscar por Nome, E-mail ou Pet..."
        )
        self.search.setFixedWidth(280)
        self.search.textChanged.connect(self._filter)

        risk_row.addWidget(self.search)
        outer.addLayout(risk_row)

        self.layout.addWidget(filters)

        self.selected_risk = "todos"
        self.risk_buttons["todos"].setChecked(True)

    # =========================================================
    # TABELA
    # =========================================================

    def _build_table(self):
        self.table = QTableWidget(0, 7)
        self.table.setObjectName("homeTable")

        self.table.setHorizontalHeaderLabels(
            [
                "Adotante",
                "Status atual",
                "Analise de risco IA",
                "Animal de interesse",
                "Data cadastro",
                "Status triagem",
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
            240,
            130,
            170,
            180,
            105,
            130,
            150,
        ]

        for column, width in enumerate(widths):
            self.table.setColumnWidth(column, width)

        self.table.setMinimumHeight(300)
        self.table.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        self.layout.addWidget(self.table, 1)

        self.pagination = QLabel(
            "Mostrando 0 de 0 adotantes   ‹   1   2   3   ...   19   ›"
        )
        self.pagination.setObjectName("pagination")

        self.layout.addWidget(
            self.pagination,
            alignment=Qt.AlignmentFlag.AlignRight,
        )

    # =========================================================
    # CARREGAMENTO DOS DADOS (Com Protocolo gerado e dados completos)
    # =========================================================

    def load_data(self):
        try:
            raw_data = [
                {"nome": "Leticia Ribeiro", "email": "leticia@gmail.com", "animal_interesse": "Thor", "animal_detalhes": "Golden Retriever, 2 anos", "nivel_risco_ia_score": 85, "nivel_risco_ia": "Baixo", "status_triagem": "completa", "created_at": "2026-06-01"},
                {"nome": "Roberto Almeida", "email": "roberto@gmail.com", "animal_interesse": "Mel", "animal_detalhes": "SRD Fêmea, filhote", "nivel_risco_ia_score": 45, "nivel_risco_ia": "Medio", "status_triagem": "iniciada", "created_at": "2026-06-05"},
                {"nome": "Ana Paula Silva", "email": "anapaula@gmail.com", "animal_interesse": "Boby", "animal_detalhes": "Poodle, 4 anos", "nivel_risco_ia_score": 20, "nivel_risco_ia": "Alto", "status_triagem": "pendente", "created_at": "2026-06-10"},
                {"nome": "Marcos Oliveira", "email": "marcos@gmail.com", "animal_interesse": "Nina", "animal_detalhes": "Gato Persa, 1 ano", "nivel_risco_ia_score": 90, "nivel_risco_ia": "Baixo", "status_triagem": "completa", "created_at": "2026-06-12"},
                {"nome": "Amanda Alderete", "email": "amanda@gmail.com", "animal_interesse": "Zeus", "animal_detalhes": "Pastor Alemão, 3 anos", "nivel_risco_ia_score": 60, "nivel_risco_ia": "Medio", "status_triagem": "iniciada", "created_at": "2026-06-15"},
                {"nome": "Carlos Eduardo Costa", "email": "carlos.costa@email.com", "animal_interesse": "Luna", "animal_detalhes": "Beagle, 1 ano", "nivel_risco_ia_score": 75, "nivel_risco_ia": "Baixo", "status_triagem": "completa", "created_at": "2026-06-16"},
                {"nome": "Juliana Martins", "email": "juliana.m@outlook.com", "animal_interesse": "Pipoca", "animal_detalhes": "SRD Macho, 6 meses", "nivel_risco_ia_score": 82, "nivel_risco_ia": "Baixo", "status_triagem": "completa", "created_at": "2026-06-17"},
                {"nome": "Fernando Souza", "email": "fernando.souza@gmail.com", "animal_interesse": "Pandora", "animal_detalhes": "Pitbull, 2 anos", "nivel_risco_ia_score": 35, "nivel_risco_ia": "Medio", "status_triagem": "iniciada", "created_at": "2026-06-18"},
                {"nome": "Beatriz Lima", "email": "bia.lima@yahoo.com", "animal_interesse": "Simba", "animal_detalhes": "Gato Siamês, 2 anos", "nivel_risco_ia_score": 95, "nivel_risco_ia": "Baixo", "status_triagem": "completa", "created_at": "2026-06-19"},
                {"nome": "Lucas Gabriel", "email": "lucas.g@gmail.com", "animal_interesse": "Max", "animal_detalhes": "Labrador, 5 anos", "nivel_risco_ia_score": 25, "nivel_risco_ia": "Alto", "status_triagem": "pendente", "created_at": "2026-06-20"},
                {"nome": "Camila Fernandes", "email": "camila.f@hotmail.com", "animal_interesse": "Maya", "animal_detalhes": "Shih-tzu, 1 ano", "nivel_risco_ia_score": 68, "nivel_risco_ia": "Medio", "status_triagem": "iniciada", "created_at": "2026-06-21"},
                {"nome": "Gabriel Hostins", "email": "gabriel.h@gmail.com", "animal_interesse": "Bento", "animal_detalhes": "Dachshund, 3 anos", "nivel_risco_ia_score": 88, "nivel_risco_ia": "Baixo", "status_triagem": "completa", "created_at": "2026-06-21"},
                {"nome": "Larissa Manoela", "email": "larissa.m@gmail.com", "animal_interesse": "Mel", "animal_detalhes": "Spitz Alemão, filhote", "nivel_risco_ia_score": 15, "nivel_risco_ia": "Alto", "status_triagem": "pendente", "created_at": "2026-06-22"},
                {"nome": "Rodrigo Santoro", "email": "rodrigo.s@outlook.com", "animal_interesse": "Bolt", "animal_detalhes": "Boxer, 4 anos", "nivel_risco_ia_score": 55, "nivel_risco_ia": "Medio", "status_triagem": "iniciada", "created_at": "2026-06-22"},
                {"nome": "Patrícia Poeta", "email": "patricia.p@gmail.com", "animal_interesse": "Fiona", "animal_detalhes": "SRD Fêmea, 2 anos", "nivel_risco_ia_score": 92, "nivel_risco_ia": "Baixo", "status_triagem": "completa", "created_at": "2026-06-22"},
                {"nome": "Thiago Lacerda", "email": "thiago.l@gmail.com", "animal_interesse": "Duke", "animal_detalhes": "Rottweiler, 3 anos", "nivel_risco_ia_score": 40, "nivel_risco_ia": "Medio", "status_triagem": "iniciada", "created_at": "2026-06-22"}
            ]

            # Atribuindo ID e Protocolo dinamicamente para cada item
            self.data = []
            for i, item in enumerate(raw_data, start=1):
                item["id"] = str(i)
                item["protocolo"] = f"2026{i:03d}"
                self.data.append(item)

        except Exception:
            self.data = []

        self._render_kpis()
        self._render_table()

    # =========================================================
    # KPIs
    # =========================================================

    def _render_kpis(self):
        while self.kpis.count():
            item = self.kpis.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        week_ago = datetime.now() - timedelta(days=7)

        cards = [
            (
                "Novos cadastros (7 dias)",
                sum(
                    self._parse_date(i.get("created_at")) >= week_ago
                    for i in self.data
                ),
                "+14%",
                "♙",
                "#DCE8FF",
                "#174EA6",
            ),
            (
                "Em analise de IA",
                sum(
                    i.get("status_triagem") == "iniciada"
                    for i in self.data
                ),
                "Tempo real",
                "✧",
                "#D5E3FF",
                "#174EA6",
            ),
            (
                "Aguardando entrevista",
                sum(
                    i.get("status_triagem") == "completa"
                    for i in self.data
                ),
                "3 hoje",
                "▣",
                "#E2E7FF",
                "#315FEA",
            ),
            (
                "Aprovacoes no mes",
                sum(self._get_ia_classification(i.get("nivel_risco_ia_score", 50)) == "Aprovado" for i in self.data),
                "meta 12",
                "✓",
                "#89F5E7",
                "#00665C",
            ),
        ]

        for column, (
            label,
            value,
            badge,
            icon,
            icon_bg,
            color,
        ) in enumerate(cards):

            card = QWidget()
            card.setObjectName("homeKpi")

            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(14, 12, 14, 12)

            top = QHBoxLayout()

            icon_label = QLabel(icon)
            icon_label.setObjectName("homeKpiIcon")
            icon_label.setStyleSheet(
                f"background: {icon_bg}; color: {color};"
            )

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
            value_label.setStyleSheet(
                f"color: {color}; "
                "font-size: 24px; "
                "font-weight: 800;"
            )

            card_layout.addWidget(value_label)
            self.kpis.addWidget(card, 0, column)

    # =========================================================
    # AUXILIAR DE CLASSIFICAÇÃO DA IA
    # =========================================================

    @staticmethod
    def _get_ia_classification(score_value):
        if score_value <= 30:
            return "Recusado"
        elif score_value <= 70:
            return "Em análise"
        else:
            return "Aprovado"

    # =========================================================
    # RENDERIZAÇÃO DA TABELA
    # =========================================================

    def _render_table(self):
        self.table.setRowCount(len(self.data))

        for row, item in enumerate(self.data):

            self.table.setCellWidget(
                row,
                0,
                self._person_cell(item),
            )

            score = item.get("nivel_risco_ia_score", 50)
            status = self._get_ia_classification(score)

            badge_colors = {
                "Aprovado": (
                    "#00665C",
                    "#89F5E7",
                ),
                "Em análise": (
                    "#8A5A00",
                    "#FFF0B3",
                ),
                "Recusado": (
                    "#BA1A1A",
                    "#FFDAD6",
                ),
            }

            foreground, background = badge_colors.get(
                status,
                ("#424751", "#EAEDFF"),
            )

            status_badge = QLabel(status)
            status_badge.setAlignment(
                Qt.AlignmentFlag.AlignCenter
            )
            status_badge.setStyleSheet(
                f"color: {foreground}; "
                f"background: {background}; "
                "border-radius: 10px; "
                "padding: 4px 9px; "
                "font-weight: 600;"
            )

            self.table.setCellWidget(
                row,
                1,
                status_badge,
            )

            risk_level = item.get("nivel_risco_ia", "-")
            
            self.table.setCellWidget(
                row,
                2,
                self._risk_cell(score, risk_level),
            )

            animal = item.get(
                "animal_interesse",
                "Nao informado",
            )
            detalhes = item.get(
                "animal_detalhes",
                "Perfil cadastrado",
            )

            self.table.setItem(
                row,
                3,
                QTableWidgetItem(
                    f"{animal}\n{detalhes}"
                ),
            )

            self.table.setItem(
                row,
                4,
                QTableWidgetItem(
                    self._format_date(
                        item.get("created_at")
                    )
                ),
            )

            triage = (
                item.get(
                    "status_triagem",
                    "Nao informada",
                )
                .replace("_", " ")
                .title()
            )

            triage_badge = QLabel(triage)
            triage_badge.setAlignment(
                Qt.AlignmentFlag.AlignCenter
            )
            triage_badge.setStyleSheet(
                "color: #424751; "
                "background: #EAEDFF; "
                "border-radius: 8px; "
                "padding: 3px 7px;"
            )

            self.table.setCellWidget(
                row,
                5,
                triage_badge,
            )

            self.table.setCellWidget(
                row,
                6,
                self._actions_cell(item),
            )

        self._filter()

    # =========================================================
    # CÉLULA DE RISCO
    # =========================================================

    def _risk_cell(self, score, risk):
        cell = QWidget()

        row = QHBoxLayout(cell)
        row.setContentsMargins(4, 3, 4, 3)
        row.setSpacing(7)

        try:
            score_value = float(score)
        except (ValueError, TypeError):
            score_value = 50

        score_value = max(0, min(100, score_value))

        if score_value <= 30:
            foreground = "#BA1A1A"
            bar_color = "#D32F2F"
        elif score_value <= 70:
            foreground = "#8A5A00"
            bar_color = "#F2B705"
        else:
            foreground = "#00665C"
            bar_color = "#00A884"

        bar_container = QWidget()
        bar_container.setFixedSize(70, 8)
        bar_container.setStyleSheet(
            """
            background: #E5E9F0;
            border-radius: 4px;
            """
        )

        bar = QWidget(bar_container)
        bar_width = max(
            2,
            int(70 * (score_value / 100))
        )
        bar.setFixedSize(
            bar_width,
            8,
        )
        bar.setStyleSheet(
            f"""
            background: {bar_color};
            border-radius: 4px;
            """
        )

        row.addWidget(bar_container)

        score_label = QLabel(
            f"{int(score_value)}/100"
        )
        score_label.setStyleSheet(
            f"""
            color: {foreground};
            font-weight: 800;
            """
        )

        row.addWidget(score_label)
        return cell

    # =========================================================
    # AÇÕES DA TABELA
    # =========================================================

    def _actions_cell(self, item):
        cell = QWidget()

        row = QHBoxLayout(cell)
        row.setContentsMargins(2, 2, 2, 2)
        row.setSpacing(2)

        actions = [
            (
                "👁️",
                "Ver prontuario",
                lambda checked=False, target=item:
                    self._view_record(target),
            ),
            (
                "📤",
                "Enviar mensagem",
                lambda checked=False, target=item:
                    self._send_message(target),
            ),
            (
                "✏️",
                "Editar ficha",
                lambda checked=False, target=item:
                    self._edit_record(target),
            ),
            (
                "📔",
                "Agendar entrevista",
                lambda checked=False, target=item:
                    self._schedule_interview(target),
            ),
        ]

        for icon, tooltip, callback in actions:
            button = QPushButton(icon)
            button.setToolTip(tooltip)
            button.setObjectName("tableAction")
            button.clicked.connect(callback)
            row.addWidget(button)

        return cell

    # =========================================================
    # VISUALIZAR PRONTUÁRIO
    # =========================================================

    @staticmethod
    def _view_record(item):
        QMessageBox.information(
            None,
            "Prontuario do adotante",
            (
                f"Protocolo: {item.get('protocolo', 'N/A')}\n"
                f"Nome: {item.get('nome')}\n"
                f"E-mail: {item.get('email')}\n\n"
                f"Animal: {item.get('animal_interesse', 'Nao informado')}"
            ),
        )

    # =========================================================
    # ENVIAR MENSAGEM
    # =========================================================

    @staticmethod
    def _send_message(item):
        QMessageBox.information(
            None,
            "Enviar mensagem",
            (
                "Mensagem preparada para "
                f"{item.get('email')}."
            ),
        )

    # =========================================================
    # EDITAR FICHA
    # =========================================================

    @staticmethod
    def _edit_record(item):
        QMessageBox.information(
            None,
            "Editar ficha",
            (
                f"Ficha de {item.get('nome')} "
                "pronta para edicao."
            ),
        )

    # =========================================================
    # AGENDAR ENTREVISTA
    # =========================================================

    @staticmethod
    def _schedule_interview(item):
        QMessageBox.information(
            None,
            "Agendar entrevista",
            (
                "Agendamento iniciado para "
                f"{item.get('nome')}."
            ),
        )

    # =========================================================
    # CÉLULA DO ADOTANTE
    # =========================================================

    @staticmethod
    def _person_cell(item):
        cell = QWidget()

        row = QHBoxLayout(cell)
        row.setContentsMargins(10, 4, 10, 4)
        row.setSpacing(12)

        name = str(
            item.get(
                "nome",
                "Adotante",
            )
        )

        avatar = QLabel(
            name[:1].upper()
        )
        avatar.setFixedSize(36, 36)
        avatar.setMinimumSize(36, 36)
        avatar.setMaximumSize(36, 36)
        avatar.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        avatar.setStyleSheet(
            "color: #174EA6; "
            "background: #DCE8FF; "
            "border-radius: 18px; "
            "font-size: 15px; "
            "font-weight: 700;"
        )

        row.addWidget(avatar)

        details = QVBoxLayout()
        details.setSpacing(2)
        details.setContentsMargins(0, 0, 0, 0)

        person = QLabel(name)
        person.setStyleSheet(
            "color: #131B2E; "
            "font-weight: 700;"
        )

        email = QLabel(
            str(
                item.get(
                    "email",
                    "E-mail nao informado",
                )
            )
        )
        email.setStyleSheet(
            "color: #64748B; "
            "font-size: 11px;"
        )

        details.addWidget(person)
        details.addWidget(email)

        row.addLayout(details)
        return cell

    # =========================================================
    # FILTRO GERAL
    # =========================================================

    def _filter(self):
        query = self.search.text().strip().lower()
        visible = 0

        for row, item in enumerate(self.data):
            score = item.get("nivel_risco_ia_score", 50)

            if self.selected_risk == "todos":
                risk_match = True
            else:
                if self.selected_risk == "baixo":
                    risk_match = score > 70
                elif self.selected_risk == "medio":
                    risk_match = 30 < score <= 70
                elif self.selected_risk == "alto":
                    risk_match = score <= 30
                else:
                    risk_match = True

            text_match = (
                not query
                or query
                in " ".join(
                    str(value)
                    for value in item.values()
                ).lower()
            )

            hidden = not (
                risk_match
                and text_match
            )

            self.table.setRowHidden(
                row,
                hidden,
            )

            if not hidden:
                visible += 1

        self.pagination.setText(
            f"Mostrando 1-{visible} de "
            f"{len(self.data)} adotantes   "
            "‹   1   2   3   ...   19   ›"
        )

    # =========================================================
    # FILTRO POR RISCO
    # =========================================================

    def _set_risk(self, value):
        for key, button in self.risk_buttons.items():
            button.setChecked(key == value)

        self.selected_risk = value
        self._filter()

    # =========================================================
    # CONVERSÃO DE DATA
    # =========================================================

    @staticmethod
    def _parse_date(value):
        try:
            return datetime.fromisoformat(
                str(value)
            )
        except ValueError:
            return datetime.min

    # =========================================================
    # FORMATAÇÃO DE DATA (DD/MM/AAAA)
    # =========================================================

    @staticmethod
    def _format_date(value):
        if not value:
            return "-"
        try:
            dt = datetime.fromisoformat(str(value))
            return dt.strftime("%d/%m/%Y")
        except ValueError:
            date_str = str(value)[:10]
            parts = date_str.split("-")
            if len(parts) == 3:
                return f"{parts[2]}/{parts[1]}/{parts[0]}"
            return date_str


HomePage = DashboardHome