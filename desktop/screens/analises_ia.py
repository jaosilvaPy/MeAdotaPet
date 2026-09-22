from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class AnalisesIAPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        title = QLabel("Analises de IA")
        title.setObjectName("pageTitle")
        layout.addWidget(title)
        description = QLabel("Indicadores de apoio a triagem, sem expor motivos sensiveis.")
        description.setObjectName("muted")
        layout.addWidget(description)
        layout.addStretch()
