from html import escape as html_escape
from urllib.parse import urlencode

from PySide6.QtCore import Qt, QDate, QDateTime, QTime
from PySide6.QtGui import QTextCharFormat, QColor, QFont
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFormLayout, QVBoxLayout,
    QHBoxLayout, QPushButton, QLabel, QCalendarWidget, QTimeEdit,
    QMessageBox, QTextBrowser, QLineEdit,
)

from services.interessados_service import (
    atualizar_interessado,
    atualizar_status_triagem,
    resolver_dados_animal,
)
from services.whatsapp import build_whatsapp_url, get_applicant_phone


def show_edit_record_dialog(parent, item, on_success_callback=None):
    dialog = QDialog(parent)
    dialog.setWindowTitle(f"Editar ficha - {item.get('nome', 'Adotante')}")
    dialog.setMinimumWidth(500)
    dialog.setModal(True)
    dialog.setStyleSheet("QDialog { background: #FFFFFF; }")

    layout = QVBoxLayout(dialog)
    layout.setContentsMargins(24, 24, 24, 24)
    layout.setSpacing(16)

    title = QLabel("Editar ficha do adotante")
    title.setStyleSheet("font-size: 20px; font-weight: 800; color: #1F2924;")
    layout.addWidget(title)

    subtitle = QLabel(
        "Atualize os dados de contato, interesse e andamento da triagem."
    )
    subtitle.setStyleSheet("color: #6E7B73; font-size: 12px;")
    layout.addWidget(subtitle)

    form = QFormLayout()
    form.setVerticalSpacing(12)
    nome = QLineEdit(str(item.get("nome") or ""))
    nome.setObjectName("editAdopterName")
    email = QLineEdit(str(item.get("email") or ""))
    email.setObjectName("editAdopterEmail")
    telefone = QLineEdit(str(get_applicant_phone(item) or ""))
    telefone.setObjectName("editAdopterPhone")
    telefone.setPlaceholderText("(DDD) 9XXXX-XXXX")
    animal_interesse = QLineEdit(str(item.get("animal_interesse") or ""))
    animal_interesse.setObjectName("editAdopterAnimal")
    animal_detalhes = QLineEdit(str(item.get("animal_detalhes") or ""))
    animal_detalhes.setObjectName("editAdopterAnimalDetails")

    status = QComboBox()
    status.setObjectName("editAdopterStatus")
    status_options = (
        ("Em análise", "em_analise"),
        ("Aprovado", "aprovado"),
        ("Recusado", "recusado"),
    )
    _populate_combo(status, status_options, item.get("status"))

    status_triagem = QComboBox()
    status_triagem.setObjectName("editAdopterTriageStatus")
    triagem_options = (
        ("Pendente", "pendente"),
        ("Iniciada", "iniciada"),
        ("Completa", "completa"),
        ("Aguardando confirmação", "Aguardando_confirmacao"),
    )
    _populate_combo(status_triagem, triagem_options, item.get("status_triagem"))

    form.addRow("Nome completo", nome)
    form.addRow("E-mail", email)
    form.addRow("Telefone / WhatsApp", telefone)
    form.addRow("Animal de interesse", animal_interesse)
    form.addRow("Detalhes do animal", animal_detalhes)
    form.addRow("Status do processo", status)
    form.addRow("Etapa da triagem", status_triagem)
    layout.addLayout(form)

    buttons = QDialogButtonBox(
        QDialogButtonBox.StandardButton.Save
        | QDialogButtonBox.StandardButton.Cancel
    )
    buttons.button(QDialogButtonBox.StandardButton.Save).setText("Salvar alterações")

    def validate_and_accept():
        if not nome.text().strip() or "@" not in email.text().strip():
            QMessageBox.warning(
                dialog,
                "Dados inválidos",
                "Informe o nome completo e um e-mail válido.",
            )
            return
        dialog.accept()

    buttons.accepted.connect(validate_and_accept)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)

    if dialog.exec() != QDialog.DialogCode.Accepted:
        return

    nome_value = nome.text().strip()
    email_value = email.text().strip()
    dados = {
        "nome": nome_value,
        "email": email_value,
        "telefone": telefone.text().strip(),
        "animal_interesse": animal_interesse.text().strip(),
        "animal_detalhes": animal_detalhes.text().strip(),
        "status": status.currentData(),
        "status_triagem": status_triagem.currentData(),
    }
    try:
        atualizar_interessado(item, dados)
    except Exception as error:
        QMessageBox.critical(parent, "Erro ao salvar ficha", str(error))
        return

    QMessageBox.information(parent, "Ficha atualizada", "As alterações foram salvas.")
    if on_success_callback:
        on_success_callback()


def _populate_combo(combo, options, current_value):
    for label, value in options:
        combo.addItem(label, value)
    if current_value and combo.findData(current_value) == -1:
        combo.addItem(str(current_value).replace("_", " ").title(), current_value)
    combo.setCurrentIndex(max(0, combo.findData(current_value)))


def show_view_record_dialog(parent, item):
    janela = QDialog(parent)
    janela.setWindowTitle(f"Análise de Risco IA - {item.get('nome', 'Adotante')}")
    janela.resize(900, 720)
    janela.setModal(True)
    janela.setStyleSheet("QDialog { background: #FFFFFF; }")

    layout = QVBoxLayout(janela)
    layout.setContentsMargins(24, 24, 24, 24)
    layout.setSpacing(16)

    navegador = QTextBrowser()
    navegador.setOpenExternalLinks(True)
    navegador.setStyleSheet(
        """
        QTextBrowser {
            background: #FFFFFF;
            border: 1px solid #E6E2D8;
            border-radius: 10px;
            padding: 24px;
            color: #1F2924;
        }
        """
    )

    raw_score = item.get("nivel_risco_ia_score")
    try:
        score = int(raw_score) if raw_score is not None else None
    except (ValueError, TypeError):
        score = None

    nivel = item.get("nivel_risco_ia") or ("Sem IA" if score is None else "Médio")

    pet_nome, pet_detalhe, _ = resolver_dados_animal(item)

    analise_ia = item.get("analise_ia_detalhada")
    if isinstance(analise_ia, str):
        try:
            import json
            analise_ia = json.loads(analise_ia)
        except Exception:
            analise_ia = None
    if not isinstance(analise_ia, dict):
        analise_ia = {
            "resumo": "Cadastro realizado sem análise automática da Inteligência Artificial (Sem IA).",
            "pontos_positivos": ["Sem avaliação automática da IA."],
            "pontos_negativos": ["Requer triagem manual pela equipe."]
        }

    pontos_positivos = analise_ia.get("pontos_positivos") or []
    if isinstance(pontos_positivos, str):
        pontos_positivos = [pontos_positivos]
    pontos_negativos = analise_ia.get("pontos_negativos") or []
    if isinstance(pontos_negativos, str):
        pontos_negativos = [pontos_negativos]

    if score is None:
        cor_score = "#4B5563"
        score_display = "⚪ Sem IA"
    elif score <= 30:
        cor_score = "#B83B2B"
        score_display = f"{score}/100 - Risco {nivel}"
    elif score <= 70:
        cor_score = "#8C3F27"
        score_display = f"{score}/100 - Risco {nivel}"
    else:
        cor_score = "#2F5D50"
        score_display = f"{score}/100 - Risco {nivel}"

    html = []
    html.append(
        """
        <style>
            body { font-family: 'Segoe UI', Arial, sans-serif; }
            .titulo { color: #2F5D50; font-size: 22px; font-weight: bold; margin-bottom: 5px; }
            .subtitulo { color: #6E7B73; font-size: 14px; margin-bottom: 20px; }
            .card-score { background: #FCFBF8; border: 1px solid #E6E2D8; border-radius: 10px; padding: 16px; margin-bottom: 20px; text-align: center;}
            .score-text { font-size: 28px; font-weight: 900; }
            .secao-titulo { color: #1F2924; font-size: 16px; font-weight: bold; margin-top: 25px; margin-bottom: 10px; border-bottom: 1px solid #E6E2D8; padding-bottom: 5px;}
            .texto-resumo { color: #4A5750; font-size: 14px; line-height: 1.6; }
            ul { margin-top: 5px; padding-left: 20px; }
            li { margin-bottom: 8px; font-size: 14px; line-height: 1.5; }
            .positivo li { color: #2F5D50; }
            .negativo li { color: #B83B2B; }
        </style>
        """
    )

    nome_esc = html_escape(str(item.get("nome", "Não informado")))
    pet_nome_esc = html_escape(str(pet_nome))
    pet_detalhe_esc = html_escape(str(pet_detalhe))
    score_display_esc = html_escape(str(score_display))
    resumo_esc = html_escape(str(analise_ia.get("resumo", ""))).replace("\n", "<br>")

    html.append(f"<div class='titulo'>Parecer da IA: {nome_esc}</div>")
    html.append(f"<div class='subtitulo'><b>Animal de interesse:</b> {pet_nome_esc} &nbsp;|&nbsp; <b>Detalhes:</b> {pet_detalhe_esc}</div>")

    html.append(
        f"<div class='card-score'>"
        f"  <div style='color: #6E7B73; font-size: 13px; font-weight: bold; text-transform: uppercase;'>Nível de Risco Identificado</div>"
        f"  <div class='score-text' style='color: {cor_score};'>{score_display_esc}</div>"
        f"</div>"
    )

    html.append("<div class='secao-titulo'>📋 Resumo da Avaliação</div>")
    html.append(f"<div class='texto-resumo'>{resumo_esc}</div>")

    html.append("<div class='secao-titulo' style='color: #2F5D50;'>✔️ Pontos Positivos (Prós)</div>")
    html.append("<ul class='positivo'>")
    for ponto in pontos_positivos:
        html.append(f"<li>{html_escape(str(ponto))}</li>")
    html.append("</ul>")

    html.append("<div class='secao-titulo' style='color: #B83B2B;'>⚠️ Pontos de Atenção (Riscos)</div>")
    html.append("<ul class='negativo'>")
    for ponto in pontos_negativos:
        html.append(f"<li>{html_escape(str(ponto))}</li>")
    html.append("</ul>")

    navegador.setHtml("".join(html))
    layout.addWidget(navegador, 1)

    botoes = QHBoxLayout()
    botoes.addStretch()

    fechar = QPushButton("Fechar Análise")
    fechar.setObjectName("secondaryButton")
    fechar.setMinimumHeight(44)
    fechar.setMinimumWidth(120)
    fechar.setCursor(Qt.CursorShape.PointingHandCursor)
    fechar.clicked.connect(janela.accept)

    botoes.addWidget(fechar)
    layout.addLayout(botoes)

    janela.exec()


def show_schedule_interview_dialog(parent, item, on_success_callback=None):
    dialog = QDialog(parent)
    dialog.setWindowTitle(f"Agendar Entrevista - {item.get('nome', 'Adotante')}")
    dialog.resize(460, 500)
    dialog.setModal(True)
    dialog.setStyleSheet("QDialog { background: #FFFFFF; }")

    layout = QVBoxLayout(dialog)
    layout.setContentsMargins(24, 24, 24, 24)
    layout.setSpacing(16)

    # Cabeçalho
    title = QLabel(f"Agendar entrevista com {item.get('nome')}")
    title.setStyleSheet("font-size: 18px; font-weight: 800; color: #1F2924;")
    layout.addWidget(title)

    subtitle = QLabel("Selecione a data e o horário para notificar o adotante.")
    subtitle.setStyleSheet("color: #6E7B73; font-size: 12px;")
    layout.addWidget(subtitle)

    # =================================================
    # CALENDÁRIO
    # =================================================
    calendar = QCalendarWidget()
    calendar.setMinimumDate(QDate.currentDate())
    calendar.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)

    calendar.setStyleSheet("""
        QCalendarWidget QWidget {
            alternate-background-color: #FCFBF8;
        }
        QCalendarWidget QAbstractItemView:enabled {
            background-color: #FFFFFF;
            color: #1F2924;
            font-size: 14px;
        }
        /* A REGRA DE OURO: Força a célula selecionada a mudar de cor */
        QCalendarWidget QAbstractItemView::item:selected {
            background-color: #E3EFEA;
            color: #2F5D50;
            font-weight: bold;
        }
        QCalendarWidget QAbstractItemView:disabled {
            color: #B8D1C8;
        }
        QCalendarWidget QWidget#qt_calendar_navigationbar {
            background-color: #EFECE5;
            border-bottom: 1px solid #E6E2D8;
            padding: 4px;
        }
        QCalendarWidget QToolButton {
            color: #1F2924;
            font-weight: bold;
            background: transparent;
            border: none;
        }
        QCalendarWidget QToolButton:hover {
            background-color: #E3EFEA;
            border-radius: 4px;
        }
    """)

    # Configura as cores dos dias
    header_format = QTextCharFormat()
    header_format.setForeground(QColor("#6E7B73"))
    header_format.setFontWeight(QFont.Bold)
    calendar.setHeaderTextFormat(header_format)

    normal_format = QTextCharFormat()
    normal_format.setForeground(QColor("#1F2924"))
    weekend_format = QTextCharFormat()
    weekend_format.setForeground(QColor("#DC2626"))

    calendar.setWeekdayTextFormat(Qt.DayOfWeek.Saturday, weekend_format)
    calendar.setWeekdayTextFormat(Qt.DayOfWeek.Sunday, weekend_format)
    for day in [Qt.DayOfWeek.Monday, Qt.DayOfWeek.Tuesday, Qt.DayOfWeek.Wednesday, Qt.DayOfWeek.Thursday, Qt.DayOfWeek.Friday]:
        calendar.setWeekdayTextFormat(day, normal_format)

    layout.addWidget(calendar)

    # =================================================
    # SELETOR DE HORÁRIO
    # =================================================
    time_layout = QHBoxLayout()
    time_label = QLabel("Horário da Entrevista:")
    time_label.setStyleSheet("font-weight: bold; color: #1F2924;")

    time_edit = QTimeEdit()
    time_edit.setTime(QTime(14, 0))
    time_edit.setDisplayFormat("HH:mm")
    time_edit.setFixedSize(120, 36)

    # Criação de triângulos via CSS puro para as setinhas aparecerem nítidas
    time_edit.setStyleSheet("""
        QTimeEdit {
            background: #FFFFFF;
            color: #1F2924;
            border: 1px solid #E6E2D8;
            border-radius: 10px;
            padding: 4px 12px;
            font-size: 15px;
            font-weight: bold;
        }
        QTimeEdit::up-button, QTimeEdit::down-button {
            width: 26px;
            background: #FCFBF8;
            border-left: 1px solid #E6E2D8;
        }
        QTimeEdit::up-button:hover, QTimeEdit::down-button:hover {
            background: #EFECE5;
        }
        /* Setinha para cima */
        QTimeEdit::up-arrow {
            width: 0; height: 0;
            border-left: 5px solid transparent;
            border-right: 5px solid transparent;
            border-bottom: 5px solid #4A5750;
        }
        /* Setinha para baixo */
        QTimeEdit::down-arrow {
            width: 0; height: 0;
            border-left: 5px solid transparent;
            border-right: 5px solid transparent;
            border-top: 5px solid #4A5750;
        }
    """)

    time_layout.addWidget(time_label)
    time_layout.addWidget(time_edit)
    time_layout.addStretch()
    layout.addLayout(time_layout)

    # =================================================
    # RODAPÉ E LÓGICA DE CONFIRMAÇÃO
    # =================================================
    buttons = QHBoxLayout()
    buttons.addStretch()

    cancel = QPushButton("Cancelar")
    cancel.setObjectName("secondaryButton")
    cancel.setMinimumWidth(100)
    cancel.setCursor(Qt.CursorShape.PointingHandCursor)
    cancel.clicked.connect(dialog.reject)

    confirm = QPushButton("Confirmar e Notificar")
    confirm.setObjectName("primaryButton")
    confirm.setMinimumWidth(160)
    confirm.setCursor(Qt.CursorShape.PointingHandCursor)

    def on_confirm():
            from PySide6.QtGui import QDesktopServices
            from PySide6.QtCore import QUrl
            
            data_selecionada = calendar.selectedDate().toString("dd/MM/yyyy")
            hora_selecionada = time_edit.time().toString("HH:mm")

            numero_cliente = get_applicant_phone(item)
            pet_nome, pet_detalhe, _ = resolver_dados_animal(item)
            trecho_pet = (
                f"para adoção de {pet_nome}"
                if pet_nome and pet_nome != "Sem preferência"
                else "de adoção"
            )
            mensagem = (
                f"Olá, {item.get('nome', 'tudo bem')}! A ONG Abrace aprovou a sua "
                f"fase inicial e sua entrevista {trecho_pet} foi agendada "
                f"para o dia {data_selecionada} às {hora_selecionada}. "
                "Por favor, confirme sua disponibilidade."
            )
            try:
                whatsapp_url = build_whatsapp_url(item, mensagem)
            except ValueError as error:
                QMessageBox.warning(dialog, "WhatsApp indisponível", str(error))
                return

            try:
                atualizar_status_triagem(
                    item.get("id"),
                    "Aguardando_confirmacao",
                )
            except Exception as error:
                QMessageBox.critical(
                    dialog,
                    "Erro ao atualizar agendamento",
                    f"Não foi possível atualizar o status da triagem: {error}",
                )
                return

            if not QDesktopServices.openUrl(QUrl(whatsapp_url)):
                QMessageBox.warning(
                    dialog,
                    "WhatsApp não aberto",
                    "O agendamento foi atualizado, mas não foi possível abrir o "
                    "WhatsApp Web. Verifique o navegador padrão.",
                )
            else:
                QMessageBox.information(
                    dialog,
                    "Mensagem preparada no WhatsApp",
                    "O WhatsApp Web foi aberto com o telefone e a mensagem "
                    "preenchidos. Revise o texto e clique em Enviar.",
                )
            
            # =================================================
            # 3. EXPORTAR PARA GOOGLE CALENDAR
            # =================================================
            resposta_calendar = QMessageBox.question(
                dialog,
                "Google Agenda",
                "Deseja adicionar esta entrevista ao seu Google Agenda no navegador?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if resposta_calendar == QMessageBox.StandardButton.Yes:
                # O Google exige o formato YYYYMMDDTHHmmSS (com avanço seguro caso passe da meia-noite)
                inicio_dt = QDateTime(calendar.selectedDate(), time_edit.time())
                fim_dt = inicio_dt.addSecs(3600)
                inicio_str = inicio_dt.toString("yyyyMMdd'T'HHmm00")
                fim_str = fim_dt.toString("yyyyMMdd'T'HHmm00")

                pet_resumo = (
                    f"{pet_nome} ({pet_detalhe})"
                    if pet_detalhe and pet_detalhe != "-"
                    else pet_nome
                )
                titulo = f"Entrevista de Adoção: {item.get('nome')}"
                descricao = (
                    "Entrevista presencial/online de triagem.\n"
                    f"Pet de interesse: {pet_resumo}\n"
                    f"Contato: {numero_cliente}"
                )

                params = {
                    "action": "TEMPLATE",
                    "text": titulo,
                    "details": descricao,
                    "dates": f"{inicio_str}/{fim_str}"
                }
                
                # Monta a URL e abre no navegador padrão do PC
                url_google = "https://calendar.google.com/calendar/render?" + urlencode(params)
                QDesktopServices.openUrl(QUrl(url_google))

            dialog.accept()
            if on_success_callback:
                on_success_callback()

    buttons.addWidget(cancel)
    buttons.addWidget(confirm)
    confirm.clicked.connect(on_confirm)
    layout.addLayout(buttons)

    dialog.exec()
