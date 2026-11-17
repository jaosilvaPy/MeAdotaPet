from datetime import datetime
import json
import os
import re

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import (
    QCheckBox,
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
)
from services.animais_service import (
    atualizar_animal,
    criar_animal,
    deletar_animal,
    fazer_upload_foto,
    listar_animais,
)


def _formatar_data_exibicao(valor_data) -> str:
    """Converte uma data ISO (YYYY-MM-DD) para DD/MM/YYYY na exibição."""
    if not valor_data:
        return ""
    texto = str(valor_data).strip()
    if not texto:
        return ""
    try:
        return datetime.fromisoformat(texto.replace("Z", "+00:00")).strftime("%d/%m/%Y")
    except ValueError:
        return texto


def _normalizar_data_banco(valor_data: str) -> str:
    """Normaliza datas informadas em DD/MM/AAAA ou AAAA-MM-DD para o formato ISO AAAA-MM-DD."""
    texto = str(valor_data or "").strip()
    if not texto:
        return datetime.now().strftime("%Y-%m-%d")
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(texto, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(texto.replace("Z", "+00:00")).strftime("%Y-%m-%d")
    except ValueError:
        return texto


def _formatar_vacinas_para_input(historico) -> str:
    """Formata a lista JSONB de vacinas em texto editável no formulário."""
    if not historico:
        return ""
    if isinstance(historico, str):
        texto = historico.strip()
        if texto.startswith("["):
            try:
                historico = json.loads(texto)
            except Exception:
                return texto
        else:
            return texto

    if not isinstance(historico, list):
        return str(historico)

    partes = []
    for item in historico:
        if isinstance(item, dict):
            vacina = str(item.get("vacina") or item.get("nome") or "").strip()
            data = str(item.get("data") or "").strip()
            if vacina and data:
                partes.append(f"{vacina} ({data})")
            elif vacina:
                partes.append(vacina)
        elif item is not None:
            texto_item = str(item).strip()
            if texto_item:
                partes.append(texto_item)
    return ", ".join(partes)


def _formatar_vacinas_para_exibicao(historico) -> str:
    """Formata a lista JSONB de vacinas para leitura amigável no modal de detalhes."""
    if not historico:
        return "Nenhuma vacina registrada"
    if isinstance(historico, str):
        texto = historico.strip()
        if not texto:
            return "Nenhuma vacina registrada"
        if texto.startswith("["):
            try:
                historico = json.loads(texto)
            except Exception:
                return texto
        else:
            return texto

    if not isinstance(historico, list) or len(historico) == 0:
        return "Nenhuma vacina registrada"

    partes = []
    for item in historico:
        if isinstance(item, dict):
            vacina = str(item.get("vacina") or item.get("nome") or "").strip()
            data = _formatar_data_exibicao(item.get("data"))
            if vacina and data:
                partes.append(f"{vacina} ({data})")
            elif vacina:
                partes.append(vacina)
        elif item is not None:
            texto_item = str(item).strip()
            if texto_item:
                partes.append(texto_item)
    return ", ".join(partes) if partes else "Nenhuma vacina registrada"


def _parse_historico_vacinas(valor) -> list:
    """Converte o texto digitado no formulário (ou lista existente) para lista JSONB."""
    if isinstance(valor, list):
        return valor
    texto = str(valor or "").strip()
    if not texto:
        return []

    if texto.startswith("["):
        try:
            parsed = json.loads(texto)
            if isinstance(parsed, list):
                return parsed
        except Exception:
            pass

    itens = [parte.strip() for parte in re.split(r"[,;\n]+", texto) if parte.strip()]
    resultado = []
    padrao_parenteses = re.compile(r"^(.+?)\s*\(([^)]+)\)\s*$")

    for item in itens:
        match = padrao_parenteses.match(item)
        if match:
            nome_vacina = match.group(1).strip()
            data_raw = match.group(2).strip()
            data_iso = _normalizar_data_banco(data_raw) if data_raw else ""
            resultado.append({"vacina": nome_vacina, "data": data_iso})
        else:
            resultado.append({"vacina": item, "data": ""})
    return resultado


class PetFormDialog(QDialog):
    def __init__(self, parent=None, pet_data=None):
        super().__init__(parent)
        self.pet_data = dict(pet_data) if isinstance(pet_data, dict) else {}
        is_edit = bool(self.pet_data.get("id") or self.pet_data.get("nome"))
        self.setWindowTitle("Editar Animal" if is_edit else "Cadastro de Animal")
        self.setFixedWidth(520)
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
        layout.setSpacing(14)

        title = QLabel(
            f"Editar {self.pet_data.get('nome')}"
            if is_edit and self.pet_data.get("nome")
            else "Novo Animal"
        )
        title.setStyleSheet("font-size: 20px; font-weight: 900; color: #1F2924;")
        layout.addWidget(title)

        # Formulário
        form_layout = QVBoxLayout()
        form_layout.setSpacing(8)

        # Nome e Espécie
        form_layout.addWidget(QLabel("Nome do Animal"))
        self.nome_input = QLineEdit(str(self.pet_data.get("nome") or ""))
        self.nome_input.setPlaceholderText("Ex: Thor, Mimi")
        form_layout.addWidget(self.nome_input)

        especie_data_row = QHBoxLayout()
        especie_data_row.setSpacing(12)

        especie_col = QVBoxLayout()
        especie_col.setSpacing(6)
        especie_col.addWidget(QLabel("Espécie"))
        self.especie_input = QLineEdit(str(self.pet_data.get("especie") or ""))
        self.especie_input.setPlaceholderText("Ex: Cachorro, Gato")
        especie_col.addWidget(self.especie_input)

        data_col = QVBoxLayout()
        data_col.setSpacing(6)
        data_col.addWidget(QLabel("Data de Entrada"))
        data_inicial = str(
            self.pet_data.get("data_entrada") or datetime.now().strftime("%Y-%m-%d")
        )
        self.data_entrada_input = QLineEdit(data_inicial)
        self.data_entrada_input.setPlaceholderText("AAAA-MM-DD ou DD/MM/AAAA")
        data_col.addWidget(self.data_entrada_input)

        especie_data_row.addLayout(especie_col, 3)
        especie_data_row.addLayout(data_col, 2)
        form_layout.addLayout(especie_data_row)

        # Checkboxes
        checks_layout = QHBoxLayout()
        self.disp_check = QCheckBox("Disponível para adoção")
        self.disp_check.setChecked(bool(self.pet_data.get("status_disponibilidade", True)))

        self.castrado_check = QCheckBox("Castrado")
        self.castrado_check.setChecked(bool(self.pet_data.get("castrado", False)))

        checks_layout.addWidget(self.disp_check)
        checks_layout.addWidget(self.castrado_check)
        form_layout.addLayout(checks_layout)

        # Histórico de Vacinas (JSONB no banco)
        form_layout.addWidget(QLabel("Histórico de Vacinas"))
        self.vacinas_input = QLineEdit(
            _formatar_vacinas_para_input(self.pet_data.get("historico_vacinas"))
        )
        self.vacinas_input.setPlaceholderText(
            "Ex: V10 (2024-01-10), Antirrábica (2024-06-15)"
        )
        form_layout.addWidget(self.vacinas_input)

        # Tutor Temporário (Nome e Telefone)
        tutor_row = QHBoxLayout()
        tutor_row.setSpacing(12)

        tutor_nome_col = QVBoxLayout()
        tutor_nome_col.setSpacing(6)
        tutor_nome_col.addWidget(QLabel("Tutor Temporário (Nome)"))
        self.tutor_nome_input = QLineEdit(
            str(self.pet_data.get("tutor_temporario_nome") or "")
        )
        self.tutor_nome_input.setPlaceholderText("Opcional — Ex: Maria Silva")
        tutor_nome_col.addWidget(self.tutor_nome_input)

        tutor_tel_col = QVBoxLayout()
        tutor_tel_col.setSpacing(6)
        tutor_tel_col.addWidget(QLabel("Telefone do Tutor"))
        self.tutor_telefone_input = QLineEdit(
            str(self.pet_data.get("tutor_temporario_telefone") or "")
        )
        self.tutor_telefone_input.setPlaceholderText("Opcional — Ex: 11999999999")
        tutor_tel_col.addWidget(self.tutor_telefone_input)

        tutor_row.addLayout(tutor_nome_col, 3)
        tutor_row.addLayout(tutor_tel_col, 2)
        form_layout.addLayout(tutor_row)

        # Foto
        form_layout.addWidget(QLabel("Foto do Animal"))
        foto_atual = str(self.pet_data.get("foto_url") or "").strip()
        texto_botao_foto = (
            "Alterar Imagem do Computador..."
            if foto_atual
            else "Selecionar Imagem do Computador..."
        )
        self.foto_button = QPushButton(texto_botao_foto)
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
        file_name, _ = QFileDialog.getOpenFileName(
            self, "Selecionar Foto", "", "Images (*.png *.jpg *.jpeg *.webp)"
        )
        if file_name:
            self.foto_path = file_name
            nome_arquivo = os.path.basename(file_name)
            self.foto_button.setText(f"Imagem selecionada: {nome_arquivo}")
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

        foto_url = str(self.pet_data.get("foto_url") or "").strip()
        if self.foto_path:
            nova_foto_url = fazer_upload_foto(self.foto_path)
            if nova_foto_url:
                foto_url = nova_foto_url

        data_entrada = _normalizar_data_banco(self.data_entrada_input.text())
        historico_vacinas = _parse_historico_vacinas(self.vacinas_input.text())
        tutor_nome = self.tutor_nome_input.text().strip()
        tutor_telefone = self.tutor_telefone_input.text().strip()

        novo_dado = {
            "nome": nome,
            "especie": especie,
            "status_disponibilidade": self.disp_check.isChecked(),
            "castrado": self.castrado_check.isChecked(),
            "foto_url": foto_url,
            "data_entrada": data_entrada,
            "historico_vacinas": historico_vacinas,
            "tutor_temporario_nome": tutor_nome,
            "tutor_temporario_telefone": tutor_telefone,
        }

        animal_id = self.pet_data.get("id")
        try:
            if animal_id:
                registro_salvo = atualizar_animal(animal_id, novo_dado)
                if isinstance(registro_salvo, dict):
                    self.pet_data.update(registro_salvo)
                else:
                    self.pet_data.update(novo_dado)
                QMessageBox.information(
                    self, "Sucesso", "Dados do animal atualizados com sucesso!"
                )
            else:
                registro_salvo = criar_animal(novo_dado)
                if isinstance(registro_salvo, dict):
                    self.pet_data.update(registro_salvo)
                else:
                    self.pet_data.update(novo_dado)
                QMessageBox.information(
                    self, "Sucesso", "Animal salvo com sucesso no banco de dados!"
                )
            self.accept()
        except Exception as e:
            QMessageBox.critical(
                self, "Erro", f"Ocorreu um erro ao salvar o animal:\n{str(e)}"
            )


class AnimalDetailDialog(QDialog):
    def __init__(self, pet_data, parent=None):
        super().__init__(parent)
        self.pet_data = pet_data if isinstance(pet_data, dict) else {}
        self._dados_alterados = False
        self._detalhe_labels = {}

        self.setWindowTitle(f"Informações de {self.pet_data.get('nome', 'Animal')}")
        self.setMinimumWidth(720)
        self.setStyleSheet("""
            QDialog { background: #FFFFFF; color: #1F2924; }
            QLabel { color: #1F2924; }
            QPushButton#primaryButton { background: #2F5D50; color: white; border-radius: 10px; padding: 10px 18px; font-weight: bold; }
            QPushButton#secondaryButton { background: #FCFBF8; color: #1F2924; border: 1px solid #E6E2D8; border-radius: 10px; padding: 10px 16px; font-weight: bold; }
            QPushButton#dangerButton { background: #FBECE9; color: #B83B2B; border: 1px solid #F3C7C0; border-radius: 10px; padding: 10px 16px; font-weight: bold; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        self.title_label = QLabel(self.pet_data.get("nome", "Animal sem nome"))
        self.title_label.setStyleSheet(
            "font-size: 22px; font-weight: 900; color: #1F2924;"
        )
        layout.addWidget(self.title_label)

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

        self.info_layout = QVBoxLayout()
        self.info_layout.setSpacing(10)
        self.status_label = QLabel()
        self.status_label.setStyleSheet(
            "font-weight: bold; padding: 6px 10px; border-radius: 6px;"
        )
        self.info_layout.addWidget(self.status_label)

        self._adicionar_detalhe(self.info_layout, "Espécie", "")
        self._adicionar_detalhe(self.info_layout, "Castrado", "")
        self._adicionar_detalhe(self.info_layout, "Data de entrada", "")
        self._adicionar_detalhe(self.info_layout, "Histórico de vacinas", "")
        self._adicionar_detalhe(self.info_layout, "Tutor temporário", "")
        self._adicionar_detalhe(self.info_layout, "Telefone do tutor", "")

        self.info_layout.addStretch()
        content_layout.addLayout(self.info_layout, 1)
        layout.addLayout(content_layout)

        layout.addStretch()
        buttons = QHBoxLayout()
        buttons.setSpacing(10)

        self.status_button = QPushButton()
        self.status_button.setObjectName("primaryButton")
        self.status_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.status_button.clicked.connect(self._alternar_disponibilidade)
        buttons.addWidget(self.status_button)

        self.edit_button = QPushButton("Editar")
        self.edit_button.setObjectName("secondaryButton")
        self.edit_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.edit_button.clicked.connect(self._editar_animal)
        buttons.addWidget(self.edit_button)

        self.delete_button = QPushButton("Excluir")
        self.delete_button.setObjectName("dangerButton")
        self.delete_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.delete_button.clicked.connect(self._excluir_animal)
        buttons.addWidget(self.delete_button)

        buttons.addStretch()

        close_button = QPushButton("Fechar")
        close_button.setObjectName("secondaryButton")
        close_button.setCursor(Qt.CursorShape.PointingHandCursor)
        close_button.clicked.connect(self._fechar_dialogo)
        buttons.addWidget(close_button)
        layout.addLayout(buttons)

        self._atualizar_informacoes_visuais()
        self._atualizar_status_visual()
        self._carregar_foto()

    def _adicionar_detalhe(self, layout, titulo, valor):
        texto = str(valor).strip() if valor is not None else ""
        detalhe = QLabel(f"{titulo}: {texto or 'Não informado'}")
        detalhe.setWordWrap(True)
        layout.addWidget(detalhe)
        self._detalhe_labels[titulo] = detalhe

    def _definir_texto_detalhe(self, titulo, valor):
        texto = str(valor).strip() if valor is not None else ""
        lbl = self._detalhe_labels.get(titulo)
        if lbl is not None:
            lbl.setText(f"{titulo}: {texto or 'Não informado'}")

    def _atualizar_informacoes_visuais(self):
        nome = str(self.pet_data.get("nome") or "Animal sem nome").strip()
        self.setWindowTitle(f"Informações de {nome}")
        self.title_label.setText(nome)

        self._definir_texto_detalhe("Espécie", self.pet_data.get("especie"))
        self._definir_texto_detalhe(
            "Castrado", "Sim" if self.pet_data.get("castrado") else "Não"
        )
        data_formatada = _formatar_data_exibicao(self.pet_data.get("data_entrada"))
        self._definir_texto_detalhe("Data de entrada", data_formatada)
        self._definir_texto_detalhe(
            "Histórico de vacinas",
            _formatar_vacinas_para_exibicao(self.pet_data.get("historico_vacinas")),
        )
        self._definir_texto_detalhe(
            "Tutor temporário", self.pet_data.get("tutor_temporario_nome")
        )
        self._definir_texto_detalhe(
            "Telefone do tutor", self.pet_data.get("tutor_temporario_telefone")
        )

    def _carregar_foto(self):
        self.photo_label.setPixmap(QPixmap())
        foto_url = str(self.pet_data.get("foto_url") or "").strip()
        if not foto_url:
            self.photo_label.setText("Foto não cadastrada.")
            return

        if os.path.isfile(foto_url):
            foto = QPixmap(foto_url)
            if not foto.isNull():
                self.photo_label.setText("")
                self.photo_label.setPixmap(
                    foto.scaled(
                        self.photo_label.size(),
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
                return

        url = QUrl(foto_url)
        if url.isLocalFile() and os.path.isfile(url.toLocalFile()):
            foto = QPixmap(url.toLocalFile())
            if not foto.isNull():
                self.photo_label.setText("")
                self.photo_label.setPixmap(
                    foto.scaled(
                        self.photo_label.size(),
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
                return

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

    def _editar_animal(self):
        dialog = PetFormDialog(self, self.pet_data)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.pet_data.update(dialog.pet_data)
            self._dados_alterados = True
            self._atualizar_informacoes_visuais()
            self._atualizar_status_visual()
            self._carregar_foto()

    def _excluir_animal(self):
        animal_id = self.pet_data.get("id")
        if not animal_id:
            QMessageBox.critical(
                self, "Erro", "Não foi possível identificar o animal para exclusão."
            )
            return

        nome = str(self.pet_data.get("nome") or "este animal").strip()
        resposta = QMessageBox.question(
            self,
            "Confirmar exclusão",
            f"Tem certeza que deseja excluir '{nome}' do catálogo?\n"
            "Esta ação removerá o registro permanentemente.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if resposta != QMessageBox.StandardButton.Yes:
            return

        try:
            deletar_animal(animal_id)
        except Exception as error:
            QMessageBox.critical(
                self,
                "Erro",
                f"Não foi possível excluir o animal:\n{error}",
            )
            return

        QMessageBox.information(
            self,
            "Animal excluído",
            f"O registro de '{nome}' foi removido do catálogo com sucesso.",
        )
        self.accept()

    def _fechar_dialogo(self):
        if self._dados_alterados:
            self.accept()
        else:
            self.reject()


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

        # Miniatura de Foto
        self.foto_lbl = QLabel()
        self.foto_lbl.setFixedSize(186, 140)
        self.foto_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.foto_lbl.setText("📷 Sem foto")
        self.foto_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        font = self.foto_lbl.font()
        font.setPointSize(12)
        font.setBold(True)
        self.foto_lbl.setFont(font)
        self.foto_lbl.setStyleSheet(
            "background: #EFECE5; border-radius: 10px; color: #6E7B73;"
        )
        layout.addWidget(self.foto_lbl)

        # Nome
        nome_lbl = QLabel(pet_data.get("nome", "Sem Nome"))
        nome_lbl.setStyleSheet(
            "font-size: 16px; font-weight: 800; color: #1F2924; margin-top: 8px;"
        )
        nome_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        layout.addWidget(nome_lbl)

        # Espécie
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
        status_lbl.setStyleSheet(
            f"color: {color}; background: {bg_color}; padding: 4px 8px; "
            "border-radius: 4px; font-weight: bold; font-size: 11px;"
        )
        status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        status_lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        layout.addWidget(status_lbl)

        self._carregar_foto()

    def _aplicar_pixmap_miniatura(self, foto: QPixmap) -> bool:
        if foto.isNull():
            return False
        self.foto_lbl.setText("")
        self.foto_lbl.setPixmap(
            foto.scaled(
                self.foto_lbl.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )
        return True

    def _carregar_foto(self):
        self.foto_lbl.setPixmap(QPixmap())
        foto_url = str(self.pet_data.get("foto_url") or "").strip()
        if not foto_url:
            self.foto_lbl.setText("📷 Sem foto")
            return

        if os.path.isfile(foto_url):
            if self._aplicar_pixmap_miniatura(QPixmap(foto_url)):
                return

        url = QUrl(foto_url)
        if url.isLocalFile() and os.path.isfile(url.toLocalFile()):
            if self._aplicar_pixmap_miniatura(QPixmap(url.toLocalFile())):
                return

        if url.scheme() not in ("http", "https"):
            self.foto_lbl.setText("📷 Sem foto")
            return

        self.foto_lbl.setText("Carregando...")
        self._network_manager = QNetworkAccessManager(self)
        self._network_manager.finished.connect(self._foto_carregada)
        self._network_manager.get(QNetworkRequest(url))

    def _foto_carregada(self, reply):
        try:
            if reply.error() != QNetworkReply.NetworkError.NoError:
                self.foto_lbl.setText("📷 Sem foto")
                return

            foto = QPixmap()
            if not foto.loadFromData(reply.readAll()):
                self.foto_lbl.setText("📷 Sem foto")
                return

            self._aplicar_pixmap_miniatura(foto)
        finally:
            reply.deleteLater()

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
        self.grid_layout.setAlignment(
            Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft
        )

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
        max_cols = 4  # Max cards per row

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
            mesmo_nome = (
                alvo_nome
                and str(pet.get("nome") or "").strip().casefold() == alvo_nome
            )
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
            self._carregar_animais()

    def _abrir_detalhes(self, pet):
        dialog = AnimalDetailDialog(pet, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._carregar_animais()
