import copy
import uuid
import os

from services.mock_data import MOCK_ANIMAIS
from services.supabase_client import MOCK_MODE, supabase

_mock_db = copy.deepcopy(MOCK_ANIMAIS)

def listar_animais():
    if MOCK_MODE:
        return _mock_db
    return supabase.table("animais").select("*").execute().data

def criar_animal(data):
    if MOCK_MODE:
        novo_id = str(uuid.uuid4())
        data["id"] = novo_id
        _mock_db.append(data)
        return data
    return supabase.table("animais").insert(data).execute().data[0]

def atualizar_animal(animal_id, data):
    if MOCK_MODE:
        for i, item in enumerate(_mock_db):
            if item["id"] == animal_id:
                _mock_db[i].update(data)
                return _mock_db[i]
        raise ValueError("Animal não encontrado.")
    return supabase.table("animais").update(data).eq("id", animal_id).execute().data[0]

def deletar_animal(animal_id):
    if MOCK_MODE:
        global _mock_db
        _mock_db = [item for item in _mock_db if item["id"] != animal_id]
        return
    supabase.table("animais").delete().eq("id", animal_id).execute()

def fazer_upload_foto(file_path):
    """
    Faz o upload da foto do animal para o Supabase Storage (Bucket 'animais').
    Retorna a URL pública da imagem.
    """
    if MOCK_MODE:
        # Apenas simulamos que o arquivo foi enviado, retornamos um caminho genérico
        return f"mock_url_para_{os.path.basename(file_path)}"
        
    try:
        bucket_name = "animais"
        file_name = f"{uuid.uuid4()}_{os.path.basename(file_path)}"
        
        with open(file_path, 'rb') as f:
            supabase.storage.from_(bucket_name).upload(file_name, f)
            
        public_url = supabase.storage.from_(bucket_name).get_public_url(file_name)
        return public_url
    except Exception as e:
        print(f"Erro ao fazer upload da foto: {e}")
        return ""
