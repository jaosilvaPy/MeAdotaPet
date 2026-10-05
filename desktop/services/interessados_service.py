import copy

from services.mock_data import MOCK_INTERESSADOS
from services.supabase_client import MOCK_MODE, supabase

_mock_db = copy.deepcopy(MOCK_INTERESSADOS)


def listar_interessados():
    if MOCK_MODE:
        return sorted(_mock_db, key=lambda item: item["created_at"], reverse=True)
    return supabase.table("interessados").select("*").order("created_at", desc=True).execute().data


def atualizar_status_interessado(interessado_id, status):
    if MOCK_MODE:
        for item in _mock_db:
            if item["id"] == interessado_id:
                item["status"] = status
                return
        raise ValueError("Interessado nao encontrado.")
    supabase.table("interessados").update({"status": status}).eq("id", interessado_id).execute()


def atualizar_status_triagem(interessado_id,status_triagem):
    if MOCK_MODE:
        for item in _mock_db:
            if item["id"] == interessado_id:
                item["status_triagem"] = status_triagem
                return
        raise ValueError("Interessado não encontrado.")
    supabase.table("interessados").update(
        {"status_triagem": status_triagem}).eq("id",interessado_id).execute()