from datetime import datetime, timezone
import json
import re
import unicodedata

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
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
from services.interessados_service import listar_interessados
from services.whatsapp import get_applicant_phone


class AdotantesPage(QWidget):
    def __init__(self, auto_load: bool = True):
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
        self.search.textChanged.connect(self._filter)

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
        self.table.verticalHeader().setDefaultSectionSize(58)

        widths = [
            34,
            230,
            230,
            240,
            125,
            140,
            110,
        ]

        for column, width in enumerate(widths):
            self.table.setColumnWidth(column, width)

        self.layout.addWidget(self.table, 1)

        self.pagination = QLabel(
            "Mostrando 0 de 0 adotantes"
        )
        self.pagination.setObjectName("pagination")

        self.layout.addWidget(
            self.pagination,
            alignment=Qt.AlignmentFlag.AlignRight,
        )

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
        self.table.setRowCount(len(self.data))

        for row, item in enumerate(self.data):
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

            # Ações (apenas edição de cadastro)
            self.table.setCellWidget(
                row,
                6,
                self._actions_cell(item),
            )

        self._filter()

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
        details.setSpacing(1)

        person = QLabel(name)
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
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(3)

        button = QPushButton("✏️")
        button.setToolTip("Editar cadastro")
        button.setObjectName("tableAction")
        button.clicked.connect(
            lambda checked=False, target=item: self._edit_adopter(target)
        )
        layout.addWidget(button)

        return cell

    def _edit_adopter(self, item):
        show_edit_record_dialog(self, item, self.load_data)

    def focar_adotante(self, item):
        if not isinstance(item, dict):
            return
        self._set_status("todos")
        termo = str(item.get("nome") or item.get("email") or "").strip()
        self.search.setText(termo)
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

    @staticmethod
    def _new_adopter():
        QMessageBox.information(
            None,
            "Novo adotante",
            "Cadastro de novo adotante.",
        )

    # =========================================================
    # FILTROS
    # =========================================================

    def _set_status(self, value):
        for key, button in self.status_buttons.items():
            button.setChecked(key == value)

        self.selected_status = value
        self._filter()

    def _filter(self):
        query = self.search.text().strip().lower()

        visible = 0

        for row, item in enumerate(self.data):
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

            show = status_match and text_match

            self.table.setRowHidden(
                row,
                not show,
            )

            if show:
                visible += 1

        self.pagination.setText(
            f"Mostrando {visible} de "
            f"{len(self.data)} adotantes"
        )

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