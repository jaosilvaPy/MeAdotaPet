import copy

from services.mock_data import MOCK_INTERESSADOS
from services.supabase_client import MOCK_MODE, supabase

_mock_db = copy.deepcopy(MOCK_INTERESSADOS)
for _index, _interessado in enumerate(_mock_db, start=1):
    _interessado.setdefault("id", str(_index))
    _interessado.setdefault("protocolo", f"2026{_index:03d}")

_CAMPOS_EDITAVEIS = {
    "nome",
    "email",
    "telefone",
    "animal_interesse",
    "animal_detalhes",
    "status",
    "status_triagem",
}


def listar_interessados():
    if MOCK_MODE:
        return sorted(_mock_db, key=lambda item: item["created_at"], reverse=True)
    return supabase.table("interessados").select("*").order("created_at", desc=True).execute().data


def atualizar_status_interessado(interessado_id, status):
    if status not in {"aprovado", "recusado"}:
        raise ValueError("Status de decisão inválido.")

    if MOCK_MODE:
        for item in _mock_db:
            if (
                item["id"] == interessado_id
                and item.get("status") == "em_analise"
            ):
                item["status"] = status
                return
        raise ValueError(
            "Interessado não encontrado ou não está mais em análise."
        )
    result = (
        supabase.table("interessados")
        .update({"status": status})
        .eq("id", interessado_id)
        .eq("status", "em_analise")
        .select("id")
        .execute()
    )
    if not result.data:
        raise ValueError(
            "Interessado não encontrado ou não está mais em análise."
        )


def atualizar_status_triagem(interessado_id,status_triagem):
    if MOCK_MODE:
        for item in _mock_db:
            if item["id"] == interessado_id:
                item["status_triagem"] = status_triagem
                return
        raise ValueError("Interessado não encontrado.")
    supabase.table("interessados").update(
        {"status_triagem": status_triagem}).eq("id",interessado_id).execute()


def atualizar_interessado(interessado, dados):
    campos_invalidos = set(dados) - _CAMPOS_EDITAVEIS
    if campos_invalidos:
        raise ValueError("A ficha contém campos que não podem ser editados.")
    if not dados:
        raise ValueError("Informe ao menos um campo para atualizar.")

    if MOCK_MODE:
        interessado_id = interessado.get("id")
        alvo = next(
            (
                item
                for item in _mock_db
                if item is interessado
                or (interessado_id and item.get("id") == interessado_id)
            ),
            None,
        )
        if alvo is None:
            raise ValueError("Adotante não encontrado.")
        alvo.update(dados)
        return

    interessado_id = interessado.get("id")
    if not interessado_id:
        raise ValueError("O cadastro não possui identificador para atualização.")
    result = (
        supabase.table("interessados")
        .update(dados)
        .eq("id", interessado_id)
        .select("id")
        .execute()
    )
    if not result.data:
        raise ValueError("Adotante não encontrado para atualização.")