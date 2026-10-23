import logging

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app_resources import load_logo_pixmap
from services.funcionarios_service import (
    autenticar_funcionario_mock,
    redefinir_senha_autorizada,
    solicitar_redefinicao_senha,
    verificar_status_redefinicao,
)
from services.supabase_client import MOCK_MODE, supabase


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
        info.setStyleSheet("color: #475569; font-size: 12px;")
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
    def __init__(self, on_success):
        super().__init__()

        self.on_success = on_success
        self._em_redefinicao = False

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

        brand = QLabel("Abrace")
        brand.setObjectName("loginBrand")
        brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(brand)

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

        button = QPushButton("Entrar")
        button.setObjectName("loginButton")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setMinimumHeight(44)
        button.setAutoDefault(False)
        button.setDefault(False)
        button.clicked.connect(self.login)

        card_layout.addWidget(button)

        reset_button = QPushButton("Redefinir senha")
        reset_button.setObjectName("secondaryButton")
        reset_button.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_button.setMinimumHeight(38)
        reset_button.setAutoDefault(False)
        reset_button.setDefault(False)
        reset_button.clicked.connect(self.solicitar_redefinicao)

        card_layout.addWidget(reset_button)

        # Enter para entrar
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
    # REDEFINIÇÃO DE SENHA (1º ACESSO OU AUTORIZADA PELO ADMIN)
    # =========================================================

    def _executar_fluxo_redefinicao(self, email):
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
        if self._em_redefinicao:
            return
        email = self.email.text().strip()
        self.error.hide()
        self.error.clear()

        if not email:
            self._show_error("Informe seu e-mail para redefinir a senha.")
            return

        try:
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
        if self._em_redefinicao:
            return
        email = self.email.text().strip()
        password = self.password.text()

        self.error.hide()
        self.error.clear()

        if not email:
            self._show_error("Informe seu e-mail.")
            return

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

        if MOCK_MODE:
            try:
                funcionario = autenticar_funcionario_mock(email, password)
            except Exception as error:
                self._show_error(str(error))
                return
            self.on_success(funcionario)
            return

        try:
            result = supabase.auth.sign_in_with_password(
                {
                    "email": email,
                    "password": password,
                }
            )
        except Exception as error:
            logging.error("Falha na autenticação Supabase: %s", error)
            self._show_error("E-mail ou senha inválidos.")
            return

        try:
            profile_response = (
                supabase.table("usuarios_ong")
                .select("id, nome, cargo, role, ativo, deve_redefinir_senha")
                .eq("id", str(result.user.id))
                .execute()
            )
            profile_data = profile_response.data or []
        except Exception as error:
            logging.error("Falha ao consultar perfil na tabela usuarios_ong: %s", error)
            self._show_error(
                "Não foi possível carregar as permissões do seu perfil. "
                "Tente novamente ou verifique sua conexão."
            )
            try:
                supabase.auth.sign_out()
            except Exception:
                pass
            return

        if not profile_data:
            logging.warning(
                "Usuário %s autenticado no Auth, mas sem linha em usuarios_ong.",
                result.user.id,
            )
            self._show_error(
                "Usuário autenticado, mas seu perfil não foi localizado na tabela 'usuarios_ong'. "
                "Contate o administrador da ONG para cadastrar seus dados de acesso."
            )
            try:
                supabase.auth.sign_out()
            except Exception:
                pass
            return

        profile = profile_data[0]
        if profile.get("ativo") is False:
            self._show_error(
                "Sua conta está desativada. Entre em contato com a Administração da ONG."
            )
            try:
                supabase.auth.sign_out()
            except Exception:
                pass
            return

        role = str(profile.get("role") or "").strip().lower()
        nome = profile.get("nome") or (
            result.user.email.split("@", 1)[0] if result.user.email else "Funcionário"
        )
        cargo = profile.get("cargo") or ("Administrador(a)" if role == "admin" else "Atendente")

        usuario_autenticado = {
            "id": str(result.user.id),
            "email": result.user.email,
            "nome": nome,
            "cargo": cargo,
            "role": role,
            "ativo": profile.get("ativo", True),
            "deve_redefinir_senha": bool(profile.get("deve_redefinir_senha", False)),
        }

        try:
            self.on_success(usuario_autenticado)
        except Exception as error:
            logging.error("Erro ao inicializar o painel principal após login: %s", error, exc_info=True)
            self._show_error(
                "Erro ao abrir a tela principal do sistema. Verifique os logs da aplicação."
            )

    # =========================================================
    # ERRO
    # =========================================================

    def _show_error(self, message):
        self.error.setText(message)
        self.error.show()

        self.password.clear()
        self.password.setFocus()