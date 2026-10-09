"""Diagnóstico da conexão com o Supabase do MeAdotaPet.

Uso (a partir de qualquer diretório):

    py -3 desktop/scripts/testar_conexao.py

O script:
  1. Lê as credenciais do `.env` (mesmo mecanismo do app Desktop).
  2. Testa a conexão com a API do Supabase.
  3. Consulta as tabelas do Dicionário de Dados (contagem + amostra).
  4. Opcionalmente, faz login com `SUPABASE_TEST_EMAIL`/`SUPABASE_TEST_PASSWORD`
     e repete as consultas para validar as políticas de RLS autenticadas.

Não altera nenhum dado: apenas SELECT/COUNT.
"""

import json
import os
import sys
from pathlib import Path

# Permite executar de qualquer lugar: adiciona desktop/ ao sys.path.
DESKTOP_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESKTOP_DIR))

from services.supabase_client import MOCK_MODE, SUPABASE_URL, supabase  # noqa: E402

TABELAS = ("interessados", "animais", "lgpd_metadados", "usuarios_ong")


def _contar(tabela):
    """Retorna a quantidade de linhas visíveis para o papel atual."""
    resultado = (
        supabase.table(tabela)
        .select("*", count="exact", head=True)
        .execute()
    )
    return resultado.count


def _amostra(tabela, limite=3):
    """Retorna até `limite` linhas da tabela."""
    return (
        supabase.table(tabela)
        .select("*")
        .limit(limite)
        .execute()
        .data
    )


def _descrever_erro(erro):
    """Traduz erros comuns do Supabase/PostgREST em orientações em PT-BR."""
    texto = str(erro)
    if "PGRST205" in texto or "Could not find the table" in texto:
        return "tabela não existe no banco. Rode a migration no SQL Editor."
    if "permission denied" in texto or "42501" in texto:
        return (
            "RLS negou a leitura para esta chave/sessão "
            "(esperado para anon; faça login para ver os dados)."
        )
    if "Invalid API key" in texto or "401" in texto:
        return "chave (anon key) inválida ou expirada. Confira o .env."
    if "Connection" in texto or "network" in texto or "Connect" in texto:
        return "falha de rede. Verifique sua internet/VPN/proxy."
    return "erro não mapeado — veja a mensagem original acima."


def _consultar_tabelas(papel):
    """Consulta contagem e amostra de cada tabela; retorna True se tudo OK."""
    print(f"\n--- Consultas com papel: {papel} ---")
    tudo_ok = True
    for tabela in TABELAS:
        try:
            total = _contar(tabela)
            print(f"[OK] {tabela}: {total} registro(s) visível(is)")
            if tabela == "interessados" and total:
                amostra = _amostra(tabela)
                print(
                    "     amostra: "
                    + json.dumps(
                        [
                            {
                                "protocolo": item.get("protocolo"),
                                "nome": item.get("nome"),
                                "status": item.get("status"),
                            }
                            for item in amostra
                        ],
                        ensure_ascii=False,
                    )
                )
        except Exception as erro:
            tudo_ok = False
            print(f"[ERRO] {tabela}: {erro}")
            print(f"       -> {_descrever_erro(erro)}")
    return tudo_ok


def main():
    print("=" * 70)
    print("MeAdotaPet - Diagnóstico da conexão com o Supabase")
    print("=" * 70)

    if MOCK_MODE:
        print("MODO MOCK ativo: SUPABASE_URL/SUPABASE_ANON_KEY não encontrados.")
        print("Copie '.env.example' para '.env', preencha e execute de novo.")
        return 1

    host = SUPABASE_URL.replace("https://", "").replace("http://", "")
    print(f"Projeto: {host}")
    print("Conectando ao Supabase...", end=" ")

    try:
        # SELECT simples só para confirmar round-trip com a API.
        supabase.table("interessados").select("id").limit(1).execute()
        print("conexao OK (anon).")
    except Exception as erro:
        print("falhou.")
        print(f"[ERRO] {erro}\n       -> {_descrever_erro(erro)}")
        return 2

    ok_anon = _consultar_tabelas("anon (chave pública, sem login)")

    email = os.getenv("SUPABASE_TEST_EMAIL", "").strip()
    senha = os.getenv("SUPABASE_TEST_PASSWORD", "").strip()
    ok_auth = True
    if email and senha:
        try:
            supabase.auth.sign_in_with_password(
                {"email": email, "password": senha}
            )
            print(f"\nLogin realizado como {email}.")
            ok_auth = _consultar_tabelas("authenticated (equipe logada)")
        except Exception as erro:
            ok_auth = False
            print(f"\n[ERRO] Falha no login: {erro}")
            print("       -> Confira SUPABASE_TEST_EMAIL/SUPABASE_TEST_PASSWORD.")
    else:
        print(
            "\n(Dica) Defina SUPABASE_TEST_EMAIL e SUPABASE_TEST_PASSWORD no .env "
            "para validar também a leitura autenticada (RLS da equipe)."
        )

    print("\n" + "=" * 70)
    if ok_anon and ok_auth:
        print("RESULTADO: conexão e consultas concluídas sem erros.")
        return 0
    print("RESULTADO: houve erros — revise as mensagens acima.")
    return 2


if __name__ == "__main__":
    sys.exit(main())
