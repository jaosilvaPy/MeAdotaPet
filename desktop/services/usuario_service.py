import logging

from services.supabase_client import supabase, MOCK_MODE


def cadastrar_novo_usuario_ong(
    email: str,
    senha_provisoria: str,
    nome: str,
    cargo: str,
    role: str = "atendente",
):
    """
    Chama a Edge Function de cadastro para criar o usuário de forma segura.
    """
    if MOCK_MODE:
        return {"success": True, "mensagem": "Usuário criado em MODO MOCK."}

    try:
        payload = {
            "email": email,
            "password": senha_provisoria,
            "nome": nome,
            "cargo": cargo,
            "role": role,
        }

        # Invoca a Edge Function de forma autenticada
        resposta = supabase.functions.invoke(
            "cadastrar-usuario", invoke_options={"body": payload}
        )

        if resposta.get("error"):
            raise Exception(resposta["error"])

        return {"success": True, "dados": resposta}
    except Exception as e:
        logging.error("Erro ao cadastrar usuário da ONG: %s", e)
        return {"success": False, "erro": str(e)}
