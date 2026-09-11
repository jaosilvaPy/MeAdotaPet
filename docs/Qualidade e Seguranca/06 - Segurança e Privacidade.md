# Segurança, Privacidade e Testes de Borda (Edge Cases)

## 1. Tratamento de Dados e LGPD
A conformidade com a LGPD e a privacidade do usuário são pilares deste projeto, especialmente lidando com antecedentes criminais.

* **Falha no Parsing ou Padrão Não Encontrado (ex: Mudança no site da PF, PDF com senha ou corrompido)**
  * **Comportamento do Sistema:** O back-end não conseguirá extrair ou validar o texto "NADA CONSTA". 
  * **Solução Técnica:** O sistema **não** deve rejeitar o perfil automaticamente. Em vez disso, deve registrar o `status_antecedentes` como "Falha de Leitura" e sinalizar o perfil no Dashboard com destaque para **análise manual por um funcionário**. Isso evita "falsos negativos" e frustrações. O sistema de log interno também deve registrar a falha para a equipe técnica investigar.

* **Falha de Conexão no Upload do Documento Sensível**
  * **Comportamento do Sistema:** O upload do PDF falha na metade.
  * **Solução Técnica:** O *frontend* deve impedir o envio do formulário, exibindo um erro visual ao usuário solicitando que anexe o arquivo novamente. Não deve ser criado o registro do "Perfil do Interessado" no banco de dados até o PDF subir com sucesso para o bucket provisório, garantindo a integridade dos dados.

## 2. Próximas Definições de Segurança Pendentes
* **Tokens de Validação:** Definir como o front-end irá se autenticar com o back-end (ex: JWT) e o tempo de expiração.
* **Criptografia em Trânsito e em Repouso:** Garantir que o banco (Supabase) esteja encriptado e usar apenas requisições HTTPS.
* **Variáveis de Ambiente Sensíveis:** Mapear onde e como as chaves da API de produção serão guardadas em segredo.
