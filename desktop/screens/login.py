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
                "Modo de teste ativo. "
                "Qualquer e-mail e senha podem ser utilizados."
            )
        else:
            # TODO(backend): quando a autenticação real for implementada,
            # remover o acesso livre e validar e-mail/senha no Supabase Auth.
            notice = QLabel(
                "Acesso liberado para testes. "
                "A autenticação real será implementada pela equipe de "
                "backend; por enquanto, qualquer e-mail e senha entram."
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
            self.on_success({
                "email": email,
                "nome": email.split("@", 1)[0],
                "cargo": "Administradora",
                "role": "admin",
            })
            return

        try:
            result = supabase.auth.sign_in_with_password(
                {
                    "email": email,
                    "password": password,
                }
            )

            profile = (
                supabase.table("usuarios_ong")
                .select("nome, cargo, role")
                .eq("id", str(result.user.id))
                .single()
                .execute()
                .data
            )
            self.on_success(
                {
                    **profile,
                    "id": str(result.user.id),
                    "email": result.user.email,
                }
            )
            return

        except Exception:
            logging.info(
                "Credenciais não localizadas; tentando acesso livre "
                "com sessão anônima do Supabase."
            )

        # -------------------------------------------------------------
        # TODO(backend): acesso livre TEMPORÁRIO para testes.
        # A autenticação real (validação de e-mail/senha + perfil em
        # usuarios_ong) será implementada pela equipe de backend.
        # A sessão anônima dá papel "authenticated", permitindo que o
        # dashboard LEIA os dados protegidos pelo RLS.
        # -------------------------------------------------------------
        try:
            supabase.auth.sign_in_anonymously()
            self.on_success(
                {
                    "id": None,
                    "email": email,
                    "nome": email.split("@", 1)[0],
                    "cargo": "Acesso de teste",
                    "role": "admin",
                }
            )
        except Exception as error:
            logging.error("Falha ao criar sessão anônima: %s", error)
            self._show_error(
                "Não foi possível iniciar a sessão. Ative o acesso "
                "anônimo no painel do Supabase "
                "(Authentication > Settings > Anonymous sign-ins) "
                "ou fale com a equipe de backend."
            )

    # =========================================================
    # ERRO
    # =========================================================

    def _show_error(self, message):
        self.error.setText(message)
        self.error.show()

        self.password.clear()
        self.password.setFocus()