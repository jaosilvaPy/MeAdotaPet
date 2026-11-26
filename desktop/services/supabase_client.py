"""Cliente Supabase multi-banco (um projeto Supabase por ONG).

As ONGs e seus bancos ficam em `desktop/config/ongs_config.json`. A tela de login
chama `selecionar_ong(slug)` e, a partir daí, TODOS os serviços que fazem
`from services.supabase_client import supabase` passam a falar com o banco da
ONG escolhida: `supabase` é um proxy que delega ao cliente ativo.

Docs: docs/ARQUITETURA_MULTI_BANCO.md
"""

import base64
import json
import logging
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv


def _carregar_env():
    """Carrega o arquivo `.env` de localizações conhecidas do projeto e do executável PyInstaller.

    Precedência: variáveis já existentes no ambiente > arquivos `.env`,
    na ordem: pasta do executável, pacote interno PyInstaller (`_MEIPASS`),
    diretório de trabalho, `desktop/.env`, `.env` na raiz.
    """
    raiz_services = Path(__file__).resolve().parent  # desktop/services/
    candidatos = [
        Path.cwd() / ".env",
        raiz_services.parent / ".env",        # desktop/.env
        raiz_services.parent.parent / ".env",  # raiz do repositório
    ]
    if getattr(sys, "frozen", False):
        candidatos.insert(0, Path(sys.executable).resolve().parent / ".env")
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            candidatos.insert(1, Path(meipass) / ".env")

    for caminho in candidatos:
        if caminho.is_file():
            load_dotenv(caminho, override=False)


_carregar_env()

_REFERENCIA_ENV = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")
_PLACEHOLDERS = ("seu_projeto", "sua_anon_key")

# Usado quando não existe ongs_config.json: mantém o comportamento antigo
# (apenas a ABRACE, lida do .env).
_CONFIG_LEGADA = {
    "ong_padrao": "abrace",
    "ongs": [
        {
            "slug": "abrace",
            "nome": "ABRACE",
            "marca": "Abrace",
            "supabase_url": "${SUPABASE_URL}",
            "supabase_anon_key": "${SUPABASE_ANON_KEY}",
        }
    ],
}


def _resolver_valor(valor) -> str:
    """Substitui referências `${VARIAVEL}` pelo valor do ambiente (.env)."""
    return _REFERENCIA_ENV.sub(lambda m: os.getenv(m.group(1), ""), str(valor or "")).strip()


def _eh_chave_privilegiada(chave: str) -> bool:
    """Detecta service_role/sb_secret_, que jamais podem ir para o app cliente."""
    if chave.startswith("sb_secret_"):
        return True
    if chave.startswith("eyJ") and chave.count(".") == 2:
        try:
            payload = chave.split(".")[1]
            payload += "=" * (-len(payload) % 4)
            return json.loads(base64.urlsafe_b64decode(payload)).get("role") == "service_role"
        except Exception:
            return False
    return False


def _caminhos_config():
    """Ordem de busca do ongs_config.json.

    1. variável MEADOTAPET_ONGS_CONFIG (caminho explícito);
    2. `config/ongs_config.json` no diretório de trabalho (ao lado do .exe);
    3. `desktop/config/ongs_config.json` (execução pelo código-fonte);
    4. cópia empacotada pelo PyInstaller (sys._MEIPASS).
    """
    caminhos = []
    explicito = os.getenv("MEADOTAPET_ONGS_CONFIG", "").strip()
    if explicito:
        caminhos.append(Path(explicito))
    caminhos.append(Path.cwd() / "config" / "ongs_config.json")
    caminhos.append(Path(__file__).resolve().parent.parent / "config" / "ongs_config.json")
    pacote = getattr(sys, "_MEIPASS", None)
    if pacote:
        caminhos.append(Path(pacote) / "config" / "ongs_config.json")
    return caminhos


def _ler_config() -> dict:
    for caminho in _caminhos_config():
        if not caminho.is_file():
            continue
        try:
            return json.loads(caminho.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            logging.error("Arquivo de configuração de ONGs inválido (%s): %s", caminho, error)
    logging.warning("ongs_config.json não encontrado; usando apenas a ABRACE do .env.")
    return _CONFIG_LEGADA


def _carregar_ongs():
    dados = _ler_config()
    ongs = {}
    for item in dados.get("ongs", []):
        slug = str(item.get("slug") or "").strip().lower()
        if not slug or slug in ongs:
            continue
        url = _resolver_valor(item.get("supabase_url"))
        chave = _resolver_valor(item.get("supabase_anon_key"))
        if _eh_chave_privilegiada(chave):
            logging.error(
                "A ONG '%s' está configurada com uma chave privilegiada (service_role/secret). "
                "Ela foi ignorada: use apenas a chave pública (anon / sb_publishable_).",
                slug,
            )
            chave = ""
        texto = f"{url} {chave}".lower()
        nome = str(item.get("nome") or slug)
        ongs[slug] = {
            "slug": slug,
            "nome": nome,
            "marca": str(item.get("marca") or nome),
            "project_ref": str(item.get("project_ref") or ""),
            "url": url,
            "anon_key": chave,
            "configurada": bool(url and chave) and not any(p in texto for p in _PLACEHOLDERS),
        }
    padrao = str(dados.get("ong_padrao") or "").strip().lower()
    return ongs, padrao


ONGS, _ONG_PADRAO_CONFIG = _carregar_ongs()

_clientes = {}
_erros_conexao = {}
_slug_ativo = None


def _criar_clientes():
    """Cria um cliente por ONG configurada (operação local, sem acesso à rede)."""
    from supabase import ClientOptions, create_client

    for slug, ong in ONGS.items():
        if not ong["configurada"]:
            continue
        try:
            options = ClientOptions(function_client_timeout=30)
            _clientes[slug] = create_client(ong["url"], ong["anon_key"], options=options)
        except Exception as error:
            _erros_conexao[slug] = str(error)
            logging.error("Não foi possível preparar o cliente Supabase da ONG '%s': %s", slug, error)


MOCK_MODE = os.getenv("MOCK_MODE", "").strip().lower() in ("true", "1", "yes") or not any(
    ong["configurada"] for ong in ONGS.values()
)

if not MOCK_MODE:
    try:
        _criar_clientes()
    except Exception as error:  # biblioteca supabase ausente/incompatível
        _erros_conexao["*"] = str(error)
    if not _clientes:
        # Falha de conexão/configuração não deve quebrar o app: caímos em mock.
        MOCK_MODE = True
        detalhe = "; ".join(f"{k}: {v}" for k, v in _erros_conexao.items()) or "nenhuma ONG configurada"
        print(
            "Aviso: não foi possível conectar ao Supabase "
            f"({detalhe}). O app iniciará em modo mock."
        )


def _visao_publica(ong):
    """Dados da ONG sem a chave (para telas e logs)."""
    if not ong:
        return None
    return {
        "slug": ong["slug"],
        "nome": ong["nome"],
        "marca": ong["marca"],
        "project_ref": ong["project_ref"],
        "url": ong["url"],
        "disponivel": MOCK_MODE or ong["slug"] in _clientes,
    }


def listar_ongs():
    """ONGs na ordem do arquivo de configuração (para o seletor do login)."""
    return [_visao_publica(ong) for ong in ONGS.values()]


def ong_ativa():
    """ONG cujo banco está ativo no momento (ou None)."""
    return _visao_publica(ONGS.get(_slug_ativo))


def marca_ong_ativa(padrao: str = "MeAdotaPet") -> str:
    ong = ong_ativa()
    return ong["marca"] if ong else padrao


def selecionar_ong(slug: str):
    """Ativa o banco Supabase da ONG escolhida para todos os serviços do app."""
    global _slug_ativo
    slug_normalizado = str(slug or "").strip().lower()
    ong = ONGS.get(slug_normalizado)
    if ong is None:
        raise ValueError("ONG não encontrada na configuração do aplicativo.")
    if not MOCK_MODE and slug_normalizado not in _clientes:
        if not ong["configurada"]:
            raise RuntimeError(
                f"A conexão com o banco da ONG {ong['nome']} não está configurada. "
                "Verifique o arquivo config/ongs_config.json e o .env."
            )
        raise RuntimeError(
            f"Não foi possível conectar ao banco da ONG {ong['nome']}. "
            "Verifique a URL e a chave pública configuradas."
        )
    _slug_ativo = slug_normalizado
    return ong_ativa()


class _ClienteSupabaseAtivo:
    """Proxy para o cliente da ONG ativa.

    Mantém compatível todo `from services.supabase_client import supabase`:
    cada acesso (`supabase.table`, `supabase.auth`, `supabase.functions`,
    `supabase.storage`) é resolvido no banco selecionado no momento.
    """

    def _cliente(self):
        cliente = _clientes.get(_slug_ativo)
        if cliente is None:
            raise RuntimeError(
                "Nenhum banco de ONG está ativo. Selecione a ONG na tela de login."
            )
        return cliente

    def __getattr__(self, nome):
        return getattr(self._cliente(), nome)

    def __bool__(self):
        return _slug_ativo in _clientes

    def __repr__(self):
        return f"<Supabase da ONG ativa: {_slug_ativo or 'nenhuma'}>"


supabase = _ClienteSupabaseAtivo()

# ONG inicial: a padrão da configuração, ou a primeira disponível
_slug_inicial = _ONG_PADRAO_CONFIG if _ONG_PADRAO_CONFIG in ONGS else next(iter(ONGS), None)
if not MOCK_MODE and _slug_inicial not in _clientes:
    _slug_inicial = next(iter(_clientes), None)
if _slug_inicial:
    try:
        selecionar_ong(_slug_inicial)
    except Exception as error:
        logging.error("Não foi possível ativar a ONG inicial '%s': %s", _slug_inicial, error)

# Compatibilidade com scripts antigos (ex.: scripts/testar_conexao.py):
# URL/chave da ONG inicial.
_ong_inicial = ONGS.get(_slug_inicial) or {}
SUPABASE_URL = _ong_inicial.get("url", "")
SUPABASE_ANON_KEY = _ong_inicial.get("anon_key", "")
