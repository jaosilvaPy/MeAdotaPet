from datetime import datetime, timedelta
import json

from PySide6.QtCore import Qt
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
    QDialog,
    QTextBrowser
)
try:
    from services.interessados_service import listar_interessados, atualizar_status_triagem
except ImportError:
    def listar_interessados(): return []
    def atualizar_status_triagem(id, status): pass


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
        footer = QHBoxLayout()
        footer.setSpacing(8)

        acoes = [
            ("👁️", "#F3F4F6", "#374151", lambda checked=False,
             tgt=item: self._view_record(tgt)),
            ("✉️", "#DBEAFE", "#1D4ED8", lambda checked=False,
             tgt=item: self._send_message(tgt)),
            ("✏️", "#FEF3C7", "#D97706", lambda checked=False,
             tgt=item: self._edit_record(tgt)),
            ("📅", "#FEE2E2", "#DC2626", lambda checked=False,
             tgt=item: self._schedule_interview(tgt)),
        ]

        for icon, bg, color, callback in acoes:
            btn = QPushButton(icon)
            # Aumentado para 40x40
            btn.setFixedSize(40, 40)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            # Adicionado padding: 0px para o Windows não achatar o emoji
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
        # A janela da IA que combinamos
        janela = QDialog(self)
        janela.setWindowTitle(
            f"Análise de Risco IA - {item.get('nome', 'Adotante')}")
        janela.resize(900, 720)
        janela.setModal(True)
        janela.setStyleSheet("QDialog { background: #F5F7FA; }")

        layout = QVBoxLayout(janela)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        navegador = QTextBrowser()
        navegador.setOpenExternalLinks(True)
        navegador.setStyleSheet(
            """
            QTextBrowser {
                background: #FFFFFF;
                border: 1px solid #E5E9F0;
                border-radius: 10px;
                padding: 24px;
                color: #172033;
            }
            """
        )

        score = item.get("nivel_risco_ia_score", 50)
        nivel = item.get("nivel_risco_ia", "Médio")

        analise_ia = item.get("analise_ia_detalhada", {
            "resumo": "Análise pendente. A Inteligência Artificial ainda não gerou o parecer para as respostas deste formulário.",
            "pontos_positivos": ["Aguardando processamento da IA..."],
            "pontos_negativos": ["Aguardando processamento da IA..."]
        })

        if score <= 30:
            cor_score = "#BA1A1A"
        elif score <= 70:
            cor_score = "#8A5A00"
        else:
            cor_score = "#00665C"

        html = []
        html.append(
            """
            <style>
                body { font-family: 'Segoe UI', Arial, sans-serif; }
                .titulo { color: #1E5AA0; font-size: 22px; font-weight: bold; margin-bottom: 5px; }
                .subtitulo { color: #64748B; font-size: 14px; margin-bottom: 20px; }
                .card-score { background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 8px; padding: 16px; margin-bottom: 20px; text-align: center;}
                .score-text { font-size: 28px; font-weight: 900; }
                .secao-titulo { color: #172033; font-size: 16px; font-weight: bold; margin-top: 25px; margin-bottom: 10px; border-bottom: 1px solid #E5E9F0; padding-bottom: 5px;}
                .texto-resumo { color: #475569; font-size: 14px; line-height: 1.6; }
                ul { margin-top: 5px; padding-left: 20px; }
                li { margin-bottom: 8px; font-size: 14px; line-height: 1.5; }
                .positivo li { color: #00665C; }
                .negativo li { color: #BA1A1A; }
            </style>
            """
        )

        html.append(
            f"<div class='titulo'>Parecer da IA: {item.get('nome', 'Não informado')}</div>")
        html.append(
            f"<div class='subtitulo'><b>Animal de interesse:</b> {item.get('animal_interesse', 'Não informado')} &nbsp;|&nbsp; <b>Detalhes:</b> {item.get('animal_detalhes', 'Não informado')}</div>")

        html.append(
            f"<div class='card-score'>"
            f"  <div style='color: #64748B; font-size: 13px; font-weight: bold; text-transform: uppercase;'>Nível de Risco Identificado</div>"
            f"  <div class='score-text' style='color: {cor_score};'>{score}/100 - Risco {nivel}</div>"
            f"</div>"
        )

        html.append("<div class='secao-titulo'>📋 Resumo da Avaliação</div>")
        html.append(
            f"<div class='texto-resumo'>{analise_ia.get('resumo', '')}</div>")

        html.append(
            "<div class='secao-titulo' style='color: #00665C;'>✔️ Pontos Positivos (Prós)</div>")
        html.append("<ul class='positivo'>")
        for ponto in analise_ia.get("pontos_positivos", []):
            html.append(f"<li>{ponto}</li>")
        html.append("</ul>")

        html.append(
            "<div class='secao-titulo' style='color: #BA1A1A;'>⚠️ Pontos de Atenção (Riscos)</div>")
        html.append("<ul class='negativo'>")
        for ponto in analise_ia.get("pontos_negativos", []):
            html.append(f"<li>{ponto}</li>")
        html.append("</ul>")

        navegador.setHtml("".join(html))
        layout.addWidget(navegador, 1)

        botoes = QHBoxLayout()
        botoes.addStretch()

        fechar = QPushButton("Fechar Análise")
        fechar.setObjectName("secondaryButton")
        fechar.setMinimumHeight(44)
        fechar.setMinimumWidth(120)
        fechar.setCursor(Qt.CursorShape.PointingHandCursor)
        fechar.clicked.connect(janela.accept)

        botoes.addWidget(fechar)
        layout.addLayout(botoes)

        janela.exec()

    @staticmethod
    def _send_message(item):
        QMessageBox.information(None, "Enviar mensagem",
                                f"Mensagem preparada para {item.get('email')}.")

    @staticmethod
    def _edit_record(item):
        QMessageBox.information(
            None, "Editar ficha", f"Ficha de {item.get('nome')} pronta para edicao.")

    # =========================================================
    # AGENDAR ENTREVISTA (CALENDÁRIO)
    # =========================================================

    # =========================================================
    # AGENDAR ENTREVISTA (CALENDÁRIO)
    # =========================================================

# =========================================================
    # AGENDAR ENTREVISTA (CALENDÁRIO)
    # =========================================================

# =========================================================
    # AGENDAR ENTREVISTA (CALENDÁRIO)
    # =========================================================

    def _schedule_interview(self, item):
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QCalendarWidget, QTimeEdit, QMessageBox
        from PySide6.QtCore import Qt, QDate, QTime
        from PySide6.QtGui import QTextCharFormat, QColor, QFont

        dialog = QDialog(self)
        dialog.setWindowTitle(
            f"Agendar Entrevista - {item.get('nome', 'Adotante')}")
        dialog.resize(460, 500)
        dialog.setModal(True)
        dialog.setStyleSheet("QDialog { background: #FFFFFF; }")

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Cabeçalho
        title = QLabel(f"Agendar entrevista com {item.get('nome')}")
        title.setStyleSheet(
            "font-size: 18px; font-weight: 800; color: #172033;")
        layout.addWidget(title)

        subtitle = QLabel(
            "Selecione a data e o horário para notificar o adotante.")
        subtitle.setStyleSheet("color: #64748B; font-size: 12px;")
        layout.addWidget(subtitle)

        # =================================================
        # CALENDÁRIO
        # =================================================
        calendar = QCalendarWidget()
        calendar.setMinimumDate(QDate.currentDate())
        calendar.setVerticalHeaderFormat(
            QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)

        calendar.setStyleSheet("""
            QCalendarWidget QWidget {
                alternate-background-color: #F8FAFC;
            }
            QCalendarWidget QAbstractItemView:enabled {
                background-color: #FFFFFF;
                color: #172033;
                font-size: 14px;
            }
            /* A REGRA DE OURO: Força a célula selecionada a mudar de cor */
            QCalendarWidget QAbstractItemView::item:selected {
                background-color: #E2E8F0;
                color: #174EA6;
                font-weight: bold;
            }
            QCalendarWidget QAbstractItemView:disabled {
                color: #CBD5E1;
            }
            QCalendarWidget QWidget#qt_calendar_navigationbar {
                background-color: #F1F5F9;
                border-bottom: 1px solid #E2E8F0;
                padding: 4px;
            }
            QCalendarWidget QToolButton {
                color: #1E293B;
                font-weight: bold;
                background: transparent;
                border: none;
            }
            QCalendarWidget QToolButton:hover {
                background-color: #E2E8F0;
                border-radius: 4px;
            }
        """)

        # Configura as cores dos dias
        header_format = QTextCharFormat()
        header_format.setForeground(QColor("#64748B"))
        header_format.setFontWeight(QFont.Bold)
        calendar.setHeaderTextFormat(header_format)

        normal_format = QTextCharFormat()
        normal_format.setForeground(QColor("#172033"))
        weekend_format = QTextCharFormat()
        weekend_format.setForeground(QColor("#DC2626"))

        calendar.setWeekdayTextFormat(Qt.DayOfWeek.Saturday, weekend_format)
        calendar.setWeekdayTextFormat(Qt.DayOfWeek.Sunday, weekend_format)
        for day in [Qt.DayOfWeek.Monday, Qt.DayOfWeek.Tuesday, Qt.DayOfWeek.Wednesday, Qt.DayOfWeek.Thursday, Qt.DayOfWeek.Friday]:
            calendar.setWeekdayTextFormat(day, normal_format)

        layout.addWidget(calendar)

        # =================================================
        # SELETOR DE HORÁRIO
        # =================================================
        time_layout = QHBoxLayout()
        time_label = QLabel("Horário da Entrevista:")
        time_label.setStyleSheet("font-weight: bold; color: #172033;")

        time_edit = QTimeEdit()
        time_edit.setTime(QTime(14, 0))
        time_edit.setDisplayFormat("HH:mm")
        time_edit.setFixedSize(120, 36)

        # Criação de triângulos via CSS puro para as setinhas aparecerem nítidas
        time_edit.setStyleSheet("""
            QTimeEdit {
                background: #FFFFFF;
                color: #172033;
                border: 1px solid #CBD5E1;
                border-radius: 6px;
                padding: 4px 12px;
                font-size: 15px;
                font-weight: bold;
            }
            QTimeEdit::up-button, QTimeEdit::down-button {
                width: 26px;
                background: #F8FAFC;
                border-left: 1px solid #CBD5E1;
            }
            QTimeEdit::up-button:hover, QTimeEdit::down-button:hover {
                background: #E2E8F0;
            }
            /* Setinha para cima */
            QTimeEdit::up-arrow {
                width: 0; height: 0;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-bottom: 5px solid #475569; 
            }
            /* Setinha para baixo */
            QTimeEdit::down-arrow {
                width: 0; height: 0;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 5px solid #475569;
            }
        """)

        time_layout.addWidget(time_label)
        time_layout.addWidget(time_edit)
        time_layout.addStretch()
        layout.addLayout(time_layout)

        # =================================================
        # RODAPÉ E LÓGICA DE CONFIRMAÇÃO
        # =================================================
        buttons = QHBoxLayout()
        buttons.addStretch()

        cancel = QPushButton("Cancelar")
        cancel.setObjectName("secondaryButton")
        cancel.setMinimumWidth(100)
        cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel.clicked.connect(dialog.reject)

        confirm = QPushButton("Confirmar e Notificar")
        confirm.setObjectName("primaryButton")
        confirm.setMinimumWidth(160)
        confirm.setCursor(Qt.CursorShape.PointingHandCursor)

        def on_confirm():
            data_selecionada = calendar.selectedDate().toString("dd/MM/yyyy")
            hora_selecionada = time_edit.time().toString("HH:mm")

            try:
                atualizar_status_triagem(
                    item.get("id"), "Aguardando_confirmacao")
            except Exception:
                pass

            numero_cliente = item.get("telefone", "Telefone não registado")
            pet = item.get('animal_interesse', 'o animal escolhido')

            mensagem_simulada = (
                f"Mensagem enviada com sucesso para o número {numero_cliente}:\n\n"
                f"💬 'Olá, {item.get('nome')}! A ONG Abrace aprovou a sua fase inicial e gostaríamos "
                f"de agendar a sua entrevista para adoção de {pet} no dia {data_selecionada} às {hora_selecionada}. "
                f"Por favor, confirme a sua disponibilidade.'"
            )

            QMessageBox.information(
                dialog, "Entrevista Agendada", mensagem_simulada)

            dialog.accept()
            self.load_data()

        confirm.clicked.connect(on_confirm)

        buttons.addWidget(cancel)
        buttons.addWidget(confirm)
        layout.addLayout(buttons)

        dialog.exec()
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
