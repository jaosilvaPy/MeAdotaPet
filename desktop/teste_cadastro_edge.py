"""Teste temporário da Edge Function 'cadastrar-usuario' via usuario_service.

Fases:
  1. Chamada SEM sessão  -> espera recusa (401 'Não autenticado.' / 403).
  2. Chamada COM sessão  -> login em SUPABASE_TEST_EMAIL/SUPABASE_TEST_PASSWORD
     e chamada autenticada -> sucesso (admin) ou 403 (perfil sem permissão).
     O usuário criado é removido ao final (cleanup via 'admin-funcionarios').

As credenciais da fase 2 vêm do ambiente (ou de um .env carregado pelo
supabase_client). As credenciais públicas (anon) são carregadas de
`web/.env.local` como fallback (o app desktop usa desktop/.env).

Uso (a partir de qualquer diretório):

    python desktop/teste_cadastro_edge.py
"""

import os
import sys
import time
from pathlib import Path

# Permite executar de qualquer lugar: adiciona desktop/ ao sys.path.
DESKTOP_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(DESKTOP_DIR))


def _carregar_env_web_como_fallback():
    """Pré-carrega web/.env.local antes de importar os services.

    O arquivo da web usa os nomes NEXT_PUBLIC_*; o app desktop espera
    SUPABASE_URL/SUPABASE_ANON_KEY, então fazemos o mapeamento.
    """
    if os.getenv("SUPABASE_URL"):
        return
    env_web = DESKTOP_DIR.parent / "web" / ".env.local"
    if not env_web.is_file():
        return
    mapeamento = {
        "NEXT_PUBLIC_SUPABASE_URL": "SUPABASE_URL",
        "NEXT_PUBLIC_SUPABASE_ANON_KEY": "SUPABASE_ANON_KEY",
    }
    for linha in env_web.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, _, valor = linha.partition("=")
        chave = chave.strip()
        destino = mapeamento.get(chave, chave)
        os.environ.setdefault(destino, valor.strip())


_carregar_env_web_como_fallback()

from services import usuario_service  # noqa: E402
from services.supabase_client import MOCK_MODE, supabase  # noqa: E402


def _fase_sem_sessao():
    """Fase 1: invocação sem login deve ser recusada pela Edge Function."""
    print("\n--- Fase 1: SEM sessão (espera recusa 401/403) ---")
    resultado = usuario_service.cadastrar_novo_usuario_ong(
        email="teste.funcionario@exemplo.com",
        senha_provisoria="Senha@123456",
        nome="Funcionário de Teste",
        cargo="Atendimento",
        role="atendente",
    )
    print(f"Resultado: {resultado}")

    if resultado.get("success"):
        if MOCK_MODE:
            print("[INFO] MOCK_MODE ativo: nada foi enviado ao servidor.")
            return True
        print("[FALHA] A função aceitou o cadastro sem sessão — não era esperado.")
        return False

    erro = str(resultado.get("erro", ""))
    if "autenticado" in erro.lower() or "administradores" in erro.lower():
        print("[OK] Recusa de permissão conforme esperado (401/403).")
        return True
    print(f"[FALHA] Erro inesperado: {erro}")
    return False


def _fase_com_sessao():
    """Fase 2: login e chamada autenticada; valida sucesso ou bloqueio 403."""
    print("\n--- Fase 2: COM sessão de admin (espera sucesso) ---")

    email = os.getenv("SUPABASE_TEST_EMAIL", "").strip()
    senha = os.getenv("SUPABASE_TEST_PASSWORD", "").strip()
    if not email or not senha:
        print("[AVISO] SUPABASE_TEST_EMAIL/SUPABASE_TEST_PASSWORD não definidos.")
        print("        Fase 2 pulada — defina as variáveis (ambiente ou .env) e rode de novo.")
        return None

    if MOCK_MODE:
        print("[AVISO] MOCK_MODE ativo — fase 2 pulada.")
        return None

    try:
        supabase.auth.sign_in_with_password({"email": email, "password": senha})
        print(f"Login OK: {email}")
    except Exception as error:
        print(f"[FALHA] Login: {error}")
        return False

    # Descobre o papel do usuário logado para interpretar a resposta.
    role_logado = None
    perfil_erro = None
    try:
        perfil = (
            supabase.table("usuarios_ong")
            .select("role")
            .eq("id", supabase.auth.get_user().user.id)
            .single()
            .execute()
            .data
        )
        role_logado = (perfil or {}).get("role")
        print(f"Role do perfil logado: {role_logado}")
    except Exception as error:
        perfil_erro = str(error)
        print(f"[ERRO] Não foi possível ler o perfil: {error}")

    email_novo = f"teste.edge.{int(time.time())}@example.com"
    resultado = usuario_service.cadastrar_novo_usuario_ong(
        email=email_novo,
        senha_provisoria="Senha@123456",
        nome="Usuário de Teste Edge",
        cargo="Teste automatizado",
        role="atendente",
    )
    print(f"Resultado: {resultado}")

    # Cleanup: remove o usuário criado para não deixar lixo no auth.
    if resultado.get("success"):
        novo_id = ((resultado.get("dados") or {}).get("user") or {}).get("id")
        if not novo_id:
            print("[AVISO] Sem id do usuário criado — cleanup impossível.")
        else:
            try:
                supabase.functions.invoke(
                    "admin-funcionarios",
                    {"body": {"action": "delete", "id": novo_id}},
                )
                print(f"[CLEANUP] Usuário de teste removido ({novo_id}).")
            except Exception as error:
                print(f"[AVISO] Cleanup falhou (usuário de teste pode ter ficado): {error}")

    if resultado.get("success"):
        # O servidor só aceita quem é admin: sucesso implica role=admin validado.
        print("[OK] Cadastro aceito pela Edge Function (role=admin validado no servidor).")
        return True

    erro = str(resultado.get("erro", ""))
    if "administradores" in erro.lower():
        if role_logado == "admin":
            print(f"[FALHA] Admin foi bloqueado indevidamente: {erro}")
            return False
        if role_logado is None:
            # Sem leitura do perfil não dá para confirmar um bloqueio legítimo.
            if perfil_erro and "recursion" in perfil_erro.lower():
                print("[FALHA] Política RLS em recursão infinita em 'usuarios_ong' (42P17):")
                print("        a leitura do perfil falha e a Edge Function bloqueia até admins.")
                print("        Ver PASSO 5 do guia: política auto-referente precisa de função")
                print("        SECURITY DEFINER (ex.: public.is_admin()).")
            else:
                print("[FALHA] Perfil ilegível — não foi possível confirmar o bloqueio.")
            return False
        print(f"[OK] Perfil role={role_logado} bloqueado com 403, conforme esperado.")
        return True
    print(f"[FALHA] Resposta inesperada: {resultado}")
    return False


def main():
    print("=" * 70)
    print("MeAdotaPet - Teste da Edge Function 'cadastrar-usuario'")
    print("=" * 70)
    print(f"MOCK_MODE: {MOCK_MODE}")

    resultados = {
        "fase_1_sem_sessao": _fase_sem_sessao(),
        "fase_2_com_sessao": _fase_com_sessao(),
    }

    print("\n" + "=" * 70)
    print("RESUMO:", resultados)
    falhas = [k for k, v in resultados.items() if v is False]
    if falhas:
        print(f"RESULTADO: FALHOU em: {', '.join(falhas)}")
        return 1
    pendentes = [k for k, v in resultados.items() if v is None]
    if pendentes:
        print(f"RESULTADO: parcial — pendente: {', '.join(pendentes)}")
        return 2
    print("RESULTADO: SUCESSO — todas as fases passaram.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
