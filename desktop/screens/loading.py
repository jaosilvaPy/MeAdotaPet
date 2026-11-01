import logging
import time

from PySide6.QtCore import QRectF, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QLabel,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from services.funcionarios_service import (
    MENSAGEM_CONTA_BLOQUEADA,
    autenticar_funcionario_mock,
    limpar_falhas_login,
    registrar_falha_login,
    verificar_bloqueio_brute_force,
    verificar_status_redefinicao,
)
from services.interessados_service import listar_interessados
from services.supabase_client import MOCK_MODE, supabase


def autenticar_credenciais_usuario(email: str, password: str) -> dict:
    """Executa a validação de credenciais e perfil do funcionário (Mock ou Supabase)."""
    verificar_bloqueio_brute_force(email)

    if MOCK_MODE:
        return autenticar_funcionario_mock(email, password)

    try:
        result = supabase.auth.sign_in_with_password(
            {
                "email": email,
                "password": password,
            }
        )
    except Exception as error:
        logging.error("Falha na autenticação Supabase: %s", error)
        falha = registrar_falha_login(email)
        if falha.get("bloqueado"):
            raise RuntimeError(MENSAGEM_CONTA_BLOQUEADA) from error
        restantes = falha["max_tentativas"] - falha["tentativas"]
        raise ValueError(
            f"E-mail ou senha inválidos. Tentativa {falha['tentativas']} de "
            f"{falha['max_tentativas']} (restam {restantes} antes do bloqueio)."
        ) from error

    user_meta = getattr(result.user, "user_metadata", None) or {}
    if isinstance(user_meta, dict) and user_meta.get("bloqueado_brute_force") is True:
        try:
            supabase.auth.sign_out()
        except Exception:
            pass
        raise RuntimeError(MENSAGEM_CONTA_BLOQUEADA)

    try:
        profile_response = (
            supabase.table("usuarios_ong")
            .select("id, nome, cargo, role, ativo, deve_redefinir_senha")
            .eq("id", str(result.user.id))
            .execute()
        )
        profile_data = profile_response.data or []
    except Exception as error:
        logging.error("Falha ao consultar perfil na tabela usuarios_ong: %s", error)
        try:
            supabase.auth.sign_out()
        except Exception:
            pass
        raise RuntimeError(
            "Não foi possível carregar as permissões do seu perfil. "
            "Tente novamente ou verifique sua conexão."
        ) from error

    if not profile_data:
        logging.warning(
            "Usuário %s autenticado no Auth, mas sem linha em usuarios_ong.",
            result.user.id,
        )
        try:
            supabase.auth.sign_out()
        except Exception:
            pass
        raise RuntimeError(
            "Usuário autenticado, mas seu perfil não foi localizado na tabela 'usuarios_ong'. "
            "Contate o administrador da ONG para cadastrar seus dados de acesso."
        )

    profile = profile_data[0]
    if profile.get("ativo") is False:
        try:
            supabase.auth.sign_out()
        except Exception:
            pass
        raise RuntimeError(
            "Sua conta está desativada. Entre em contato com a Administração da ONG."
        )

    limpar_falhas_login(email)

    role = str(profile.get("role") or "").strip().lower()
    nome = profile.get("nome") or (
        result.user.email.split("@", 1)[0] if result.user.email else "Funcionário"
    )
    cargo = profile.get("cargo") or (
        "Administrador(a)" if role == "admin" else "Atendente"
    )

    return {
        "id": str(result.user.id),
        "email": result.user.email,
        "nome": nome,
        "cargo": cargo,
        "role": role,
        "ativo": profile.get("ativo", True),
        "deve_redefinir_senha": bool(profile.get("deve_redefinir_senha", False)),
    }


class LoginLoaderThread(QThread):
    """Executa autenticação e carregamento de dados iniciais em segundo plano.

    Garante que a tela de carregamento apareça no exato instante em que o usuário
    pressiona Enter ou clica em Entrar, sem bloquear a thread principal (GUI).
    """

    etapa_alterada = Signal(str, str)
    redefinicao_necessaria = Signal(str)
    erro_autenticacao = Signal(str)
    erro_carregamento = Signal(str)
    login_concluido = Signal(dict, list)

    def __init__(self, email: str, password: str, parent=None):
        super().__init__(parent)
        self.email = (email or "").strip()
        self.password = password or ""

    def run(self):
        inicio = time.monotonic()
        try:
            status = verificar_status_redefinicao(self.email)
            if status.get("deve_redefinir_senha", False):
                self.redefinicao_necessaria.emit(self.email)
                return
        except Exception as error:
            self.erro_autenticacao.emit(str(error))
            return

        if not self.password:
            self.erro_autenticacao.emit("Informe seu e-mail e sua senha.")
            return

        try:
            usuario = autenticar_credenciais_usuario(self.email, self.password)
        except Exception as error:
            self.erro_autenticacao.emit(str(error))
            return

        self.etapa_alterada.emit(
            "Carregando o sistema...",
            "Buscando informações dos adotantes e preparando a tela inicial.",
        )

        try:
            registros = listar_interessados() or []
        except Exception as error:
            logging.error(
                "Erro ao carregar interessados em segundo plano durante o login: %s",
                error,
                exc_info=True,
            )
            mensagem_amigavel = (
                "Não foi possível sincronizar todos os registros no momento. "
                "O painel será aberto e você poderá atualizar os dados em seguida."
            )
            self.erro_carregamento.emit(mensagem_amigavel)
            registros = []

        # Garante tempo mínimo visual suave caso esteja em MOCK_MODE instantâneo
        decorrido = time.monotonic() - inicio
        if decorrido < 0.35:
            self.msleep(int((0.35 - decorrido) * 1000))

        self.login_concluido.emit(usuario, registros)


class DataLoaderThread(QThread):
    """Trabalhador em segundo plano (QThread) para buscar os dados iniciais do painel.

    Executa a consulta `listar_interessados()` fora da thread principal (GUI),
    garantindo que a animação de carregamento permaneça fluida e sem congelamentos.
    """

    dados_carregados = Signal(list)
    carregamento_concluido = Signal()
    erro_carregamento = Signal(str)

    def run(self):
        try:
            registros = listar_interessados() or []
            self.dados_carregados.emit(registros)
            self.carregamento_concluido.emit()
        except Exception as error:
            logging.error(
                "Erro ao carregar interessados em segundo plano durante a transição: %s",
                error,
                exc_info=True,
            )
            mensagem_amigavel = (
                "Não foi possível sincronizar todos os registros no momento. "
                "O painel será aberto e você poderá atualizar os dados em seguida."
            )
            self.erro_carregamento.emit(mensagem_amigavel)
            self.dados_carregados.emit([])
            self.carregamento_concluido.emit()


class LoadingSpinner(QWidget):
    """Spinner vetorial customizado renderizado via QPainter (100% nativo do PySide6).

    Desenha um anel de base suave e dois arcos concêntricos animados nas cores
    institucionais da ONG Abrace (Verde Sálvia #2F5D50 e Terracota #C86D51).
    """

    def __init__(self, size: int = 64, parent=None):
        super().__init__(parent)
        self._size = size
        self._angle = 0
        self.setFixedSize(size, size)

        self._timer = QTimer(self)
        self._timer.setInterval(16)  # ~60 FPS
        self._timer.timeout.connect(self._advance_frame)

    def start(self):
        if not self._timer.isActive():
            self._timer.start()
        self.update()

    def stop(self):
        if self._timer.isActive():
            self._timer.stop()

    def showEvent(self, event):
        super().showEvent(event)
        self.start()

    def hideEvent(self, event):
        self.stop()
        super().hideEvent(event)

    def _advance_frame(self):
        self._angle = (self._angle + 6) % 360
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        stroke_width = 4.5
        margin = stroke_width + 3.0
        rect = QRectF(
            margin,
            margin,
            self.width() - (margin * 2),
            self.height() - (margin * 2),
        )

        # 1. Trilha circular de fundo (Verde Sálvia Suave)
        track_pen = QPen(QColor("#E3EFEA"), stroke_width)
        track_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(track_pen)
        painter.drawEllipse(rect)

        # 2. Arco principal em rotação (Verde Sálvia Profundo)
        primary_pen = QPen(QColor("#2F5D50"), stroke_width)
        primary_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(primary_pen)
        start_angle_qt = int(-self._angle * 16)
        span_angle_qt = int(-110 * 16)
        painter.drawArc(rect, start_angle_qt, span_angle_qt)

        # 3. Arco secundário em contra-rotação sutil (Terracota Acolhedor)
        inner_margin = margin + 8.5
        inner_rect = QRectF(
            inner_margin,
            inner_margin,
            self.width() - (inner_margin * 2),
            self.height() - (inner_margin * 2),
        )
        accent_pen = QPen(QColor("#C86D51"), 3.0)
        accent_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(accent_pen)
        inner_start_qt = int((self._angle * 1.4) * 16)
        inner_span_qt = int(75 * 16)
        painter.drawArc(inner_rect, inner_start_qt, inner_span_qt)

        painter.end()


class LoadingPage(QWidget):
    """Tela de transição exibida entre o Login e o Dashboard (Home).

    Combina um spinner vetorial animado e uma barra de progresso indeterminada
    nativa do PySide6 com feedback textual claro para o usuário.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("loadingPage")
        self._build_ui()

    def _build_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(32, 32, 32, 32)
        root_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card = QFrame()
        card.setObjectName("loadingCard")
        card.setFixedWidth(440)

        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(31, 41, 36, 18))
        card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(40, 42, 40, 38)
        card_layout.setSpacing(14)
        card_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Animação 1: Spinner vetorial nativo via QPainter
        self.spinner = LoadingSpinner(size=68, parent=card)
        card_layout.addWidget(
            self.spinner,
            alignment=Qt.AlignmentFlag.AlignHCenter,
        )

        card_layout.addSpacing(6)

        # Rótulo principal estilizado
        self.title_label = QLabel("Carregando o sistema...")
        self.title_label.setObjectName("loadingTitle")
        self.title_label.setFont(QFont("Segoe UI", 17, QFont.Weight.Bold))
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.title_label)

        # Rótulo complementar com contexto da operação
        self.subtitle_label = QLabel(
            "Buscando informações dos adotantes e preparando o painel de triagem."
        )
        self.subtitle_label.setObjectName("loadingSubtitle")
        self.subtitle_label.setFont(QFont("Segoe UI", 10, QFont.Weight.Normal))
        self.subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.subtitle_label.setWordWrap(True)
        card_layout.addWidget(self.subtitle_label)

        card_layout.addSpacing(8)

        # Animação 2: QProgressBar nativo em modo indeterminado infinito (0, 0)
        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("loadingProgressBar")
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(6)
        self.progress_bar.setFixedWidth(280)
        card_layout.addWidget(
            self.progress_bar,
            alignment=Qt.AlignmentFlag.AlignHCenter,
        )

        root_layout.addWidget(card)

    def set_messages(self, title: str, subtitle: str = ""):
        """Permite atualizar os textos informativos durante a transição."""
        self.title_label.setText(title)
        if subtitle:
            self.subtitle_label.setText(subtitle)

    def start_animation(self):
        self.spinner.start()

    def stop_animation(self):
        self.spinner.stop()


LoadingScreen = LoadingPage
