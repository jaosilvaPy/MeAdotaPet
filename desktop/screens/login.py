from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from services.supabase_client import MOCK_MODE, supabase


class LoginPage(QWidget):
    def __init__(self, on_success):
        super().__init__()
        self.on_success = on_success
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        form = QFrame()
        form.setObjectName("card")
        form.setFixedWidth(380)
        form_layout = QVBoxLayout(form)
        title = QLabel("MeAdotaPet")
        title.setObjectName("title")
        form_layout.addWidget(title)
        subtitle = QLabel("Painel de gestao da ONG")
        subtitle.setObjectName("muted")
        form_layout.addWidget(subtitle)
        if MOCK_MODE:
            notice = QLabel("Modo de teste ativo: qualquer email e senha entram.")
            notice.setObjectName("notice")
            form_layout.addWidget(notice)
        self.email = QLineEdit()
        self.email.setPlaceholderText("Email")
        self.password = QLineEdit()
        self.password.setPlaceholderText("Senha")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        form_layout.addWidget(self.email)
        form_layout.addWidget(self.password)
        self.error = QLabel()
        self.error.setObjectName("error")
        form_layout.addWidget(self.error)
        button = QPushButton("Entrar")
        button.clicked.connect(self.login)
        form_layout.addWidget(button)
        layout.addWidget(form)

    def login(self):
        email = self.email.text().strip()
        password = self.password.text()
        if not email or not password:
            self.error.setText("Informe email e senha.")
            return
        if MOCK_MODE:
            self.on_success({"email": email})
            return
        try:
            result = supabase.auth.sign_in_with_password({"email": email, "password": password})
            self.on_success({"email": result.user.email})
        except Exception:
            self.error.setText("Email ou senha invalidos.")
