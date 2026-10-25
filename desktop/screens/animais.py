from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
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
from services.animais_service import (
    atualizar_animal,
    criar_animal,
    fazer_upload_foto,
    listar_animais,
)

class PetFormDialog(QDialog):
    def __init__(self, parent=None, pet_data=None):
        super().__init__(parent)
        self.pet_data = pet_data or {}
        self.setWindowTitle("Cadastro de Animal" if not pet_data else "Editar Animal")
        self.setFixedWidth(500)
        self.setStyleSheet("""
            QDialog { background: #FFFFFF; color: #1F2924; }
            QLabel { color: #1F2924; font-weight: bold; }
            QLineEdit { background: #FCFBF8; color: #1F2924; border: 1px solid #E6E2D8; border-radius: 10px; padding: 9px 13px; }
            QPushButton#primaryButton { background: #2F5D50; color: white; border-radius: 10px; padding: 10px 18px; font-weight: bold; }
            QPushButton#secondaryButton { background: #FCFBF8; color: #1F2924; border: 1px solid #E6E2D8; border-radius: 10px; padding: 10px 16px; font-weight: bold; }
            QPushButton#photoButton { background: #EFECE5; color: #4A5750; border-radius: 10px; padding: 10px; border: 1px dashed #E6E2D8; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Novo Animal" if not pet_data else f"Editar {pet_data.get('nome')}")
        title.setStyleSheet("font-size: 20px; font-weight: 900; color: #1F2924;")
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
            self.foto_button.setStyleSheet(
                "background: #E3EFEA; color: #2F5D50; border: 1px solid #B8D1C8;"
            )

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


class AnimalDetailDialog(QDialog):
    def __init__(self, pet_data, parent=None):
        super().__init__(parent)
        self.pet_data = pet_data
        self.setWindowTitle(f"Informações de {pet_data.get('nome', 'Animal')}")
        self.setMinimumWidth(700)
        self.setStyleSheet("""
            QDialog { background: #FFFFFF; color: #1F2924; }
            QLabel { color: #1F2924; }
            QPushButton#primaryButton { background: #2F5D50; color: white; border-radius: 10px; padding: 10px 18px; font-weight: bold; }
            QPushButton#secondaryButton { background: #FCFBF8; color: #1F2924; border: 1px solid #E6E2D8; border-radius: 10px; padding: 10px 16px; font-weight: bold; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        title = QLabel(pet_data.get("nome", "Animal sem nome"))
        title.setStyleSheet("font-size: 22px; font-weight: 900; color: #1F2924;")
        layout.addWidget(title)

        content_layout = QHBoxLayout()
        content_layout.setSpacing(20)

        self.photo_label = QLabel()
        self.photo_label.setFixedSize(260, 280)
        self.photo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.photo_label.setWordWrap(True)
        self.photo_label.setStyleSheet(
            "background: #EFECE5; color: #6E7B73; border-radius: 10px;"
        )
        content_layout.addWidget(self.photo_label)

        info_layout = QVBoxLayout()
        info_layout.setSpacing(12)
        self.status_label = QLabel()
        self.status_label.setStyleSheet(
            "font-weight: bold; padding: 6px 10px; border-radius: 6px;"
        )
        info_layout.addWidget(self.status_label)

        self._adicionar_detalhe(info_layout, "Espécie", pet_data.get("especie"))
        self._adicionar_detalhe(
            info_layout,
            "Castrado", "Sim" if pet_data.get("castrado") else "Não"
        )
        data_entrada = pet_data.get("data_entrada")
        if data_entrada:
            try:
                data_entrada = datetime.fromisoformat(
                    str(data_entrada).replace("Z", "+00:00")
                ).strftime("%d/%m/%Y")
            except ValueError:
                data_entrada = str(data_entrada)
        self._adicionar_detalhe(
            info_layout, "Data de entrada", data_entrada
        )
        info_layout.addStretch()
        content_layout.addLayout(info_layout, 1)
        layout.addLayout(content_layout)
        self._carregar_foto()

        layout.addStretch()
        buttons = QHBoxLayout()
        self.status_button = QPushButton()
        self.status_button.setObjectName("primaryButton")
        self.status_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.status_button.clicked.connect(self._alternar_disponibilidade)
        buttons.addWidget(self.status_button)

        close_button = QPushButton("Fechar")
        close_button.setObjectName("secondaryButton")
        close_button.clicked.connect(self.reject)
        buttons.addWidget(close_button)
        layout.addLayout(buttons)
        self._atualizar_status_visual()

    def _adicionar_detalhe(self, layout, titulo, valor):
        texto = str(valor).strip() if valor is not None else ""
        detalhe = QLabel(f"{titulo}: {texto or 'Não informado'}")
        detalhe.setWordWrap(True)
        layout.addWidget(detalhe)

    def _carregar_foto(self):
        foto_url = str(self.pet_data.get("foto_url") or "").strip()
        if not foto_url:
            self.photo_label.setText("Foto não cadastrada.")
            return

        url = QUrl(foto_url)
        if url.scheme() not in ("http", "https"):
            self.photo_label.setText("Não foi possível carregar a foto.")
            return

        self.photo_label.setText("Carregando foto...")
        self._network_manager = QNetworkAccessManager(self)
        self._network_manager.finished.connect(self._foto_carregada)
        self._network_manager.get(QNetworkRequest(url))

    def _foto_carregada(self, reply):
        try:
            if reply.error() != QNetworkReply.NetworkError.NoError:
                self.photo_label.setText("Não foi possível carregar a foto.")
                return

            foto = QPixmap()
            if not foto.loadFromData(reply.readAll()):
                self.photo_label.setText("O arquivo da foto é inválido.")
                return

            self.photo_label.setText("")
            self.photo_label.setPixmap(
                foto.scaled(
                    self.photo_label.size(),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
        finally:
            reply.deleteLater()

    def _atualizar_status_visual(self):
        disponivel = bool(self.pet_data.get("status_disponibilidade", False))
        self.status_label.setText(
            "Disponível para adoção" if disponivel else "Já adotado"
        )
        if disponivel:
            self.status_label.setStyleSheet(
                "color: #2F5D50; background: #E3EFEA; "
                "font-weight: bold; padding: 6px 10px; border-radius: 6px;"
            )
        else:
            self.status_label.setStyleSheet(
                "color: #B83B2B; background: #FBECE9; "
                "font-weight: bold; padding: 6px 10px; border-radius: 6px;"
            )
        self.status_button.setText(
            "Marcar como adotado" if disponivel else "Marcar como disponível"
        )

    def _alternar_disponibilidade(self):
        animal_id = self.pet_data.get("id")
        if not animal_id:
            QMessageBox.critical(
                self, "Erro", "Não foi possível identificar o animal para atualização."
            )
            return

        novo_status = not bool(
            self.pet_data.get("status_disponibilidade", False)
        )
        try:
            atualizar_animal(
                animal_id, {"status_disponibilidade": novo_status}
            )
        except Exception as error:
            QMessageBox.critical(
                self,
                "Erro",
                f"Não foi possível atualizar a disponibilidade do animal:\n{error}",
            )
            return

        self.pet_data["status_disponibilidade"] = novo_status
        QMessageBox.information(
            self,
            "Status atualizado",
            "Animal marcado como disponível."
            if novo_status
            else "Animal marcado como adotado.",
        )
        self.accept()


class AnimalCard(QFrame):
    clicked = Signal()

    def __init__(self, pet_data, parent=None):
        super().__init__(parent)
        self.pet_data = pet_data
        self.setObjectName("animalCard")
        self.setFixedSize(220, 280)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet("""
            QFrame#animalCard {
                background: #FFFFFF;
                border: 1px solid #E6E2D8;
                border-radius: 14px;
            }
            QFrame#animalCard:hover {
                border: 1px solid #B8D1C8;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)

        # Placeholder de Foto
        foto_lbl = QLabel()
        foto_lbl.setFixedSize(186, 140)
        foto_lbl.setStyleSheet("background: #EFECE5; border-radius: 10px;")
        foto_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        foto_lbl.setText("📷 Sem foto")
        foto_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        font = foto_lbl.font()
        font.setPointSize(12)
        font.setBold(True)
        foto_lbl.setFont(font)
        foto_lbl.setStyleSheet(
            "background: #EFECE5; border-radius: 10px; color: #6E7B73;"
        )
        layout.addWidget(foto_lbl)

        # Nome
        nome_lbl = QLabel(pet_data.get("nome", "Sem Nome"))
        nome_lbl.setStyleSheet("font-size: 16px; font-weight: 800; color: #1F2924; margin-top: 8px;")
        nome_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        layout.addWidget(nome_lbl)

        # Especie
        esp_lbl = QLabel(pet_data.get("especie", "Desconhecido"))
        esp_lbl.setStyleSheet("font-size: 13px; color: #6E7B73;")
        esp_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        layout.addWidget(esp_lbl)

        layout.addStretch()

        # Status
        status_disp = pet_data.get("status_disponibilidade", False)
        status_lbl = QLabel("Disponível" if status_disp else "Adotado")
        color = "#2F5D50" if status_disp else "#B83B2B"
        bg_color = "#E3EFEA" if status_disp else "#FBECE9"
        status_lbl.setStyleSheet(f"color: {color}; background: {bg_color}; padding: 4px 8px; border-radius: 4px; font-weight: bold; font-size: 11px;")
        status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        status_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        layout.addWidget(status_lbl)

    def mouseReleaseEvent(self, event):
        if (
            event.button() == Qt.MouseButton.LeftButton
            and self.rect().contains(event.position().toPoint())
        ):
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class AnimaisPage(QWidget):
    def __init__(self, auto_load: bool = True):
        super().__init__()

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(32, 24, 32, 24)
        main_layout.setSpacing(24)

        # Header
        header_layout = QHBoxLayout()
        title_layout = QVBoxLayout()
        
        title = QLabel("Catálogo de Animais")
        title.setObjectName("pageTitle")
        
        subtitle = QLabel("Gerencie os animais do abrigo.")
        subtitle.setObjectName("muted")
        
        title_layout.addWidget(title)
        title_layout.addWidget(subtitle)
        header_layout.addLayout(title_layout)
        header_layout.addStretch()

        # Botão Novo
        btn_novo = QPushButton("+ Cadastrar Animal")
        btn_novo.setObjectName("newButton")
        btn_novo.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_novo.clicked.connect(self._abrir_modal_novo)
        header_layout.addWidget(btn_novo)
        
        main_layout.addLayout(header_layout)

        # Área de Scroll com Grid
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setStyleSheet("QScrollArea { background: transparent; }")

        container = QWidget()
        container.setStyleSheet("background: transparent;")
        
        self.grid_layout = QGridLayout(container)
        self.grid_layout.setSpacing(20)
        self.grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        
        self.scroll.setWidget(container)
        main_layout.addWidget(self.scroll)

        self.cards_animais = []

        if auto_load:
            self._carregar_animais()

    def _carregar_animais(self):
        # Limpar grid
        for i in reversed(range(self.grid_layout.count())): 
            widget = self.grid_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)

        self.cards_animais = []
        animais = listar_animais()
        
        col = 0
        row = 0
        max_cols = 4 # Max cards per row

        for pet in animais:
            card = AnimalCard(pet)
            card.clicked.connect(lambda pet=pet: self._abrir_detalhes(pet))
            self.grid_layout.addWidget(card, row, col)
            self.cards_animais.append((pet, card))
            col += 1
            if col >= max_cols:
                col = 0
                row += 1

    def destacar_animal(self, pet_alvo):
        if not isinstance(pet_alvo, dict):
            return
        alvo_id = pet_alvo.get("id")
        alvo_nome = str(pet_alvo.get("nome") or "").strip().casefold()

        card_encontrado = None
        for pet, card in getattr(self, "cards_animais", []):
            mesmo_id = alvo_id is not None and pet.get("id") == alvo_id
            mesmo_nome = alvo_nome and str(pet.get("nome") or "").strip().casefold() == alvo_nome
            if mesmo_id or mesmo_nome:
                card.setStyleSheet("""
                    QFrame#animalCard {
                        background: #FCFBF8;
                        border: 2px solid #2F5D50;
                        border-radius: 14px;
                    }
                    QFrame#animalCard:hover {
                        border: 2px solid #244A3F;
                    }
                """)
                card_encontrado = card
            else:
                card.setStyleSheet("""
                    QFrame#animalCard {
                        background: #FFFFFF;
                        border: 1px solid #E6E2D8;
                        border-radius: 14px;
                    }
                    QFrame#animalCard:hover {
                        border: 1px solid #B8D1C8;
                    }
                """)

        if card_encontrado is not None and hasattr(self, "scroll"):
            self.scroll.ensureWidgetVisible(card_encontrado, 24, 24)

    def _abrir_modal_novo(self):
        dialog = PetFormDialog(self)
        if dialog.exec():
            # Refresh if needed
            self._carregar_animais()

    def _abrir_detalhes(self, pet):
        dialog = AnimalDetailDialog(pet, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._carregar_animais()
