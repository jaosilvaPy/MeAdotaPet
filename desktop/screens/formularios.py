from datetime import datetime
import json
import logging
import re
import unicodedata

from PySide6.QtCore import QDate, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDateEdit,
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
from ui_styles import configure_table, create_action_button

logger = logging.getLogger(__name__)

class FormulariosPage(QWidget):

    def __init__(self, usuario=None):
        super().__init__()

        self.usuario = usuario or {}
        self.data = []
        self.selected_status = "todos"

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(24, 22, 24, 24)
        self.layout.setSpacing(14)

        self._build_heading()
        self._build_error_message()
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

    def _build_error_message(self):
        self.error_message = QLabel()
        self.error_message.setObjectName("error")
        self.error_message.setWordWrap(True)
        self.error_message.hide()
        self.layout.addWidget(self.error_message)

    def _build_kpis(self):
        container = QHBoxLayout()
        container.setSpacing(12)

        self.kpi_total = self._create_kpi(
            "Total de formulários",
            "0",
            "Recebidos",
            "#1D4ED8",
            "#EFF6FF",
        )

        self.kpi_novos = self._create_kpi(
            "Novos formulários",
            "0",
            "Recentes",
            "#0F766E",
            "#ECFDF5",
        )

        self.kpi_analise = self._create_kpi(
            "Em análise",
            "0",
            "Aguardando avaliação",
            "#B45309",
            "#FFFBEB",
        )

        self.kpi_aprovados = self._create_kpi(
            "Aprovados",
            "0",
            "Formulários aprovados",
            "#15803D",
            "#F0FDF4",
        )

        container.addWidget(self.kpi_total)
        container.addWidget(self.kpi_novos)
        container.addWidget(self.kpi_analise)
        container.addWidget(self.kpi_aprovados)

        self.layout.addLayout(container)

    @staticmethod
    def _create_kpi(label, value, badge, accent, accent_background):
        card = QWidget()
        card.setObjectName("homeKpi")
        card.setStyleSheet(
            "QWidget#homeKpi {"
            "background: #FFFFFF;"
            "border: 1px solid #E2E8F0;"
            "border-radius: 10px;"
            "}"
        )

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
        chip.setStyleSheet(
            f"color: {accent}; background: {accent_background}; "
            "border-radius: 9px; padding: 4px 8px; font-size: 10px;"
        )

        top.addWidget(chip)

        layout.addLayout(top)

        value_label = QLabel(value)
        value_label.setObjectName("value")
        value_label.setStyleSheet(
            f"color: {accent}; font-size: 30px; font-weight: 700;"
        )

        layout.addWidget(value_label)

        return card

    def _build_filters(self):
        filters = QWidget()
        filters.setObjectName("homeFilters")

        filters_layout = QVBoxLayout(filters)
        filters_layout.setContentsMargins(12, 10, 12, 10)
        filters_layout.setSpacing(8)

        layout = QHBoxLayout()
        layout.setSpacing(8)
        filters_layout.addLayout(layout)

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
        self.search.setMinimumWidth(220)
        self.search.setAccessibleName("Buscar formulários")
        self.search.setClearButtonEnabled(True)

        self.search.textChanged.connect(self._filter)

        layout.addWidget(self.search)

        self.clear_filters_button = QPushButton("Limpar filtros")
        self.clear_filters_button.setObjectName("secondaryButton")
        self.clear_filters_button.setAccessibleName("Limpar pesquisa e filtros")
        self.clear_filters_button.clicked.connect(self._clear_filters)
        layout.addWidget(self.clear_filters_button)

        period_layout = QHBoxLayout()
        period_layout.setSpacing(8)
        period_label = QLabel("Período de envio:")
        period_layout.addWidget(period_label)

        self.period_start_check = QCheckBox("De")
        self.period_start_check.toggled.connect(self._toggle_start_date)
        period_layout.addWidget(self.period_start_check)

        self.period_start = QDateEdit()
        self.period_start.setCalendarPopup(True)
        self.period_start.setDisplayFormat("dd/MM/yyyy")
        self.period_start.setDate(QDate.currentDate())
        self.period_start.setEnabled(False)
        self.period_start.setAccessibleName("Data inicial do período")
        self.period_start.dateChanged.connect(self._filter)
        period_layout.addWidget(self.period_start)

        self.period_end_check = QCheckBox("Até")
        self.period_end_check.toggled.connect(self._toggle_end_date)
        period_layout.addWidget(self.period_end_check)

        self.period_end = QDateEdit()
        self.period_end.setCalendarPopup(True)
        self.period_end.setDisplayFormat("dd/MM/yyyy")
        self.period_end.setDate(QDate.currentDate())
        self.period_end.setEnabled(False)
        self.period_end.setAccessibleName("Data final do período")
        self.period_end.dateChanged.connect(self._filter)
        period_layout.addWidget(self.period_end)
        period_layout.addStretch()
        filters_layout.addLayout(period_layout)

        self.layout.addWidget(filters)

        self.status_buttons["todos"].setChecked(True)

    def _toggle_start_date(self, enabled):
        self.period_start.setEnabled(enabled)
        self._filter()

    def _toggle_end_date(self, enabled):
        self.period_end.setEnabled(enabled)
        self._filter()

    def _clear_filters(self):
        self._set_status("todos")
        self.search.clear()
        self.period_start_check.setChecked(False)
        self.period_end_check.setChecked(False)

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

        configure_table(self.table, row_height=64)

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
            logger.exception("Falha ao carregar formulários recebidos.")
            self.error_message.setText(
                "Não foi possível carregar os formulários. "
                "Verifique a conexão e as permissões e tente novamente."
            )
            self.error_message.show()
            return

        self.error_message.hide()
        self._render_kpis()
        self._render_table()

    def _render_kpis(self):
        total = len(self.data)

        hoje = datetime.now().date()
        novos = 0

        for item in self.data:
            sent_at = self._parse_submission_date(item.get("created_at"))
            if sent_at == hoje:
                novos += 1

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
            checkbox.setAccessibleName(
                f"Selecionar formulário {item.get('protocolo') or item.get('id') or ''}"
            )
            checkbox_cell = QWidget()
            checkbox_layout = QHBoxLayout(checkbox_cell)
            checkbox_layout.setContentsMargins(0, 0, 0, 0)
            checkbox_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            checkbox_layout.addWidget(checkbox)

            self.table.setCellWidget(
                row,
                0,
                checkbox_cell,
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
                f"{self._format_answer(item.get('animal_interesse'))}\n"
                f"{self._format_answer(item.get('animal_detalhes'))}"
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
            self.table.item(row, 4).setTextAlignment(
                Qt.AlignmentFlag.AlignCenter
                | Qt.AlignmentFlag.AlignVCenter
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
            "color: #172033; font-weight: 700;"
        )

        description = QLabel(
            "Formulário recebido"
        )

        description.setStyleSheet(
            "color: #64748B; font-size: 10px;"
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

        name = FormulariosPage._format_answer(item.get("nome"))

        avatar = QLabel(
            name[:1].upper()
        )

        avatar.setFixedSize(36, 36)
        avatar.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        avatar.setStyleSheet(
            """
            color: #174EA6;
            background: #DCE8FF;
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
            "color: #131B2E; font-weight: 700;"
        )

        email = QLabel(
            FormulariosPage._format_answer(item.get("email"))
        )

        email.setStyleSheet(
            "color: #64748B; font-size: 10px;"
        )

        details.addWidget(person)
        details.addWidget(email)

        layout.addLayout(details)

        return cell

    @staticmethod
    def _status_badge(status):
        status = str(status or "não informado").strip().lower()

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
                "#166534",
                "#DCFCE7",
            ),
            "em_analise": (
                "#1D4ED8",
                "#DBEAFE",
            ),
            "recusado": (
                "#B91C1C",
                "#FEE2E2",
            ),
        }

        foreground, background = colors.get(
            status,
            (
                "#424751",
                "#EAEDFF",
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
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        status = str(item.get("status") or "").strip().lower()
        can_change_status = status == "em_analise"
        actions = []

        if self._can_view_details():
            actions.append(
                (
                    "view",
                    "Visualizar formulário",
                    lambda checked=False, target=item: self._view_form(target),
                    True,
                )
            )

        actions.extend(
            [
                (
                    "approve",
                    "Aprovar formulário",
                    lambda checked=False, target=item: self._approve_form(target),
                    can_change_status,
                ),
                (
                    "reject",
                    "Recusar formulário",
                    lambda checked=False, target=item: self._reject_form(target),
                    can_change_status,
                ),
            ]
        )

        for icon, tooltip, callback, enabled in actions:
            button = create_action_button(
                cell,
                icon,
                tooltip,
                callback,
                description=(
                    tooltip
                    if enabled
                    else f"{tooltip}. Disponível apenas para formulários em análise."
                ),
                accent="#15803D" if icon == "approve" else (
                    "#B91C1C" if icon == "reject" else None
                ),
                enabled=enabled,
            )
            layout.addWidget(button)

        return cell

    def _can_view_details(self):
        role = str(self.usuario.get("role") or "").strip().lower()
        return role in {"admin", "atendente"}

    def _view_form(self, item):
        if not self._can_view_details():
            QMessageBox.warning(
                self,
                "Acesso restrito",
                "A visualização de formulários está disponível para "
                "Administradores e Atendentes.",
            )
            return

        respostas = self._get_respostas(item)
        for campo in (
            "nome",
            "email",
            "telefone",
            "animal_interesse",
            "animal_detalhes",
        ):
            if item.get(campo) not in (None, ""):
                respostas.setdefault(campo, item[campo])

        janela = QDialog(self)

        janela.setWindowTitle(
            "Visualizar formulário - "
            f"{self._format_answer(item.get('nome'))}"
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
            self._format_answer(item.get("nome"))
        )

        title.setStyleSheet(
            """
            color: #172033;
            font-size: 22px;
            font-weight: 700;
            """
        )

        header_layout.addWidget(title)

        protocolo = item.get("protocolo") or item.get("id")

        raw_status = item.get("status")
        status = (
            str(raw_status).replace("_", " ").title()
            if raw_status
            else None
        )

        info = QLabel(
            f"Protocolo: #{self._format_answer(protocolo)}    |    "
            f"Status: {self._format_answer(status)}"
        )

        info.setStyleSheet(
            """
            color: #64748B;
            font-size: 12px;
            """
        )

        header_layout.addWidget(info)
        layout.addWidget(header)

        navegador = QTextBrowser()
        navegador.setOpenExternalLinks(False)
        navegador.setOpenLinks(False)

        navegador.setStyleSheet(
            """
            QTextBrowser {
                background: #FFFFFF;
                border: 1px solid #E5E9F0;
                border-radius: 10px;
                padding: 18px;
                color: #172033;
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

        cartao_section = QWidget()
        cartao_layout = QVBoxLayout(cartao_section)
        cartao_layout.setContentsMargins(0, 0, 0, 0)
        cartao_layout.setSpacing(6)

        cartao_title = QLabel("10. Documentos e anexos")
        cartao_title.setStyleSheet(
            "font-size: 17px; font-weight: 700; color: #1E5AA0;"
        )
        cartao_layout.addWidget(cartao_title)

        cartao_subtitle = QLabel("Cartão de vacinação")
        cartao_subtitle.setStyleSheet(
            "font-size: 13px; font-weight: 600; color: #172033;"
        )
        cartao_layout.addWidget(cartao_subtitle)

        cartao_links = self._get_cartao_vacinacao_links(respostas)
        if not cartao_links:
            cartao_message = (
                "O Forms registrou uma resposta para o cartão, mas não há "
                "uma URL HTTPS autorizada associada ao anexo. A integração "
                "atual não converte IDs de upload do Forms em arquivos "
                "privados acessíveis pelo aplicativo."
                if self._has_cartao_vacinacao(respostas)
                else "Não informado: nenhum cartão de vacinação foi "
                "identificado nas respostas recebidas."
            )
            unavailable = QLabel(cartao_message)
            unavailable.setWordWrap(True)
            unavailable.setObjectName("muted")
            cartao_layout.addWidget(unavailable)
        else:
            cartao_content = QHBoxLayout()
            cartao_content.setSpacing(12)

            preview = QLabel("Carregando imagem...")
            preview.setAccessibleName("Prévia do cartão de vacinação")
            preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
            preview.setFixedSize(220, 120)
            preview.setStyleSheet(
                "background: #F5F7FA; border: 1px solid #E5E9F0; "
                "border-radius: 8px; color: #64748B;"
            )
            cartao_content.addWidget(preview)

            cartao_actions = QVBoxLayout()
            abrir_arquivo = QPushButton("Abrir arquivo original")
            abrir_arquivo.setObjectName("secondaryButton")
            abrir_arquivo.clicked.connect(
                lambda checked=False, url=QUrl(cartao_links[0]):
                self._open_original_card(url)
            )
            cartao_actions.addWidget(abrir_arquivo)

            ampliar = QPushButton("Ampliar imagem")
            ampliar.setObjectName("secondaryButton")
            ampliar.setEnabled(False)
            cartao_actions.addWidget(ampliar)
            cartao_actions.addStretch()
            cartao_content.addLayout(cartao_actions)
            cartao_content.addStretch()
            cartao_layout.addLayout(cartao_content)

            image_state = {"pixmap": None}
            ampliar.clicked.connect(
                lambda checked=False:
                self._show_card_image(image_state["pixmap"])
            )

            manager = QNetworkAccessManager(janela)
            manager.finished.connect(
                lambda reply:
                self._finish_card_preview(reply, preview, ampliar, image_state)
            )
            request = QNetworkRequest(QUrl(cartao_links[0]))
            request.setTransferTimeout(15000)
            manager.get(request)

        layout.addWidget(cartao_section)

        botoes = QHBoxLayout()
        botoes.addStretch()

        fechar = QPushButton("Fechar")
        fechar.setObjectName("secondaryButton")
        fechar.clicked.connect(janela.accept)

        botoes.addWidget(fechar)
        layout.addLayout(botoes)

        janela.exec()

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
    def _get_cartao_vacinacao_links(respostas):
        for chave, valor in respostas.items():
            chave_normalizada = unicodedata.normalize(
                "NFKD", str(chave)
            ).encode("ascii", "ignore").decode("ascii").lower()
            chave_normalizada = re.sub(r"[^a-z0-9]", "", chave_normalizada)
            if "cartao" not in chave_normalizada or "vacin" not in chave_normalizada:
                continue

            valores = valor if isinstance(valor, list) else [valor]
            links = []
            for resposta in valores:
                if isinstance(resposta, dict):
                    resposta = resposta.get("url") or resposta.get("link") or ""
                for link in re.findall(
                    r"https?://[^\s,;]+",
                    str(resposta),
                    re.IGNORECASE,
                ):
                    link = link.rstrip(").]}>'\"")
                    url = QUrl(link)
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
                return links

        return []

    @staticmethod
    def _has_cartao_vacinacao(respostas):
        for chave, valor in respostas.items():
            if FormulariosPage._is_cartao_vacinacao_key(chave):
                if isinstance(valor, (list, dict)):
                    return any(
                        str(resposta).strip()
                        for resposta in (
                            valor.values()
                            if isinstance(valor, dict)
                            else valor
                        )
                        if resposta is not None
                    )
                return valor is not None and bool(str(valor).strip())
        return False

    @staticmethod
    def _finish_card_preview(reply, preview, ampliar, image_state):
        status_code = reply.attribute(
            QNetworkRequest.Attribute.HttpStatusCodeAttribute
        )
        if (
            reply.error() != QNetworkReply.NetworkError.NoError
            or (status_code is not None and status_code >= 400)
        ):
            preview.setText(
                "O arquivo não está acessível para esta sessão. "
                "Verifique o compartilhamento no Google Drive."
            )
            reply.deleteLater()
            return

        pixmap = QPixmap()
        if not pixmap.loadFromData(bytes(reply.readAll())):
            preview.setText(
                "O arquivo não pôde ser exibido como imagem. "
                "Use o arquivo original."
            )
            reply.deleteLater()
            return

        image_state["pixmap"] = pixmap
        preview.setText("")
        preview.setPixmap(
            pixmap.scaled(
                preview.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )
        ampliar.setEnabled(True)
        reply.deleteLater()

    def _show_card_image(self, pixmap):
        if pixmap is None:
            return

        janela = QDialog(self)
        janela.setWindowTitle("Cartão de vacinação")
        janela.resize(1000, 800)

        layout = QVBoxLayout(janela)
        visualizacao = QScrollArea()
        visualizacao.setWidgetResizable(True)

        imagem = QLabel()
        fator = min(
            2.0,
            960 / pixmap.width(),
            720 / pixmap.height(),
        )
        imagem.setPixmap(
            pixmap.scaled(
                max(1, round(pixmap.width() * fator)),
                max(1, round(pixmap.height() * fator)),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )
        imagem.setAlignment(Qt.AlignmentFlag.AlignCenter)
        visualizacao.setWidget(imagem)
        layout.addWidget(visualizacao)

        fechar = QPushButton("Fechar")
        fechar.setObjectName("secondaryButton")
        fechar.clicked.connect(janela.accept)
        layout.addWidget(fechar, alignment=Qt.AlignmentFlag.AlignRight)

        janela.exec()

    def _open_original_card(self, url):
        if not QDesktopServices.openUrl(url):
            QMessageBox.warning(
                self,
                "Cartão de vacinação",
                "Não foi possível abrir o arquivo original no navegador.",
            )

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
                        "O animal viverá preso/amarrado ou restrito exclusivamente a um canil?",
                        [
                            "animal_vivera_preso",
                            "animal_preso",
                            "restrito_a_canil",
                            "O animal viverá preso/amarrado ou restrito exclusivamente a um canil?",
                        ],
                    ),
                    (
                        "Onde o animal vai dormir?",
                        [
                            "onde_animal_dormir",
                            "onde_vai_dormir",
                            "Onde o animal vai dormir?",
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
                    (
                        "Como serão os passeios do animal?",
                        [
                            "passeios_animal",
                            "como_serao_os_passeios",
                            "Como serão os passeios do animal?",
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
                            "Já viu um animal específico nas redes sociais que te interessou? Qual?",
                            "animal_especifico",
                            "animal_redes_sociais",
                            "animal_especifico_interesse",
                        ],
                    ),
                    (
                        "Animal de interesse",
                        [
                            "animal_interesse",
                        ],
                    ),
                    (
                        "Detalhes do animal de interesse",
                        [
                            "animal_detalhes",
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
                    (
                        "Qual seria sua reação caso o animal tivesse um comportamento inesperado?",
                        [
                            "reacao_comportamento_inesperado",
                            "reacao_animal_comportamento",
                            "Qual seria sua reação caso o animal tivesse um comportamento inesperado (ex: destruísse um objeto, sujasse a casa, latisse/miasse muito)?",
                        ],
                    ),
                    (
                        "Se o animal precisasse de um tratamento veterinário de custo alto, o que você faria?",
                        [
                            "tratamento_veterinario_custo_alto",
                            "tratamento_custo_alto",
                            "Se o animal precisasse de um tratamento veterinário de custo alto (ex: cirurgia, doença crônica), o que você faria?",
                        ],
                    ),
                    (
                        "Se o animal fosse diagnosticado com uma doença grave e de tratamento longo, o que você faria?",
                        [
                            "doenca_grave_tratamento_longo",
                            "doenca_grave",
                            "Se o animal fosse diagnosticado com uma doença grave e de tratamento longo (ex: Leishmaniose/Calazar, Cinomose), o que você faria?",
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
                            "Declaro que tenho conhecimento sobre as condições da minha residência informadas acima (incluindo telas de proteção) e autorizo o tratamento dos meus dados pessoais e das respostas deste formulário para fins de análise de adoção, conforme a LGPD.",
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
                    color: #172033;
                }

                .section {
                    margin-top: 20px;
                    margin-bottom: 20px;
                }

                .section-title {
                    color: #1E5AA0;
                    font-size: 17px;
                    font-weight: bold;
                    padding-bottom: 8px;
                    border-bottom: 2px solid #E5E9F0;
                    margin-bottom: 15px;
                }

                .question {
                    color: #172033;
                    font-size: 13px;
                    font-weight: bold;
                    margin-top: 12px;
                    margin-bottom: 4px;
                }

                .answer {
                    color: #475569;
                    background: #F5F7FA;
                    border: 1px solid #E5E9F0;
                    border-radius: 7px;
                    padding: 9px;
                    margin-bottom: 10px;
                }

                .empty {
                    color: #94A3B8;
                    font-style: italic;
                }

                .header-card {
                    background: #F5F7FA;
                    border: 1px solid #E5E9F0;
                    border-radius: 10px;
                    padding: 12px;
                    margin-bottom: 20px;
                }
            </style>
            """
        )

        html.append('<div class="header-card">')

        html.append(
            "<b>Adotante:</b> "
            + self._html_escape(self._format_answer(item.get("nome")))
            + "<br>"
        )

        html.append(
            "<b>E-mail:</b> "
            + self._html_escape(self._format_answer(item.get("email")))
            + "<br>"
        )

        html.append(
            "<b>Protocolo:</b> "
            + self._html_escape(
                self._format_answer(item.get("protocolo") or item.get("id"))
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

        respostas_exibidas = set()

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
                chave_encontrada, resposta = self._find_answer_entry(
                    respostas,
                    chaves,
                )
                if chave_encontrada is not None:
                    respostas_exibidas.add(chave_encontrada)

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

        respostas_adicionais = [
            (chave, valor)
            for chave, valor in respostas.items()
            if chave not in respostas_exibidas
            and not self._is_cartao_vacinacao_key(chave)
        ]
        if respostas_adicionais:
            html.extend(
                [
                    '<div class="section">',
                    '<div class="section-title">Respostas adicionais</div>',
                ]
            )
            for pergunta, resposta in respostas_adicionais:
                resposta_formatada = self._format_answer(resposta)
                html.append(
                    '<div class="question">'
                    + self._html_escape(pergunta)
                    + "</div>"
                )
                css_class = (
                    "answer empty"
                    if resposta_formatada == "Não informado"
                    else "answer"
                )
                html.append(
                    f'<div class="{css_class}">'
                    + self._html_escape_multiline(resposta_formatada)
                    + "</div>"
                )
            html.append("</div>")

        return "".join(html)

    @staticmethod
    def _normalize_answer_key(chave):
        normalized = unicodedata.normalize("NFKD", str(chave))
        normalized = normalized.encode("ascii", "ignore").decode("ascii")
        return re.sub(r"[^a-z0-9]", "", normalized.lower())

    @classmethod
    def _is_cartao_vacinacao_key(cls, chave):
        normalized = cls._normalize_answer_key(chave)
        return "cartao" in normalized and "vacin" in normalized

    @classmethod
    def _find_answer_entry(cls, respostas, chaves):
        for chave in chaves:
            if chave in respostas:
                return chave, respostas[chave]

        normalizadas = {}
        for chave, valor in respostas.items():
            normalizadas[cls._normalize_answer_key(chave)] = (chave, valor)
        for chave in chaves:
            answer = normalizadas.get(cls._normalize_answer_key(chave))
            if answer is not None:
                return answer
        return None, None

    @staticmethod
    def _format_answer(resposta):
        if resposta is None:
            return "Não informado"

        if isinstance(resposta, str) and not resposta.strip():
            return "Não informado"

        if isinstance(resposta, bool):
            return "Sim" if resposta else "Não"

        if isinstance(resposta, list):
            valores = [
                FormulariosPage._format_answer(valor)
                for valor in resposta
            ]
            valores = [valor for valor in valores if valor != "Não informado"]
            if not valores:
                return "Não informado"
            return ", ".join(valores)

        if isinstance(resposta, dict):
            partes = [
                f"{chave}: {FormulariosPage._format_answer(valor)}"
                for chave, valor in resposta.items()
                if FormulariosPage._format_answer(valor) != "Não informado"
            ]
            if not partes:
                return "Não informado"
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
        start_date = self.period_start.date().toPython()
        end_date = self.period_end.date().toPython()

        for row in range(self.table.rowCount()):
            if row >= len(self.data):
                break

            item = self.data[row]
            status = str(item.get("status", "")).strip().lower()

            match_status = (
                self.selected_status == "todos"
                or status == self.selected_status
            )

            text_blob = " ".join([
                str(item.get("protocolo", "")),
                str(item.get("id", "")),
                str(item.get("nome", "")),
                str(item.get("email", "")),
                str(item.get("animal_interesse", "")),
                str(item.get("animal_detalhes", ""))
            ]).lower()
            match_query = not query or query in text_blob

            sent_at = self._parse_submission_date(item.get("created_at"))
            match_start = (
                not self.period_start_check.isChecked()
                or (sent_at is not None and sent_at >= start_date)
            )
            match_end = (
                not self.period_end_check.isChecked()
                or (sent_at is not None and sent_at <= end_date)
            )

            should_show = (
                match_status and match_query and match_start and match_end
            )
            self.table.setRowHidden(row, not should_show)

            if should_show:
                visible_count += 1

        self.pagination.setText(
            f"Mostrando {visible_count} de {len(self.data)} formulários"
        )

    @staticmethod
    def _parse_submission_date(value):
        if not value:
            return None
        try:
            submitted = datetime.fromisoformat(
                str(value).replace("Z", "+00:00")
            )
            if submitted.tzinfo is not None:
                submitted = submitted.astimezone()
            return submitted.date()
        except (ValueError, TypeError):
            return None

    @classmethod
    def _format_datetime(cls, value):
        if not value:
            return "Data não informada"
        try:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            if dt.tzinfo is not None:
                dt = dt.astimezone()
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
        self._change_form_status(item, "aprovado")

    def _reject_form(self, item):
        self._change_form_status(item, "recusado")

    def _change_form_status(self, item, target_status):
        if str(item.get("status") or "").strip().lower() != "em_analise":
            QMessageBox.information(
                self,
                "Formulário já atualizado",
                "Aprovação e recusa estão disponíveis apenas para "
                "formulários em análise.",
            )
            return

        protocolo = item.get("protocolo") or item.get("id") or "Não informado"
        action = "Aprovar" if target_status == "aprovado" else "Recusar"
        answer = QMessageBox.question(
            self,
            f"{action} formulário",
            f"{action} o formulário do protocolo #{protocolo}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        interessado_id = item.get("id")
        if not interessado_id:
            QMessageBox.warning(
                self,
                "Não foi possível atualizar",
                "Este formulário não possui identificador para atualização.",
            )
            return

        try:
            atualizar_status_interessado(interessado_id, target_status)
        except Exception:
            logger.exception(
                "Falha ao alterar status de formulário para %s.",
                target_status,
            )
            QMessageBox.warning(
                self,
                "Não foi possível atualizar",
                "O status não foi alterado. Verifique sua conexão e "
                "permissões e tente novamente.",
            )
            return

        QMessageBox.information(
            self,
            "Formulário atualizado",
            f"O formulário #{protocolo} foi "
            f"{'aprovado' if target_status == 'aprovado' else 'recusado'}.",
        )
        self.load_data()