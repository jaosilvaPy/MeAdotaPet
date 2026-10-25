from components.home_dialogs import (
    show_edit_record_dialog,
    show_schedule_interview_dialog,
    show_view_record_dialog,
)
from datetime import datetime, timedelta, timezone
import logging

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
    QScrollArea,
    QFrame,
)
from services.interessados_service import (
    listar_interessados,
    resolver_dados_animal,
)
from services.whatsapp import build_whatsapp_url


class DashboardHome(QWidget):
    def __init__(self, auto_load: bool = True):
        super().__init__()

        self.data = []
        self.cards_refs = []  # Para guardar as referências dos cards para o filtro

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(18, 18, 18, 18)
        self.layout.setSpacing(14)

        self._build_heading()
        self._build_kpis()
        self._build_filters()

        # Mudança principal: Substituímos a tabela pelos Cards
        self._build_cards_area()

        if auto_load:
            self.load_data()
        else:
            self._render_kpis()

    # =========================================================
    # CABEÇALHO (MANTIDO INTACTO)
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
    # INDICADORES (MANTIDO INTACTO)
    # =========================================================

    def _build_kpis(self):
        self.kpis = QGridLayout()
        self.kpis.setHorizontalSpacing(12)
        self.layout.addLayout(self.kpis)

    def _render_kpis(self):
        while self.kpis.count():
            item = self.kpis.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        week_ago = datetime.now(timezone.utc) - timedelta(days=7)

        cards = [
            (
                "Novos cadastros (7 dias)",
                sum(
                    self._parse_date(i.get("created_at")) >= week_ago
                    for i in self.data
                ),
                "+14%",
                "♙",
                "#E3EFEA",
                "#2F5D50",
            ),
            (
                "Em analise de IA",
                sum(
                    i.get("status_triagem") == "iniciada"
                    for i in self.data
                ),
                "Tempo real",
                "✧",
                "#E3EFEA",
                "#2F5D50",
            ),
            (
                "Aguardando entrevista",
                sum(
                    i.get("status_triagem") == "completa"
                    for i in self.data
                ),
                "3 hoje",
                "▣",
                "#E3EFEA",
                "#2F5D50",
            ),
            (
                "Aprovacoes no mes",
                sum(
                    self._get_ia_classification(
                        i.get("nivel_risco_ia_score")
                    ) == "Aprovado"
                    for i in self.data
                ),
                None,
                "✓",
                "#F6E5DF",
                "#8C3F27",
            ),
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

            if badge:
                chip = QLabel(badge)
                chip.setObjectName("homeKpiChip")
                top.addWidget(chip)

            card_layout.addLayout(top)

            value_label = QLabel(str(value))
            value_label.setObjectName("value")
            value_label.setStyleSheet(
                f"color: {color}; "
                "font-size: 24px; "
                "font-weight: 800;"
            )

            card_layout.addWidget(value_label)
            self.kpis.addWidget(card, 0, column)

    # =========================================================
    # FILTROS (MANTIDO INTACTO)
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
        self.search.setPlaceholderText("Buscar por Nome, E-mail ou Pet...")
        self.search.setFixedWidth(280)
        self.search.textChanged.connect(self._filter)

        risk_row.addWidget(self.search)
        outer.addLayout(risk_row)

        self.layout.addWidget(filters)

        self.selected_risk = "todos"
        self.risk_buttons["todos"].setChecked(True)

    # =========================================================
    # ÁREA DE CARDS (SUBSTITUI A TABELA)
    # =========================================================

    def _build_cards_area(self):
        # Área rolável para conter o Grid
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setStyleSheet("background: transparent;")

        self.cards_container = QWidget()
        self.cards_container.setStyleSheet("background: transparent;")

        # Grid Layout (3 colunas dinâmicas)
        self.cards_layout = QGridLayout(self.cards_container)
        self.cards_layout.setSpacing(16)
        self.cards_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        self.scroll_area.setWidget(self.cards_container)
        self.layout.addWidget(self.scroll_area, 1)

        self.pagination = QLabel("Mostrando 0 de 0 adotantes")
        self.pagination.setObjectName("pagination")

        self.layout.addWidget(
            self.pagination,
            alignment=Qt.AlignmentFlag.AlignRight,
        )

    # =========================================================
    # CARREGAMENTO DOS DADOS (AGORA PUXA DO BANCO/SERVIÇO)
    # =========================================================

    def load_data(self, dados_iniciais=None):
        if isinstance(dados_iniciais, list):
            self.data = dados_iniciais
        else:
            try:
                # Puxa os dados centralizados do mock/supabase
                self.data = listar_interessados() or []
            except Exception as error:
                logging.error("Erro ao listar interessados na Home: %s", error)
                self.data = []

        try:
            self._render_kpis()
        except Exception as error:
            logging.error("Erro ao renderizar KPIs da Home: %s", error)

        try:
            self._render_cards()
        except Exception as error:
            logging.error("Erro ao renderizar cards da Home: %s", error)

    # =========================================================
    # RENDERIZAÇÃO DOS CARDS
    # =========================================================

    def _render_cards(self):
        # Limpar cards existentes
        for i in reversed(range(self.cards_layout.count())):
            widget = self.cards_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)

        self.cards_refs = []

        # Apenas cria os cards e guarda as referências
        for item in self.data:
            card_widget = self._create_card(item)
            self.cards_refs.append((item, card_widget))

        # O _filter agora faz o trabalho inteligente de posicionar na grade!
        self._filter()

    def _create_card(self, item):
        card = QFrame()
        card.setStyleSheet(
            """
            QFrame {
                background: #FFFFFF;
                border: 1px solid #E6E2D8;
                border-radius: 14px;
            }
            """
        )
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 16, 16, 16)
        card_layout.setSpacing(14)

        # ---------------------------------------------
        # 1. Header: Avatar + Nome + E-mail
        # ---------------------------------------------
        header = QHBoxLayout()
        header.setSpacing(12)

        nome = str(item.get("nome", "Adotante"))
        avatar = QLabel(nome[:1].upper())
        avatar.setFixedSize(40, 40)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setStyleSheet(
            """
            color: #2F5D50;
            background: #E3EFEA;
            border-radius: 20px;
            font-size: 18px;
            font-weight: bold;
            border: none;
            """
        )

        nome_box = QVBoxLayout()
        nome_box.setSpacing(0)
        lbl_nome = QLabel(nome)
        lbl_nome.setStyleSheet(
            "color: #1F2924; font-size: 16px; font-weight: 800; border: none;")

        lbl_email = QLabel(str(item.get("email", "E-mail não informado")))
        lbl_email.setStyleSheet(
            "color: #6E7B73; font-size: 12px; border: none;")

        nome_box.addWidget(lbl_nome)
        nome_box.addWidget(lbl_email)

        header.addWidget(avatar)
        header.addLayout(nome_box)
        header.addStretch()

        card_layout.addLayout(header)

        # ---------------------------------------------
        # 2. Risk Badge (IA)
        # ---------------------------------------------
        raw_score = item.get("nivel_risco_ia_score")
        if raw_score is None:
            has_score = False
            score = 50
            bg_color = "#E0E7FF"
            text_color = "#3730A3"
            bar_color = "#6366F1"
            status_text = "🐾 EM ANÁLISE"
            score_text = "Pendente"
        else:
            try:
                score = int(raw_score)
                has_score = True
            except (ValueError, TypeError):
                has_score = False
                score = 50

            if not has_score:
                bg_color = "#E0E7FF"
                text_color = "#3730A3"
                bar_color = "#6366F1"
                status_text = "🐾 EM ANÁLISE"
                score_text = "Pendente"
            elif score <= 30:
                bg_color = "#FECACA"
                text_color = "#B91C1C"
                bar_color = "#EF4444"
                status_text = "🐾 ALTO RISCO"
                score_text = f"{score}/100"
            elif score <= 70:
                bg_color = "#FDE68A"
                text_color = "#B45309"
                bar_color = "#F59E0B"
                status_text = "🐾 MÉDIO"
                score_text = f"{score}/100"
            else:
                bg_color = "#A7F3D0"
                text_color = "#047857"
                bar_color = "#10B981"
                status_text = "🐾 COMPATÍVEL"
                score_text = f"{score}/100"

        risk_box = QFrame()
        risk_box.setStyleSheet(
            f"background: {bg_color}; border-radius: 8px; border: none;")
        risk_layout = QVBoxLayout(risk_box)
        risk_layout.setContentsMargins(12, 10, 12, 10)

        risk_text_row = QHBoxLayout()
        lbl_status = QLabel(status_text)
        lbl_status.setStyleSheet(
            f"color: {text_color}; font-weight: bold; font-size: 12px; border: none;")

        lbl_score = QLabel(score_text)
        lbl_score.setStyleSheet(
            f"color: {text_color}; font-weight: bold; font-size: 14px; border: none;")

        risk_text_row.addWidget(lbl_status)
        risk_text_row.addStretch()
        risk_text_row.addWidget(lbl_score)

        progress_bg = QFrame()
        progress_bg.setFixedHeight(6)
        progress_bg.setStyleSheet(
            "background: rgba(255,255,255,0.5); border-radius: 3px; border: none;")

        progress_bar = QFrame(progress_bg)
        width_percent = max(5, int((score / 100.0) * 250))
        progress_bar.setFixedSize(width_percent, 6)
        progress_bar.setStyleSheet(
            f"background: {bar_color}; border-radius: 3px; border: none;")

        risk_layout.addLayout(risk_text_row)
        risk_layout.addWidget(progress_bg)

        card_layout.addWidget(risk_box)

        # ---------------------------------------------
        # 3. Animal de Interesse
        # ---------------------------------------------
        lbl_animal_title = QLabel("Animal de Interesse:")
        lbl_animal_title.setStyleSheet(
            "color: #4A5750; font-size: 12px; border: none;")
        card_layout.addWidget(lbl_animal_title)

        pet_nome, pet_detalhe, pet_emoji = resolver_dados_animal(item)

        animal_row = QHBoxLayout()
        animal_avatar = QLabel(pet_emoji)
        animal_avatar.setStyleSheet(
            "font-size: 24px; background: transparent; border: none;")

        animal_info = QVBoxLayout()
        animal_info.setSpacing(0)
        lbl_pet_name = QLabel(pet_nome)
        lbl_pet_name.setStyleSheet(
            "color: #1F2924; font-weight: bold; font-size: 13px; border: none;")
        lbl_pet_detalhe = QLabel(pet_detalhe)
        lbl_pet_detalhe.setStyleSheet(
            "color: #6E7B73; font-size: 11px; border: none;")

        animal_info.addWidget(lbl_pet_name)
        animal_info.addWidget(lbl_pet_detalhe)

        animal_row.addWidget(animal_avatar)
        animal_row.addLayout(animal_info)
        animal_row.addStretch()

        card_layout.addLayout(animal_row)

        # ---------------------------------------------
        # 4. Status Triagem (Corrigido e Destacado)
        # ---------------------------------------------
        meta_row = QHBoxLayout()

        meta_box = QVBoxLayout()
        meta_box.setSpacing(8)

        # Linha interna pro Badge da Triagem
        triagem_row = QHBoxLayout()
        triagem_row.setSpacing(8)
        triagem_row.setAlignment(Qt.AlignmentFlag.AlignLeft)

        lbl_triagem_title = QLabel("Status Triagem:")
        lbl_triagem_title.setStyleSheet(
            "color: #6E7B73; font-size: 12px; border: none;")

        status_triagem = str(
            item.get("status_triagem", "pendente")).replace("_", " ").title()
        lbl_triagem_badge = QLabel(status_triagem)
        # Componente QLabel nativo garantindo que o CSS aplique margens e bordas perfeitamente
        lbl_triagem_badge.setStyleSheet(
            """
            background: #E3EFEA;
            color: #2F5D50;
            font-weight: 900; 
            font-size: 12px; 
            padding: 4px 10px; 
            border-radius: 6px; 
            border: none;
            """
        )

        triagem_row.addWidget(lbl_triagem_title)
        triagem_row.addWidget(lbl_triagem_badge)
        triagem_row.addStretch()

        lbl_protocolo = QLabel(
            f"Protocolo: #{item.get('protocolo', '000000')}")
        lbl_protocolo.setStyleSheet(
            "color: #6E7B73; font-size: 11px; border: none;")

        meta_box.addLayout(triagem_row)
        meta_box.addWidget(lbl_protocolo)

        meta_row.addLayout(meta_box)
        meta_row.addStretch()
        card_layout.addLayout(meta_row)

        # ---------------------------------------------
        # 5. Botões de Ação (Ajuste de Padding)
        # ---------------------------------------------
        # ---------------------------------------------
        # 5. Botões de Ação
        # ---------------------------------------------
        footer = QHBoxLayout()
        footer.setSpacing(8)

        acoes = [
            ("👁️", "#E3EFEA", "#2F5D50", lambda checked=False,
             tgt=item: show_view_record_dialog(self, tgt)),
            ("💬", "#E3EFEA", "#2F5D50", lambda checked=False,
             tgt=item: self._send_message(tgt)),
            ("✏️", "#F6E5DF", "#8C3F27", lambda checked=False,
             tgt=item: self._edit_record(tgt)),
            ("📅", "#FBECE9", "#B83B2B", lambda checked=False,
             tgt=item: show_schedule_interview_dialog(self, tgt, self.load_data)),
        ]

        for icon, bg, color, callback in acoes:
            btn = QPushButton(icon)
            btn.setFixedSize(40, 40)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            if icon == "💬":
                btn.setToolTip("Abrir conversa no WhatsApp Web")
            elif icon == "✏️":
                btn.setToolTip("Editar ficha do adotante")
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: {bg}; 
                    color: {color}; 
                    border-radius: 8px; 
                    border: none; 
                    font-size: 18px; 
                    padding: 0px;
                }}
            """)
            btn.clicked.connect(callback)
            footer.addWidget(btn)

        footer.addStretch()
        card_layout.addLayout(footer)

        return card

    # =========================================================
    # AÇÕES
    # =========================================================

    def _view_record(self, item):
        show_view_record_dialog(self, item)

    @staticmethod
    def _send_message(item):
        try:
            url = DashboardHome._whatsapp_url(item)
        except ValueError as error:
            QMessageBox.warning(None, "WhatsApp indisponível", str(error))
            return

        if not QDesktopServices.openUrl(QUrl(url)):
            QMessageBox.warning(
                None,
                "Não foi possível abrir o WhatsApp",
                "Verifique se há um navegador configurado para abrir links.",
            )

    @staticmethod
    def _whatsapp_url(item):
        return build_whatsapp_url(item)

    def _edit_record(self, item):
        show_edit_record_dialog(self, item, self.load_data)

    def _schedule_interview(self, item):
        show_schedule_interview_dialog(
            self, item, on_success_callback=self.load_data)

    # =========================================================
    # AUXILIARES E FILTROS
    # =========================================================

    @staticmethod
    def _get_ia_classification(score_value):
        if score_value is None:
            return "Em análise"
        try:
            score = int(score_value)
        except (ValueError, TypeError):
            return "Em análise"
        if score <= 30:
            return "Recusado"
        elif score <= 70:
            return "Em análise"
        else:
            return "Aprovado"

    def _filter(self):
        query = self.search.text().strip().lower()
        visible = 0

        # Passo 1: Remover todos os cards da grade (limpa os buracos)
        for item, card_widget in self.cards_refs:
            self.cards_layout.removeWidget(card_widget)
            card_widget.hide()

        row, col = 0, 0

        # Passo 2: Adicionar na grade apenas os cards que passam no filtro, um ao lado do outro
        for item, card_widget in self.cards_refs:
            raw_score = item.get("nivel_risco_ia_score")
            try:
                score = int(raw_score) if raw_score is not None else None
            except (ValueError, TypeError):
                score = None

            if self.selected_risk == "todos":
                risk_match = True
            elif score is None:
                risk_match = (self.selected_risk == "medio")
            elif self.selected_risk == "baixo":
                risk_match = score > 70
            elif self.selected_risk == "medio":
                risk_match = 30 < score <= 70
            elif self.selected_risk == "alto":
                risk_match = score <= 30
            else:
                risk_match = True

            text_match = (
                not query
                or query in " ".join(str(value) for value in item.values()).lower()
            )

            show = risk_match and text_match

            # Reflow: Se deve mostrar, recoloca na posição correta e incrementa colunas/linhas
            if show:
                self.cards_layout.addWidget(card_widget, row, col)
                card_widget.show()
                visible += 1
                col += 1

                # Quebra de linha da grade (limite de 3 colunas)
                if col > 2:
                    col = 0
                    row += 1

        self.pagination.setText(
            f"Mostrando {visible} de {len(self.data)} adotantes")

    def _set_risk(self, value):
        for key, button in self.risk_buttons.items():
            button.setChecked(key == value)

        self.selected_risk = value
        self._filter()

    @staticmethod
    def _parse_date(value):
        if not value:
            return datetime.min.replace(tzinfo=timezone.utc)
        try:
            clean_value = str(value).replace("Z", "+00:00")
            dt = datetime.fromisoformat(clean_value)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            else:
                dt = dt.astimezone(timezone.utc)
            return dt
        except (ValueError, TypeError):
            return datetime.min.replace(tzinfo=timezone.utc)


HomePage = DashboardHome
