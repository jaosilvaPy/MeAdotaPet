from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class AnimaisPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        title = QLabel("Animais para adocao")
        title.setObjectName("pageTitle")
        layout.addWidget(title)
        description = QLabel("Catalogo de animais disponiveis para adocao.")
        description.setObjectName("muted")
        layout.addWidget(description)
        layout.addStretch()
