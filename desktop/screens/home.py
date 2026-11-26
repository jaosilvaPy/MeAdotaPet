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
    PAGE_SIZE = 12  # 12 cards por página (4 linhas de 3 cards)

    def __init__(self, auto_load: bool = True):
        super().__init__()

        self.data = []
        self.cards_refs = []  # Para guardar as referências dos cards da página atual
        self.current_page = 1
        self.total_pages = 1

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
            widget = item.widget() if item else None
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()

        agora = datetime.now(timezone.utc)
        sete_dias_atras = agora - timedelta(days=7)
        catorze_dias_atras = agora - timedelta(days=14)
        inicio_hoje = agora.replace(hour=0, minute=0, second=0, microsecond=0)
        inicio_mes = agora.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        # 1. Novos cadastros (últimos 7 dias) e comparativo com os 7 dias anteriores
        novos_7_dias = sum(
            1
            for i in self.data
            if self._parse_date(i.get("created_at")) >= sete_dias_atras
        )
        novos_semana_anterior = sum(
            1
            for i in self.data
            if catorze_dias_atras <= self._parse_date(i.get("created_at")) < sete_dias_atras
        )
        if novos_semana_anterior > 0:
            diff = novos_7_dias - novos_semana_anterior
            perc = int((diff / novos_semana_anterior) * 100)
            badge_novos = f"+{perc}%" if perc > 0 else f"{perc}%"
        else:
            badge_novos = "Últimos 7 dias"

        # 2. Em análise de IA (status_triagem == 'iniciada')
        em_analise_ia = sum(
            1
            for i in self.data
            if str(i.get("status_triagem") or "").strip().lower() == "iniciada"
        )

        # 3. Aguardando entrevista (status_triagem == 'completa') e quantos entraram hoje
        aguardando_entrevista = sum(
            1
            for i in self.data
            if str(i.get("status_triagem") or "").strip().lower() == "completa"
        )
        entrevistas_hoje = sum(
            1
            for i in self.data
            if str(i.get("status_triagem") or "").strip().lower() == "completa"
            and self._parse_date(i.get("created_at")) >= inicio_hoje
        )
        badge_entrevistas = f"{entrevistas_hoje} hoje" if entrevistas_hoje > 0 else "Triagem concluída"

        # 4. Aprovações no mês vigente (decisão humana status == 'aprovado' filtrada pelo mês corrente)
        nomes_meses = [
            "", "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
            "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"
        ]
        nome_mes = nomes_meses[agora.month]
        aprovacoes_mes = sum(
            1
            for i in self.data
            if str(i.get("status") or "").strip().lower() == "aprovado"
            and self._parse_date(i.get("created_at")) >= inicio_mes
        )

        cards = [
            (
                "Novos cadastros (7 dias)",
                novos_7_dias,
                badge_novos,
                "♙",
                "#E3EFEA",
                "#2F5D50",
            ),
            (
                "Em análise de IA",
                em_analise_ia,
                "Tempo real",
                "✧",
                "#E3EFEA",
                "#2F5D50",
            ),
            (
                "Aguardando entrevista",
                aguardando_entrevista,
                badge_entrevistas,
                "▣",
                "#E3EFEA",
                "#2F5D50",
            ),
            (
                "Aprovações no mês",
                aprovacoes_mes,
                nome_mes,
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
            ("sem_ia", "⚪ Sem IA"),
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
        self.search.textChanged.connect(self._on_search_changed)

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

        footer_bar = QHBoxLayout()
        footer_bar.setContentsMargins(4, 2, 4, 0)
        footer_bar.setSpacing(10)

        self.pagination = QLabel("Mostrando 0 de 0 adotantes")
        self.pagination.setObjectName("pagination")
        footer_bar.addWidget(self.pagination)

        footer_bar.addStretch()

        btn_style = """
            QPushButton {
                background: #FFFFFF;
                color: #2F5D50;
                border: 1px solid #D5DDD8;
                border-radius: 8px;
                padding: 5px 12px;
                font-size: 12px;
                font-weight: 700;
            }
            QPushButton:hover:enabled {
                background: #E3EFEA;
                border-color: #2F5D50;
            }
            QPushButton:disabled {
                background: #F4F2EC;
                color: #9CA6A0;
                border-color: #E6E2D8;
            }
        """

        self.prev_page_btn = QPushButton("← Anterior")
        self.prev_page_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.prev_page_btn.setStyleSheet(btn_style)
        self.prev_page_btn.clicked.connect(self._prev_page)

        self.page_info_label = QLabel("Página 1 de 1")
        self.page_info_label.setStyleSheet(
            "color: #4A5750; font-size: 12px; font-weight: 700; padding: 0 4px;"
        )

        self.next_page_btn = QPushButton("Próxima →")
        self.next_page_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.next_page_btn.setStyleSheet(btn_style)
        self.next_page_btn.clicked.connect(self._next_page)

        footer_bar.addWidget(self.prev_page_btn)
        footer_bar.addWidget(self.page_info_label)
        footer_bar.addWidget(self.next_page_btn)

        self.layout.addLayout(footer_bar)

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
            score = 0
            bg_color = "#F3F4F6"
            text_color = "#4B5563"
            bar_color = "#9CA3AF"
            status_text = "⚪ SEM IA"
            score_text = "Sem avaliação"
        else:
            try:
                score = int(raw_score)
                has_score = True
            except (ValueError, TypeError):
                has_score = False
                score = 0

            if not has_score:
                bg_color = "#F3F4F6"
                text_color = "#4B5563"
                bar_color = "#9CA3AF"
                status_text = "⚪ SEM IA"
                score_text = "Sem avaliação"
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
            if icon == "👁️":
                btn.setToolTip("Ver parecer de triagem da IA")
            elif icon == "💬":
                btn.setToolTip("Abrir conversa no WhatsApp Web")
            elif icon == "✏️":
                btn.setToolTip("Editar ficha do adotante")
            elif icon == "📅":
                btn.setToolTip("Agendar entrevista de adoção")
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

    def _clear_cards_grid(self):
        for i in reversed(range(self.cards_layout.count())):
            item_layout = self.cards_layout.takeAt(i)
            widget = item_layout.widget() if item_layout else None
            if widget is not None:
                widget.hide()
                widget.setParent(None)
                widget.deleteLater()
        self.cards_refs = []

    def _filter(self):
        query = self.search.text().strip().lower()
        filtrados = []

        for item in self.data:
            raw_score = item.get("nivel_risco_ia_score")
            try:
                score = int(raw_score) if raw_score is not None else None
            except (ValueError, TypeError):
                score = None

            if self.selected_risk == "todos":
                risk_match = True
            elif self.selected_risk == "sem_ia":
                risk_match = score is None
            elif score is None:
                risk_match = False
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

            if risk_match and text_match:
                filtrados.append(item)

        total_filtrados = len(filtrados)
        self.total_pages = max(1, (total_filtrados + self.PAGE_SIZE - 1) // self.PAGE_SIZE)
        self.current_page = max(1, min(self.current_page, self.total_pages))

        inicio = (self.current_page - 1) * self.PAGE_SIZE
        fim = min(inicio + self.PAGE_SIZE, total_filtrados)
        pagina_itens = filtrados[inicio:fim]

        self._clear_cards_grid()

        row, col = 0, 0
        for item in pagina_itens:
            card_widget = self._create_card(item)
            self.cards_refs.append((item, card_widget))
            self.cards_layout.addWidget(card_widget, row, col)
            col += 1
            if col > 2:
                col = 0
                row += 1

        if total_filtrados == 0:
            self.pagination.setText(f"Mostrando 0 de {len(self.data)} adotantes")
        else:
            self.pagination.setText(
                f"Mostrando {inicio + 1}–{fim} de {total_filtrados} adotantes"
                + (f" (total: {len(self.data)})" if total_filtrados != len(self.data) else "")
            )

        self.page_info_label.setText(f"Página {self.current_page} de {self.total_pages}")
        self.prev_page_btn.setEnabled(self.current_page > 1)
        self.next_page_btn.setEnabled(self.current_page < self.total_pages)

    def _on_search_changed(self):
        self.current_page = 1
        self._filter()

    def _prev_page(self):
        if self.current_page > 1:
            self.current_page -= 1
            self._filter()
            self.scroll_area.verticalScrollBar().setValue(0)

    def _next_page(self):
        if self.current_page < self.total_pages:
            self.current_page += 1
            self._filter()
            self.scroll_area.verticalScrollBar().setValue(0)

    def _set_risk(self, value):
        for key, button in self.risk_buttons.items():
            button.setChecked(key == value)

        self.selected_risk = value
        self.current_page = 1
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
