from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget
)

from services.interessados_service import listar_interessados


class FormulariosPage(QWidget):

    def __init__(self):
        super().__init__()

        self.data = []
        self.selected_tab = "todos"

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(24, 22, 24, 24)
        self.layout.setSpacing(14)

        self._build_header()
        self._build_kpis()
        self._build_filters()
        self._build_table()
        self.load_data()

    # =========================================================
    # HEADER
    # =========================================================

    def _build_header(self):

        title = QLabel(
            "Formularios de intencao de adocao recebidos"
        )

        title.setObjectName("pageTitle")

        self.layout.addWidget(title)

        subtitle = QLabel(
            "Acompanhe a triagem, os indicadores de IA "
            "e as pendencias de cada solicitacao."
        )

        subtitle.setObjectName("muted")

        self.layout.addWidget(subtitle)

    # =========================================================
    # KPIs
    # =========================================================

    def _build_kpis(self):

        self.kpis = QGridLayout()

        self.kpis.setHorizontalSpacing(12)

        self.layout.addLayout(self.kpis)

    # =========================================================
    # FILTROS
    # =========================================================

    def _build_filters(self):

        container = QWidget()

        container.setObjectName("formsFilters")

        outer = QVBoxLayout(container)

        outer.setContentsMargins(
            12,
            10,
            12,
            10
        )

        # -----------------------------------------------------
        # ABAS
        # -----------------------------------------------------

        tabs = QHBoxLayout()

        self.tabs = {}

        options = [
            ("todos", "Todos"),
            ("nao_lidos", "Nao lidos"),
            ("triados", "Triados por IA"),
            ("pendencias", "Com pendencias"),
            ("desqualificados", "Desqualificados")
        ]

        for key, label in options:

            button = QPushButton(label)

            button.setCheckable(True)

            button.clicked.connect(
                lambda checked=False,
                target=key:
                self._set_tab(target)
            )

            self.tabs[key] = button

            tabs.addWidget(button)

        tabs.addStretch()

        outer.addLayout(tabs)

        # -----------------------------------------------------
        # CONTROLES
        # -----------------------------------------------------

        controls = QGridLayout()

        # Busca
        self.search = QLineEdit()

        self.search.setPlaceholderText(
            "Buscar por nome, CPF, protocolo ou pet de interesse..."
        )

        self.search.textChanged.connect(
            self._filter
        )

        # Animal
        self.animal_filter = QComboBox()

        self.animal_filter.addItems([
            "Todos os animais",
            "Caes",
            "Gatos",
            "Filhotes"
        ])

        self.animal_filter.currentTextChanged.connect(
            self._filter
        )

        # Risco
        self.risk_filter = QComboBox()

        self.risk_filter.addItems([
            "Aptidao IA: Todos",
            "Alta compatibilidade (>=80)",
            "Media (50-79)",
            "Risco (<50)"
        ])

        self.risk_filter.currentTextChanged.connect(
            self._filter
        )

        # Filtro avançado
        advanced = QPushButton("☷")

        advanced.setObjectName(
            "filterIconButton"
        )

        advanced.setToolTip(
            "Filtros avancados"
        )

        controls.addWidget(
            self.search,
            0,
            0,
            1,
            5
        )

        controls.addWidget(
            self.animal_filter,
            0,
            5,
            1,
            3
        )

        controls.addWidget(
            self.risk_filter,
            0,
            8,
            1,
            3
        )

        controls.addWidget(
            advanced,
            0,
            11
        )

        outer.addLayout(controls)

        self.layout.addWidget(container)

        self._set_tab("todos")

    # =========================================================
    # TABELA
    # =========================================================

    def _build_table(self):

        self.table = QTableWidget(
            0,
            8
        )

        self.table.setObjectName(
            "formsTable"
        )

        self.table.setHorizontalHeaderLabels([
            "",
            "Protocolo e envio",
            "Candidato / contato",
            "Pet pretendido",
            "Condicoes declaradas",
            "Analise IA / match",
            "Status",
            "Acoes"
        ])

        self.table.horizontalHeader().setStretchLastSection(
            True
        )

        self.table.verticalHeader().setVisible(
            False
        )

        self.table.setAlternatingRowColors(
            True
        )

        self.table.setWordWrap(
            True
        )

        # Mantém a seleção de linha como estava
        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        # =====================================================
        # CORREÇÃO:
        # Mantém a seleção funcionando, mas remove o VINHO.
        #
        # A linha selecionada ficará com o mesmo fundo branco
        # e o mesmo texto normal.
        # =====================================================

        self.table.setStyleSheet("""
            QTableWidget {
                background-color: white;
                alternate-background-color: #F8FAFC;
                border: 1px solid #E2E8F0;
                border-radius: 8px;
                gridline-color: #F1F5F9;
                selection-background-color: white;
                selection-color: #131B2E;
                outline: none;
            }

            QTableWidget::item {
                background-color: white;
                color: #131B2E;
                padding: 4px;
            }

            QTableWidget::item:alternate {
                background-color: #F8FAFC;
            }

            QTableWidget::item:selected {
                background-color: white;
                color: #131B2E;
            }

            QTableWidget::item:selected:active {
                background-color: white;
                color: #131B2E;
            }

            QTableWidget::item:selected:!active {
                background-color: white;
                color: #131B2E;
            }

            QHeaderView::section {
                background-color: #F1F5F9;
                color: #475569;
                padding: 8px;
                border: none;
                font-weight: bold;
                font-size: 11px;
            }
        """)

        self.table.verticalHeader().setDefaultSectionSize(
            82
        )

        for column, width in enumerate([
            34,
            130,
            210,
            190,
            190,
            200,
            145,
            125
        ]):

            self.table.setColumnWidth(
                column,
                width
            )

        self.layout.addWidget(
            self.table,
            1
        )

        # =====================================================
        # RODAPÉ
        # =====================================================

        footer = QHBoxLayout()

        self.summary = QLabel(
            "Mostrando 0 de 0 formularios recebidos"
        )

        self.summary.setObjectName(
            "muted"
        )

        footer.addWidget(
            self.summary
        )

        footer.addStretch()

        footer.addWidget(
            QLabel("Exibir:")
        )

        size = QComboBox()

        size.addItems([
            "10 por pagina",
            "25 por pagina",
            "50 por pagina"
        ])

        size.setCurrentText(
            "25 por pagina"
        )

        footer.addWidget(
            size
        )

        self.pagination = QLabel(
            "‹   1   2   3   ...   13   ›"
        )

        self.pagination.setObjectName(
            "pagination"
        )

        footer.addWidget(
            self.pagination
        )

        self.layout.addLayout(
            footer
        )

    # =========================================================
    # CARREGAR DADOS
    # =========================================================

    def load_data(self):

        try:
            self.data = (
                listar_interessados()
                or []
            )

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

        today = sum(
            str(
                item.get(
                    "created_at",
                    ""
                )
            ).startswith(
                datetime.now().strftime(
                    "%Y-%m-%d"
                )
            )
            for item in self.data
        )

        waiting = sum(
            item.get("status") == "em_analise"
            for item in self.data
        )

        high = sum(
            (
                item.get(
                    "score_risco_ia"
                )
                or 0
            ) >= 80
            for item in self.data
        )

        alerts = sum(
            (
                item.get(
                    "score_risco_ia"
                )
                or 0
            ) < 50
            for item in self.data
        )

        cards = [
            (
                "Novos formularios hoje",
                today,
                "+28%",
                "#4263EB"
            ),
            (
                "Aguardando analise inicial",
                waiting,
                "Prioridade alta",
                "#315FEA"
            ),
            (
                "Compatibilidade alta (>80%)",
                high,
                "Match confirmado por IA",
                "#00665C"
            ),
            (
                "Revisao com alerta",
                f"{alerts:02d}",
                "Incompatibilidade ou pendencia",
                "#BA1A1A"
            )
        ]

        for column, (
            label,
            value,
            badge,
            color
        ) in enumerate(cards):

            card = QWidget()

            card.setObjectName(
                "formKpi"
            )

            box = QVBoxLayout(card)

            box.setContentsMargins(
                14,
                12,
                14,
                12
            )

            top = QHBoxLayout()

            caption = QLabel(
                label.upper()
            )

            caption.setObjectName(
                "formKpiLabel"
            )

            top.addWidget(
                caption
            )

            top.addStretch()

            chip = QLabel(
                badge
            )

            chip.setObjectName(
                "formKpiChip"
            )

            top.addWidget(
                chip
            )

            box.addLayout(
                top
            )

            number = QLabel(
                str(value)
            )

            number.setStyleSheet(
                f"""
                color: {color};
                font-size: 28px;
                font-weight: 800;
                """
            )

            box.addWidget(
                number
            )

            self.kpis.addWidget(
                card,
                0,
                column
            )

    # =========================================================
    # RENDERIZAR TABELA
    # =========================================================

    def _render_table(self):

        self.table.setRowCount(
            len(self.data)
        )

        for row, item in enumerate(
            self.data
        ):

            # Checkbox
            check = QCheckBox()

            self.table.setCellWidget(
                row,
                0,
                check
            )

            # Protocolo
            self.table.setItem(
                row,
                1,
                QTableWidgetItem(
                    f"#FRM-2024-{8912 - row * 3}\n"
                    f"{self._date_label(item.get('created_at'))}"
                )
            )

            # Candidato
            self.table.setCellWidget(
                row,
                2,
                self._candidate_cell(item)
            )

            # Pet
            self.table.setCellWidget(
                row,
                3,
                self._pet_cell(item)
            )

            # Condições
            self.table.setCellWidget(
                row,
                4,
                self._conditions_cell(item)
            )

            # Score
            self.table.setCellWidget(
                row,
                5,
                self._score_cell(item)
            )

            # Status
            self.table.setCellWidget(
                row,
                6,
                self._status_cell(item)
            )

            # Ações
            self.table.setCellWidget(
                row,
                7,
                self._actions_cell(item)
            )

        self._filter()

    # =========================================================
    # CANDIDATO
    # =========================================================

    def _candidate_cell(
        self,
        item
    ):

        return self._two_line_cell(
            item.get(
                "nome",
                "Candidato"
            ),

            f"{item.get('email', 'E-mail')}  |  "
            f"contato verificado",

            "#DCE8FF",

            item.get(
                "nome",
                "?"
            )[:2].upper()
        )

    # =========================================================
    # PET
    # =========================================================

    def _pet_cell(
        self,
        item
    ):

        return self._two_line_cell(
            item.get(
                "animal_interesse",
                "Pet nao informado"
            ),

            item.get(
                "animal_detalhes",
                "Perfil nao informado"
            ),

            "#E2E7FF",

            "🐾"
        )

    # =========================================================
    # CÉLULA DE DUAS LINHAS
    # =========================================================

    @staticmethod
    def _two_line_cell(
        title,
        subtitle,
        background,
        avatar
    ):

        cell = QWidget()

        row = QHBoxLayout(cell)

        row.setContentsMargins(
            5,
            4,
            5,
            4
        )

        avatar_label = QLabel(
            avatar
        )

        avatar_label.setFixedSize(
            36,
            36
        )

        avatar_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        avatar_label.setStyleSheet(
            f"""
            background: {background};
            color: #174EA6;
            border-radius: 18px;
            font-weight: 700;
            """
        )

        row.addWidget(
            avatar_label
        )

        text = QVBoxLayout()

        text.setSpacing(1)

        main = QLabel(
            str(title)
        )

        main.setStyleSheet("""
            font-weight: 700;
            color: #131B2E;
        """)

        sub = QLabel(
            str(subtitle)
        )

        sub.setWordWrap(
            True
        )

        sub.setStyleSheet("""
            font-size: 10px;
            color: #64748B;
        """)

        text.addWidget(
            main
        )

        text.addWidget(
            sub
        )

        row.addLayout(
            text
        )

        return cell

    # =========================================================
    # CONDIÇÕES
    # =========================================================

    @staticmethod
    def _conditions_cell(
        item
    ):

        return QLabel(
            "Casa/quintal\n"
            "Rotina compativel\n"
            "Renda declarada OK"
        )

    # =========================================================
    # SCORE
    # =========================================================

    @staticmethod
    def _score_cell(
        item
    ):

        score = item.get(
            "score_risco_ia",
            0
        )

        color = (
            "#00665C"
            if score >= 80
            else "#315FEA"
            if score >= 50
            else "#BA1A1A"
        )

        cell = QWidget()

        box = QVBoxLayout(cell)

        box.setContentsMargins(
            4,
            7,
            4,
            7
        )

        label = QLabel(
            f"{score}/100 "
            f"({'Excelente' if score >= 80 else 'Moderado' if score >= 50 else 'Atencao'})"
        )

        label.setStyleSheet(
            f"""
            color: {color};
            font-weight: 700;
            """
        )

        box.addWidget(
            label
        )

        bar = QLabel(
            "▰ ▰ ▰ ▰ ▰"
        )

        bar.setStyleSheet(
            f"""
            color: {color};
            font-size: 12px;
            """
        )

        box.addWidget(
            bar
        )

        return cell

    # =========================================================
    # STATUS
    # =========================================================

    @staticmethod
    def _status_cell(
        item
    ):

        score = item.get(
            "score_risco_ia",
            0
        )

        if score >= 80:

            text = "Apto p/ entrevista"
            foreground = "#00665C"
            background = "#89F5E7"

        elif score >= 50:

            text = "Em analise IA"
            foreground = "#174EA6"
            background = "#D5E3FF"

        else:

            text = "Revisao critica"
            foreground = "#BA1A1A"
            background = "#FFDAD6"

        label = QLabel(
            text
        )

        label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        label.setStyleSheet(
            f"""
            color: {foreground};
            background: {background};
            border-radius: 11px;
            padding: 5px 8px;
            font-weight: 700;
            """
        )

        return label

    # =========================================================
    # AÇÕES
    # =========================================================

    def _actions_cell(
        self,
        item
    ):

        cell = QWidget()

        row = QHBoxLayout(cell)

        row.setContentsMargins(
            1,
            2,
            1,
            2
        )

        for icon, title in [
            ("◉", "Ver respostas"),
            ("✓", "Aprovar"),
            ("⋮", "Mais opcoes")
        ]:

            button = QPushButton(
                icon
            )

            button.setObjectName(
                "tableAction"
            )

            button.setToolTip(
                title
            )

            button.clicked.connect(
                lambda checked=False,
                action=title:
                self._action_message(
                    action,
                    item
                )
            )

            row.addWidget(
                button
            )

        return cell

    # =========================================================
    # AÇÃO
    # =========================================================

    @staticmethod
    def _action_message(
        action,
        item
    ):

        QMessageBox.information(
            None,
            action,
            f"{action} para "
            f"{item.get('nome', 'candidato')}."
        )

    # =========================================================
    # ABA
    # =========================================================

    def _set_tab(
        self,
        value
    ):

        self.selected_tab = value

        for key, button in self.tabs.items():

            button.setChecked(
                key == value
            )

        if hasattr(
            self,
            "summary"
        ):

            self._filter()

    # =========================================================
    # FILTRO
    # =========================================================

    def _filter(
        self
    ):

        query = (
            self.search.text()
            .strip()
            .lower()
        )

        animal = (
            self.animal_filter
            .currentText()
            .lower()
        )

        risk = (
            self.risk_filter
            .currentText()
            .lower()
        )

        visible = 0

        for row, item in enumerate(
            self.data
        ):

            haystack = " ".join(
                str(value)
                for value in item.values()
            ).lower()

            matches_query = (
                not query
                or query in haystack
            )

            detalhes = str(
                item.get(
                    "animal_detalhes",
                    ""
                )
            ).lower()

            matches_animal = (
                animal.startswith("todos")
                or (
                    "gato" in detalhes
                    and animal.startswith("gatos")
                )
                or (
                    "cao" in detalhes
                    and animal.startswith("caes")
                )
                or (
                    "filhote" in detalhes
                    and animal.startswith("filhotes")
                )
            )

            score = item.get(
                "score_risco_ia",
                0
            )

            matches_risk = (
                risk.startswith("aptidao")
                or (
                    "alta" in risk
                    and score >= 80
                )
                or (
                    "media" in risk
                    and 50 <= score < 80
                )
                or (
                    "risco" in risk
                    and score < 50
                )
            )

            hidden = not (
                matches_query
                and matches_animal
                and matches_risk
            )

            self.table.setRowHidden(
                row,
                hidden
            )

            visible += not hidden

        self.summary.setText(
            f"Mostrando 1-{visible} "
            f"de {len(self.data)} "
            f"formularios recebidos"
        )

    # =========================================================
    # DATA
    # =========================================================

    @staticmethod
    def _date_label(
        value
    ):

        return str(
            value or "Data nao informada"
        )[:16].replace(
            "T",
            " "
        )