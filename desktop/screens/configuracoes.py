from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from services.supabase_client import MOCK_MODE


class ConfiguracoesPage(QWidget):
    def __init__(self, usuario=None):
        super().__init__()
        layout = QVBoxLayout(self)
        title = QLabel("Configuracoes")
        title.setObjectName("pageTitle")
        layout.addWidget(title)
        description = QLabel("Configuracoes da sessao e do ambiente.")
        description.setObjectName("muted")
        layout.addWidget(description)
        for label, value in [
            ("Usuario", (usuario or {}).get("email", "Nao informado")),
            ("Ambiente", "Modo mock" if MOCK_MODE else "Supabase conectado"),
            ("Chave usada", "anon key"),
        ]:
            row = QHBoxLayout()
            row.addWidget(QLabel(label))
            row.addStretch()
            value_label = QLabel(value)
            value_label.setObjectName("value")
            row.addWidget(value_label)
            layout.addLayout(row)
        layout.addStretch()
