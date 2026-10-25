import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from services.supabase_client import MOCK_MODE, supabase

META_PADRAO_APROVACOES = 12
_CHAVE_META_APROVACOES = "meta_aprovacoes_mes"
_STORAGE_BUCKET = "animais"
_STORAGE_PATH = "_config/metas_ong.json"
_CACHE_FILE = Path(__file__).resolve().parent.parent / ".metas_ong_cache.json"

_meta_em_memoria: int | None = None


def _ler_cache_local() -> int | None:
    try:
        if _CACHE_FILE.exists():
            dados = json.loads(_CACHE_FILE.read_text(encoding="utf-8"))
            valor = int(dados.get(_CHAVE_META_APROVACOES, 0))
            if valor > 0:
                return valor
    except Exception as error:
        logging.debug("Não foi possível ler cache local de metas: %s", error)
    return None


def _salvar_cache_local(meta: int) -> None:
    try:
        payload = {
            _CHAVE_META_APROVACOES: int(meta),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        _CACHE_FILE.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception as error:
        logging.debug("Não foi possível gravar cache local de metas: %s", error)


def obter_meta_aprovacoes() -> int:
    """Retorna a meta geral de aprovações no mês definida pela Administração para toda a ONG."""
    global _meta_em_memoria

    if MOCK_MODE:
        if _meta_em_memoria is not None and _meta_em_memoria > 0:
            return _meta_em_memoria
        cache = _ler_cache_local()
        if cache is not None:
            _meta_em_memoria = cache
            return cache
        _meta_em_memoria = META_PADRAO_APROVACOES
        return META_PADRAO_APROVACOES

    # 1. Tenta consultar a tabela global configuracoes_ong no Supabase
    try:
        response = (
            supabase.table("configuracoes_ong")
            .select("valor_inteiro")
            .eq("chave", _CHAVE_META_APROVACOES)
            .maybe_single()
            .execute()
        )
        data = getattr(response, "data", None)
        if isinstance(data, dict) and data.get("valor_inteiro") is not None:
            valor = int(data["valor_inteiro"])
            if valor > 0:
                _meta_em_memoria = valor
                _salvar_cache_local(valor)
                return valor
    except Exception as error:
        logging.debug(
            "Tabela configuracoes_ong indisponível ou ainda não migrada (%s). Consultando Storage compartilhado.",
            error,
        )

    # 2. Fallback compartilhado no Supabase Storage (acessível por todos os usuários autenticados da ONG)
    try:
        raw_bytes = supabase.storage.from_(_STORAGE_BUCKET).download(_STORAGE_PATH)
        if isinstance(raw_bytes, (bytes, bytearray)) and raw_bytes:
            dados = json.loads(raw_bytes.decode("utf-8"))
            valor = int(dados.get(_CHAVE_META_APROVACOES, 0))
            if valor > 0:
                _meta_em_memoria = valor
                _salvar_cache_local(valor)
                return valor
    except Exception as error:
        logging.debug("Configuração de meta no Storage ainda não definida: %s", error)

    # 3. Fallback em memória ou cache local ou valor padrão (12)
    if _meta_em_memoria is not None and _meta_em_memoria > 0:
        return _meta_em_memoria

    cache = _ler_cache_local()
    if cache is not None:
        _meta_em_memoria = cache
        return cache

    return META_PADRAO_APROVACOES


def salvar_meta_aprovacoes(nova_meta: int, usuario: dict | None = None) -> int:
    """Salva a meta geral de aprovações da ONG para que apareça para todos os usuários."""
    global _meta_em_memoria

    if isinstance(usuario, dict):
        role = str(usuario.get("role") or "").strip().lower()
        if role and role != "admin":
            raise PermissionError(
                "Apenas administradores podem alterar a meta geral da ONG."
            )

    try:
        meta_int = int(nova_meta)
    except (ValueError, TypeError) as error:
        raise ValueError("Informe um número inteiro válido para a meta.") from error

    if meta_int < 1 or meta_int > 9999:
        raise ValueError("A meta mensal deve ser um valor entre 1 e 9999.")

    _meta_em_memoria = meta_int
    _salvar_cache_local(meta_int)

    if MOCK_MODE:
        return meta_int

    salvo_remoto = False
    agora_iso = datetime.now(timezone.utc).isoformat()

    # 1. Tenta persistir na tabela global configuracoes_ong
    try:
        supabase.table("configuracoes_ong").upsert(
            {
                "chave": _CHAVE_META_APROVACOES,
                "valor_inteiro": meta_int,
                "updated_at": agora_iso,
            },
            on_conflict="chave",
        ).execute()
        salvo_remoto = True
    except Exception as error:
        logging.debug(
            "Não foi possível salvar em configuracoes_ong (%s); utilizando Storage compartilhado.",
            error,
        )

    # 2. Persiste também no Storage compartilhado da ONG para sincronização imediata entre todos os usuários
    try:
        payload_bytes = json.dumps(
            {
                _CHAVE_META_APROVACOES: meta_int,
                "updated_at": agora_iso,
            },
            ensure_ascii=False,
        ).encode("utf-8")
        supabase.storage.from_(_STORAGE_BUCKET).upload(
            path=_STORAGE_PATH,
            file=payload_bytes,
            file_options={
                "content-type": "application/json",
                "upsert": "true",
            },
        )
        salvo_remoto = True
    except Exception as error:
        logging.warning("Falha ao sincronizar meta no Storage compartilhado: %s", error)

    if not salvo_remoto:
        logging.warning(
            "A meta foi salva localmente, mas não pôde ser sincronizada com o servidor Supabase."
        )

    return meta_int
