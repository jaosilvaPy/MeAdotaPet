import copy
import logging
import uuid
from datetime import datetime, timezone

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


def resolver_dados_animal(item):
    """Normaliza as informacoes do animal para exibicao (nome/interesse, detalhes e emoji).

    Substitui respostas booleanas/negativas (ex: 'Sim', 'Nao', 'None', vazio) por 'Sem preferencia',
    e extrai do formulario o tipo de animal desejado (ex: 'Cachorro adulto', 'Gato filhote').

    Retorna uma tupla: (animal_interesse, animal_detalhes, emoji)
    """
    if not isinstance(item, dict):
        return ("Sem preferência", "Não informado", "🐾")

    animal_raw = str(item.get("animal_interesse") or "").strip()
    detalhe_raw = str(item.get("animal_detalhes") or "").strip()

    # Procura o tipo de animal em respostas_formulario caso animal_detalhes esteja vazio
    tipo_form = ""
    respostas = item.get("respostas_formulario")
    if isinstance(respostas, dict):
        for chave, valor in respostas.items():
            chave_lower = chave.lower()
            if "tipo de animal" in chave_lower or "tipo de adocao" in chave_lower:
                if isinstance(valor, list) and valor:
                    tipo_form = str(valor[0]).strip()
                elif valor:
                    tipo_form = str(valor).strip()
                break

    # Valores que nao representam o nome de um pet especifico
    valores_sem_preferencia = {
        "", "sim", "não", "nao", "s", "n", "none", "null", "nenhum", "nenhuma",
        "nada", "não tenho", "nao tenho", "não sei", "nao sei", "não vi", "nao vi",
        "não informado", "nao informado", "sem preferência", "sem preferencia",
        "qualquer", "qualquer um", "tanto faz"
    }

    eh_sem_preferencia = animal_raw.lower() in valores_sem_preferencia

    if eh_sem_preferencia:
        animal_interesse = "Sem preferência"
    else:
        animal_interesse = animal_raw

    # Determinar detalhes do pet
    if detalhe_raw and detalhe_raw.lower() not in {"none", "null", "-", ""}:
        animal_detalhes = detalhe_raw
    elif tipo_form:
        animal_detalhes = tipo_form
    elif animal_interesse == "Sem preferência":
        animal_detalhes = "Sem preferência de porte/idade"
    else:
        animal_detalhes = "-"

    if animal_detalhes.lower() in {"none", "null", ""}:
        animal_detalhes = "-"

    # Determinar emoji do animal (Gato, Cachorro ou Geral)
    texto_busca = f"{animal_interesse} {animal_detalhes} {tipo_form}".lower()
    if "gato" in texto_busca or "felino" in texto_busca or "gatinho" in texto_busca:
        emoji = "🐱"
    elif "cachorro" in texto_busca or "cão" in texto_busca or "cao" in texto_busca or "canino" in texto_busca or "cadela" in texto_busca:
        emoji = "🐶"
    else:
        emoji = "🐾"

    return animal_interesse, animal_detalhes, emoji


def listar_interessados():
    if MOCK_MODE:
        return sorted(_mock_db, key=lambda item: item["created_at"], reverse=True)
    return supabase.table("interessados").select("*").order("created_at", desc=True).execute().data


def criar_interessado(dados, consentimento_lgpd):
    """Cadastra manualmente um interessado (feito pela equipe no Desktop).

    Também grava o registro de consentimento em `lgpd_metadados`. Se essa
    gravação falhar, o interessado recém-criado é removido para não deixar
    cadastro sem consentimento registrado (exigência da LGPD).
    """
    if not consentimento_lgpd:
        raise ValueError(
            "O consentimento do titular (LGPD) é obrigatório para realizar o cadastro."
        )
    if not isinstance(dados, dict):
        raise ValueError("Os dados do adotante são inválidos.")
    for campo, rotulo in (("nome", "nome"), ("email", "e-mail"), ("telefone", "telefone")):
        if not str(dados.get(campo) or "").strip():
            raise ValueError(f"O campo {rotulo} é obrigatório.")

    registro = {
        "nome": str(dados["nome"]).strip(),
        "email": str(dados["email"]).strip(),
        "telefone": str(dados["telefone"]).strip(),
        "animal_interesse": dados.get("animal_interesse") or "Sem preferência",
        "animal_detalhes": dados.get("animal_detalhes") or "Sem preferência",
        "respostas_formulario": dados.get("respostas_formulario") or {},
        "nivel_risco_ia_score": None,
        "nivel_risco_ia": None,
        "analise_ia_detalhada": None,
        "status": "em_analise",
        "status_triagem": "pendente",
    }

    if MOCK_MODE:
        proximo = len(_mock_db) + 1
        registro["id"] = str(uuid.uuid4())
        registro["protocolo"] = f"2026{proximo:03d}"
        registro["created_at"] = datetime.now(timezone.utc).isoformat()
        _mock_db.append(registro)
        return registro

    try:
        resultado = supabase.table("interessados").insert(registro).execute()
    except Exception as e:
        logging.error("Erro ao cadastrar interessado no Supabase: %s", e)
        raise RuntimeError("Não foi possível cadastrar o adotante no banco de dados.") from e

    if not resultado.data:
        raise RuntimeError("O banco de dados não confirmou o cadastro do adotante.")
    criado = resultado.data[0]

    try:
        supabase.table("lgpd_metadados").insert(
            {
                "interessado_id": criado["id"],
                "data_verificacao": datetime.now(timezone.utc).isoformat(),
                "consentimento_lgpd": True,
            }
        ).execute()
    except Exception as e:
        logging.error("Erro ao registrar consentimento LGPD do interessado %s: %s", criado.get("id"), e)
        try:
            supabase.table("interessados").delete().eq("id", criado["id"]).execute()
        except Exception as rollback_error:
            logging.error("Falha ao desfazer cadastro sem consentimento: %s", rollback_error)
        raise RuntimeError(
            "Não foi possível registrar o consentimento LGPD. O cadastro foi cancelado."
        ) from e

    return criado


def atualizar_status_interessado(interessado_id, status):
    if status not in {"em_analise", "aprovado", "recusado"}:
        raise ValueError("Status de processo inválido.")
    if not interessado_id:
        raise ValueError("O cadastro não possui identificador para atualização.")

    if MOCK_MODE:
        for item in _mock_db:
            if item["id"] == interessado_id:
                item["status"] = status
                return
        raise ValueError("Adotante não encontrado.")

    result = (
        supabase.table("interessados")
        .update({"status": status})
        .eq("id", interessado_id)
        .select("id")
        .execute()
    )
    if not result.data:
        raise ValueError("Adotante não encontrado para atualizar.")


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