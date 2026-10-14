from datetime import date

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHeaderView,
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

from services.funcionarios_service import (
    listar_funcionarios,
    remover_funcionario,
    salvar_funcionario,
)
from services.supabase_client import MOCK_MODE

ROLES = {
    "Administrador": "admin",
    "Atendente": "atendente",
    "Voluntário": "voluntario",
}


class FuncionarioDialog(QDialog):
    def __init__(self, parent=None, funcionario=None):
        super().__init__(parent)
        self.funcionario = funcionario or {}
        self.setWindowTitle(
            "Editar funcionário" if funcionario else "Adicionar funcionário"
        )
        self.setMinimumWidth(440)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.nome = QLineEdit(self.funcionario.get("nome", ""))
        self.email = QLineEdit(self.funcionario.get("email", ""))
        self.cargo = QLineEdit(self.funcionario.get("cargo") or "")
        self.role = QComboBox()
        for label, value in ROLES.items():
            self.role.addItem(label, value)
        current_role = self.funcionario.get("role", "atendente")
        self.role.setCurrentIndex(max(0, self.role.findData(current_role)))

        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setPlaceholderText(
            "Obrigatória para novo funcionário" if not funcionario
            else "Deixe em branco para manter a senha atual"
        )

        form.addRow("Nome", self.nome)
        form.addRow("E-mail", self.email)
        form.addRow("Cargo", self.cargo)
        form.addRow("Perfil de acesso", self.role)
        form.addRow("Senha inicial / nova senha", self.password)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def dados(self):
        nome = self.nome.text().strip()
        email = self.email.text().strip()
        if not nome or not email or "@" not in email:
            raise ValueError("Informe um nome e um e-mail válido.")

        password = self.password.text()
        if not self.funcionario and not password:
            raise ValueError("Informe uma senha inicial para o funcionário.")

        dados = {
            "nome": nome,
            "email": email,
            "cargo": self.cargo.text().strip(),
            "role": self.role.currentData(),
        }
        if password:
            dados["password"] = password
        return dados

    def accept(self):
        try:
            self.dados()
        except ValueError as error:
            QMessageBox.warning(self, "Dados inválidos", str(error))
            return
        super().accept()


class AdminPage(QWidget):
    def __init__(self, usuario):
        super().__init__()
        self.usuario = usuario
        self.funcionarios = []

        is_admin = (
            isinstance(usuario, dict)
            and str(usuario.get("role") or "").strip().lower() == "admin"
        )
        if not is_admin:
            layout = QVBoxLayout(self)
            layout.setContentsMargins(24, 20, 24, 24)
            msg = QLabel(
                "Acesso restrito: apenas funcionários com perfil 'admin' "
                "na tabela usuarios_ong podem acessar esta página."
            )
            msg.setStyleSheet("color: #E03131; font-weight: bold; font-size: 15px;")
            layout.addWidget(msg)
            return

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 24)
        layout.setSpacing(16)

        heading = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(4)
        title = QLabel("Administração da equipe")
        title.setObjectName("pageTitle")
        subtitle = QLabel(
            "Filtre por perfil e gerencie os acessos dos funcionários da ONG."
        )
        subtitle.setObjectName("muted")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        heading.addLayout(titles)
        heading.addStretch()

        add = QPushButton("+  Adicionar funcionário")
        add.setObjectName("newButton")
        add.clicked.connect(self.adicionar_funcionario)
        heading.addWidget(add)
        layout.addLayout(heading)

        metrics = QHBoxLayout()
        metrics.setSpacing(10)
        self.metric_total, self.metric_total_value = self._create_metric(
            "EQUIPE", "0"
        )
        self.metric_admins, self.metric_admins_value = self._create_metric(
            "ADMINISTRADORES", "0"
        )
        self.metric_attendance, self.metric_attendance_value = self._create_metric(
            "ATENDIMENTO", "0"
        )
        metrics.addWidget(self.metric_total, 1)
        metrics.addWidget(self.metric_admins, 1)
        metrics.addWidget(self.metric_attendance, 1)
        metrics.addStretch(2)
        layout.addLayout(metrics)

        if MOCK_MODE:
            notice = QLabel(
                "Modo de teste: alterações ficam apenas nesta execução."
            )
            notice.setObjectName("loginNotice")
            layout.addWidget(notice)

        filters = QHBoxLayout()
        filters.setSpacing(12)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar por nome ou e-mail...")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._aplicar_filtros)
        filters.addWidget(self.search, 3)

        self.role_filter = QComboBox()
        self.role_filter.addItem("Todos os perfis", "")
        for label, value in ROLES.items():
            self.role_filter.addItem(label, value)
        self.role_filter.currentIndexChanged.connect(self._aplicar_filtros)
        filters.addWidget(self.role_filter, 1)

        refresh = QPushButton("Atualizar")
        refresh.setObjectName("secondaryButton")
        refresh.clicked.connect(self.carregar_funcionarios)
        filters.addWidget(refresh)
        layout.addLayout(filters)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["USUÁRIO", "CARGO", "PERFIL", "DATA DE CADASTRO", "GERENCIAR"]
        )
        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(False)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(76)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        header.setStretchLastSection(False)
        self.table.setColumnWidth(0, 320)
        self.table.setColumnWidth(1, 145)
        self.table.setColumnWidth(2, 145)
        self.table.setColumnWidth(3, 170)
        self.table.setColumnWidth(4, 250)
        self.table.setStyleSheet(
            """
            QTableWidget {
                background: #FFFFFF;
                border: 1px solid #E5E9F0;
                border-radius: 10px;
                color: #172033;
                selection-background-color: #F1F5F9;
            }
            QHeaderView::section {
                background: #F8FAFC;
                color: #64748B;
                border: none;
                border-bottom: 1px solid #E5E9F0;
                padding: 12px 14px;
                font-size: 10px;
                font-weight: 700;
            }
            """
        )
        self.table.verticalScrollBar().setStyleSheet(
            """
            QScrollBar:vertical {
                background: #F8FAFC;
                width: 10px;
                margin: 2px;
                border: none;
            }
            QScrollBar::handle:vertical {
                background: #CBD5E1;
                min-height: 28px;
                border-radius: 5px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0;
            }
            """
        )
        layout.addWidget(self.table, 1)

        self.carregar_funcionarios()

    @staticmethod
    def _create_metric(caption, value):
        card = QWidget()
        card.setStyleSheet(
            "background: #FFFFFF; border: 1px solid #E5E9F0; "
            "border-radius: 10px;"
        )
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(14, 10, 14, 10)
        card_layout.setSpacing(2)

        value_label = QLabel(value)
        value_label.setStyleSheet(
            "border: none; color: #1E5AA0; font-size: 20px; font-weight: 700;"
        )
        caption_label = QLabel(caption)
        caption_label.setStyleSheet(
            "border: none; color: #64748B; font-size: 10px; font-weight: 700;"
        )
        card_layout.addWidget(value_label)
        card_layout.addWidget(caption_label)
        return card, value_label

    def carregar_funcionarios(self):
        try:
            self.funcionarios = listar_funcionarios()
        except Exception as error:
            QMessageBox.critical(self, "Erro ao carregar equipe", str(error))
            return

        total_admins = sum(
            funcionario.get("role") == "admin"
            for funcionario in self.funcionarios
        )
        total_atendimento = sum(
            funcionario.get("role") in {"atendente", "voluntario"}
            for funcionario in self.funcionarios
        )
        self.metric_total_value.setText(str(len(self.funcionarios)))
        self.metric_admins_value.setText(str(total_admins))
        self.metric_attendance_value.setText(str(total_atendimento))
        self._aplicar_filtros()

    def _aplicar_filtros(self, *_):
        termo = self.search.text().strip().casefold()
        role = self.role_filter.currentData()
        funcionarios_visiveis = [
            funcionario
            for funcionario in self.funcionarios
            if (not role or funcionario.get("role") == role)
            and (
                not termo
                or termo in str(funcionario.get("nome", "")).casefold()
                or termo in str(funcionario.get("email", "")).casefold()
            )
        ]
        self.table.setRowCount(len(funcionarios_visiveis))
        role_names = {value: label for label, value in ROLES.items()}
        for row, funcionario in enumerate(funcionarios_visiveis):
            self.table.setRowHeight(row, 76)
            self.table.setCellWidget(row, 0, self._create_user_cell(funcionario))
            self.table.setCellWidget(
                row,
                1,
                self._create_tag_cell(
                    funcionario.get("cargo") or "Cargo não definido",
                    "#F1F5F9",
                    "#475569",
                ),
            )
            role = funcionario.get("role")
            role_colors = {
                "admin": ("#EEF2FF", "#4338CA"),
                "atendente": ("#ECFDF5", "#047857"),
                "voluntario": ("#FFF7ED", "#C2410C"),
            }
            role_background, role_foreground = role_colors.get(
                role, ("#F1F5F9", "#475569")
            )
            self.table.setCellWidget(
                row,
                2,
                self._create_tag_cell(
                    role_names.get(role, "Não definido"),
                    role_background,
                    role_foreground,
                ),
            )
            created_at = QTableWidgetItem(
                self._format_created_at(funcionario.get("created_at"))
            )
            created_at.setTextAlignment(
                Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter
            )
            created_at.setForeground(Qt.GlobalColor.darkGray)
            self.table.setItem(row, 3, created_at)

            actions = QWidget()
            actions_layout = QHBoxLayout(actions)
            actions_layout.setContentsMargins(8, 4, 8, 4)
            actions_layout.setSpacing(8)

            edit_button = QPushButton("Editar")
            edit_button.setObjectName("secondaryButton")
            edit_button.setFixedSize(82, 38)
            edit_button.clicked.connect(
                lambda checked=False, employee_id=funcionario["id"]:
                self.editar_funcionario(employee_id)
            )
            remove_button = QPushButton("Remover")
            remove_button.setObjectName("logoutButton")
            remove_button.setFixedSize(92, 38)
            remove_button.setStyleSheet(
                "QPushButton { color: #BA1A1A; background: #FFF5F5; "
                "border: 1px solid #FFD1D1; border-radius: 8px; padding: 6px; }"
                "QPushButton:hover { background: #FEE2E2; }"
            )
            remove_button.clicked.connect(
                lambda checked=False, employee_id=funcionario["id"]:
                self.excluir_funcionario(employee_id)
            )
            actions_layout.addWidget(edit_button)
            actions_layout.addWidget(remove_button)
            actions_layout.addStretch()
            self.table.setCellWidget(row, 4, actions)

    @staticmethod
    def _create_tag_cell(text, background, foreground):
        cell = QWidget()
        layout = QHBoxLayout(cell)
        layout.setContentsMargins(12, 4, 8, 4)
        layout.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)

        tag = QLabel(str(text))
        tag.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tag.setStyleSheet(
            f"""
            QLabel {{
                color: {foreground};
                background: {background};
                border: 1px solid {background};
                border-radius: 12px;
                padding: 6px 11px;
                font-size: 11px;
                font-weight: 700;
            }}
            """
        )
        layout.addWidget(tag)
        return cell

    @staticmethod
    def _create_user_cell(funcionario):
        cell = QWidget()
        row = QHBoxLayout(cell)
        row.setContentsMargins(10, 4, 10, 4)
        row.setSpacing(12)

        name = str(funcionario.get("nome") or "Usuário")
        parts = name.strip().split()
        initials = (
            (parts[0][0] + parts[-1][0]).upper()
            if len(parts) > 1
            else name[:2].upper()
        )
        avatar = QLabel(initials)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setFixedSize(42, 42)
        avatar.setStyleSheet(
            "background: #EAF0FA; color: #1E5AA0; border: none; "
            "border-radius: 12px; font-weight: 700;"
        )
        row.addWidget(avatar)

        details = QVBoxLayout()
        details.setContentsMargins(0, 0, 0, 0)
        details.setSpacing(2)
        name_label = QLabel(name)
        name_label.setStyleSheet(
            "border: none; background: transparent; font-weight: 700;"
        )
        email_label = QLabel(str(funcionario.get("email") or ""))
        email_label.setStyleSheet(
            "border: none; background: transparent; color: #64748B; font-size: 11px;"
        )
        details.addWidget(name_label)
        details.addWidget(email_label)
        row.addLayout(details, 1)
        return cell

    @staticmethod
    def _format_created_at(value):
        if not value:
            return "—"
        try:
            parsed_date = date.fromisoformat(
                str(value).replace("Z", "+00:00")[:10]
            )
            return parsed_date.strftime("%d/%m/%Y")
        except (TypeError, ValueError):
            return str(value)[:10].replace("-", "/")

    def adicionar_funcionario(self):
        dialog = FuncionarioDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._salvar(dialog.dados())

    def editar_funcionario(self, funcionario_id):
        funcionario = next(
            (item for item in self.funcionarios if item["id"] == funcionario_id),
            None,
        )
        if not funcionario:
            return
        dialog = FuncionarioDialog(self, funcionario)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._salvar(dialog.dados(), funcionario["id"])

    def _salvar(self, dados, funcionario_id=None):
        try:
            salvar_funcionario(dados, funcionario_id)
        except Exception as error:
            QMessageBox.critical(self, "Erro ao salvar funcionário", str(error))
            return
        self.carregar_funcionarios()

    def excluir_funcionario(self, funcionario_id):
        funcionario = next(
            (item for item in self.funcionarios if item["id"] == funcionario_id),
            None,
        )
        if not funcionario:
            return
        answer = QMessageBox.question(
            self,
            "Remover funcionário",
            f"Remover o acesso de {funcionario.get('nome', 'este funcionário')}? "
            "Esta ação não pode ser desfeita.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            remover_funcionario(funcionario["id"])
        except Exception as error:
            QMessageBox.critical(self, "Erro ao remover funcionário", str(error))
            return
        self.carregar_funcionarios()
