from datetime import datetime, timezone
import logging
import json
import re
import unicodedata

from PySide6.QtCore import Qt, QUrl, QUrlQuery
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTextBrowser,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from services.interessados_service import (
    atualizar_status_interessado,
    deletar_interessado,
    listar_interessados,
    resolver_dados_animal,
)

class FormulariosPage(QWidget):
    PAGE_SIZE = 12  # 12 formulários por página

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

    def _build_heading(self):
        heading = QHBoxLayout()

        title_box = QVBoxLayout()
        title_box.setSpacing(3)

        title = QLabel("Formulários recebidos")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Acompanhe e organize os formulários de intenção de adoção recebidos."
        )
        subtitle.setObjectName("muted")

        title_box.addWidget(title)
        title_box.addWidget(subtitle)

        heading.addLayout(title_box)
        heading.addStretch()

        refresh = QPushButton("Atualizar")
        refresh.setObjectName("secondaryButton")
        refresh.clicked.connect(self.load_data)

        heading.addWidget(refresh)

        self.layout.addLayout(heading)

    def _build_kpis(self):
        container = QHBoxLayout()
        container.setSpacing(12)

        self.kpi_total = self._create_kpi(
            "Total de formulários",
            "0",
            "Recebidos",
        )

        self.kpi_novos = self._create_kpi(
            "Novos formulários",
            "0",
            "Recentes",
        )

        self.kpi_analise = self._create_kpi(
            "Em análise",
            "0",
            "Aguardando avaliação",
        )

        self.kpi_aprovados = self._create_kpi(
            "Aprovados",
            "0",
            "Formulários aprovados",
        )

        container.addWidget(self.kpi_total)
        container.addWidget(self.kpi_novos)
        container.addWidget(self.kpi_analise)
        container.addWidget(self.kpi_aprovados)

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

    def _build_filters(self):
        filters = QWidget()
        filters.setObjectName("homeFilters")

        layout = QHBoxLayout(filters)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        status_label = QLabel("Status:")
        layout.addWidget(status_label)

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
            "Buscar por nome, e-mail, protocolo ou animal..."
        )
        self.search.setFixedWidth(330)

        self.search.textChanged.connect(self._on_search_changed)

        layout.addWidget(self.search)

        self.layout.addWidget(filters)

        self.status_buttons["todos"].setChecked(True)

    def _build_table(self):
        self.table = QTableWidget(0, 7)
        self.table.setObjectName("homeTable")

        self.table.setHorizontalHeaderLabels(
            [
                "",
                "Protocolo",
                "Adotante",
                "Animal de interesse",
                "Data de envio",
                "Status",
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
            115,
            180,
            170,
            125,
            110,
            155,
        ]

        for column, width in enumerate(widths):
            self.table.setColumnWidth(column, width)

        self.layout.addWidget(self.table, 1)

        footer_bar = QHBoxLayout()
        footer_bar.setContentsMargins(4, 2, 4, 0)
        footer_bar.setSpacing(10)

        self.pagination = QLabel(
            "Mostrando 0 de 0 formulários"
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

    def _render_kpis(self):
        total = len(self.data)

        hoje = datetime.now().date()
        novos = 0

        for item in self.data:
            value = item.get("created_at")

            try:
                dt = datetime.fromisoformat(
                    str(value).replace("Z", "+00:00")
                )
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                date = dt.astimezone().date()

                if date == hoje:
                    novos += 1

            except (ValueError, TypeError):
                pass

        em_analise = sum(
            item.get("status") == "em_analise"
            for item in self.data
        )

        aprovados = sum(
            item.get("status") == "aprovado"
            for item in self.data
        )

        self.kpi_total.findChild(
            QLabel,
            "value",
        ).setText(str(total))

        self.kpi_novos.findChild(
            QLabel,
            "value",
        ).setText(str(novos))

        self.kpi_analise.findChild(
            QLabel,
            "value",
        ).setText(str(em_analise))

        self.kpi_aprovados.findChild(
            QLabel,
            "value",
        ).setText(str(aprovados))

    def _render_table(self):
        self._filter()

    def _populate_table_page(self, pagina_itens):
        self.table.setRowCount(0)
        self.table.setRowCount(len(pagina_itens))

        for row, item in enumerate(pagina_itens):

            checkbox = QCheckBox()

            self.table.setCellWidget(
                row,
                0,
                checkbox,
            )

            self.table.setCellWidget(
                row,
                1,
                self._protocol_cell(item),
            )

            self.table.setCellWidget(
                row,
                2,
                self._person_cell(item),
            )

            pet_nome, pet_detalhe, _ = resolver_dados_animal(item)
            animal = QLabel(
                f"{pet_nome}\n"
                f"{pet_detalhe}"
            )
            animal.setWordWrap(True)
            animal.setObjectName("muted")

            self.table.setCellWidget(
                row,
                3,
                animal,
            )

            self.table.setItem(
                row,
                4,
                QTableWidgetItem(
                    self._format_datetime(
                        item.get("created_at")
                    )
                ),
            )

            self.table.setCellWidget(
                row,
                5,
                self._status_badge(
                    item.get("status")
                ),
            )

            self.table.setCellWidget(
                row,
                6,
                self._actions_cell(item),
            )

    @staticmethod
    def _protocol_cell(item):
        cell = QWidget()

        layout = QVBoxLayout(cell)
        layout.setContentsMargins(6, 3, 6, 3)
        layout.setSpacing(1)

        protocol = (
            item.get("protocolo")
            or item.get("id")
            or "Sem protocolo"
        )

        label = QLabel(
            f"#{str(protocol)[:12]}"
        )

        label.setStyleSheet(
            "color: #1F2924; font-weight: 700;"
        )

        description = QLabel(
            "Formulário recebido"
        )

        description.setStyleSheet(
            "color: #6E7B73; font-size: 10px;"
        )

        layout.addWidget(label)
        layout.addWidget(description)

        return cell

    @staticmethod
    def _person_cell(item):
        cell = QWidget()

        layout = QHBoxLayout(cell)
        layout.setContentsMargins(6, 3, 6, 3)
        layout.setSpacing(10)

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

        email = QLabel(
            str(
                item.get(
                    "email",
                    "E-mail não informado",
                )
            )
        )
        email.setWordWrap(True)
        email.setStyleSheet(
            "color: #6E7B73; font-size: 10px;"
        )

        details.addWidget(person)
        details.addWidget(email)

        layout.addLayout(details)

        return cell

    @staticmethod
    def _status_badge(status):
        status = str(
            status or "não informado"
        )

        text = {
            "aprovado": "Aprovado",
            "em_analise": "Em análise",
            "recusado": "Recusado",
        }.get(
            status,
            status.replace(
                "_",
                " ",
            ).title(),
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
            (
                "#4A5750",
                "#EFECE5",
            ),
        )

        badge = QLabel(text)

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

    def _actions_cell(self, item):
        cell = QWidget()

        layout = QHBoxLayout(cell)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(4)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        actions = [
            (
                "👁️",
                "Visualizar formulário",
                "tableActionView",
                """
                QPushButton#tableActionView {
                    min-width: 28px;
                    max-width: 30px;
                    min-height: 28px;
                    max-height: 30px;
                    padding: 0px;
                    border-radius: 7px;
                    background: #F4F6F5;
                    color: #2F5D50;
                    border: 1px solid #D5DDD8;
                    font-size: 13px;
                }
                QPushButton#tableActionView:hover {
                    background: #E3EFEA;
                    border-color: #2F5D50;
                }
                """,
                lambda checked=False, target=item: self._view_form(target),
            ),
            (
                "✅",
                "Aprovar formulário",
                "tableActionApprove",
                """
                QPushButton#tableActionApprove {
                    min-width: 28px;
                    max-width: 30px;
                    min-height: 28px;
                    max-height: 30px;
                    padding: 0px;
                    border-radius: 7px;
                    background: #EAF5EE;
                    color: #2E7D46;
                    border: 1px solid #BCE3C8;
                    font-size: 12px;
                }
                QPushButton#tableActionApprove:hover {
                    background: #D6EEDB;
                    border-color: #2E7D46;
                }
                """,
                lambda checked=False, target=item: self._approve_form(target),
            ),
            (
                "❌",
                "Recusar formulário",
                "tableActionReject",
                """
                QPushButton#tableActionReject {
                    min-width: 28px;
                    max-width: 30px;
                    min-height: 28px;
                    max-height: 30px;
                    padding: 0px;
                    border-radius: 7px;
                    background: #FFF3EB;
                    color: #C25E2E;
                    border: 1px solid #FED7C2;
                    font-size: 12px;
                }
                QPushButton#tableActionReject:hover {
                    background: #FEE6D6;
                    border-color: #C25E2E;
                }
                """,
                lambda checked=False, target=item: self._reject_form(target),
            ),
            (
                "🗑️",
                "Excluir formulário e anexos do Drive (LGPD)",
                "tableActionDelete",
                """
                QPushButton#tableActionDelete {
                    min-width: 28px;
                    max-width: 30px;
                    min-height: 28px;
                    max-height: 30px;
                    padding: 0px;
                    border-radius: 7px;
                    background: #FBECE9;
                    color: #B83B2B;
                    border: 1px solid #F3CFC8;
                    font-size: 13px;
                }
                QPushButton#tableActionDelete:hover {
                    background: #F6DCD7;
                    border-color: #B83B2B;
                }
                """,
                lambda checked=False, target=item: self._delete_form(target),
            ),
        ]

        for icon, tooltip, obj_name, stylesheet, callback in actions:
            button = QPushButton(icon)
            button.setToolTip(tooltip)
            button.setObjectName(obj_name)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setStyleSheet(stylesheet)
            button.clicked.connect(callback)
            layout.addWidget(button)

        return cell

    def _view_form(self, item):
        respostas = self._get_respostas(item)

        janela = QDialog(self)
        janela.setWindowTitle(
            f"Visualizar formulário — {item.get('nome', 'Adotante')}"
        )
        janela.resize(980, 820)
        janela.setMinimumSize(800, 600)
        janela.setModal(True)

        layout = QVBoxLayout(janela)
        layout.setContentsMargins(20, 20, 20, 16)
        layout.setSpacing(12)

        header = QWidget()
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(2)

        title = QLabel(str(item.get("nome", "Adotante")))
        title.setObjectName("dialogTitle")
        header_layout.addWidget(title)

        protocolo = item.get("protocolo") or item.get("id") or "-"
        status = str(item.get("status", "não informado")).replace("_", " ").title()

        info = QLabel(f"Protocolo: #{protocolo}    |    Status: {status}")
        info.setObjectName("dialogSubtitle")
        header_layout.addWidget(info)
        layout.addWidget(header)

        navegador = QTextBrowser()
        navegador.setOpenExternalLinks(True)
        navegador.setStyleSheet(
            """
            QTextBrowser {
                background: #FFFFFF;
                border: 1px solid #E6E2D8;
                border-radius: 10px;
                padding: 18px;
                color: #1F2924;
                font-size: 13px;
            }
            """
        )
        html = self._montar_formulario_html(item, respostas)
        navegador.setHtml(html)
        layout.addWidget(navegador, 1)

        # Seção do Cartão de Vacinação com altura fixa/garantida para nunca ser cortada
        self._add_vaccine_card_section(janela, layout, respostas, item)

        botoes = QHBoxLayout()

        excluir_btn = QPushButton("🗑️ Excluir formulário e anexo (LGPD)")
        excluir_btn.setMinimumHeight(38)
        excluir_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        excluir_btn.setStyleSheet(
            "QPushButton { background: #FBECE9; color: #B83B2B; border: 1px solid #F3CFC8; "
            "border-radius: 10px; padding: 8px 14px; font-weight: 700; }"
            "QPushButton:hover { background: #F6DCD7; border-color: #B83B2B; }"
        )
        excluir_btn.clicked.connect(
            lambda checked=False, target=item, dlg=janela:
            self._delete_form(target, parent_dialog=dlg)
        )
        botoes.addWidget(excluir_btn)
        botoes.addStretch()

        fechar = QPushButton("Fechar")
        fechar.setObjectName("secondaryButton")
        fechar.setMinimumHeight(38)
        fechar.setMinimumWidth(100)
        fechar.setCursor(Qt.CursorShape.PointingHandCursor)
        fechar.clicked.connect(janela.accept)

        botoes.addWidget(fechar)
        layout.addLayout(botoes)

        janela.exec()

    def _add_vaccine_card_section(self, janela, layout, respostas, item):
        section = QWidget()
        section.setObjectName("cardAttachmentSection")
        section.setMinimumHeight(140)
        section.setSizePolicy(
            QSizePolicy.Policy.Preferred,
            QSizePolicy.Policy.Fixed,
        )
        section_layout = QVBoxLayout(section)
        section_layout.setContentsMargins(14, 12, 14, 12)
        section_layout.setSpacing(8)

        title = QLabel("Cartão de vacinação")
        title.setObjectName("dialogSectionTitle")
        section_layout.addWidget(title)

        links = self._get_cartao_vacinacao_links(respostas, item)
        if not links:
            missing = QLabel("Nenhum comprovante/cartão de vacinação anexado")
            missing.setObjectName("muted")
            section_layout.addWidget(missing)
            layout.addWidget(section, 0)
            return

        content = QHBoxLayout()
        content.setSpacing(14)

        preview = QLabel("⏳ Carregando imagem...")
        preview.setObjectName("cardAttachmentPreview")
        preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview.setFixedSize(220, 110)
        preview.setWordWrap(True)
        preview.setStyleSheet(
            "QLabel#cardAttachmentPreview { background: #F4F2EC; border: 1px dashed #C8C3B7; "
            "border-radius: 8px; color: #4A5750; font-size: 11px; padding: 6px; }"
        )
        preview.setCursor(Qt.CursorShape.PointingHandCursor)
        content.addWidget(preview)

        actions = QVBoxLayout()
        actions.setSpacing(8)

        open_original = QPushButton("🔗 Abrir no Google Drive")
        open_original.setObjectName("secondaryButton")
        open_original.setMinimumHeight(34)
        open_original.setCursor(Qt.CursorShape.PointingHandCursor)
        open_original.clicked.connect(
            lambda checked=False, url=QUrl(links[0]):
            self._open_original_card(url)
        )
        actions.addWidget(open_original)

        enlarge = QPushButton("🔍 Ampliar imagem")
        enlarge.setObjectName("secondaryButton")
        enlarge.setMinimumHeight(34)
        enlarge.setCursor(Qt.CursorShape.PointingHandCursor)
        actions.addWidget(enlarge)
        actions.addStretch()
        content.addLayout(actions)
        content.addStretch()
        section_layout.addLayout(content)
        layout.addWidget(section, 0)

        image_state = {"pixmap": None}
        enlarge.clicked.connect(
            lambda checked=False:
            self._show_card_image(image_state["pixmap"], QUrl(links[0]))
        )
        preview.mousePressEvent = lambda ev: self._show_card_image(
            image_state["pixmap"], QUrl(links[0])
        )

        preview_urls = self._card_preview_urls(links[0])
        self._load_card_preview(janela, preview_urls, preview, enlarge, image_state, QUrl(links[0]))

    @classmethod
    def _get_cartao_vacinacao_links(cls, respostas, item=None):
        sources = [respostas]
        if isinstance(item, dict):
            sources.append(
                {
                    key: value
                    for key, value in item.items()
                    if key != "respostas_formulario"
                }
            )

        links = []
        vaccine_terms = ["vacin", "cartao", "carteir", "comprovante", "anexo", "arquivo"]

        # Passo 1: Busca em campos que mencionam vacina / carteira / cartao / comprovante / anexo
        for source in sources:
            if not isinstance(source, dict):
                continue
            for key, value in source.items():
                norm_key = cls._clean_key(str(key))
                if any(term in norm_key for term in vaccine_terms):
                    values = value if isinstance(value, list) else [value]
                    for answer in values:
                        if isinstance(answer, dict):
                            answer = next(
                                (
                                    answer[k]
                                    for k in ("url", "file_url", "link", "id", "file_id", "fileId")
                                    if answer.get(k)
                                ),
                                "",
                            )
                        fid = cls._extract_drive_file_id(answer)
                        if fid:
                            links.append(f"https://drive.google.com/file/d/{fid}/view?usp=sharing")
                        elif isinstance(answer, str) and answer.strip().startswith("http"):
                            links.append(answer.strip())

        # Passo 2: Se ainda não encontrou, busca em QUALQUER resposta por links do Drive ou IDs de arquivos
        if not links:
            for source in sources:
                if not isinstance(source, dict):
                    continue
                for key, value in source.items():
                    values = value if isinstance(value, list) else [value]
                    for answer in values:
                        fid = cls._extract_drive_file_id(answer)
                        if fid:
                            links.append(f"https://drive.google.com/file/d/{fid}/view?usp=sharing")
                        elif isinstance(answer, str) and ("drive.google.com" in answer or "docs.google.com" in answer):
                            links.append(answer.strip())

        return list(dict.fromkeys(links))

    @staticmethod
    def _extract_drive_file_id(card_url):
        if not card_url:
            return None
        text = str(card_url).strip()

        # 1. Se for URL do Google Drive
        if "drive.google.com" in text or "docs.google.com" in text or "googleusercontent.com" in text:
            url = QUrl(text)
            file_id = QUrlQuery(url).queryItemValue("id")
            if file_id and re.fullmatch(r"[A-Za-z0-9_-]{10,}", file_id):
                return file_id

            path_parts = [p for p in url.path().split("/") if p]
            if "d" in path_parts:
                idx = path_parts.index("d") + 1
                if idx < len(path_parts):
                    fid = path_parts[idx]
                    if re.fullmatch(r"[A-Za-z0-9_-]{10,}", fid):
                        return fid

        # 2. Se for ID direto
        clean_id = text.rstrip(").]}>'\"")
        if re.fullmatch(r"[A-Za-z0-9_-]{15,}", clean_id):
            return clean_id

        # 3. Regex para encontrar ID na string
        m = re.search(r"[?&]id=([A-Za-z0-9_-]{15,})", text)
        if m:
            return m.group(1)
        m = re.search(r"/d/([A-Za-z0-9_-]{15,})", text)
        if m:
            return m.group(1)

        return None

    @classmethod
    def _card_preview_urls(cls, card_url):
        file_id = cls._extract_drive_file_id(card_url)
        if file_id:
            thumb_url = QUrl(f"https://drive.google.com/thumbnail?id={file_id}&sz=w1200")
            lh3_url = QUrl(f"https://lh3.googleusercontent.com/d/{file_id}")
            uc_view = QUrl(f"https://drive.google.com/uc?export=view&id={file_id}")
            uc_dl = QUrl(f"https://drive.google.com/uc?export=download&id={file_id}")
            return [thumb_url, lh3_url, uc_view, uc_dl]

        return [QUrl(str(card_url))]

    def _load_card_preview(self, parent, urls, preview, enlarge, image_state, original_url=None):
        if not urls:
            preview.setText(
                "📄 Documento anexado\n"
                "(Clique para abrir no Google Drive)"
            )
            enlarge.setText("🌐 Abrir no navegador")
            return

        current_url = urls[0]
        remaining_urls = urls[1:]

        manager = QNetworkAccessManager(parent)
        redirect_count = {"hops": 0}

        def make_request(target_url):
            req = QNetworkRequest(target_url)
            req.setAttribute(
                QNetworkRequest.Attribute.RedirectPolicyAttribute,
                QNetworkRequest.RedirectPolicy.NoLessSafeRedirectPolicy,
            )
            req.setHeader(
                QNetworkRequest.KnownHeaders.UserAgentHeader,
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            )
            return manager.get(req)

        def handle_reply(reply):
            nonlocal remaining_urls
            target = reply.attribute(QNetworkRequest.Attribute.RedirectionTargetAttribute)
            if target and redirect_count["hops"] < 5:
                redirect_count["hops"] += 1
                new_url = reply.url().resolved(target)
                reply.deleteLater()
                new_reply = make_request(new_url)
                new_reply.finished.connect(lambda: handle_reply(new_reply))
                return

            if reply.error() != QNetworkReply.NetworkError.NoError:
                reply.deleteLater()
                self._load_card_preview(parent, remaining_urls, preview, enlarge, image_state, original_url)
                return

            data = bytes(reply.readAll())
            reply.deleteLater()

            trimmed = data.lstrip()[:100].lower()
            if trimmed.startswith(b"<html") or trimmed.startswith(b"<!doctype"):
                self._load_card_preview(parent, remaining_urls, preview, enlarge, image_state, original_url)
                return

            pixmap = QPixmap()
            if not pixmap.loadFromData(data):
                self._load_card_preview(parent, remaining_urls, preview, enlarge, image_state, original_url)
                return

            image_state["pixmap"] = pixmap
            preview.setText("")
            preview.setPixmap(
                pixmap.scaled(
                    preview.contentsRect().size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
            enlarge.setText("🔍 Ampliar imagem")

        reply = make_request(current_url)
        reply.finished.connect(lambda: handle_reply(reply))

    def _show_card_image(self, pixmap, original_url=None):
        if pixmap is None or pixmap.isNull():
            if original_url:
                self._open_original_card(original_url)
            return

        window = QDialog(self)
        window.setWindowTitle("Cartão de vacinação")
        window.resize(1000, 800)

        layout = QVBoxLayout(window)
        viewer = QScrollArea()
        viewer.setWidgetResizable(True)

        image = QLabel()
        factor = min(
            2.0,
            960 / max(1, pixmap.width()),
            720 / max(1, pixmap.height()),
        )
        image.setPixmap(
            pixmap.scaled(
                max(1, round(pixmap.width() * factor)),
                max(1, round(pixmap.height() * factor)),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )
        image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        viewer.setWidget(image)
        layout.addWidget(viewer)

        botoes = QHBoxLayout()
        if original_url:
            open_ext = QPushButton("Abrir no navegador")
            open_ext.setObjectName("secondaryButton")
            open_ext.setCursor(Qt.CursorShape.PointingHandCursor)
            open_ext.clicked.connect(lambda checked=False: self._open_original_card(original_url))
            botoes.addWidget(open_ext)

        botoes.addStretch()
        close = QPushButton("Fechar")
        close.setObjectName("secondaryButton")
        close.setCursor(Qt.CursorShape.PointingHandCursor)
        close.clicked.connect(window.accept)
        botoes.addWidget(close)

        layout.addLayout(botoes)
        window.exec()

    def _open_original_card(self, url):
        if not QDesktopServices.openUrl(url):
            QMessageBox.warning(
                self,
                "Cartão de vacinação",
                "Não foi possível abrir o arquivo original no navegador.",
            )

    @staticmethod
    def _get_respostas(item):
        respostas = item.get(
            "respostas_formulario",
            {},
        )

        if isinstance(respostas, str):
            try:
                respostas = json.loads(respostas)
            except (
                json.JSONDecodeError,
                TypeError,
            ):
                respostas = {}

        if not isinstance(respostas, dict):
            respostas = {}

        return respostas

    @staticmethod
    def _clean_key(text):
        if not text:
            return ""
        text = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode("ascii")
        text = re.sub(r"[^a-zA-Z0-9\s]", " ", text.lower())
        return " ".join(text.split())

    @staticmethod
    def _calculate_age_answer(resposta):
        if resposta is None or resposta == "":
            return "Não informado"

        if isinstance(resposta, list):
            if not resposta:
                return "Não informado"
            resposta = resposta[0]

        texto = str(resposta).strip()
        if not texto:
            return "Não informado"

        hoje = datetime.now().date()

        # 1. Tentar detectar data (YYYY-MM-DD ou DD/MM/YYYY ou DD-MM-YYYY)
        padroes = [
            r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})",
            r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})",
        ]
        for p in padroes:
            m = re.search(p, texto)
            if m:
                g = m.groups()
                try:
                    if len(g[0]) == 4:
                        ano, mes, dia = int(g[0]), int(g[1]), int(g[2])
                    else:
                        dia, mes, ano = int(g[0]), int(g[1]), int(g[2])

                    if 1900 <= ano <= hoje.year and 1 <= mes <= 12 and 1 <= dia <= 31:
                        dt_nasc = datetime(ano, mes, dia).date()
                        idade = hoje.year - ano - ((hoje.month, hoje.day) < (mes, dia))
                        return f"{idade} anos (nasc. {dt_nasc.strftime('%d/%m/%Y')})"
                except (ValueError, TypeError):
                    pass

        # 2. Número puro ou com 'anos'
        m_num = re.search(r"^\s*(\d{1,3})\s*(?:anos?)?\s*$", texto, re.IGNORECASE)
        if m_num:
            return f"{m_num.group(1)} anos"

        return texto

    @classmethod
    def _find_answer(cls, respostas, chaves, used_keys=None):
        if not isinstance(respostas, dict):
            return None

        # 1. Busca exata de chave
        for chave in chaves:
            if chave in respostas and respostas[chave] not in (None, "", []):
                if used_keys is not None:
                    used_keys.add(chave)
                return respostas[chave]

        # Mapeamento com chaves limpas
        norm_map = {}
        for k, v in respostas.items():
            if v not in (None, "", []):
                norm_map[cls._clean_key(k)] = (k, v)

        # 2. Busca por igualdade normalizada
        for chave in chaves:
            clean_ch = cls._clean_key(chave)
            if clean_ch in norm_map:
                orig_k, val = norm_map[clean_ch]
                if used_keys is not None:
                    used_keys.add(orig_k)
                return val

        # 3. Busca por termos/palavras-chave contidas na pergunta
        for chave in chaves:
            terms = cls._clean_key(chave).split()
            if not terms:
                continue
            for norm_k, (orig_k, val) in norm_map.items():
                if all(t in norm_k for t in terms):
                    if used_keys is not None:
                        used_keys.add(orig_k)
                    return val

        # 4. Busca por substring se o termo chave tiver mais de 4 caracteres
        for chave in chaves:
            clean_ch = cls._clean_key(chave)
            if len(clean_ch) >= 4:
                for norm_k, (orig_k, val) in norm_map.items():
                    if clean_ch in norm_k or norm_k in clean_ch:
                        if used_keys is not None:
                            used_keys.add(orig_k)
                        return val

        return None

    def _montar_formulario_html(
        self,
        item,
        respostas,
    ):
        used_keys = set()

        secoes = [
            (
                "1. Identificação e Contato",
                [
                    (
                        "Nome completo",
                        [
                            "nome completo",
                            "nome",
                            "nome adotante",
                        ],
                    ),
                    (
                        "Telefone/WhatsApp",
                        [
                            "telefone whatsapp",
                            "telefone",
                            "whatsapp",
                            "contato",
                        ],
                    ),
                    (
                        "Email",
                        [
                            "email",
                            "e mail",
                            "endereco de e mail",
                        ],
                    ),
                    (
                        "Data de nascimento / Idade",
                        [
                            "data nascimento",
                            "data de nascimento",
                            "nascimento",
                            "idade",
                            "qual sua data de nascimento",
                            "qual a sua idade",
                        ],
                    ),
                    (
                        "Endereço",
                        [
                            "endereco",
                            "logradouro",
                            "rua",
                        ],
                    ),
                    (
                        "Bairro/Cidade",
                        [
                            "bairro cidade",
                            "bairro",
                            "cidade",
                        ],
                    ),
                    (
                        "Instagram",
                        [
                            "instagram",
                            "perfil instagram",
                            "rede social",
                        ],
                    ),
                    (
                        "Emprego / Profissão",
                        [
                            "emprego",
                            "profissao",
                            "ocupacao",
                            "trabalho",
                        ],
                    ),
                ],
            ),
            (
                "2. Moradia",
                [
                    (
                        "Mora em:",
                        [
                            "mora em",
                            "tipo moradia",
                            "moradia tipo",
                            "casa apartamento",
                        ],
                    ),
                    (
                        "Sua moradia é:",
                        [
                            "sua moradia e",
                            "moradia",
                            "situacao moradia",
                            "tipo residencia",
                            "propria alugada",
                        ],
                    ),
                    (
                        "Se alugada, o proprietário permite animais?",
                        [
                            "proprietario permite",
                            "proprietarios aceitam",
                            "permite animais",
                            "autorizacao proprietario",
                        ],
                    ),
                    (
                        "Sua residência é segura contra fuga do animal?",
                        [
                            "segura contra fuga",
                            "fuga do animal",
                            "residencia segura",
                            "telas protecao",
                            "portao muro",
                            "janelas teladas",
                            "possui tela nas janelas",
                        ],
                    ),
                    (
                        "Tem quintal ou área externa?",
                        [
                            "possui quintal",
                            "tem quintal",
                            "area externa",
                            "quintal area",
                            "varanda",
                            "sobre o quintal",
                            "quintal",
                        ],
                    ),
                    (
                        "O animal viverá preso/amarrado ou restrito a canil?",
                        [
                            "vivera preso",
                            "ficara amarrado",
                            "restrito exclusivamente a um canil",
                            "horas amarrado",
                            "amarrado preso",
                            "comodo da casa o animal ficara",
                        ],
                    ),
                    (
                        "Onde o animal vai dormir?",
                        [
                            "animal vai dormir",
                            "onde o animalzinho ira dormir",
                            "dormir",
                        ],
                    ),
                ],
            ),
            (
                "3. Convívio Familiar",
                [
                    (
                        "Quantas pessoas moram com você e todas estão de acordo com a adoção?",
                        [
                            "pessoas moram",
                            "todas estao de acordo",
                            "todas de acordo",
                            "concordancia familiar",
                            "acordo familiar",
                            "reside com quantas pessoas",
                            "quem sao estao de acordo",
                        ],
                    ),
                    (
                        "Detalhes sobre a convivência familiar",
                        [
                            "detalhes familia",
                            "observacao familia",
                            "trabalham qual a profissao",
                            "passara a maioria do tempo",
                            "convivencia familiar",
                            "adaptacao do animal",
                        ],
                    ),
                    (
                        "Há crianças, idosos ou pessoas alérgicas a animais na sua casa?",
                        [
                            "criancas idosos alergicos",
                            "tem criancas em casa",
                            "mora com idosos",
                            "algum morador da residencia e alergico",
                            "alergico",
                            "alergias",
                        ],
                    ),
                    (
                        "Quem será o responsável financeiro pelo animal?",
                        [
                            "responsavel financeiro",
                            "responsavel pelo animal",
                            "quem sera o responsavel financeiro",
                        ],
                    ),
                ],
            ),
            (
                "4. Experiência com Animais",
                [
                    (
                        "Já teve outros animais? O que houve com eles?",
                        [
                            "ja teve outros animais",
                            "teve outros animais",
                            "houve com os seus antigos animais",
                            "houve com eles",
                            "experiencia animais",
                            "eram vacinados",
                            "eram castrados",
                            "tiveram filhotes",
                        ],
                    ),
                    (
                        "Atualmente tem outros animais? Quantos e quais espécies?",
                        [
                            "atualmente tem outros animais",
                            "atualmente voce tem outros animais",
                            "outros animais em casa",
                            "quais especies de animais que ja teve",
                            "quantos",
                            "outros animais",
                        ],
                    ),
                ],
            ),
            (
                "5. Rotina e Disponibilidade",
                [
                    (
                        "Quantas horas por dia o animal ficará sozinho?",
                        [
                            "horas por dia o animal ficara sozinho",
                            "quanto tempo o animal ficara sozinho",
                            "tempo sozinho",
                            "horas sozinho",
                            "animal ficara sozinho",
                        ],
                    ),
                    (
                        "Tem veículo ou outro meio de levar o animal ao veterinário rapidamente em uma emergência?",
                        [
                            "veiculo",
                            "transporte do animal",
                            "levar ao veterinario",
                            "levar o animalzinho imediatamente ao veterinario",
                            "emergencia veterinario",
                            "dirige",
                        ],
                    ),
                    (
                        "Como serão os passeios do animal?",
                        [
                            "como serao os passeios",
                            "em relacao aos passeios",
                            "passeios",
                            "passear",
                            "conseguem passear",
                        ],
                    ),
                ],
            ),
            (
                "6. Sobre a Adoção Desejada",
                [
                    (
                        "Que tipo de animal você quer adotar?",
                        [
                            "tipo de animal",
                            "tipo de adocao",
                            "animal desejado",
                            "interesse de adotar",
                            "destino seria o animal",
                        ],
                    ),
                    (
                        "Já viu um animal específico nas redes sociais que te interessou?",
                        [
                            "ja viu um animal especifico",
                            "animal especifico",
                            "animal de interesse",
                            "redes sociais que te interessou",
                            "ja esta interessado em algum animal",
                        ],
                    ),
                    (
                        "Pretende castrar o animal?",
                        [
                            "pretende castrar",
                            "castracao",
                            "pretende por o animalzinho para ter filhotes",
                            "castrar",
                        ],
                    ),
                ],
            ),
            (
                "7. Cuidados e Custos",
                [
                    (
                        "Qual valor mensal você consegue reservar para os cuidados do animal?",
                        [
                            "valor mensal",
                            "quantia mensal",
                            "reserva mensal",
                            "orcamento mensal",
                            "cuidados do animal mensalmente",
                        ],
                    ),
                    (
                        "Tem veterinário de confiança ou conhece planos de saúde pet?",
                        [
                            "veterinario de confianca",
                            "planos de saude pet",
                            "veterinario",
                            "plano saude",
                        ],
                    ),
                    (
                        "Cuidados adicionais e alimentação",
                        [
                            "quais vacinas ira dar",
                            "como pretende alimentar",
                            "remedio de verme",
                            "frequencia leva para o veterinario",
                            "alimentacao",
                        ],
                    ),
                ],
            ),
            (
                "8. Triagem Qualitativa",
                [
                    (
                        "Por que você quer adotar um animal agora?",
                        [
                            "o que motivou o desejo de adotar",
                            "por que voce quer adotar",
                            "motivo adocao",
                            "destino seria o animal",
                            "por que quer adotar",
                        ],
                    ),
                    (
                        "Se o animal tivesse um comportamento inesperado ou ficasse doente com um tratamento caro, como você agiria?",
                        [
                            "reacao caso o animal tivesse um comportamento inesperado",
                            "comportamento inesperado",
                            "tratamento veterinario de custo alto",
                            "tratamento caro",
                            "doenca grave",
                            "calazar cinomose",
                            "devolveria o animal em alguma circunstancia",
                            "mordesse arranhasse",
                            "como agiria",
                        ],
                    ),
                ],
            ),
            (
                "9. Consentimento (LGPD)",
                [
                    (
                        "Consentimento para tratamento dos dados",
                        [
                            "declaracao lgpd",
                            "consentimento",
                            "autorizo o tratamento",
                            "lgpd",
                            "condicoes da minha residencia informadas acima",
                        ],
                    ),
                ],
            ),
        ]

        html = []

        html.append(
            """
            <style>
                body {
                    font-family: 'Segoe UI', Arial, sans-serif;
                    color: #1F2924;
                }

                .header-card {
                    background: #FCFBF8;
                    border: 1px solid #E6E2D8;
                    border-radius: 10px;
                    padding: 14px 18px;
                    margin-bottom: 20px;
                    font-size: 13px;
                    line-height: 1.8;
                }

                .header-card b {
                    color: #2F5D50;
                }

                .section {
                    margin-bottom: 22px;
                }

                .section-title {
                    color: #2F5D50;
                    font-size: 14px;
                    font-weight: 800;
                    border-bottom: 2px solid #E3EFEA;
                    padding-bottom: 5px;
                    margin-bottom: 12px;
                }

                .question {
                    color: #1F2924;
                    font-size: 13px;
                    font-weight: 700;
                    margin-top: 10px;
                    margin-bottom: 3px;
                }

                .answer {
                    background: #FAF9F5;
                    border-radius: 6px;
                    padding: 8px 12px;
                    font-size: 12px;
                    color: #374151;
                    line-height: 1.5;
                    border-left: 3px solid #2F5D50;
                    margin-bottom: 8px;
                }

                .answer.empty {
                    background: #F9FAFB;
                    color: #9CA3AF;
                    font-style: italic;
                    border-left: 3px solid #D1D5DB;
                }
            </style>
            """
        )

        html.append('<div class="header-card">')

        html.append(
            "<b>Adotante:</b> "
            + self._html_escape(
                item.get(
                    "nome",
                    "Não informado",
                )
            )
            + "<br>"
        )

        html.append(
            "<b>E-mail:</b> "
            + self._html_escape(
                item.get(
                    "email",
                    "Não informado",
                )
            )
            + "<br>"
        )

        html.append(
            "<b>Protocolo:</b> "
            + self._html_escape(
                item.get(
                    "protocolo",
                    item.get(
                        "id",
                        "-",
                    ),
                )
            )
            + "<br>"
        )

        html.append(
            "<b>Data de envio:</b> "
            + self._html_escape(
                self._format_datetime(
                    item.get("created_at")
                )
            )
        )

        html.append("</div>")

        for titulo, campos in secoes:
            html.append('<div class="section">')
            html.append(
                '<div class="section-title">'
                + self._html_escape(titulo)
                + "</div>"
            )

            for pergunta, chaves in campos:
                # Tratamentos especiais para combinar perguntas separadas do Google Forms
                resposta_formatada = "Não informado"

                if "pessoas moram com você e todas estão de acordo" in pergunta.lower():
                    v_moram = self._find_answer(respostas, ["quantas pessoas moram com voce", "pessoas moram"], used_keys)
                    v_acordo = self._find_answer(respostas, ["todas estao de acordo", "de acordo com a adocao"], used_keys)
                    if v_moram and v_acordo:
                        resposta_formatada = f"Moram: {self._format_answer(v_moram)} | De acordo com a adoção: {self._format_answer(v_acordo)}"
                    elif v_moram or v_acordo:
                        resposta_formatada = self._format_answer(v_moram or v_acordo)
                    else:
                        ans_direct = self._find_answer(respostas, chaves, used_keys)
                        resposta_formatada = self._format_answer(ans_direct)

                elif "crianças, idosos ou pessoas alérgicas" in pergunta.lower():
                    ans_direct = self._find_answer(respostas, chaves, used_keys)
                    if ans_direct:
                        resposta_formatada = self._format_answer(ans_direct)
                    else:
                        v_cri = self._find_answer(respostas, ["tem criancas em casa", "criancas"], used_keys)
                        v_idosos = self._find_answer(respostas, ["mora com idosos", "idosos"], used_keys)
                        v_alerg = self._find_answer(respostas, ["algum morador da residencia e alergico", "alergico", "alergias"], used_keys)
                        partes = []
                        if v_cri: partes.append(f"Crianças: {self._format_answer(v_cri)}")
                        if v_idosos: partes.append(f"Idosos: {self._format_answer(v_idosos)}")
                        if v_alerg: partes.append(f"Alérgicos: {self._format_answer(v_alerg)}")
                        if partes:
                            resposta_formatada = " | ".join(partes)

                elif "comportamento inesperado ou ficasse doente" in pergunta.lower():
                    v_comp = self._find_answer(respostas, ["reacao caso o animal tivesse um comportamento inesperado", "comportamento inesperado"], used_keys)
                    v_trat = self._find_answer(respostas, ["tratamento veterinario de custo alto", "tratamento caro", "calazar cinomose"], used_keys)
                    if v_comp and v_trat:
                        resposta_formatada = f"Comportamento inesperado: {self._format_answer(v_comp)}\nTratamento veterinário: {self._format_answer(v_trat)}"
                    elif v_comp or v_trat:
                        resposta_formatada = self._format_answer(v_comp or v_trat)
                    else:
                        ans_direct = self._find_answer(respostas, chaves, used_keys)
                        resposta_formatada = self._format_answer(ans_direct)

                else:
                    resposta = self._find_answer(respostas, chaves, used_keys)
                    if "idade" in pergunta.lower() or "nascimento" in pergunta.lower():
                        resposta_formatada = self._calculate_age_answer(resposta)
                    else:
                        resposta_formatada = self._format_answer(resposta)

                html.append(
                    '<div class="question">'
                    + self._html_escape(pergunta)
                    + "</div>"
                )

                if resposta_formatada == "Não informado":
                    html.append(
                        '<div class="answer empty">'
                        "Não informado"
                        "</div>"
                    )
                else:
                    html.append(
                        '<div class="answer">'
                        + self._html_escape_multiline(resposta_formatada)
                        + "</div>"
                    )

            html.append("</div>")

        # Coleta dinamicamente quaisquer outras perguntas preenchidas no formulário que não caíram nas seções acima
        outras_perguntas = []
        if isinstance(respostas, dict):
            for orig_k, orig_v in respostas.items():
                if orig_k not in used_keys and orig_v not in (None, "", []):
                    clean_k = self._clean_key(orig_k)
                    # Ignora se for o anexo do cartão de vacinação (já tem seção destacada)
                    is_vaccine = any(t in clean_k for t in ["vacin", "carteir", "cartao", "comprovante"]) and self._extract_drive_file_id(orig_v)
                    if not is_vaccine:
                        outras_perguntas.append((orig_k, orig_v))

        if outras_perguntas:
            html.append('<div class="section">')
            html.append('<div class="section-title">Outras Perguntas e Respostas do Formulário</div>')
            for pergunta_extra, valor_extra in outras_perguntas:
                fmt_valor = self._format_answer(valor_extra)
                html.append(
                    '<div class="question">'
                    + self._html_escape(pergunta_extra)
                    + "</div>"
                )
                if fmt_valor == "Não informado":
                    html.append(
                        '<div class="answer empty">'
                        "Não informado"
                        "</div>"
                    )
                else:
                    html.append(
                        '<div class="answer">'
                        + self._html_escape_multiline(fmt_valor)
                        + "</div>"
                    )
            html.append("</div>")

        return "".join(html)

    @staticmethod
    def _format_answer(resposta):
        if resposta is None:
            return "Não informado"

        if resposta == "":
            return "Não informado"

        if isinstance(resposta, bool):
            return "Sim" if resposta else "Não"

        if isinstance(resposta, list):
            if not resposta:
                return "Não informado"
            return ", ".join(
                str(valor)
                for valor in resposta
            )

        if isinstance(resposta, dict):
            if not resposta:
                return "Não informado"
            partes = [f"{k}: {v}" for k, v in resposta.items()]
            return ", ".join(partes)

        return str(resposta)

    def _set_status(self, target):
        self.selected_status = target
        for value, button in self.status_buttons.items():
            button.setChecked(value == target)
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

    def focar_formulario(self, item):
        if not isinstance(item, dict):
            return
        self._set_status("todos")
        termo = str(
            item.get("protocolo")
            or item.get("nome")
            or item.get("email")
            or ""
        ).strip()
        self.search.setText(termo)
        self.current_page = 1
        self._filter()
        for row in range(self.table.rowCount()):
            if not self.table.isRowHidden(row):
                self.table.selectRow(row)
                break

    def _filter(self):
        query = self.search.text().strip().lower()
        filtrados = []

        for item in self.data:
            status = str(item.get("status", ""))

            # Filtro por status
            match_status = (
                self.selected_status == "todos"
                or status == self.selected_status
            )

            # Filtro por texto de busca
            text_blob = " ".join([
                str(item.get("protocolo", "")),
                str(item.get("id", "")),
                str(item.get("nome", "")),
                str(item.get("email", "")),
                str(item.get("animal_interesse", "")),
                str(item.get("animal_detalhes", ""))
            ]).lower()

            match_query = not query or query in text_blob

            if match_status and match_query:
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
                f"Mostrando 0 de {len(self.data)} formulários"
            )
        else:
            self.pagination.setText(
                f"Mostrando {inicio + 1}–{fim} de {total_filtrados} formulários"
                + (f" (total: {len(self.data)})" if total_filtrados != len(self.data) else "")
            )

        self.page_info_label.setText(f"Página {self.current_page} de {self.total_pages}")
        self.prev_page_btn.setEnabled(self.current_page > 1)
        self.next_page_btn.setEnabled(self.current_page < self.total_pages)

    @staticmethod
    def _format_datetime(value):
        if not value:
            return "Data não informada"
        try:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            local_dt = dt.astimezone()
            return local_dt.strftime("%d/%m/%Y às %H:%M")
        except (ValueError, TypeError):
            return str(value)

    @staticmethod
    def _html_escape(text):
        if text is None:
            return ""
        return (
            str(text)
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
            .replace("'", "&#x27;")
        )

    @staticmethod
    def _html_escape_multiline(text):
        escaped = FormulariosPage._html_escape(text)
        return escaped.replace("\n", "<br>")

    def _approve_form(self, item):
        protocolo = item.get("protocolo", item.get("id", "N/A"))
        resposta = QMessageBox.question(
            self,
            "Aprovar formulário",
            f"Aprovar o formulário do protocolo #{protocolo}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if resposta != QMessageBox.StandardButton.Yes:
            return
        self._update_form_status(item, "aprovado")

    def _reject_form(self, item):
        protocolo = item.get("protocolo", item.get("id", "N/A"))
        resposta = QMessageBox.question(
            self,
            "Recusar formulário",
            f"Recusar o formulário do protocolo #{protocolo}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if resposta != QMessageBox.StandardButton.Yes:
            return
        self._update_form_status(item, "recusado")

    def _update_form_status(self, item, status):
        interessado_id = item.get("id")
        if not interessado_id:
            QMessageBox.critical(
                self,
                "Não foi possível atualizar o formulário",
                "Este registro não possui identificador para salvar a decisão.",
            )
            return

        try:
            atualizar_status_interessado(interessado_id, status)
            self.load_data()
        except Exception as error:
            logging.exception("Falha ao atualizar status do formulário.")
            QMessageBox.critical(
                self,
                "Erro ao atualizar formulário",
                f"Não foi possível salvar o novo status:\n{error}",
            )
            return

        status_label = "aprovado" if status == "aprovado" else "recusado"
        QMessageBox.information(
            self,
            "Status atualizado",
            f"O formulário foi {status_label} com sucesso.",
        )


    def _delete_form(self, item, parent_dialog=None):
        if not isinstance(item, dict):
            return

        interessado_id = item.get("id")
        nome = str(item.get("nome") or "este adotante").strip()
        protocolo = item.get("protocolo")
        identificacao = f"{nome} (protocolo #{protocolo})" if protocolo else nome
        parent_widget = parent_dialog or self

        resposta = QMessageBox.question(
            parent_widget,
            "Confirmar exclusão de formulário e anexos (LGPD)",
            (
                f"Tem certeza que deseja excluir permanentemente o formulário de {identificacao}?\n\n"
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
                parent_widget,
                "Erro ao excluir formulário",
                str(error),
            )
            return

        if parent_dialog is not None:
            parent_dialog.accept()

        QMessageBox.information(
            self,
            "Formulário excluído (LGPD)",
            f"O formulário e os anexos de {nome} foram removidos permanentemente do sistema e do Google Drive da ONG.",
        )
        self.load_data()
