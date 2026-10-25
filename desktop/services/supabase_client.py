import os
from pathlib import Path

from dotenv import load_dotenv


def _carregar_env():
    """Carrega o arquivo `.env` de localizações conhecidas do projeto.

    Precedência: variáveis já existentes no ambiente > arquivos `.env`,
    na ordem: diretório de trabalho, `desktop/.env`, `.env` na raiz.
    Assim o app funciona se executado de `desktop/` ou da raiz do repositório.
    """
    raiz_services = Path(__file__).resolve().parent  # desktop/services/
    candidatos = [
        Path.cwd() / ".env",
        raiz_services.parent / ".env",        # desktop/.env
        raiz_services.parent.parent / ".env",  # raiz do repositório
    ]
    for caminho in candidatos:
        if caminho.is_file():
            load_dotenv(caminho, override=False)


_carregar_env()

SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip()
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "").strip()

MOCK_MODE = (
    os.getenv("MOCK_MODE", "").strip().lower() in ("true", "1", "yes")
    or not SUPABASE_URL
    or not SUPABASE_ANON_KEY
    or "SEU_PROJETO" in SUPABASE_URL
    or "sua_anon_key" in SUPABASE_ANON_KEY
)

supabase = None
if not MOCK_MODE:
    try:
        from supabase import ClientOptions, create_client

        options = ClientOptions(function_client_timeout=30)
        supabase = create_client(SUPABASE_URL, SUPABASE_ANON_KEY, options=options)
    except Exception as error:
        # Falha de conexão/configuração não deve quebrar o app: caimos em mock.
        MOCK_MODE = True
        supabase = None
        print(
            "Aviso: não foi possível conectar ao Supabase "
            f"({error}). O app iniciará em modo mock."
        )

