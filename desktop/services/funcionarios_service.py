from datetime import datetime, timezone
import logging
from uuid import uuid4

from services.supabase_client import MOCK_MODE, supabase

_mock_funcionarios = [
    {
        "id": "demo-admin-001",
        "nome": "Ana Souza (Teste)",
        "email": "ana.admin@example.org",
        "cargo": "Coordenação",
        "role": "admin",
        "ativo": True,
        "deve_redefinir_senha": True,
        "solicitou_redefinicao_senha": False,
        "senha": None,
        "created_at": "2026-10-01T09:00:00+00:00",
    },
    {
        "id": "demo-atendente-001",
        "nome": "Bruno Lima (Teste)",
        "email": "bruno.atendimento@example.org",
        "cargo": "Atendimento",
        "role": "atendente",
        "ativo": True,
        "deve_redefinir_senha": True,
        "solicitou_redefinicao_senha": False,
        "senha": None,
        "created_at": "2026-10-03T10:30:00+00:00",
    },
    {
        "id": "demo-voluntario-001",
        "nome": "Clara Reis (Teste)",
        "email": "clara.voluntaria@example.org",
        "cargo": "Apoio voluntário",
        "role": "voluntario",
        "ativo": False,
        "deve_redefinir_senha": False,
        "solicitou_redefinicao_senha": False,
        "senha": "clara123",
        "created_at": "2026-10-06T14:15:00+00:00",
    },
]


def obter_funcionario_mock(email):
    """Busca funcionário mock cadastrado por e-mail."""
    email_normalizado = (email or "").strip().casefold()
    for funcionario in _mock_funcionarios:
        if funcionario.get("email", "").strip().casefold() == email_normalizado:
            return funcionario.copy()
    raise ValueError("E-mail não encontrado. Verifique se digitou corretamente.")


def autenticar_funcionario_mock(email, senha):
    """Valida e-mail, status ativo e senha exata do funcionário em modo de teste."""
    funcionario = obter_funcionario_mock(email)
    if not funcionario.get("ativo", True):
        raise RuntimeError(
            "Sua conta está desativada. Entre em contato com a Administração da ONG."
        )
    if funcionario.get("deve_redefinir_senha", False) or not funcionario.get("senha"):
        raise RuntimeError(
            "É necessário redefinir sua senha antes de acessar o sistema."
        )
    if str(senha or "") != str(funcionario.get("senha")):
        raise ValueError("E-mail ou senha inválidos.")
    return funcionario


def verificar_status_redefinicao(email):
    """Verifica se o funcionário está ativo e autorizado a redefinir a senha."""
    try:
        email_limpo = (email or "").strip()
        if not email_limpo:
            raise ValueError("Informe o seu e-mail para continuar.")

        if MOCK_MODE:
            funcionario = obter_funcionario_mock(email_limpo)
            if not funcionario.get("ativo", True):
                raise RuntimeError(
                    "Sua conta está desativada. Entre em contato com a Administração da ONG."
                )
            return {
                "ativo": True,
                "deve_redefinir_senha": bool(funcionario.get("deve_redefinir_senha", False)),
                "solicitou_redefinicao_senha": bool(
                    funcionario.get("solicitou_redefinicao_senha", False)
                ),
            }

        return _invocar_admin("check_reset_status", {"email": email_limpo})
    except (ValueError, RuntimeError):
        raise
    except Exception as error:
        logging.error("Erro ao verificar status de redefinição de senha: %s", error)
        raise RuntimeError(
            "Não foi possível verificar a permissão de redefinição de senha."
        ) from error


def solicitar_redefinicao_senha(email):
    """Registra que o funcionário solicitou à Administração a troca de sua senha."""
    try:
        email_limpo = (email or "").strip()
        if not email_limpo:
            raise ValueError("Não foi possível identificar o e-mail do usuário.")

        if MOCK_MODE:
            email_normalizado = email_limpo.casefold()
            encontrados = [
                f
                for f in _mock_funcionarios
                if f.get("email", "").strip().casefold() == email_normalizado
            ]
            if not encontrados:
                raise ValueError("Funcionário não encontrado.")
            for funcionario in encontrados:
                funcionario["solicitou_redefinicao_senha"] = True
            return {"id": encontrados[0]["id"], "solicitou_redefinicao_senha": True}

        return _invocar_admin("request_reset", {"email": email_limpo})
    except (ValueError, RuntimeError):
        raise
    except Exception as error:
        logging.error("Erro ao solicitar redefinição de senha: %s", error)
        raise RuntimeError(
            "Não foi possível enviar a solicitação de troca de senha."
        ) from error


def redefinir_senha_autorizada(email, nova_senha):
    """Redefine a senha do funcionário no primeiro acesso ou quando autorizado pelo Admin."""
    try:
        email_limpo = (email or "").strip()
        if not email_limpo:
            raise ValueError("Informe o seu e-mail.")
        if not nova_senha or len(nova_senha) < 6:
            raise ValueError("A nova senha deve ter pelo menos 6 caracteres.")

        if MOCK_MODE:
            email_normalizado = email_limpo.casefold()
            encontrados = [
                f
                for f in _mock_funcionarios
                if f.get("email", "").strip().casefold() == email_normalizado
            ]
            if not encontrados:
                raise ValueError("Funcionário não encontrado.")
            if any(not f.get("ativo", True) for f in encontrados):
                raise RuntimeError(
                    "Sua conta está desativada. Entre em contato com a Administração da ONG."
                )
            if not any(f.get("deve_redefinir_senha", False) for f in encontrados):
                raise RuntimeError(
                    "Você já redefiniu sua senha anteriormente. "
                    "Entre em contato com a Administração para autorizar uma nova redefinição."
                )
            for funcionario in encontrados:
                funcionario["senha"] = nova_senha
                funcionario["deve_redefinir_senha"] = False
                funcionario["solicitou_redefinicao_senha"] = False
            return {"id": encontrados[0]["id"]}

        return _invocar_admin(
            "reset_password",
            {"email": email_limpo, "new_password": nova_senha},
        )
    except (ValueError, RuntimeError):
        raise
    except Exception as error:
        logging.error("Erro ao redefinir senha do funcionário: %s", error)
        raise RuntimeError(
            "Não foi possível redefinir sua senha no momento. Tente novamente."
        ) from error


def listar_funcionarios():
    try:
        if MOCK_MODE:
            return [funcionario.copy() for funcionario in _mock_funcionarios]
        return _invocar_admin("list")
    except Exception as error:
        logging.error("Erro ao listar funcionários: %s", error)
        raise


def salvar_funcionario(dados, funcionario_id=None):
    try:
        action = "update" if funcionario_id else "create"
        payload = {"action": action, **dados}
        if funcionario_id:
            payload["id"] = funcionario_id

        if MOCK_MODE:
            email_novo = str(dados.get("email") or "").strip().casefold()
            for existente in _mock_funcionarios:
                if (
                    existente.get("email", "").strip().casefold() == email_novo
                    and existente["id"] != funcionario_id
                ):
                    raise ValueError("Já existe um funcionário cadastrado com este e-mail.")

            if funcionario_id:
                for funcionario in _mock_funcionarios:
                    if funcionario["id"] == funcionario_id:
                        funcionario.update(
                            {key: value for key, value in dados.items() if key != "password"}
                        )
                        return
                raise ValueError("Funcionário não encontrado.")

            _mock_funcionarios.append(
                {key: value for key, value in dados.items() if key != "password"}
                | {
                    "id": str(uuid4()),
                    "ativo": True,
                    "deve_redefinir_senha": True,
                    "solicitou_redefinicao_senha": False,
                    "senha": None,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                }
            )
            return

        _invocar_admin(action, payload)
    except Exception as error:
        logging.error("Erro ao salvar funcionário: %s", error)
        raise


def autorizar_redefinicao_senha(funcionario_id):
    """Marca o funcionário para que possa redefinir a própria senha no próximo login."""
    try:
        if MOCK_MODE:
            alvo = next((f for f in _mock_funcionarios if f["id"] == funcionario_id), None)
            if not alvo:
                raise ValueError("Funcionário não encontrado.")
            email_alvo = alvo.get("email", "").strip().casefold()
            for funcionario in _mock_funcionarios:
                if (
                    funcionario["id"] == funcionario_id
                    or funcionario.get("email", "").strip().casefold() == email_alvo
                ):
                    funcionario["deve_redefinir_senha"] = True
            return

        _invocar_admin("authorize_reset", {"id": funcionario_id})
    except Exception as error:
        logging.error("Erro ao autorizar redefinição de senha: %s", error)
        raise


def atualizar_proprio_perfil(nome, email, usuario_id=None):
    """Atualiza o nome e o e-mail do próprio funcionário logado."""
    try:
        nome_limpo = (nome or "").strip()
        email_limpo = (email or "").strip()
        if not nome_limpo or not email_limpo or "@" not in email_limpo:
            raise ValueError("Informe um nome e um e-mail válidos.")

        if MOCK_MODE:
            email_normalizado = email_limpo.casefold()
            for existente in _mock_funcionarios:
                if (
                    existente.get("email", "").strip().casefold() == email_normalizado
                    and existente["id"] != usuario_id
                ):
                    raise ValueError("Já existe um funcionário cadastrado com este e-mail.")

            for funcionario in _mock_funcionarios:
                if funcionario["id"] == usuario_id:
                    funcionario["nome"] = nome_limpo
                    funcionario["email"] = email_limpo
                    return {
                        "id": funcionario["id"],
                        "nome": nome_limpo,
                        "email": email_limpo,
                    }
            return {"id": usuario_id, "nome": nome_limpo, "email": email_limpo}

        return _invocar_admin(
            "update_self",
            {"nome": nome_limpo, "email": email_limpo},
        )
    except (ValueError, RuntimeError):
        raise
    except Exception as error:
        logging.error("Erro ao atualizar próprio perfil: %s", error)
        raise RuntimeError("Não foi possível atualizar as informações do seu perfil.") from error


def alterar_status_funcionario(funcionario_id, ativo):
    """Ativa ou desativa um funcionário sem apagá-lo dos registros."""
    try:
        novo_status = bool(ativo)
        if MOCK_MODE:
            for funcionario in _mock_funcionarios:
                if funcionario["id"] == funcionario_id:
                    if not novo_status and funcionario.get("role") == "admin" and funcionario.get("ativo", True):
                        admins_ativos = sum(
                            1
                            for f in _mock_funcionarios
                            if f.get("role") == "admin" and f.get("ativo", True)
                        )
                        if admins_ativos <= 1:
                            raise RuntimeError(
                                "O sistema precisa manter ao menos um administrador ativo."
                            )
                    funcionario["ativo"] = novo_status
                    if not novo_status:
                        funcionario["solicitou_redefinicao_senha"] = False
                    return
            raise ValueError("Funcionário não encontrado.")

        _invocar_admin("set_active", {"id": funcionario_id, "ativo": novo_status})
    except Exception as error:
        logging.error("Erro ao alterar status do funcionário: %s", error)
        raise


def remover_funcionario(funcionario_id):
    try:
        if MOCK_MODE:
            for index, funcionario in enumerate(_mock_funcionarios):
                if funcionario["id"] == funcionario_id:
                    del _mock_funcionarios[index]
                    return
            raise ValueError("Funcionário não encontrado.")

        _invocar_admin("delete", {"id": funcionario_id})
    except Exception as error:
        logging.error("Erro ao remover funcionário: %s", error)
        raise


def _invocar_admin(action, payload=None):
    import json

    try:
        result = supabase.functions.invoke(
            "admin-funcionarios",
            {
                "body": {"action": action, **(payload or {})},
                "responseType": "json",
            },
        )
    except Exception as error:
        logging.error("Falha na invocação da Edge Function admin-funcionarios (%s): %s", action, error)
        mensagem = getattr(error, "message", None) or str(error).strip()
        if "timed out" in mensagem.lower() or "timeout" in mensagem.lower():
            raise RuntimeError(
                "O tempo limite de conexão com o servidor foi atingido. "
                "Isso pode ocorrer na primeira chamada enquanto o servidor inicia. "
                "Por favor, tente novamente em alguns segundos."
            ) from error
        if (
            mensagem
            and not mensagem.startswith("An error occurred while requesting your edge function")
            and "Connection" not in mensagem
        ):
            raise RuntimeError(mensagem) from error
        raise RuntimeError(
            "Não foi possível concluir a operação administrativa. "
            "Verifique a conexão e a configuração da função segura."
        ) from error

    dados = getattr(result, "data", result)
    if isinstance(dados, (bytes, bytearray)):
        try:
            dados = json.loads(dados.decode("utf-8"))
        except Exception:
            pass
    elif isinstance(dados, str):
        try:
            dados = json.loads(dados)
        except Exception:
            pass

    if isinstance(dados, dict) and dados.get("error"):
        raise RuntimeError(dados["error"])
    if isinstance(dados, dict) and "data" in dados:
        return dados["data"]
    return dados


