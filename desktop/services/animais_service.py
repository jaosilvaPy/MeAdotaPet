import copy
import logging
import os
import uuid

from services.mock_data import MOCK_ANIMAIS
from services.supabase_client import MOCK_MODE, supabase

_mock_db = copy.deepcopy(MOCK_ANIMAIS)


def listar_animais():
    if MOCK_MODE:
        return _mock_db
    try:
        resposta = supabase.table("animais").select("*").execute()
        return resposta.data or []
    except Exception as e:
        logging.error("Erro ao listar animais no Supabase: %s", e)
        raise RuntimeError("Não foi possível carregar o catálogo de animais.") from e


def criar_animal(data):
    if not isinstance(data, dict):
        raise ValueError("Os dados do animal são inválidos.")
    if MOCK_MODE:
        novo_id = str(data.get("id") or uuid.uuid4())
        data["id"] = novo_id
        _mock_db.append(data)
        return data
    try:
        resposta = supabase.table("animais").insert(data).execute()
        if resposta.data:
            return resposta.data[0]
        return data
    except Exception as e:
        logging.error("Erro ao cadastrar animal no Supabase: %s", e)
        raise RuntimeError("Não foi possível cadastrar o animal no banco de dados.") from e


def atualizar_animal(animal_id, data):
    if not animal_id:
        raise ValueError("O identificador do animal é obrigatório para atualização.")
    if not isinstance(data, dict) or not data:
        raise ValueError("Os dados para atualização do animal são inválidos.")
    if MOCK_MODE:
        for i, item in enumerate(_mock_db):
            if str(item.get("id")) == str(animal_id):
                _mock_db[i].update(data)
                return _mock_db[i]
        raise ValueError("Animal não encontrado.")
    try:
        resposta = (
            supabase.table("animais")
            .update(data)
            .eq("id", animal_id)
            .execute()
        )
        if not resposta.data:
            raise ValueError("Animal não encontrado para atualização.")
        return resposta.data[0]
    except ValueError:
        raise
    except Exception as e:
        logging.error("Erro ao atualizar animal %s no Supabase: %s", animal_id, e)
        raise RuntimeError("Não foi possível atualizar os dados do animal.") from e


def deletar_animal(animal_id):
    if not animal_id:
        raise ValueError("O identificador do animal é obrigatório para exclusão.")
    if MOCK_MODE:
        global _mock_db
        tamanho_anterior = len(_mock_db)
        _mock_db = [item for item in _mock_db if str(item.get("id")) != str(animal_id)]
        if len(_mock_db) == tamanho_anterior:
            raise ValueError("Animal não encontrado.")
        return True
    try:
        resposta = (
            supabase.table("animais")
            .delete()
            .eq("id", animal_id)
            .execute()
        )
        if resposta.data is not None and len(resposta.data) == 0:
            raise ValueError("Animal não encontrado ou sem permissão para exclusão.")
        return True
    except ValueError:
        raise
    except Exception as e:
        logging.error("Erro ao excluir animal %s no Supabase: %s", animal_id, e)
        raise RuntimeError("Não foi possível excluir o animal do banco de dados.") from e


def fazer_upload_foto(file_path):
    """
    Faz o upload da foto do animal para o Supabase Storage (Bucket 'animais').
    Retorna a URL pública da imagem.
    """
    if MOCK_MODE:
        if file_path and os.path.isfile(file_path):
            return file_path
        return f"mock_url_para_{os.path.basename(file_path)}"

    try:
        bucket_name = "animais"
        file_name = f"{uuid.uuid4()}_{os.path.basename(file_path)}"

        with open(file_path, "rb") as f:
            supabase.storage.from_(bucket_name).upload(file_name, f)

        public_url = supabase.storage.from_(bucket_name).get_public_url(file_name)
        return public_url
    except Exception as e:
        logging.error("Erro ao fazer upload da foto do animal: %s", e)
        return ""
