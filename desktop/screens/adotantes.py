from datetime import datetime, timezone
import json
import re
import unicodedata

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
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

from components.home_dialogs import show_edit_record_dialog
from services.interessados_service import (
    criar_interessado,
    deletar_interessado,
    listar_interessados,
)
from services.whatsapp import get_applicant_phone


_TIPOS_ANIMAL = [
    "Sem preferência",
    "Cachorro filhote",
    "Cachorro adulto",
    "Gato filhote",
    "Gato adulto",
    "Animal idoso",
]

_TEXTO_CONSENTIMENTO = (
    "O titular declarou ciência e autorizou o tratamento dos seus dados pessoais "
    "para fins de análise de adoção, conforme a LGPD."
)

_AVISO_CADASTRO_MANUAL = (
    "Este formato de cadastro é exclusivo para registrar os dados do adotante no sistema "
    "(por exemplo, atendimentos presenciais ou por telefone).\n\n"
    "Dessa forma, o formulário completo de triagem NÃO é avaliado pelo sistema e "
    "NÃO há análise de compatibilidade ou pontuação da Inteligência Artificial (IA) sobre o adotante."
)


class _ConsentCheckBox(QCheckBox):
    """Caixa de seleção de alto contraste para o consentimento obrigatório da LGPD."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(24, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        checked = self.isChecked()
        bg_color = QColor("#2F5D50") if checked else QColor("#FFFFFF")
        border_color = QColor("#1F4037") if checked else QColor("#2F5D50")

        pen = QPen(border_color, 2.2)
        painter.setPen(pen)
        painter.setBrush(bg_color)
        painter.drawRoundedRect(2, 2, 20, 20, 5, 5)

        if checked:
            check_pen = QPen(
                QColor("#FFFFFF"),
                2.6,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin,
            )
            painter.setPen(check_pen)
            painter.drawLine(6, 12, 10, 16)
            painter.drawLine(10, 16, 18, 8)
        painter.end()


class NovoAdotanteDialog(QDialog):
    """Cadastro manual de adotante pela equipe (ex.: atendimento presencial ou por telefone)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Novo adotante")
        self.setMinimumWidth(560)
        self.setStyleSheet("""
            QDialog { background: #FFFFFF; color: #1F2924; }
            QLabel { color: #1F2924; background: transparent; }
            QLabel#fieldLabel { font-weight: bold; }
            QLineEdit, QComboBox { background: #FCFBF8; color: #1F2924; border: 1px solid #E6E2D8; border-radius: 10px; padding: 8px 12px; }
            QFrame#warningBanner { background: #FFFBEB; border: 1.5px solid #F59E0B; border-radius: 10px; }
            QLabel#warningBannerText { color: #92400E; font-size: 12px; }
            QFrame#consentBox { background: #EEF5F2; border: 2px solid #2F5D50; border-radius: 10px; }
            QPushButton#primaryButton { background: #2F5D50; color: white; border-radius: 10px; padding: 10px 18px; font-weight: bold; }
            QPushButton#secondaryButton { background: #FCFBF8; color: #1F2924; border: 1px solid #E6E2D8; border-radius: 10px; padding: 10px 16px; font-weight: bold; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        title = QLabel("Cadastrar novo adotante")
        title.setStyleSheet("font-size: 20px; font-weight: 900;")
        layout.addWidget(title)

        warning_banner = QFrame()
        warning_banner.setObjectName("warningBanner")
        warning_layout = QVBoxLayout(warning_banner)
        warning_layout.setContentsMargins(12, 10, 12, 10)
        warning_label = QLabel(
            "<b>⚠️ Aviso importante — Apenas registro no sistema (Sem análise de IA):</b><br>"
            "Este formato serve apenas para registrar o cadastro do adotante no sistema. "
            "O formulário de triagem não é avaliado por aqui e este cadastro <b>não envolve "
            "a análise da IA</b> sobre o adotante."
        )
        warning_label.setObjectName("warningBannerText")
        warning_label.setWordWrap(True)
        warning_layout.addWidget(warning_label)
        layout.addWidget(warning_banner)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(6)

        self.nome_input = self._add_field(grid, 0, 0, "Nome completo *", "Ex: Maria da Silva", span=2)
        self.telefone_input = self._add_field(grid, 2, 0, "Telefone/WhatsApp *", "Ex: (85) 98765-4321")
        self.email_input = self._add_field(grid, 2, 1, "E-mail *", "Ex: maria@email.com")
        self.idade_input = self._add_field(grid, 4, 0, "Idade *", "Ex: 30")
        self.instagram_input = self._add_field(grid, 4, 1, "Instagram", "Opcional — Ex: @maria")
        self.endereco_input = self._add_field(grid, 6, 0, "Endereço", "Rua, número")
        self.bairro_input = self._add_field(grid, 6, 1, "Bairro/Cidade", "Ex: Cambeba / Fortaleza")

        tipo_label = QLabel("Que tipo de animal quer adotar?")
        tipo_label.setObjectName("fieldLabel")
        grid.addWidget(tipo_label, 8, 0)
        self.tipo_combo = QComboBox()
        self.tipo_combo.addItems(_TIPOS_ANIMAL)
        grid.addWidget(self.tipo_combo, 9, 0)

        self.animal_input = self._add_field(grid, 8, 1, "Animal específico de interesse", "Opcional — Ex: Thor")

        layout.addLayout(grid)

        # Bloco destacado de Consentimento LGPD com caixa de seleção de alto contraste
        consent_box = QFrame()
        consent_box.setObjectName("consentBox")
        consent_box.setCursor(Qt.CursorShape.PointingHandCursor)
        consent_row = QHBoxLayout(consent_box)
        consent_row.setContentsMargins(14, 12, 14, 12)
        consent_row.setSpacing(12)

        self.consent_check = _ConsentCheckBox()
        consent_row.addWidget(self.consent_check, 0, Qt.AlignmentFlag.AlignTop)

        consent_label = QLabel(
            f"<span style='color:#1F4037; font-weight:800;'>Consentimento LGPD obrigatório *</span><br>"
            f"<span style='color:#1F2924;'>{_TEXTO_CONSENTIMENTO}</span>"
        )
        consent_label.setWordWrap(True)
        consent_label.setCursor(Qt.CursorShape.PointingHandCursor)
        consent_label.mousePressEvent = lambda _e: self.consent_check.toggle()
        consent_box.mousePressEvent = lambda _e: self.consent_check.toggle()
        consent_row.addWidget(consent_label, 1)
        layout.addWidget(consent_box)

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton("Cancelar")
        cancel.setObjectName("secondaryButton")
        cancel.clicked.connect(self.reject)
        save = QPushButton("Cadastrar adotante")
        save.setObjectName("primaryButton")
        save.clicked.connect(self._salvar)
        buttons.addWidget(cancel)
        buttons.addWidget(save)
        layout.addLayout(buttons)

        self.registro_criado = None

    @staticmethod
    def _add_field(grid, row, col, label, placeholder, span=1):
        lbl = QLabel(label)
        lbl.setObjectName("fieldLabel")
        grid.addWidget(lbl, row, col, 1, span)
        field = QLineEdit()
        field.setPlaceholderText(placeholder)
        grid.addWidget(field, row + 1, col, 1, span)
        return field

    def _salvar(self):
        nome = self.nome_input.text().strip()
        telefone = self.telefone_input.text().strip()
        email = self.email_input.text().strip()
        idade_txt = self.idade_input.text().strip()

        if not nome or not telefone or not email or not idade_txt:
            QMessageBox.warning(self, "Campos obrigatórios", "Preencha nome, telefone, e-mail e idade.")
            return
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            QMessageBox.warning(self, "E-mail inválido", "Informe um e-mail válido.")
            return
        if len(re.sub(r"\D", "", telefone)) < 10:
            QMessageBox.warning(self, "Telefone inválido", "Informe o telefone com DDD.")
            return
        if not idade_txt.isdigit():
            QMessageBox.warning(self, "Idade inválida", "Informe a idade em anos (somente números).")
            return
        if int(idade_txt) < 18:
            QMessageBox.warning(
                self,
                "Adoção não permitida",
                "É necessário ter atingido a maioridade (18 anos) para adotar.",
            )
            return
        if not self.consent_check.isChecked():
            QMessageBox.warning(
                self,
                "Consentimento obrigatório",
                "Confirme que o titular autorizou o tratamento dos dados (LGPD).",
            )
            return

        tipo_animal = self.tipo_combo.currentText()
        animal_especifico = self.animal_input.text().strip()

        # Chaves iguais às perguntas do Google Forms para reaproveitar a exibição atual
        respostas = {
            "Nome completo": [nome],
            "Telefone/WhatsApp": [telefone],
            "Email": [email],
            "Idade": [idade_txt],
            "Endereço": [self.endereco_input.text().strip()],
            "Bairro/Cidade": [self.bairro_input.text().strip()],
            "Instagram": [self.instagram_input.text().strip()],
            "Que tipo de animal você quer adotar?": [tipo_animal],
            "Já viu um animal específico nas redes sociais que te interessou? Qual?": [animal_especifico],
            "Consentimento (LGPD)": [_TEXTO_CONSENTIMENTO],
            "Origem do cadastro": ["Cadastro manual pela equipe (Desktop)"],
        }
        respostas = {k: v for k, v in respostas.items() if v and v[0]}

        dados = {
            "nome": nome,
            "email": email,
            "telefone": telefone,
            "animal_interesse": animal_especifico or "Sem preferência",
            "animal_detalhes": tipo_animal,
            "respostas_formulario": respostas,
        }

        try:
            self.registro_criado = criar_interessado(dados, consentimento_lgpd=True)
        except Exception as error:
            QMessageBox.critical(self, "Erro ao cadastrar", str(error))
            return

        protocolo = (self.registro_criado or {}).get("protocolo")
        QMessageBox.information(
            self,
            "Adotante cadastrado",
            f"{nome} foi cadastrado(a) com sucesso"
            + (f" (protocolo #{protocolo})." if protocolo else "."),
        )
        self.accept()


class AdotantesPage(QWidget):
    PAGE_SIZE = 12  # 12 adotantes por página

    def __init__(self, auto_load: bool = True):
        super().__init__()

        self.data = []
        self.selected_status = "todos"
        self.current_page = 1
        self.total_pages = 1

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(24, 22, 24, 24)
        self.layout.setSpacing(14)

        self._build_heading()
        self._build_kpis()
        self._build_filters()
        self._build_table()

        if auto_load:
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
            "Buscar por nome, e-mail, telefone ou bairro..."
        )
        self.search.setFixedWidth(320)
        self.search.textChanged.connect(self._on_search_changed)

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
                "Endereço / Localização",
                "Status",
                "Data de cadastro",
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
        self.table.verticalHeader().setDefaultSectionSize(64)

        widths = [
            32,
            210,
            175,
            165,
            105,
            105,
            85,
        ]

        for column, width in enumerate(widths):
            self.table.setColumnWidth(column, width)

        self.layout.addWidget(self.table, 1)

        footer_bar = QHBoxLayout()
        footer_bar.setContentsMargins(4, 2, 4, 0)
        footer_bar.setSpacing(10)

        self.pagination = QLabel(
            "Mostrando 0 de 0 adotantes"
        )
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
    # DADOS
    # =========================================================

    def load_data(self, dados_iniciais=None):
        if isinstance(dados_iniciais, list):
            self.data = dados_iniciais
        else:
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
        self._filter()

    def _populate_table_page(self, pagina_itens):
        self.table.setRowCount(0)
        self.table.setRowCount(len(pagina_itens))

        for row, item in enumerate(pagina_itens):
            # Checkbox
            checkbox = QCheckBox()
            self.table.setCellWidget(row, 0, checkbox)

            # Adotante (Nome + Idade / Instagram / CPF)
            self.table.setCellWidget(
                row,
                1,
                self._person_cell(item),
            )

            # Contato (E-mail + Telefone/WhatsApp)
            telefone = (
                get_applicant_phone(item)
                or item.get("telefone")
                or "Telefone não informado"
            )
            email = (
                item.get("email")
                or self._get_form_field(item, ("email", "e mail"))
                or "E-mail não informado"
            )
            contact = QLabel(f"{email}\n{telefone}")
            contact.setObjectName("muted")
            self.table.setCellWidget(row, 2, contact)

            # Endereço / Localização
            self.table.setCellWidget(
                row,
                3,
                self._location_cell(item),
            )

            # Status
            self.table.setCellWidget(
                row,
                4,
                self._status_badge(item.get("status")),
            )

            # Data cadastro
            self.table.setItem(
                row,
                5,
                QTableWidgetItem(
                    self._format_date(item.get("created_at"))
                ),
            )

            # Ações (edição de cadastro e exclusão LGPD)
            self.table.setCellWidget(
                row,
                6,
                self._actions_cell(item),
            )

    # =========================================================
    # CÉLULAS
    # =========================================================

    @classmethod
    def _person_cell(cls, item):
        cell = QWidget()

        layout = QHBoxLayout(cell)
        layout.setContentsMargins(6, 3, 6, 3)
        layout.setSpacing(10)

        name = str(
            item.get("nome")
            or cls._get_form_field(item, ("nome completo", "nome"))
            or "Adotante"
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
        details.setContentsMargins(0, 0, 0, 0)
        details.setSpacing(1)

        person = QLabel(name)
        person.setWordWrap(True)
        person.setStyleSheet(
            "color: #1F2924; font-weight: 700;"
        )

        sub_parts = []
        cpf = item.get("cpf")
        idade = cls._format_age(
            cls._get_form_field(
                item,
                ("idade", "data nascimento", "data de nascimento", "nascimento"),
            )
        )
        instagram = cls._get_form_field(
            item,
            ("instagram", "perfil instagram", "rede social"),
        )

        if cpf:
            sub_parts.append(str(cpf))
        if idade:
            sub_parts.append(idade)
        if instagram:
            ig_str = str(instagram).strip()
            if ig_str and not ig_str.startswith("@") and " " not in ig_str:
                ig_str = f"@{ig_str}"
            sub_parts.append(ig_str)

        sub_text = " · ".join(sub_parts) if sub_parts else "Dados complementares não informados"

        meta = QLabel(sub_text)
        meta.setWordWrap(True)
        meta.setStyleSheet(
            "color: #6E7B73; font-size: 10px;"
        )

        details.addWidget(person)
        details.addWidget(meta)

        layout.addLayout(details)

        return cell

    @classmethod
    def _location_cell(cls, item):
        endereco = (
            item.get("endereco")
            or cls._get_form_field(item, ("endereco", "logradouro", "rua"))
            or "Endereço não informado"
        )
        bairro_cidade = (
            item.get("bairro_cidade")
            or item.get("cidade")
            or cls._get_form_field(item, ("bairro cidade", "bairro", "cidade"))
            or "Bairro/Cidade não informado"
        )
        label = QLabel(f"{bairro_cidade}\n{endereco}")
        label.setWordWrap(True)
        label.setObjectName("muted")
        return label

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
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        edit_button = QPushButton("✏️")
        edit_button.setToolTip("Editar cadastro")
        edit_button.setObjectName("tableActionEdit")
        edit_button.setCursor(Qt.CursorShape.PointingHandCursor)
        edit_button.setStyleSheet(
            """
            QPushButton#tableActionEdit {
                min-width: 30px;
                max-width: 32px;
                min-height: 30px;
                max-height: 32px;
                padding: 0px;
                border-radius: 8px;
                background: #E3EFEA;
                color: #2F5D50;
                border: 1px solid #B8D1C8;
                font-size: 13px;
            }
            QPushButton#tableActionEdit:hover {
                background: #2F5D50;
                color: #FFFFFF;
                border-color: #2F5D50;
            }
            """
        )
        edit_button.clicked.connect(
            lambda checked=False, target=item: self._edit_adopter(target)
        )
        layout.addWidget(edit_button)

        delete_button = QPushButton("🗑️")
        delete_button.setToolTip(
            "Excluir cadastro a pedido do titular (Direito ao Esquecimento - LGPD)"
        )
        delete_button.setObjectName("tableActionDanger")
        delete_button.setCursor(Qt.CursorShape.PointingHandCursor)
        delete_button.setStyleSheet(
            """
            QPushButton#tableActionDanger {
                min-width: 30px;
                max-width: 32px;
                min-height: 30px;
                max-height: 32px;
                padding: 0px;
                border-radius: 8px;
                background: #FBECE9;
                color: #B83B2B;
                border: 1px solid #F3CFC8;
                font-size: 13px;
            }
            QPushButton#tableActionDanger:hover {
                background: #F6DCD7;
                border-color: #B83B2B;
            }
            """
        )
        delete_button.clicked.connect(
            lambda checked=False, target=item: self._delete_adopter(target)
        )
        layout.addWidget(delete_button)

        return cell

    def _edit_adopter(self, item):
        show_edit_record_dialog(self, item, self.load_data)

    def _delete_adopter(self, item):
        if not isinstance(item, dict):
            return

        interessado_id = item.get("id")
        nome = str(item.get("nome") or "este adotante").strip()
        protocolo = item.get("protocolo")
        identificacao = f"{nome} (protocolo #{protocolo})" if protocolo else nome

        resposta = QMessageBox.question(
            self,
            "Confirmar exclusão de dados (LGPD)",
            (
                f"Tem certeza que deseja excluir permanentemente o cadastro de {identificacao}?\n\n"
                "Esta ação atende à solicitação do titular (Direito ao Esquecimento - LGPD) "
                "e removerá definitivamente:\n"
                "• Os dados pessoais e respostas do formulário no banco de dados;\n"
                "• Os metadados de auditoria LGPD;\n"
                "• A foto do cartão de vacinação enviada para o Google Drive da ONG.\n\n"
                "Esta operação não poderá ser desfeita."
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if resposta != QMessageBox.StandardButton.Yes:
            return

        try:
            deletar_interessado(interessado_id, dados_interessado=item)
        except Exception as error:
            QMessageBox.critical(
                self,
                "Erro ao excluir cadastro",
                str(error),
            )
            return

        QMessageBox.information(
            self,
            "Cadastro excluído (LGPD)",
            f"Os dados e anexos de {nome} foram removidos permanentemente do sistema e do Google Drive da ONG.",
        )
        self.load_data()

    def focar_adotante(self, item):
        if not isinstance(item, dict):
            return
        self._set_status("todos")
        termo = str(item.get("nome") or item.get("email") or "").strip()
        self.search.setText(termo)
        self.current_page = 1
        self._filter()
        for row in range(self.table.rowCount()):
            if not self.table.isRowHidden(row):
                self.table.selectRow(row)
                break

    def _view_adopter(self, item):
        self.focar_adotante(item)

    @staticmethod
    def _more_options(item):
        QMessageBox.information(
            None,
            "Mais opções",
            f"Mais opções para {item.get('nome', 'adotante')}.",
        )

    def _new_adopter(self):
        QMessageBox.information(
            self,
            "Aviso — Cadastro Manual de Adotante",
            _AVISO_CADASTRO_MANUAL,
        )
        dialog = NovoAdotanteDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_data()

    # =========================================================
    # FILTROS
    # =========================================================

    def _set_status(self, value):
        for key, button in self.status_buttons.items():
            button.setChecked(key == value)

        self.selected_status = value
        self.current_page = 1
        self._filter()

    def _on_search_changed(self):
        self.current_page = 1
        self._filter()

    def _prev_page(self):
        if self.current_page > 1:
            self.current_page -= 1
            self._filter()
            self.table.scrollToTop()

    def _next_page(self):
        if self.current_page < self.total_pages:
            self.current_page += 1
            self._filter()
            self.table.scrollToTop()

    def _filter(self):
        query = self.search.text().strip().lower()
        filtrados = []

        for item in self.data:
            status_match = (
                self.selected_status == "todos"
                or item.get("status") == self.selected_status
            )

            campos_cadastro = [
                item.get("nome"),
                item.get("email"),
                get_applicant_phone(item),
                item.get("cpf"),
                item.get("endereco"),
                item.get("bairro_cidade"),
                self._get_form_field(item, ("endereco", "logradouro", "rua")),
                self._get_form_field(item, ("bairro cidade", "bairro", "cidade")),
                self._get_form_field(item, ("instagram", "perfil instagram")),
            ]
            searchable = " ".join(
                str(value)
                for value in campos_cadastro
                if value
            ).lower()

            text_match = (
                not query
                or query in searchable
            )

            if status_match and text_match:
                filtrados.append(item)

        total_filtrados = len(filtrados)
        self.total_pages = max(1, (total_filtrados + self.PAGE_SIZE - 1) // self.PAGE_SIZE)
        self.current_page = max(1, min(self.current_page, self.total_pages))

        inicio = (self.current_page - 1) * self.PAGE_SIZE
        fim = min(inicio + self.PAGE_SIZE, total_filtrados)
        pagina_itens = filtrados[inicio:fim]

        self._populate_table_page(pagina_itens)

        if total_filtrados == 0:
            self.pagination.setText(
                f"Mostrando 0 de {len(self.data)} adotantes"
            )
        else:
            self.pagination.setText(
                f"Mostrando {inicio + 1}–{fim} de {total_filtrados} adotantes"
                + (f" (total: {len(self.data)})" if total_filtrados != len(self.data) else "")
            )

        self.page_info_label.setText(f"Página {self.current_page} de {self.total_pages}")
        self.prev_page_btn.setEnabled(self.current_page > 1)
        self.next_page_btn.setEnabled(self.current_page < self.total_pages)

    # =========================================================
    # UTILITÁRIOS
    # =========================================================

    @staticmethod
    def _clean_key(text):
        if not text:
            return ""
        text = (
            unicodedata.normalize("NFKD", str(text))
            .encode("ascii", "ignore")
            .decode("ascii")
        )
        text = re.sub(r"[^a-zA-Z0-9\s]", " ", text.lower())
        return " ".join(text.split())

    @classmethod
    def _get_form_field(cls, item, candidates):
        respostas = item.get("respostas_formulario")
        if isinstance(respostas, str):
            try:
                respostas = json.loads(respostas)
            except (json.JSONDecodeError, TypeError):
                respostas = {}
        if not isinstance(respostas, dict):
            return ""

        norm_map = {}
        for key, value in respostas.items():
            if value not in (None, "", []):
                norm_map[cls._clean_key(key)] = value

        for candidate in candidates:
            clean_cand = cls._clean_key(candidate)
            if clean_cand in norm_map:
                val = norm_map[clean_cand]
                return str(val[0]).strip() if isinstance(val, list) and val else str(val).strip()

        for candidate in candidates:
            terms = cls._clean_key(candidate).split()
            if not terms:
                continue
            for norm_key, val in norm_map.items():
                if all(t in norm_key for t in terms):
                    return str(val[0]).strip() if isinstance(val, list) and val else str(val).strip()

        return ""

    @staticmethod
    def _format_age(raw_value):
        if not raw_value:
            return ""
        texto = str(raw_value).strip()
        if not texto:
            return ""

        hoje = datetime.now().date()
        for pattern in (
            r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})",
            r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})",
        ):
            match = re.search(pattern, texto)
            if match:
                g = match.groups()
                try:
                    if len(g[0]) == 4:
                        ano, mes, dia = int(g[0]), int(g[1]), int(g[2])
                    else:
                        dia, mes, ano = int(g[0]), int(g[1]), int(g[2])
                    if 1900 <= ano <= hoje.year and 1 <= mes <= 12 and 1 <= dia <= 31:
                        idade = hoje.year - ano - ((hoje.month, hoje.day) < (mes, dia))
                        return f"{idade} anos"
                except (ValueError, TypeError):
                    pass

        if re.fullmatch(r"\d{1,3}", texto):
            return f"{texto} anos"
        return texto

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