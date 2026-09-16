# Segurança, Privacidade e Testes de Borda (Edge Cases)

## 1. Tratamento de Dados e LGPD
A conformidade com a LGPD e a privacidade do usuário são pilares deste projeto.

  * **Comportamento do Sistema:** O back-end não conseguirá extrair ou validar o texto "NADA CONSTA". 

* **Falha de Conexão no Upload do Documento Sensível**

## 2. Próximas Definições de Segurança Pendentes
* **Tokens de Validação:** Definir como o front-end irá se autenticar com o back-end (ex: JWT) e o tempo de expiração.
* **Criptografia em Trânsito e em Repouso:** Garantir que o banco (Supabase) esteja encriptado e usar apenas requisições HTTPS.
* **Variáveis de Ambiente Sensíveis:** Mapear onde e como as chaves da API de produção serão guardadas em segredo.
