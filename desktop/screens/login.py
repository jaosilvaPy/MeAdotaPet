import logging

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from services.funcionarios_service import obter_funcionario_mock
from services.supabase_client import MOCK_MODE, supabase


class LoginPage(QWidget):
    def __init__(self, on_success):
        super().__init__()

        self.on_success = on_success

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
        card_layout.setSpacing(14)

        # -----------------------------------------------------
        # Marca
        # -----------------------------------------------------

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
                "Modo de teste ativo: use 'ana.admin@example.org' para testar como "
                "Admin ou 'bruno.atendimento@example.org' como Atendente."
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
        # Botão
        # -----------------------------------------------------

        button = QPushButton("Entrar")
        button.setObjectName("loginButton")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setMinimumHeight(44)
        button.clicked.connect(self.login)

        card_layout.addWidget(button)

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
    # LOGIN
    # =========================================================

    def login(self):
        email = self.email.text().strip()
        password = self.password.text()

        self.error.hide()
        self.error.clear()

        if not email or not password:
            self._show_error(
                "Informe seu e-mail e sua senha."
            )
            return

        if MOCK_MODE:
            self.on_success(obter_funcionario_mock(email))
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
                .select("id, nome, cargo, role")
                .eq("id", str(result.user.id))
                .execute()
            )
            profile_data = profile_response.data or []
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
            role = str(profile.get("role") or "").strip().lower()
            nome = profile.get("nome") or (
                result.user.email.split("@", 1)[0] if result.user.email else "Funcionário"
            )
            cargo = profile.get("cargo") or ("Administrador(a)" if role == "admin" else "Atendente")

            self.on_success(
                {
                    "id": str(result.user.id),
                    "email": result.user.email,
                    "nome": nome,
                    "cargo": cargo,
                    "role": role,
                }
            )
            return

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

    # =========================================================
    # ERRO
    # =========================================================

    def _show_error(self, message):
        self.error.setText(message)
        self.error.show()

        self.password.clear()
        self.password.setFocus()