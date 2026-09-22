from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class EntrevistasPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        title = QLabel("Entrevistas")
        title.setObjectName("pageTitle")
        layout.addWidget(title)
        description = QLabel("Acompanhe os agendamentos de entrevistas.")
        description.setObjectName("muted")
        layout.addWidget(description)
        layout.addStretch()
