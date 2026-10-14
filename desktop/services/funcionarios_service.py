from uuid import uuid4

from services.supabase_client import MOCK_MODE, supabase

_mock_funcionarios = [
    {
        "id": "demo-admin-001",
        "nome": "Ana Souza (Teste)",
        "email": "ana.admin@example.org",
        "cargo": "Coordenação",
        "role": "admin",
        "created_at": "2026-10-01T09:00:00+00:00",
    },
    {
        "id": "demo-atendente-001",
        "nome": "Bruno Lima (Teste)",
        "email": "bruno.atendimento@example.org",
        "cargo": "Atendimento",
        "role": "atendente",
        "created_at": "2026-10-03T10:30:00+00:00",
    },
    {
        "id": "demo-voluntario-001",
        "nome": "Clara Reis (Teste)",
        "email": "clara.voluntaria@example.org",
        "cargo": "Apoio voluntário",
        "role": "voluntario",
        "created_at": "2026-10-06T14:15:00+00:00",
    },
]


def obter_funcionario_mock(email):
    """Busca funcionário mock por e-mail ou gera perfil coerente para testes."""
    email_normalizado = (email or "").strip().casefold()
    for funcionario in _mock_funcionarios:
        if funcionario.get("email", "").strip().casefold() == email_normalizado:
            return funcionario.copy()
    is_admin = "admin" in email_normalizado
    return {
        "id": "mock-auto-id",
        "nome": email.split("@", 1)[0] if email else "Usuário Teste",
        "email": email,
        "cargo": "Coordenação" if is_admin else "Atendente",
        "role": "admin" if is_admin else "atendente",
        "created_at": "2026-10-01T00:00:00+00:00",
    }


def listar_funcionarios():
    if MOCK_MODE:
        return [funcionario.copy() for funcionario in _mock_funcionarios]
    return _invocar_admin("list")


def salvar_funcionario(dados, funcionario_id=None):
    action = "update" if funcionario_id else "create"
    payload = {"action": action, **dados}
    if funcionario_id:
        payload["id"] = funcionario_id

    if MOCK_MODE:
        if funcionario_id:
            for funcionario in _mock_funcionarios:
                if funcionario["id"] == funcionario_id:
                    funcionario.update(
                        {key: value for key, value in dados.items() if key != "password"}
                    )
                    return
            raise ValueError("Funcionário não encontrado.")

        _mock_funcionarios.append({
            key: value for key, value in dados.items() if key != "password"
        } | {"id": str(uuid4())})
        return

    _invocar_admin(action, payload)


def remover_funcionario(funcionario_id):
    if MOCK_MODE:
        for index, funcionario in enumerate(_mock_funcionarios):
            if funcionario["id"] == funcionario_id:
                del _mock_funcionarios[index]
                return
        raise ValueError("Funcionário não encontrado.")

    _invocar_admin("delete", {"id": funcionario_id})


def _invocar_admin(action, payload=None):
    try:
        result = supabase.functions.invoke(
            "admin-funcionarios",
            {"body": {"action": action, **(payload or {})}},
        )
    except Exception as error:
        raise RuntimeError(
            "Não foi possível concluir a operação administrativa. "
            "Verifique a conexão e a configuração da função segura."
        ) from error

    if isinstance(result.data, dict) and result.data.get("error"):
        raise RuntimeError(result.data["error"])
    if isinstance(result.data, dict) and "data" in result.data:
        return result.data["data"]
    return result.data
