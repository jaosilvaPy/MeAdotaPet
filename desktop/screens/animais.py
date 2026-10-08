from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
    QCheckBox,
)
from datetime import datetime
from services.animais_service import listar_animais, criar_animal, fazer_upload_foto

class PetFormDialog(QDialog):
    def __init__(self, parent=None, pet_data=None):
        super().__init__(parent)
        self.pet_data = pet_data or {}
        self.setWindowTitle("Cadastro de Animal" if not pet_data else "Editar Animal")
        self.setFixedWidth(500)
        self.setStyleSheet("""
            QDialog { background: #FFFFFF; color: #172033; }
            QLabel { color: #172033; font-weight: bold; }
            QLineEdit { background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 6px; padding: 8px; }
            QPushButton#primaryButton { background: #4263EB; color: white; border-radius: 6px; padding: 10px; font-weight: bold; }
            QPushButton#secondaryButton { background: #F1F5F9; color: #475569; border-radius: 6px; padding: 10px; font-weight: bold; }
            QPushButton#photoButton { background: #E2E8F0; color: #475569; border-radius: 6px; padding: 10px; border: 1px dashed #CBD5E1; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Novo Animal" if not pet_data else f"Editar {pet_data.get('nome')}")
        title.setStyleSheet("font-size: 20px; font-weight: 900; color: #1E293B;")
        layout.addWidget(title)

        # Formulário
        form_layout = QVBoxLayout()
        form_layout.setSpacing(10)

        # Nome
        form_layout.addWidget(QLabel("Nome do Animal"))
        self.nome_input = QLineEdit(self.pet_data.get("nome", ""))
        form_layout.addWidget(self.nome_input)

        # Especie
        form_layout.addWidget(QLabel("Espécie"))
        self.especie_input = QLineEdit(self.pet_data.get("especie", ""))
        self.especie_input.setPlaceholderText("Ex: Cachorro, Gato")
        form_layout.addWidget(self.especie_input)

        # Checkboxes
        checks_layout = QHBoxLayout()
        self.disp_check = QCheckBox("Disponível para adoção")
        self.disp_check.setChecked(self.pet_data.get("status_disponibilidade", True))
        
        self.castrado_check = QCheckBox("Castrado")
        self.castrado_check.setChecked(self.pet_data.get("castrado", False))
        
        checks_layout.addWidget(self.disp_check)
        checks_layout.addWidget(self.castrado_check)
        form_layout.addLayout(checks_layout)

        # Foto
        form_layout.addWidget(QLabel("Foto do Animal"))
        self.foto_button = QPushButton("Selecionar Imagem do Computador...")
        self.foto_button.setObjectName("photoButton")
        self.foto_path = ""
        self.foto_button.clicked.connect(self._selecionar_foto)
        form_layout.addWidget(self.foto_button)

        layout.addLayout(form_layout)
        layout.addStretch()

        # Botões
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        cancel_btn = QPushButton("Cancelar")
        cancel_btn.setObjectName("secondaryButton")
        cancel_btn.clicked.connect(self.reject)
        
        save_btn = QPushButton("Salvar Animal")
        save_btn.setObjectName("primaryButton")
        save_btn.clicked.connect(self._salvar)

        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(save_btn)
        layout.addLayout(btn_layout)

    def _selecionar_foto(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Selecionar Foto", "", "Images (*.png *.jpg *.jpeg)")
        if file_name:
            self.foto_path = file_name
            self.foto_button.setText(f"Imagem selecionada: {file_name.split('/')[-1]}")
            self.foto_button.setStyleSheet("background: #E0F2FE; color: #0369A1; border: 1px solid #7DD3FC;")

    def _salvar(self):
        nome = self.nome_input.text().strip()
        especie = self.especie_input.text().strip()

        if not nome:
            QMessageBox.warning(self, "Erro", "O nome do animal é obrigatório.")
            return
        if not especie:
            QMessageBox.warning(self, "Erro", "A espécie do animal é obrigatória.")
            return
        
        foto_url = self.pet_data.get("foto_url", "")
        if self.foto_path:
            foto_url = fazer_upload_foto(self.foto_path)
        
        novo_dado = {
            "nome": nome,
            "especie": especie,
            "status_disponibilidade": self.disp_check.isChecked(),
            "castrado": self.castrado_check.isChecked(),
            "foto_url": foto_url,
            "data_entrada": self.pet_data.get("data_entrada", datetime.now().strftime("%Y-%m-%d")),
            "historico_vacinas": self.pet_data.get("historico_vacinas", []),
            "tutor_temporario_nome": self.pet_data.get("tutor_temporario_nome", ""),
            "tutor_temporario_telefone": self.pet_data.get("tutor_temporario_telefone", "")
        }

        try:
            # Aqui no futuro poderia ter o 'atualizar_animal' caso a gente editasse. Como é novo:
            criar_animal(novo_dado)
            QMessageBox.information(self, "Sucesso", "Animal salvo com sucesso no banco de dados!")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Erro", f"Ocorreu um erro ao salvar o animal:\n{str(e)}")


class AnimalCard(QFrame):
    def __init__(self, pet_data, parent=None):
        super().__init__(parent)
        self.pet_data = pet_data
        self.setObjectName("animalCard")
        self.setFixedSize(220, 280)
        self.setStyleSheet("""
            QFrame#animalCard {
                background: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 12px;
            }
            QFrame#animalCard:hover {
                border: 1px solid #4263EB;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)

        # Placeholder de Foto
        foto_lbl = QLabel()
        foto_lbl.setFixedSize(186, 140)
        foto_lbl.setStyleSheet("background: #F1F5F9; border-radius: 8px;")
        foto_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        foto_lbl.setText("📷 Sem foto")
        font = foto_lbl.font()
        font.setPointSize(12)
        font.setBold(True)
        foto_lbl.setFont(font)
        foto_lbl.setStyleSheet("background: #F1F5F9; border-radius: 8px; color: #94A3B8;")
        layout.addWidget(foto_lbl)

        # Nome
        nome_lbl = QLabel(pet_data.get("nome", "Sem Nome"))
        nome_lbl.setStyleSheet("font-size: 16px; font-weight: 800; color: #1E293B; margin-top: 8px;")
        layout.addWidget(nome_lbl)

        # Especie
        esp_lbl = QLabel(pet_data.get("especie", "Desconhecido"))
        esp_lbl.setStyleSheet("font-size: 13px; color: #64748B;")
        layout.addWidget(esp_lbl)

        layout.addStretch()

        # Status
        status_disp = pet_data.get("status_disponibilidade", False)
        status_lbl = QLabel("Disponível" if status_disp else "Adotado/Indisponível")
        color = "#10B981" if status_disp else "#EF4444"
        bg_color = "#D1FAE5" if status_disp else "#FEE2E2"
        status_lbl.setStyleSheet(f"color: {color}; background: {bg_color}; padding: 4px 8px; border-radius: 4px; font-weight: bold; font-size: 11px;")
        status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(status_lbl)


class AnimaisPage(QWidget):
    def __init__(self):
        super().__init__()

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(32, 24, 32, 24)
        main_layout.setSpacing(24)

        # Header
        header_layout = QHBoxLayout()
        title_layout = QVBoxLayout()
        
        title = QLabel("Catálogo de Animais")
        title.setStyleSheet("font-size: 24px; font-weight: 900; color: #1E293B;")
        
        subtitle = QLabel("Gerencie os animais do abrigo.")
        subtitle.setStyleSheet("color: #64748B; font-size: 14px;")
        
        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)
        header_layout.addLayout(title_layout)
        header_layout.addStretch()

        # Botão Novo
        btn_novo = QPushButton("+ Cadastrar Animal")
        btn_novo.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_novo.setStyleSheet("""
            QPushButton {
                background: #4263EB;
                color: white;
                font-weight: 800;
                padding: 10px 20px;
                border-radius: 8px;
                font-size: 14px;
            }
            QPushButton:hover { background: #364FC7; }
        """)
        btn_novo.clicked.connect(self._abrir_modal_novo)
        header_layout.addWidget(btn_novo)
        
        main_layout.addLayout(header_layout)

        # Área de Scroll com Grid
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; }")

        container = QWidget()
        container.setStyleSheet("background: transparent;")
        
        self.grid_layout = QGridLayout(container)
        self.grid_layout.setSpacing(20)
        self.grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        
        scroll.setWidget(container)
        main_layout.addWidget(scroll)

        self._carregar_animais()

    def _carregar_animais(self):
        # Limpar grid
        for i in reversed(range(self.grid_layout.count())): 
            widget = self.grid_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)

        animais = listar_animais()
        
        col = 0
        row = 0
        max_cols = 4 # Max cards per row

        for pet in animais:
            card = AnimalCard(pet)
            self.grid_layout.addWidget(card, row, col)
            col += 1
            if col >= max_cols:
                col = 0
                row += 1

    def _abrir_modal_novo(self):
        dialog = PetFormDialog(self)
        if dialog.exec():
            # Refresh if needed
            self._carregar_animais()
