import logging

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QGraphicsDropShadowEffect,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app_resources import load_logo_pixmap
from screens.loading import autenticar_credenciais_usuario
from services.funcionarios_service import (
    redefinir_senha_autorizada,
    solicitar_redefinicao_senha,
    verificar_bloqueio_brute_force,
    verificar_status_redefinicao,
)
from services.supabase_client import (
    MOCK_MODE,
    listar_ongs,
    marca_ong_ativa,
    ong_ativa,
    selecionar_ong,
)


class RedefinirSenhaDialog(QDialog):
    def __init__(self, parent=None, email=""):
        super().__init__(parent)
        self.email = email
        self.senha_salva = None
        self.setWindowTitle("Redefinir senha de acesso")
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        info = QLabel(
            f"Defina uma nova senha para a conta:\n{email}\n\n"
            "Após confirmar, novas redefinições dependerão de autorização da Administração."
        )
        info.setWordWrap(True)
        info.setStyleSheet("color: #4A5750; font-size: 12px;")
        layout.addWidget(info)

        form = QFormLayout()
        self.nova_senha_input = QLineEdit()
        self.nova_senha_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.nova_senha_input.setPlaceholderText("Mínimo de 6 caracteres")

        self.confirmar_senha_input = QLineEdit()
        self.confirmar_senha_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirmar_senha_input.setPlaceholderText("Repita a nova senha")

        form.addRow("Nova senha", self.nova_senha_input)
        form.addRow("Confirmar senha", self.confirmar_senha_input)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Salvar nova senha")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def nova_senha(self):
        senha = self.nova_senha_input.text()
        confirmacao = self.confirmar_senha_input.text()
        if len(senha) < 6:
            raise ValueError("A nova senha deve ter pelo menos 6 caracteres.")
        if senha != confirmacao:
            raise ValueError("A confirmação da senha não confere.")
        return senha

    def accept(self):
        try:
            senha = self.nova_senha()
            redefinir_senha_autorizada(self.email, senha)
            self.senha_salva = senha
        except Exception as error:
            QMessageBox.warning(self, "Não foi possível redefinir a senha", str(error))
            return
        super().accept()


class LoginPage(QWidget):
    def __init__(self, on_success, on_start_login=None, on_ong_changed=None):
        super().__init__()

        self.on_success = on_success
        self.on_start_login = on_start_login
        # Chamado após trocar a ONG (ex.: MainWindow atualiza o título da janela)
        self.on_ong_changed = on_ong_changed
        self._em_redefinicao = False
        self._em_autenticacao = False

        self._build_ui()

    # =========================================================
    # INTERFACE
    # =========================================================

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card = QFrame()
        card.setObjectName("loginCard")
        card.setFixedWidth(420)

        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(31, 41, 36, 18))
        card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(38, 36, 38, 36)
        card_layout.setSpacing(11)

        # -----------------------------------------------------
        # Marca
        # -----------------------------------------------------

        logo = QLabel()
        logo.setObjectName("organizationLogo")
        logo.setFixedSize(100, 100)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setPixmap(load_logo_pixmap(QSize(100, 100)))
        card_layout.addWidget(
            logo,
            alignment=Qt.AlignmentFlag.AlignHCenter,
        )

        self.brand = QLabel(marca_ong_ativa("Abrace"))
        self.brand.setObjectName("loginBrand")
        self.brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.brand)

        app_name = QLabel("MEADOTAPET")
        app_name.setObjectName("loginAppName")
        app_name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(app_name)

        # -----------------------------------------------------
        # Título
        # -----------------------------------------------------

        title = QLabel("Bem-vindo de volta")
        title.setObjectName("loginTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(title)

        subtitle = QLabel(
            "Entre no painel para gerenciar os adotantes."
        )
        subtitle.setObjectName("loginSubtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setWordWrap(True)
        card_layout.addWidget(subtitle)

        # -----------------------------------------------------
        # Aviso de modo de teste / acesso livre
        # -----------------------------------------------------

        if MOCK_MODE:
            notice = QLabel(
                "Modo de teste ativo: use 'ana.admin@example.org' (Admin) "
                "ou 'bruno.atendimento@example.org' (Atendente). "
                "No 1º acesso, defina sua senha para entrar."
            )
        else:
            notice = QLabel(
                "Acesso restrito à equipe da ONG. O perfil e as permissões são "
                "validados diretamente na tabela usuarios_ong do Supabase."
            )

        notice.setObjectName("loginNotice")
        notice.setWordWrap(True)
        notice.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card_layout.addWidget(notice)

        # -----------------------------------------------------
        # ONG (cada ONG tem o próprio banco Supabase)
        # -----------------------------------------------------

        self.ong_label = QLabel("Selecione a ONG")
        self.ong_label.setObjectName("loginFieldLabel")
        card_layout.addWidget(self.ong_label)

        self.ong_select = QComboBox()
        self.ong_select.setObjectName("loginOngSelect")
        self.ong_select.setCursor(Qt.CursorShape.PointingHandCursor)
        self.ong_select.setToolTip(
            "Cada ONG tem o próprio banco de dados. Os dados exibidos após o "
            "login serão os da ONG selecionada."
        )
        ativa = ong_ativa()
        for ong in listar_ongs():
            rotulo = ong["nome"] if ong["disponivel"] else f"{ong['nome']} (indisponível)"
            self.ong_select.addItem(rotulo, ong["slug"])
            if ativa and ong["slug"] == ativa["slug"]:
                self.ong_select.setCurrentIndex(self.ong_select.count() - 1)
        self.ong_select.currentIndexChanged.connect(self._on_ong_alterada)
        card_layout.addWidget(self.ong_select)

        # Em modo de teste os dados são fictícios: não há banco para escolher
        if MOCK_MODE:
            self.ong_label.hide()
            self.ong_select.hide()

        # -----------------------------------------------------
        # E-mail
        # -----------------------------------------------------

        email_label = QLabel("E-mail")
        email_label.setObjectName("loginFieldLabel")
        card_layout.addWidget(email_label)

        self.email = QLineEdit()
        self.email.setObjectName("loginInput")
        self.email.setPlaceholderText("Digite seu e-mail")
        self.email.setClearButtonEnabled(True)

        card_layout.addWidget(self.email)

        # -----------------------------------------------------
        # Senha
        # -----------------------------------------------------

        password_label = QLabel("Senha")
        password_label.setObjectName("loginFieldLabel")
        card_layout.addWidget(password_label)

        self.password = QLineEdit()
        self.password.setObjectName("loginInput")
        self.password.setPlaceholderText("Digite sua senha")
        self.password.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        card_layout.addWidget(self.password)

        # -----------------------------------------------------
        # Erro
        # -----------------------------------------------------

        self.error = QLabel()
        self.error.setObjectName("loginError")
        self.error.setWordWrap(True)
        self.error.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.error.hide()

        card_layout.addWidget(self.error)

        # -----------------------------------------------------
        # Botões
        # -----------------------------------------------------

        self.login_button = QPushButton("Entrar")
        self.login_button.setObjectName("loginButton")
        self.login_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.login_button.setMinimumHeight(44)
        self.login_button.setAutoDefault(True)
        self.login_button.setDefault(True)
        self.login_button.clicked.connect(self.login)

        card_layout.addWidget(self.login_button)

        self.reset_button = QPushButton("Redefinir senha")
        self.reset_button.setObjectName("secondaryButton")
        self.reset_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reset_button.setMinimumHeight(38)
        self.reset_button.setAutoDefault(False)
        self.reset_button.setDefault(False)
        self.reset_button.clicked.connect(self.solicitar_redefinicao)

        card_layout.addWidget(self.reset_button)

        # Enter em qualquer campo de entrada inicia imediatamente o login
        self.email.returnPressed.connect(self.login)
        self.password.returnPressed.connect(self.login)

        # -----------------------------------------------------
        # Rodapé
        # -----------------------------------------------------

        footer = QLabel(
            "Acesso restrito à equipe da ONG"
        )
        footer.setObjectName("loginFooter")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card_layout.addWidget(footer)

        root.addWidget(card)

    # =========================================================
    # SELEÇÃO DA ONG / BANCO
    # =========================================================

    def _aplicar_ong_selecionada(self) -> bool:
        """Ativa o banco da ONG escolhida no seletor. Retorna False em caso de erro."""
        if MOCK_MODE:
            return True
        slug = self.ong_select.currentData()
        try:
            ong = selecionar_ong(slug)
        except Exception as error:
            logging.error("Falha ao selecionar o banco da ONG '%s': %s", slug, error)
            self._show_error(str(error), focus_email=True)
            return False
        self.brand.setText(ong["marca"])
        if callable(self.on_ong_changed):
            self.on_ong_changed()
        return True

    def _on_ong_alterada(self, _index):
        self.error.hide()
        self.error.clear()
        self._aplicar_ong_selecionada()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if self.focusWidget() is self.reset_button:
                self.solicitar_redefinicao()
            else:
                self.login()
            event.accept()
            return
        super().keyPressEvent(event)

    # =========================================================
    # REDEFINIÇÃO DE SENHA (1º ACESSO OU AUTORIZADA PELO ADMIN)
    # =========================================================

    def _executar_fluxo_redefinicao(self, email):
        self._em_autenticacao = False
        if self._em_redefinicao:
            return None
        self._em_redefinicao = True
        try:
            dialog = RedefinirSenhaDialog(self, email)
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return None
            self.password.clear()
            self.password.setFocus()
            QMessageBox.information(
                self,
                "Senha redefinida",
                "Sua nova senha foi cadastrada com sucesso! "
                "Agora digite sua nova senha no campo 'Senha' e clique em Entrar.",
            )
            return dialog.senha_salva
        finally:
            self._em_redefinicao = False

    def solicitar_redefinicao(self):
        if self._em_redefinicao or self._em_autenticacao:
            return
        email = self.email.text().strip()
        self.error.hide()
        self.error.clear()

        if not email:
            self._show_error("Informe seu e-mail para redefinir a senha.")
            return

        # A redefinição consulta o banco da ONG selecionada
        if not self._aplicar_ong_selecionada():
            return

        try:
            verificar_bloqueio_brute_force(email)
            status = verificar_status_redefinicao(email)
        except Exception as error:
            self._show_error(str(error))
            return

        if not status.get("deve_redefinir_senha", False):
            resposta = QMessageBox.question(
                self,
                "Solicitar redefinição à Administração",
                "A redefinição direta de senha só é permitida na primeira tentativa de login.\n\n"
                "Deseja enviar uma solicitação para que a Administração autorize a "
                "redefinição da sua senha?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes,
            )
            if resposta == QMessageBox.StandardButton.Yes:
                try:
                    solicitar_redefinicao_senha(email)
                    QMessageBox.information(
                        self,
                        "Solicitação enviada",
                        "Sua solicitação foi enviada para a Administração!\n"
                        "Assim que um administrador autorizar, você poderá redefinir sua senha aqui no login.",
                    )
                except Exception as error:
                    self._show_error(str(error))
            return

        self._executar_fluxo_redefinicao(email)

    # =========================================================
    # LOGIN
    # =========================================================

    def login(self):
        if self._em_redefinicao or self._em_autenticacao:
            return
        email = self.email.text().strip()
        password = self.password.text()

        self.error.hide()
        self.error.clear()

        if not email:
            self._show_error("Informe seu e-mail.", focus_email=True)
            return

        # Garante que autenticação e carga de dados usem o banco da ONG escolhida
        if not self._aplicar_ong_selecionada():
            return

        try:
            verificar_bloqueio_brute_force(email)
        except Exception as error:
            self._show_error(str(error))
            return

        # Se integrado ao MainWindow com transição imediata para LoadingPage,
        # transfere a tela no mesmo instante (0ms) e executa autenticação + carga em background
        if callable(self.on_start_login):
            self._em_autenticacao = True
            self.on_start_login(email, password)
            return

        # Fallback síncrono caso LoginPage seja instanciada isoladamente
        try:
            status = verificar_status_redefinicao(email)
            if status.get("deve_redefinir_senha", False):
                self._executar_fluxo_redefinicao(email)
                return
        except Exception as error:
            self._show_error(str(error))
            return

        if not password:
            self._show_error("Informe seu e-mail e sua senha.")
            return

        try:
            usuario_autenticado = autenticar_credenciais_usuario(email, password)
        except Exception as error:
            self._show_error(str(error))
            return

        try:
            self.on_success(usuario_autenticado)
        except Exception as error:
            logging.error(
                "Erro ao inicializar o painel principal após login: %s",
                error,
                exc_info=True,
            )
            self._show_error(
                "Erro ao abrir a tela principal do sistema. Verifique os logs da aplicação."
            )

    # =========================================================
    # ERRO E RETORNO DE FALHA DE AUTENTICAÇÃO
    # =========================================================

    def exibir_erro_autenticacao(self, message: str):
        self._em_autenticacao = False
        self._show_error(message)

    def _show_error(self, message, focus_email: bool = False):
        self.error.setText(message)
        self.error.show()

        if "bloqueada por segurança" in str(message).lower():
            QMessageBox.critical(
                self,
                "Conta bloqueada por segurança",
                str(message),
            )

        if focus_email:
            self.email.setFocus()
        else:
            self.password.clear()
            self.password.setFocus()
