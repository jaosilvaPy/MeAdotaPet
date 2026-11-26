import copy
import json
import logging
import os
import re
import uuid
from datetime import datetime, timezone

import httpx

from services.mock_data import MOCK_INTERESSADOS
from services.supabase_client import MOCK_MODE, supabase

_mock_db = copy.deepcopy(MOCK_INTERESSADOS)
for _index, _interessado in enumerate(_mock_db, start=1):
    _interessado.setdefault("id", str(_index))
    _interessado.setdefault("protocolo", f"2026{_index:03d}")
    _interessado.setdefault("telefone", f"(85) 98888-{1000 + _index:04d}")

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


def atualizar_status_triagem(interessado_id, status_triagem):
    if status_triagem not in {"pendente", "iniciada", "completa", "Aguardando_confirmacao"}:
        raise ValueError("Status de triagem inválido.")
    if not interessado_id:
        raise ValueError("O cadastro não possui identificador para atualização.")

    if MOCK_MODE:
        for item in _mock_db:
            if item["id"] == interessado_id:
                item["status_triagem"] = status_triagem
                return
        raise ValueError("Adotante não encontrado.")

    try:
        result = (
            supabase.table("interessados")
            .update({"status_triagem": status_triagem})
            .eq("id", interessado_id)
            .select("id")
            .execute()
        )
    except Exception as e:
        logging.error("Erro ao atualizar status_triagem do interessado %s: %s", interessado_id, e)
        raise RuntimeError(
            "Não foi possível atualizar a etapa da triagem no banco de dados."
        ) from e

    if not result.data:
        raise ValueError("Adotante não encontrado para atualizar.")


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


def _extrair_drive_file_id_de_valor(valor):
    """Extrai o ID de um arquivo do Google Drive a partir de uma URL ou ID direto."""
    if not valor:
        return None
    texto = str(valor).strip()

    # 1. URLs com ?id=... ou /d/...
    m = re.search(r"[?&]id=([A-Za-z0-9_-]{15,})", texto)
    if m:
        return m.group(1)
    m = re.search(r"/d/([A-Za-z0-9_-]{15,})", texto)
    if m:
        return m.group(1)

    # 2. ID direto salvo pelo FormApp.ItemType.FILE_UPLOAD (ex.: 1AbC... de 25 a 60 chars)
    limpo = texto.rstrip(").]}>'\"")
    if re.fullmatch(r"[A-Za-z0-9_-]{20,}", limpo):
        return limpo

    return None


def extrair_ids_arquivos_drive(item):
    """Retorna a lista de IDs de arquivos do Google Drive (ex.: cartão de vacina) vinculados ao cadastro."""
    if not isinstance(item, dict):
        return []

    respostas = item.get("respostas_formulario")
    if isinstance(respostas, str):
        try:
            respostas = json.loads(respostas)
        except Exception:
            respostas = {}
    if not isinstance(respostas, dict):
        respostas = {}

    termos_anexo = ("vacin", "cartao", "cartão", "carteir", "comprovante", "anexo", "arquivo", "foto")
    ids_encontrados = []

    fontes = [respostas, {k: v for k, v in item.items() if k not in ("respostas_formulario", "id")}]
    for fonte in fontes:
        for chave, valor in fonte.items():
            if chave == "_webhook_drive_url":
                continue
            chave_lower = str(chave).lower()
            eh_campo_anexo = any(t in chave_lower for t in termos_anexo)
            valores = valor if isinstance(valor, list) else [valor]
            for v in valores:
                if isinstance(v, dict):
                    v = next(
                        (v[k] for k in ("url", "file_url", "link", "id", "file_id", "fileId") if v.get(k)),
                        "",
                    )
                texto_v = str(v or "").strip()
                # Se for link explícito do Drive ou campo de vacina/anexo, extrai o file_id
                if (
                    "drive.google.com" in texto_v
                    or "docs.google.com" in texto_v
                    or "googleusercontent.com" in texto_v
                    or eh_campo_anexo
                ):
                    fid = _extrair_drive_file_id_de_valor(texto_v)
                    if fid and fid not in ids_encontrados:
                        ids_encontrados.append(fid)

    return ids_encontrados


def excluir_arquivos_drive_ong(file_ids, webapp_url=None):
    """Solicita ao Webhook do Google Apps Script a exclusão dos arquivos (cartão de vacina) no Google Drive da ONG."""
    if not file_ids:
        return True

    if MOCK_MODE:
        logging.info("[MOCK] Exclusão de arquivos do Google Drive simulada: %s", file_ids)
        return True

    if isinstance(webapp_url, list):
        webapp_url = webapp_url[0] if webapp_url else None
    url = (
        str(webapp_url or "").strip()
        or os.getenv("GOOGLE_APPS_SCRIPT_URL", "").strip()
        or os.getenv("APPS_SCRIPT_WEBAPP_URL", "").strip()
    )
    if not url:
        logging.warning(
            "GOOGLE_APPS_SCRIPT_URL não configurada; os arquivos %s serão removidos na sincronização do Apps Script.",
            file_ids,
        )
        return False

    try:
        resposta = httpx.post(
            url,
            json={
                "action": "delete_drive_files",
                "file_ids": list(file_ids),
            },
            follow_redirects=True,
            timeout=15.0,
        )
        if resposta.status_code >= 400:
            logging.error(
                "Aviso: Apps Script retornou status %s ao excluir arquivos do Drive: %s",
                resposta.status_code,
                resposta.text,
            )
            return False
        return True
    except Exception as e:
        logging.error("Erro ao acionar exclusão de arquivos no Google Drive (%s): %s", file_ids, e)
        return False


def deletar_interessado(interessado_id, dados_interessado=None):
    """Exclui permanentemente o cadastro de um interessado (Direito ao Esquecimento - LGPD).

    - Remove o registro de `public.interessados` (e `public.lgpd_metadados` via ON DELETE CASCADE).
    - Caso o adotante tenha enviado foto do cartão de vacinação pelo Google Forms,
      solicita também a exclusão do(s) arquivo(s) no Google Drive da ONG.
    """
    if isinstance(interessado_id, dict) and dados_interessado is None:
        dados_interessado = interessado_id
        interessado_id = dados_interessado.get("id")

    if not interessado_id:
        raise ValueError("O cadastro não possui identificador para exclusão.")

    file_ids = extrair_ids_arquivos_drive(dados_interessado) if isinstance(dados_interessado, dict) else []
    webapp_url = None
    if isinstance(dados_interessado, dict):
        respostas_form = dados_interessado.get("respostas_formulario")
        if isinstance(respostas_form, dict):
            webapp_url = respostas_form.get("_webhook_drive_url")

    if MOCK_MODE:
        for index, item in enumerate(_mock_db):
            if item.get("id") == interessado_id:
                for fid in extrair_ids_arquivos_drive(item):
                    if fid not in file_ids:
                        file_ids.append(fid)
                _mock_db.pop(index)
                if file_ids:
                    excluir_arquivos_drive_ong(file_ids, webapp_url=webapp_url)
                return True
        raise ValueError("Adotante não encontrado para exclusão.")

    try:
        result = (
            supabase.table("interessados")
            .delete()
            .eq("id", interessado_id)
            .execute()
        )
    except Exception as e:
        logging.error("Erro ao excluir interessado %s no Supabase: %s", interessado_id, e)
        raise RuntimeError(
            "Não foi possível excluir o cadastro do adotante no banco de dados."
        ) from e

    if not result.data:
        raise ValueError("Adotante não encontrado ou sem permissão para exclusão.")

    registro_excluido = result.data[0] if isinstance(result.data, list) and result.data else {}
    for fid in extrair_ids_arquivos_drive(registro_excluido):
        if fid not in file_ids:
            file_ids.append(fid)
    if not webapp_url and isinstance(registro_excluido, dict):
        resp_excluido = registro_excluido.get("respostas_formulario")
        if isinstance(resp_excluido, dict):
            webapp_url = resp_excluido.get("_webhook_drive_url")

    if file_ids:
        excluir_arquivos_drive_ong(file_ids, webapp_url=webapp_url)

    return True
