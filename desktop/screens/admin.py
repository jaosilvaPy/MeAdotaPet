from datetime import date, datetime, timezone

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from services.funcionarios_service import (
    alterar_status_funcionario,
    autorizar_redefinicao_senha,
    listar_funcionarios,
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
        self.setMinimumWidth(460)
        self.setStyleSheet(
            """
            QDialog {
                background: #FFFFFF;
                color: #1F2924;
            }
            QLabel {
                color: #1F2924;
                background: transparent;
                font-weight: 600;
            }
            QLineEdit, QComboBox {
                background: #FFFFFF;
                color: #1F2924;
                border: 1px solid #E6E2D8;
                border-radius: 10px;
                padding: 9px 13px;
            }
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        form = QFormLayout()
        form.setSpacing(10)

        self.nome = QLineEdit(self.funcionario.get("nome", ""))
        self.email = QLineEdit(self.funcionario.get("email", ""))
        self.cargo = QLineEdit(self.funcionario.get("cargo") or "")
        self.role = QComboBox()
        for label, value in ROLES.items():
            self.role.addItem(label, value)
        current_role = self.funcionario.get("role", "atendente")
        self.role.setCurrentIndex(max(0, self.role.findData(current_role)))

        form.addRow("Nome:", self.nome)
        form.addRow("E-mail:", self.email)
        form.addRow("Cargo:", self.cargo)
        form.addRow("Perfil de acesso:", self.role)
        layout.addLayout(form)

        info_senha = QLabel(
            "Nota: O próprio funcionário definirá sua senha na primeira tentativa de login "
            "(ou quando a redefinição for autorizada pela Administração)."
        )
        info_senha.setWordWrap(True)
        info_senha.setStyleSheet(
            "color: #4A5750; font-size: 12px; font-weight: 400; padding-top: 4px;"
        )
        layout.addWidget(info_senha)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Salvar")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def dados(self):
        nome = self.nome.text().strip()
        email = self.email.text().strip()
        if not nome or not email or "@" not in email:
            raise ValueError("Informe um nome e um e-mail válido.")

        return {
            "nome": nome,
            "email": email,
            "cargo": self.cargo.text().strip(),
            "role": self.role.currentData(),
        }

    def accept(self):
        try:
            self.dados()
        except ValueError as error:
            QMessageBox.warning(self, "Dados inválidos", str(error))
            return
        super().accept()


class AdminPage(QWidget):
    usuario_atualizado = Signal(dict)

    def __init__(self, usuario):
        super().__init__()
        self.usuario = usuario or {}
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
            msg.setStyleSheet("color: #B83B2B; font-weight: bold; font-size: 15px;")
            layout.addWidget(msg)
            return

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 22, 28, 24)
        layout.setSpacing(16)

        heading = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(4)
        title = QLabel("Administração da Equipe")
        title.setObjectName("pageTitle")
        subtitle = QLabel(
            "Gerencie os funcionários da ONG, acompanhe solicitações de troca de senha e controle contas ativas ou desativadas."
        )
        subtitle.setObjectName("muted")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        heading.addLayout(titles)
        heading.addStretch()

        add = QPushButton("+  Adicionar funcionário")
        add.setObjectName("newButton")
        add.setCursor(Qt.CursorShape.PointingHandCursor)
        add.clicked.connect(self.adicionar_funcionario)
        heading.addWidget(add)
        layout.addLayout(heading)

        metrics = QHBoxLayout()
        metrics.setSpacing(12)
        self.metric_total, self.metric_total_value = self._create_metric(
            "FUNCIONÁRIOS ATIVOS", "0", "#2F5D50"
        )
        self.metric_admins, self.metric_admins_value = self._create_metric(
            "ADMINISTRADORES", "0", "#2F5D50"
        )
        self.metric_attendance, self.metric_attendance_value = self._create_metric(
            "ATENDIMENTO / VOLUNTÁRIOS", "0", "#2F5D50"
        )
        self.metric_requests, self.metric_requests_value = self._create_metric(
            "SOLICITAÇÕES DE SENHA", "0", "#C86D51"
        )
        metrics.addWidget(self.metric_total, 1)
        metrics.addWidget(self.metric_admins, 1)
        metrics.addWidget(self.metric_attendance, 1)
        metrics.addWidget(self.metric_requests, 1)
        layout.addLayout(metrics)

        if MOCK_MODE:
            notice = QLabel(
                "Modo de teste ativo: as alterações de equipe, status e senhas ficam salvas durante esta execução."
            )
            notice.setStyleSheet(
                "background: #E3EFEA; color: #2F5D50; border: 1px solid #B8D1C8; "
                "border-radius: 8px; padding: 10px 14px; font-size: 12px; font-weight: 600;"
            )
            layout.addWidget(notice)

        filters_frame = QFrame()
        filters_frame.setStyleSheet(
            "QFrame { background: #FCFBF8; border: 1px solid #E6E2D8; border-radius: 12px; }"
        )
        filters = QHBoxLayout(filters_frame)
        filters.setContentsMargins(14, 12, 14, 12)
        filters.setSpacing(12)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar funcionário por nome ou e-mail...")
        self.search.setClearButtonEnabled(True)
        self.search.setStyleSheet(
            "QLineEdit { background: #FFFFFF; color: #1F2924; border: 1px solid #E6E2D8; "
            "border-radius: 10px; padding: 9px 13px; font-size: 13px; }"
            "QLineEdit:focus { border: 1px solid #2F5D50; background: #FFFFFF; }"
        )
        self.search.textChanged.connect(self._aplicar_filtros)
        filters.addWidget(self.search, 3)

        self.status_filter = QComboBox()
        self.status_filter.addItem("Status: Todos (Ativos e Desativados)", "")
        self.status_filter.addItem("Status: Somente Ativos", "ativo")
        self.status_filter.addItem("Status: Somente Desativados", "inativo")
        self.status_filter.addItem("Status: Solicitaram troca de senha", "solicitou_senha")
        self.status_filter.setStyleSheet(
            "QComboBox { background: #FFFFFF; color: #1F2924; border: 1px solid #E6E2D8; "
            "border-radius: 10px; padding: 9px 13px; font-size: 13px; font-weight: 600; }"
        )
        self.status_filter.currentIndexChanged.connect(self._aplicar_filtros)
        filters.addWidget(self.status_filter, 2)

        self.role_filter = QComboBox()
        self.role_filter.addItem("Perfil: Todos os perfis", "")
        for label, value in ROLES.items():
            self.role_filter.addItem(f"Perfil: {label}", value)
        self.role_filter.setStyleSheet(
            "QComboBox { background: #FFFFFF; color: #1F2924; border: 1px solid #E6E2D8; "
            "border-radius: 10px; padding: 9px 13px; font-size: 13px; font-weight: 600; }"
        )
        self.role_filter.currentIndexChanged.connect(self._aplicar_filtros)
        filters.addWidget(self.role_filter, 2)

        refresh = QPushButton("Atualizar lista")
        refresh.setObjectName("secondaryButton")
        refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        refresh.clicked.connect(self.carregar_funcionarios)
        filters.addWidget(refresh)
        layout.addWidget(filters_frame)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        self.cards_container = QWidget()
        self.cards_container.setStyleSheet("background: transparent;")
        self.cards_layout = QVBoxLayout(self.cards_container)
        self.cards_layout.setContentsMargins(0, 4, 4, 12)
        self.cards_layout.setSpacing(12)
        self.scroll.setWidget(self.cards_container)
        layout.addWidget(self.scroll, 1)

        # Os funcionários são carregados sob demanda ao acessar a aba
        # de Administração, evitando bloquear a interface durante o login.
        self._aplicar_filtros()

    @staticmethod
    def _create_metric(caption, value, value_color="#2F5D50"):
        card = QFrame()
        card.setStyleSheet(
            "QFrame { background: #FCFBF8; border: 1px solid #E6E2D8; border-radius: 14px; }"
        )
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 12, 16, 12)
        card_layout.setSpacing(4)

        value_label = QLabel(value)
        value_label.setStyleSheet(
            f"border: none; background: transparent; color: {value_color}; font-size: 22px; font-weight: 800;"
        )
        caption_label = QLabel(caption)
        caption_label.setStyleSheet(
            "border: none; background: transparent; color: #4A5750; font-size: 11px; font-weight: 700;"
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

        # Sincroniza dados mais recentes do usuário autenticado caso esteja na lista
        if isinstance(self.usuario, dict):
            user_id = str(self.usuario.get("id") or "")
            user_email = str(self.usuario.get("email") or "").strip().lower()
            for f in self.funcionarios:
                if (user_id and str(f.get("id")) == user_id) or (
                    user_email and str(f.get("email", "")).strip().lower() == user_email
                ):
                    self.usuario.update(f)
                    self.usuario_atualizado.emit(self.usuario)
                    break

        ativos = [f for f in self.funcionarios if f.get("ativo", True)]
        total_admins = sum(
            funcionario.get("role") == "admin"
            for funcionario in ativos
        )
        total_atendimento = sum(
            funcionario.get("role") in {"atendente", "voluntario"}
            for funcionario in ativos
        )
        total_solicitacoes = sum(
            bool(funcionario.get("ativo", True))
            and bool(funcionario.get("solicitou_redefinicao_senha", False))
            and not bool(funcionario.get("deve_redefinir_senha", False))
            for funcionario in self.funcionarios
        )
        self.metric_total_value.setText(str(len(ativos)))
        self.metric_admins_value.setText(str(total_admins))
        self.metric_attendance_value.setText(str(total_atendimento))
        self.metric_requests_value.setText(str(total_solicitacoes))
        self._aplicar_filtros()

    def _limpar_cards(self):
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _aplicar_filtros(self, *_):
        termo = self.search.text().strip().casefold()
        role = self.role_filter.currentData()
        status_filtro = self.status_filter.currentData()

        funcionarios_visiveis = []
        for funcionario in self.funcionarios:
            ativo = funcionario.get("ativo", True)
            solicitou = bool(funcionario.get("solicitou_redefinicao_senha", False))
            if status_filtro == "ativo" and not ativo:
                continue
            if status_filtro == "inativo" and ativo:
                continue
            if status_filtro == "solicitou_senha" and not solicitou:
                continue
            if role and funcionario.get("role") != role:
                continue
            if termo and (
                termo not in str(funcionario.get("nome", "")).casefold()
                and termo not in str(funcionario.get("email", "")).casefold()
            ):
                continue
            funcionarios_visiveis.append(funcionario)

        self._limpar_cards()

        if not funcionarios_visiveis:
            vazio = QLabel("Nenhum funcionário encontrado para os filtros selecionados.")
            vazio.setAlignment(Qt.AlignmentFlag.AlignCenter)
            vazio.setStyleSheet(
                "background: #FCFBF8; color: #6E7B73; border: 1px dashed #E6E2D8; "
                "border-radius: 10px; padding: 32px; font-size: 14px; font-weight: 600;"
            )
            self.cards_layout.addWidget(vazio)
            self.cards_layout.addStretch()
            return

        for funcionario in funcionarios_visiveis:
            self.cards_layout.addWidget(self._criar_card_funcionario(funcionario))
        self.cards_layout.addStretch()

    @staticmethod
    def _criar_badge(texto, bg_color, text_color, border_color=None):
        badge = QLabel(str(texto))
        borda = border_color or bg_color
        badge.setStyleSheet(
            f"""
            QLabel {{
                background: {bg_color};
                color: {text_color};
                border: 1px solid {borda};
                border-radius: 12px;
                padding: 5px 12px;
                font-size: 12px;
                font-weight: 700;
            }}
            """
        )
        return badge

    def _criar_card_funcionario(self, funcionario):
        ativo = funcionario.get("ativo", True)
        deve_redefinir = bool(funcionario.get("deve_redefinir_senha", False))
        solicitou = bool(funcionario.get("solicitou_redefinicao_senha", False))

        card = QFrame()
        if solicitou and not deve_redefinir and ativo:
            card.setStyleSheet(
                "QFrame#empCard { background: #FFF5E5; border: 2px solid #C86D51; border-radius: 14px; }"
            )
        elif not ativo:
            card.setStyleSheet(
                "QFrame#empCard { background: #FCFBF8; border: 1px solid #E6E2D8; border-radius: 14px; }"
            )
        else:
            card.setStyleSheet(
                "QFrame#empCard { background: #FFFFFF; border: 1px solid #E6E2D8; border-radius: 14px; }"
            )
        card.setObjectName("empCard")

        row = QHBoxLayout(card)
        row.setContentsMargins(18, 16, 18, 16)
        row.setSpacing(16)

        # 1. Avatar + Identificação
        name = str(funcionario.get("nome") or "Usuário")
        parts = name.strip().split()
        initials = (
            (parts[0][0] + parts[-1][0]).upper()
            if len(parts) > 1
            else name[:2].upper()
        )
        avatar = QLabel(initials)
        avatar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        avatar.setFixedSize(48, 48)
        avatar_bg = "#E3EFEA" if ativo else "#EFECE5"
        avatar_fg = "#2F5D50" if ativo else "#6E7B73"
        avatar.setStyleSheet(
            f"background: {avatar_bg}; color: {avatar_fg}; border: none; "
            "border-radius: 12px; font-size: 15px; font-weight: 800;"
        )
        row.addWidget(avatar)

        info_col = QVBoxLayout()
        info_col.setSpacing(4)

        name_label = QLabel(name)
        name_label.setStyleSheet(
            "color: #1F2924; font-size: 15px; font-weight: 800; background: transparent; border: none;"
        )
        email_text = str(funcionario.get("email") or "Sem e-mail")
        cadastro_text = self._format_created_at(funcionario.get("created_at"))
        sub_label = QLabel(f"{email_text}  •  Cadastrado em {cadastro_text}")
        sub_label.setStyleSheet(
            "color: #4A5750; font-size: 12px; font-weight: 500; background: transparent; border: none;"
        )
        info_col.addWidget(name_label)
        info_col.addWidget(sub_label)

        # Linha de Badges (Status, Perfil, Cargo, Estado da Senha)
        badges_row = QHBoxLayout()
        badges_row.setSpacing(8)

        if ativo:
            badges_row.addWidget(
                self._criar_badge("● Ativo", "#E3EFEA", "#2F5D50", "#B8D1C8")
            )
        else:
            badges_row.addWidget(
                self._criar_badge("● Desativado", "#FBECE9", "#B83B2B", "#EFC2B9")
            )

        role = funcionario.get("role")
        role_names = {value: label for label, value in ROLES.items()}
        role_colors = {
            "admin": ("#E3EFEA", "#2F5D50", "#B8D1C8"),
            "atendente": ("#E3EFEA", "#2F5D50", "#B8D1C8"),
            "voluntario": ("#F6E5DF", "#8C3F27", "#EBD0C6"),
        }
        r_bg, r_fg, r_border = role_colors.get(
            role, ("#EFECE5", "#4A5750", "#E6E2D8")
        )
        badges_row.addWidget(
            self._criar_badge(f"Perfil: {role_names.get(role, 'Não definido')}", r_bg, r_fg, r_border)
        )

        cargo_texto = funcionario.get("cargo") or "Cargo não informado"
        badges_row.addWidget(
            self._criar_badge(
                f"Cargo: {cargo_texto}", "#EFECE5", "#4A5750", "#E6E2D8"
            )
        )

        if solicitou:
            badges_row.addWidget(
                self._criar_badge(
                    "🔔 Solicitou troca de senha"
                    if not deve_redefinir
                    else "🔑 Troca autorizada (aguardando usuário)",
                    "#FFF5E5" if not deve_redefinir else "#E3EFEA",
                    "#8C3F27" if not deve_redefinir else "#2F5D50",
                    "#C86D51" if not deve_redefinir else "#B8D1C8",
                )
            )

        badges_row.addStretch()
        info_col.addLayout(badges_row)
        row.addLayout(info_col, 1)

        # 2. Botões de Ação claros e legíveis
        actions_row = QHBoxLayout()
        actions_row.setSpacing(10)

        edit_button = QPushButton("Editar dados")
        edit_button.setCursor(Qt.CursorShape.PointingHandCursor)
        edit_button.setFixedHeight(38)
        edit_button.setStyleSheet(
            "QPushButton { background: #E3EFEA; color: #2F5D50; border: 1px solid #B8D1C8; "
            "border-radius: 8px; padding: 8px 14px; font-size: 12px; font-weight: 700; }"
            "QPushButton:hover { background: #B8D1C8; }"
        )
        edit_button.clicked.connect(
            lambda checked=False, employee_id=funcionario["id"]:
            self.editar_funcionario(employee_id)
        )
        actions_row.addWidget(edit_button)

        if solicitou:
            if deve_redefinir:
                reset_button = QPushButton("✓ Autorizado (aguardando troca)")
                reset_button.setEnabled(False)
                reset_button.setFixedHeight(38)
                reset_button.setStyleSheet(
                    "QPushButton { background: #E3EFEA; color: #2F5D50; border: 1px solid #B8D1C8; "
                    "border-radius: 8px; padding: 8px 14px; font-size: 12px; font-weight: 700; }"
                )
            else:
                reset_button = QPushButton("🔑 Autorizar pedido de senha")
                reset_button.setCursor(Qt.CursorShape.PointingHandCursor)
                reset_button.setEnabled(ativo)
                reset_button.setFixedHeight(38)
                reset_button.setStyleSheet(
                    "QPushButton { background: #C86D51; color: #FFFFFF; border: none; "
                    "border-radius: 8px; padding: 8px 16px; font-size: 12px; font-weight: 800; }"
                    "QPushButton:hover { background: #B55D42; }"
                    "QPushButton:disabled { background: #EFECE5; color: #6E7B73; }"
                )
                reset_button.clicked.connect(
                    lambda checked=False, employee_id=funcionario["id"]:
                    self.liberar_redefinicao_senha(employee_id)
                )
            actions_row.addWidget(reset_button)

        toggle_button = QPushButton("Desativar conta" if ativo else "Reativar conta")
        toggle_button.setCursor(Qt.CursorShape.PointingHandCursor)
        toggle_button.setFixedHeight(38)
        if ativo:
            toggle_button.setStyleSheet(
                "QPushButton { color: #B83B2B; background: #FBECE9; "
                "border: 1px solid #EFC2B9; border-radius: 8px; padding: 8px 14px; font-size: 12px; font-weight: 700; }"
                "QPushButton:hover { background: #F5D7D2; }"
            )
        else:
            toggle_button.setStyleSheet(
                "QPushButton { color: #2F5D50; background: #E3EFEA; "
                "border: 1px solid #B8D1C8; border-radius: 8px; padding: 8px 14px; font-size: 12px; font-weight: 700; }"
                "QPushButton:hover { background: #B8D1C8; }"
            )
        toggle_button.clicked.connect(
            lambda checked=False, employee_id=funcionario["id"]:
            self.alternar_status_funcionario(employee_id)
        )

        actions_row.addWidget(toggle_button)
        row.addLayout(actions_row)

        return card

    @staticmethod
    def _format_created_at(value):
        if not value:
            return "—"
        try:
            dt = datetime.fromisoformat(
                str(value).replace("Z", "+00:00")
            )
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            local_dt = dt.astimezone()
            return local_dt.strftime("%d/%m/%Y")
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

        # Sincroniza imediatamente caso o funcionário editado seja o usuário autenticado
        if isinstance(self.usuario, dict):
            user_id = str(self.usuario.get("id") or "")
            user_email = str(self.usuario.get("email") or "").strip().lower()
            if (funcionario_id and str(funcionario_id) == user_id) or (
                dados.get("email") and str(dados.get("email")).strip().lower() == user_email
            ):
                self.usuario.update(dados)
                self.usuario_atualizado.emit(self.usuario)

        self.carregar_funcionarios()

    def liberar_redefinicao_senha(self, funcionario_id):
        funcionario = next(
            (item for item in self.funcionarios if item["id"] == funcionario_id),
            None,
        )
        if not funcionario:
            return
        answer = QMessageBox.question(
            self,
            "Autorizar redefinição de senha",
            f"Autorizar que {funcionario.get('nome', 'este funcionário')} redefina "
            "a própria senha na próxima tentativa de login?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            autorizar_redefinicao_senha(funcionario["id"])
            QMessageBox.information(
                self,
                "Redefinição autorizada",
                f"A redefinição de senha foi liberada para {funcionario.get('nome')}.\n\n"
                "O próprio usuário poderá cadastrar a nova senha no próximo login.",
            )
        except Exception as error:
            QMessageBox.critical(
                self, "Erro ao autorizar redefinição", str(error)
            )
            return
        self.carregar_funcionarios()

    def alternar_status_funcionario(self, funcionario_id):
        funcionario = next(
            (item for item in self.funcionarios if item["id"] == funcionario_id),
            None,
        )
        if not funcionario:
            return
        ativo_atual = funcionario.get("ativo", True)
        novo_status = not ativo_atual
        acao = "desativar" if ativo_atual else "reativar"
        answer = QMessageBox.question(
            self,
            f"{acao.capitalize()} funcionário",
            f"Deseja {acao} o funcionário {funcionario.get('nome', '')}?\n\n"
            "O registro será mantido no histórico da equipe.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            alterar_status_funcionario(funcionario["id"], novo_status)
        except Exception as error:
            QMessageBox.critical(
                self, f"Erro ao {acao} funcionário", str(error)
            )
            return
        self.carregar_funcionarios()
