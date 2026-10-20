from datetime import datetime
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
    QTextBrowser,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from services.interessados_service import (
    atualizar_status_interessado,
    listar_interessados,
)

class FormulariosPage(QWidget):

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
            "2",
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

        self.search.textChanged.connect(self._filter)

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

        self.table.verticalHeader().setDefaultSectionSize(58)

        widths = [
            34,
            135,
            230,
            210,
            140,
            130,
            150,
        ]

        for column, width in enumerate(widths):
            self.table.setColumnWidth(column, width)

        self.layout.addWidget(self.table, 1)

        self.pagination = QLabel(
            "Mostrando 0 de 0 formulários"
        )
        self.pagination.setObjectName("pagination")

        self.layout.addWidget(
            self.pagination,
            alignment=Qt.AlignmentFlag.AlignRight,
        )

    def load_data(self):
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
                date = datetime.fromisoformat(
                    str(value).replace("Z", "+00:00")
                ).date()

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
        self.table.setRowCount(len(self.data))

        for row, item in enumerate(self.data):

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

            animal = QLabel(
                f"{item.get('animal_interesse', 'Não informado')}\n"
                f"{item.get('animal_detalhes', 'Perfil não informado')}"
            )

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

        self._filter()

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
        details.setSpacing(1)

        person = QLabel(name)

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
        layout.setContentsMargins(
            2,
            2,
            2,
            2,
        )
        layout.setSpacing(3)

        actions = [
            (
                "👁️",
                "Visualizar formulário",
                lambda checked=False, target=item:
                self._view_form(target),
            ),
            (
                "✅",
                "Aprovar formulário",
                lambda checked=False, target=item:
                self._approve_form(target),
            ),
            (
                "❌",
                "Recusar formulário",
                lambda checked=False, target=item:
                self._reject_form(target),
            ),
        ]

        for icon, tooltip, callback in actions:
            button = QPushButton(icon)

            button.setToolTip(tooltip)
            button.setObjectName("tableAction")

            button.clicked.connect(callback)

            layout.addWidget(button)

        return cell

    def _view_form(self, item):
        respostas = self._get_respostas(item)

        janela = QDialog(self)

        janela.setWindowTitle(
            "Visualizar formulário - "
            f"{item.get('nome', 'Adotante')}"
        )

        janela.resize(900, 720)
        janela.setModal(True)

        layout = QVBoxLayout(janela)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        header = QWidget()

        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)

        title = QLabel(
            str(
                item.get(
                    "nome",
                    "Adotante",
                )
            )
        )
        title.setObjectName("dialogTitle")

        header_layout.addWidget(title)

        protocolo = item.get(
            "protocolo",
            item.get(
                "id",
                "-",
            ),
        )

        status = str(
            item.get(
                "status",
                "não informado",
            )
        )

        status = status.replace(
            "_",
            " ",
        ).title()

        info = QLabel(
            f"Protocolo: #{protocolo}    |    "
            f"Status: {status}"
        )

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

        html = self._montar_formulario_html(
            item,
            respostas,
        )

        navegador.setHtml(html)

        layout.addWidget(
            navegador,
            1,
        )

        self._add_vaccine_card_section(janela, layout, respostas, item)

        botoes = QHBoxLayout()
        botoes.addStretch()

        fechar = QPushButton("Fechar")
        fechar.setObjectName("secondaryButton")
        fechar.clicked.connect(janela.accept)

        botoes.addWidget(fechar)
        layout.addLayout(botoes)

        janela.exec()

    def _add_vaccine_card_section(self, janela, layout, respostas, item):
        section = QWidget()
        section.setObjectName("cardAttachmentSection")
        section_layout = QVBoxLayout(section)
        section_layout.setContentsMargins(14, 12, 14, 12)
        section_layout.setSpacing(8)

        title = QLabel("Cartão de vacinação")
        title.setObjectName("dialogSectionTitle")
        section_layout.addWidget(title)

        links = self._get_cartao_vacinacao_links(respostas, item)
        if not links:
            missing = QLabel("Nenhum cartão de vacinação anexado")
            missing.setObjectName("muted")
            section_layout.addWidget(missing)
            layout.addWidget(section)
            return

        content = QHBoxLayout()
        content.setSpacing(12)

        preview = QLabel("Carregando imagem...")
        preview.setObjectName("cardAttachmentPreview")
        preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview.setFixedSize(220, 120)
        preview.setWordWrap(True)
        content.addWidget(preview)

        actions = QVBoxLayout()
        open_original = QPushButton("Abrir arquivo original")
        open_original.setObjectName("secondaryButton")
        open_original.clicked.connect(
            lambda checked=False, url=QUrl(links[0]):
            self._open_original_card(url)
        )
        actions.addWidget(open_original)

        enlarge = QPushButton("Ampliar imagem")
        enlarge.setObjectName("secondaryButton")
        enlarge.setEnabled(False)
        actions.addWidget(enlarge)
        actions.addStretch()
        content.addLayout(actions)
        content.addStretch()
        section_layout.addLayout(content)
        layout.addWidget(section)

        image_state = {"pixmap": None}
        enlarge.clicked.connect(
            lambda checked=False:
            self._show_card_image(image_state["pixmap"])
        )

        manager = QNetworkAccessManager(janela)
        manager.finished.connect(
            lambda reply:
            self._finish_card_preview(reply, preview, enlarge, image_state)
        )
        manager.get(
            QNetworkRequest(self._card_preview_url(links[0]))
        )

    @staticmethod
    def _get_cartao_vacinacao_links(respostas, item=None):
        sources = [respostas]
        if isinstance(item, dict):
            sources.append(
                {
                    key: value
                    for key, value in item.items()
                    if key != "respostas_formulario"
                }
            )

        for source in sources:
            if not isinstance(source, dict):
                continue

            for key, value in source.items():
                normalized_key = unicodedata.normalize(
                    "NFKD", str(key)
                ).encode("ascii", "ignore").decode("ascii").lower()
                normalized_key = re.sub(r"[^a-z0-9]", "", normalized_key)
                if "cartao" not in normalized_key or "vacin" not in normalized_key:
                    continue

                values = value if isinstance(value, list) else [value]
                links = []
                for answer in values:
                    if isinstance(answer, dict):
                        answer = next(
                            (
                                answer[key]
                                for key in (
                                    "url",
                                    "file_url",
                                    "link",
                                    "id",
                                    "file_id",
                                    "fileId",
                                )
                                if answer.get(key)
                            ),
                            "",
                        )

                    text = str(answer or "")
                    candidates = re.findall(
                        r"https?://[^\s,;]+",
                        text,
                        re.IGNORECASE,
                    )
                    if not candidates and re.fullmatch(r"[A-Za-z0-9_-]{10,}", text):
                        candidates = [text]

                    for candidate in candidates:
                        candidate = candidate.rstrip(").]}>'\"")
                        if re.fullmatch(r"[A-Za-z0-9_-]{10,}", candidate):
                            drive_url = QUrl("https://drive.google.com/open")
                            query = QUrlQuery()
                            query.addQueryItem("id", candidate)
                            drive_url.setQuery(query)
                            links.append(drive_url.toString())
                            continue

                        url = QUrl(candidate)
                        if (
                            url.isValid()
                            and url.scheme().lower() == "https"
                            and url.host().lower()
                            in {
                                "drive.google.com",
                                "www.drive.google.com",
                                "docs.google.com",
                            }
                        ):
                            links.append(url.toString())

                if links:
                    return list(dict.fromkeys(links))

        return []

    @staticmethod
    def _card_preview_url(card_url):
        url = QUrl(card_url)
        if url.host().lower() not in {
            "drive.google.com",
            "www.drive.google.com",
        }:
            return url

        file_id = QUrlQuery(url).queryItemValue("id")
        if not file_id:
            path_parts = url.path().split("/")
            if "d" in path_parts:
                file_index = path_parts.index("d") + 1
                if file_index < len(path_parts):
                    file_id = path_parts[file_index]
        if not re.fullmatch(r"[A-Za-z0-9_-]{10,}", file_id or ""):
            return url

        download_url = QUrl("https://drive.google.com/uc")
        query = QUrlQuery()
        query.addQueryItem("export", "download")
        query.addQueryItem("id", file_id)
        download_url.setQuery(query)
        return download_url

    @staticmethod
    def _finish_card_preview(reply, preview, enlarge, image_state):
        if reply.error() != QNetworkReply.NetworkError.NoError:
            preview.setText(
                "Não foi possível exibir a imagem. "
                "Use o arquivo original."
            )
            reply.deleteLater()
            return

        pixmap = QPixmap()
        if not pixmap.loadFromData(bytes(reply.readAll())):
            preview.setText(
                "O anexo não pôde ser exibido como imagem. "
                "Use o arquivo original."
            )
            reply.deleteLater()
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
        enlarge.setEnabled(True)
        reply.deleteLater()

    def _show_card_image(self, pixmap):
        if pixmap is None or pixmap.isNull():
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
            960 / pixmap.width(),
            720 / pixmap.height(),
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

        close = QPushButton("Fechar")
        close.setObjectName("secondaryButton")
        close.clicked.connect(window.accept)
        layout.addWidget(close, alignment=Qt.AlignmentFlag.AlignRight)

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

    def _montar_formulario_html(
        self,
        item,
        respostas,
    ):
        secoes = [
            (
                "1. Identificação e Contato",
                [
                    (
                        "Nome completo",
                        [
                            "nome_completo",
                            "nome",
                            "Nome completo",
                        ],
                    ),
                    (
                        "Telefone/WhatsApp",
                        [
                            "telefone",
                            "whatsapp",
                            "telefone_whatsapp",
                            "Telefone/WhatsApp",
                        ],
                    ),
                    (
                        "Email",
                        [
                            "email",
                            "e_mail",
                            "Email",
                        ],
                    ),
                    (
                        "Idade",
                        [
                            "idade",
                            "Idade",
                        ],
                    ),
                    (
                        "Endereço",
                        [
                            "endereco",
                            "endereço",
                            "Endereco",
                            "Endereço",
                        ],
                    ),
                    (
                        "Bairro/Cidade",
                        [
                            "bairro_cidade",
                            "bairro",
                            "cidade",
                            "Bairro/Cidade",
                        ],
                    ),
                    (
                        "Instagram",
                        [
                            "instagram",
                            "Instagram",
                        ],
                    ),
                ],
            ),
            (
                "2. Moradia",
                [
                    (
                        "Mora em",
                        [
                            "mora_em",
                            "tipo_moradia",
                            "moradia_tipo",
                            "Mora em:",
                            "Mora em",
                        ],
                    ),
                    (
                        "Sua moradia é",
                        [
                            "moradia",
                            "situacao_moradia",
                            "tipo_residencia",
                            "Sua moradia é:",
                            "Sua moradia é",
                        ],
                    ),
                    (
                        "Se alugada, o proprietário permite animais?",
                        [
                            "proprietario_permite_animais",
                            "permite_animais",
                            "autorizacao_proprietario",
                            "Se alugada, o proprietário permite animais?",
                        ],
                    ),
                    (
                        "Sua residência é segura contra fuga do animal?",
                        [
                            "residencia_segura",
                            "segura_contra_fuga",
                            "seguranca_residencia",
                            "Sua residência é segura contra fuga do animal?",
                        ],
                    ),
                    (
                        "Tem quintal ou área externa?",
                        [
                            "quintal",
                            "area_externa",
                            "tem_quintal",
                            "Tem quintal ou área externa?",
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
                            "pessoas_moram",
                            "pessoas_concordam",
                            "concordancia_familiar",
                            "acordo_familiar",
                        ],
                    ),
                    (
                        "Detalhes sobre a convivência familiar",
                        [
                            "detalhes_familia",
                            "observacao_familia",
                            "observacoes_familia",
                        ],
                    ),
                    (
                        "Há crianças, idosos ou pessoas alérgicas a animais na sua casa?",
                        [
                            "criancas_idosos_alergicos",
                            "criancas_idosos_alergias",
                            "alergias",
                            "criancas_idosos",
                        ],
                    ),
                    (
                        "Quem será o responsável financeiro pelo animal?",
                        [
                            "responsavel_financeiro",
                            "responsavel_pelo_animal",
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
                            "experiencia_animais",
                            "ja_teve_animais",
                            "historico_animais",
                            "experiencia_com_animais",
                        ],
                    ),
                    (
                        "Atualmente tem outros animais? Quantos e quais espécies?",
                        [
                            "animais_atualmente",
                            "outros_animais",
                            "quantidade_animais",
                            "animais_atuais",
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
                            "horas_animal_sozinho",
                            "tempo_sozinho",
                            "horas_sozinho",
                        ],
                    ),
                    (
                        "Tem veículo ou outro meio de levar o animal ao veterinário rapidamente em uma emergência?",
                        [
                            "veiculo_emergencia",
                            "meio_transporte",
                            "transporte_veterinario",
                            "transporte_emergencia",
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
                            "tipo_animal",
                            "tipo_animal_adotar",
                            "animal_desejado",
                            "tipo_adocao",
                        ],
                    ),
                    (
                        "Já viu um animal específico nas redes sociais que te interessou?",
                        [
                            "animal_especifico",
                            "animal_interesse",
                            "animal_redes_sociais",
                            "animal_especifico_interesse",
                        ],
                    ),
                    (
                        "Pretende castrar o animal?",
                        [
                            "pretende_castrar",
                            "castrar",
                            "castracao",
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
                            "valor_mensal",
                            "valor_mensal_cuidados",
                            "orcamento_mensal",
                            "valor_cuidados",
                        ],
                    ),
                    (
                        "Tem veterinário de confiança ou conhece planos de saúde pet?",
                        [
                            "veterinario_confianca",
                            "plano_saude_pet",
                            "veterinario_plano",
                            "veterinario",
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
                            "motivo_adocao",
                            "porque_adotar",
                            "por_que_adotar",
                            "motivo",
                        ],
                    ),
                    (
                        "Se o animal tivesse um comportamento inesperado ou ficasse doente com um tratamento caro, como você agiria?",
                        [
                            "comportamento_inesperado",
                            "tratamento_caro",
                            "como_agiria",
                            "situacao_dificil",
                            "comportamento_do_animal",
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
                            "consentimento_lgpd",
                            "lgpd",
                            "consentimento",
                            "aceite_lgpd",
                            "autorizacao_lgpd",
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
                    font-family: Arial;
                    color: #1F2924;
                }

                .section {
                    margin-top: 20px;
                    margin-bottom: 20px;
                }

                .section-title {
                    color: #2F5D50;
                    font-size: 17px;
                    font-weight: bold;
                    padding-bottom: 8px;
                    border-bottom: 2px solid #E6E2D8;
                    margin-bottom: 15px;
                }

                .question {
                    color: #1F2924;
                    font-size: 13px;
                    font-weight: bold;
                    margin-top: 12px;
                    margin-bottom: 4px;
                }

                .answer {
                    color: #4A5750;
                    background: #FCFBF8;
                    border: 1px solid #E6E2D8;
                    border-radius: 10px;
                    padding: 9px;
                    margin-bottom: 10px;
                }

                .empty {
                    color: #6E7B73;
                    font-style: italic;
                }

                .header-card {
                    background: #FCFBF8;
                    border: 1px solid #E6E2D8;
                    border-radius: 12px;
                    padding: 12px;
                    margin-bottom: 20px;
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

            html.append(
                '<div class="section">'
            )

            html.append(
                '<div class="section-title">'
                + self._html_escape(titulo)
                + "</div>"
            )

            for pergunta, chaves in campos:

                resposta = self._find_answer(
                    respostas,
                    chaves,
                )

                resposta_formatada = (
                    self._format_answer(
                        resposta
                    )
                )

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
                        + self._html_escape_multiline(
                            resposta_formatada
                        )
                        + "</div>"
                    )

            html.append("</div>")

        return "".join(html)

    @staticmethod
    def _find_answer(
        respostas,
        chaves,
    ):
        for chave in chaves:
            if chave in respostas:
                return respostas[chave]

        normalizadas = {}

        for chave, valor in respostas.items():

            chave_normalizada = (
                str(chave)
                .strip()
                .lower()
                .replace(" ", "_")
                .replace("-", "_")
            )

            normalizadas[chave_normalizada] = valor

        for chave in chaves:

            chave_normalizada = (
                str(chave)
                .strip()
                .lower()
                .replace(" ", "_")
                .replace("-", "_")
            )

            if chave_normalizada in normalizadas:
                return normalizadas[chave_normalizada]

        return None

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
        self._filter()

    def _filter(self):
        query = self.search.text().strip().lower()
        visible_count = 0

        for row in range(self.table.rowCount()):
            if row >= len(self.data):
                break
            
            item = self.data[row]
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

            should_show = match_status and match_query
            self.table.setRowHidden(row, not should_show)

            if should_show:
                visible_count += 1

        self.pagination.setText(
            f"Mostrando {visible_count} de {len(self.data)} formulários"
        )

    @staticmethod
    def _format_datetime(value):
        if not value:
            return "Data não informada"
        try:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            return dt.strftime("%d/%m/%Y às %H:%M")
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