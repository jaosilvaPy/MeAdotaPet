# Integração Google Forms -> Supabase

Esta pasta contém os scripts e códigos referentes à integração direta entre o Google Forms (área pública) e o Supabase (banco de dados), conforme a arquitetura de custo zero definida na **ADR-05**.

## Como utilizar

O arquivo `supabase_webhook.js` **não roda localmente** nesta máquina nem precisa ser empacotado junto ao executável Python. Ele deve ser hospedado no ambiente da planilha de respostas do Google:

1. Acesse o Google Forms do projeto e abra a **Planilha de Respostas**.
2. No menu superior da planilha, vá em **Extensões > Apps Script**.
3. Copie o conteúdo inteiro de `supabase_webhook.js` e cole no arquivo `Código.gs` do editor do Apps Script.
4. Preencha as credenciais `SUPABASE_URL` (terminando em `/rest/v1/interessados`) e `SUPABASE_ANON_KEY` — use os mesmos valores do `.env.example` na raiz do projeto.
5. Ajuste o mapeamento (objeto `payload`) para que os nomes das perguntas do Forms coincidam com as perguntas reais. As chaves do payload devem ser colunas da tabela `interessados` (ver `docs/Dados/08 - Dicionário de Dados.md`).
6. Salve o projeto do Apps Script.
7. No menu esquerdo, vá na seção de **Acionadores** (ícone de relógio).
8. Adicione um novo acionador para a função `onSubmit`:
   - Evento: **Na planilha**
   - Tipo de evento: **Ao enviar o formulário**
9. Conceda as permissões exigidas pela conta do Google.
10. Faça um teste preenchendo o formulário para checar se a linha aparece corretamente no seu banco Supabase.
