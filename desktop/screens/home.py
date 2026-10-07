import re
import unicodedata
from urllib.parse import urlencode

from components.home_dialogs import (
    show_edit_record_dialog,
    show_schedule_interview_dialog,
    show_view_record_dialog,
)
from datetime import datetime, timedelta

from PySide6.QtCore import Qt
from PySide6.QtCore import QUrl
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
from services.interessados_service import listar_interessados


class DashboardHome(QWidget):
    def __init__(self):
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

        self.load_data()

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
                sum(self._get_ia_classification(
                    i.get("nivel_risco_ia_score", 50)) == "Aprovado" for i in self.data),
                "meta 12",
                "✓",
                "#89F5E7",
                "#00665C",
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

    def load_data(self):
        try:
            # Puxa os dados centralizados do mock/supabase
            self.data = listar_interessados() or []
        except Exception:
            self.data = []

        self._render_kpis()
        self._render_cards()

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
                border: 1px solid #E2E8F0;
                border-radius: 12px;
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
            color: #174EA6;
            background: #DCE8FF;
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
            "color: #111827; font-size: 16px; font-weight: 800; border: none;")

        lbl_email = QLabel(str(item.get("email", "E-mail não informado")))
        lbl_email.setStyleSheet(
            "color: #6B7280; font-size: 12px; border: none;")

        nome_box.addWidget(lbl_nome)
        nome_box.addWidget(lbl_email)

        header.addWidget(avatar)
        header.addLayout(nome_box)
        header.addStretch()

        card_layout.addLayout(header)

        # ---------------------------------------------
        # 2. Risk Badge (IA)
        # ---------------------------------------------
        score = item.get("nivel_risco_ia_score", 50)

        if score <= 30:
            bg_color = "#FECACA"
            text_color = "#B91C1C"
            bar_color = "#EF4444"
            status_text = "🐾 ALTO RISCO"
        elif score <= 70:
            bg_color = "#FDE68A"
            text_color = "#B45309"
            bar_color = "#F59E0B"
            status_text = "🐾 MÉDIO"
        else:
            bg_color = "#A7F3D0"
            text_color = "#047857"
            bar_color = "#10B981"
            status_text = "🐾 COMPATÍVEL"

        risk_box = QFrame()
        risk_box.setStyleSheet(
            f"background: {bg_color}; border-radius: 8px; border: none;")
        risk_layout = QVBoxLayout(risk_box)
        risk_layout.setContentsMargins(12, 10, 12, 10)

        risk_text_row = QHBoxLayout()
        lbl_status = QLabel(status_text)
        lbl_status.setStyleSheet(
            f"color: {text_color}; font-weight: bold; font-size: 12px; border: none;")

        lbl_score = QLabel(f"{score}/100")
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
            "color: #374151; font-size: 12px; border: none;")
        card_layout.addWidget(lbl_animal_title)

        animal_row = QHBoxLayout()
        animal_avatar = QLabel("🐶" if score > 50 else "🐱")
        animal_avatar.setStyleSheet(
            "font-size: 24px; background: transparent; border: none;")

        animal_info = QVBoxLayout()
        animal_info.setSpacing(0)
        lbl_pet_name = QLabel(
            str(item.get("animal_interesse", "Não informado")))
        lbl_pet_name.setStyleSheet(
            "color: #111827; font-weight: bold; font-size: 13px; border: none;")
        lbl_pet_detalhe = QLabel(str(item.get("animal_detalhes", "-")))
        lbl_pet_detalhe.setStyleSheet(
            "color: #6B7280; font-size: 11px; border: none;")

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
            "color: #6B7280; font-size: 12px; border: none;")

        status_triagem = str(
            item.get("status_triagem", "pendente")).replace("_", " ").title()
        lbl_triagem_badge = QLabel(status_triagem)
        # Componente QLabel nativo garantindo que o CSS aplique margens e bordas perfeitamente
        lbl_triagem_badge.setStyleSheet(
            """
            background: #DBEAFE; 
            color: #1D4ED8; 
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
            "color: #6B7280; font-size: 11px; border: none;")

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
            ("👁️", "#F3F4F6", "#374151", lambda checked=False, tgt=item: show_view_record_dialog(self, tgt)),
            ("💬", "#DCFCE7", "#15803D", lambda checked=False, tgt=item: self._send_message(tgt)),
            ("✏️", "#FEF3C7", "#D97706", lambda checked=False, tgt=item: self._edit_record(tgt)),
            ("📅", "#FEE2E2", "#DC2626", lambda checked=False, tgt=item: show_schedule_interview_dialog(self, tgt, self.load_data)),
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
        phone = item.get("telefone") or item.get("telefone_whatsapp")
        if not phone and isinstance(item.get("respostas_formulario"), dict):
            for key, value in item["respostas_formulario"].items():
                normalized_key = unicodedata.normalize("NFKD", str(key))
                normalized_key = "".join(
                    char for char in normalized_key
                    if not unicodedata.combining(char)
                ).casefold()
                normalized_key = re.sub(r"[^a-z0-9]", "", normalized_key)
                if (
                    normalized_key in {"telefone", "whatsapp", "telefonewhatsapp"}
                    or (
                        "contato" in normalized_key
                        and ("telefone" in normalized_key or "whatsapp" in normalized_key)
                    )
                ):
                    phone = value[0] if isinstance(value, (list, tuple)) and value else value
                    if phone:
                        break

        digits = re.sub(r"\D", "", str(phone or ""))
        if digits.startswith("00"):
            digits = digits[2:]
        if len(digits) in {10, 11}:
            digits = f"55{digits}"
        elif not (
            digits.startswith("55")
            and len(digits) in {12, 13}
        ):
            raise ValueError(
                "O cadastro não contém um telefone/WhatsApp válido. "
                "Edite a ficha e informe o número com DDD."
            )
        return "https://web.whatsapp.com/send?" + urlencode({"phone": digits})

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
        if score_value <= 30:
            return "Recusado"
        elif score_value <= 70:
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
            score = item.get("nivel_risco_ia_score", 50)

            if self.selected_risk == "todos":
                risk_match = True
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
        try:
            return datetime.fromisoformat(str(value))
        except ValueError:
            return datetime.min


HomePage = DashboardHome
