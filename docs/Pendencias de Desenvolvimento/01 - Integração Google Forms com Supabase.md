# Integração Google Forms com Supabase

## Descrição da Pendência
Desenvolver e configurar o script de automação (webhook) que enviará os dados dos adotantes do Google Forms diretamente para o banco de dados Supabase em tempo real.

## Tarefas a realizar:
- [ ] Criar a tabela `adotantes` (ou nome similar definido no 08 - [[08 - Dicionário de Dados]]) no banco de dados Supabase, configurando as colunas equivalentes às perguntas do formulário.
- [ ] Gerar as credenciais de acesso (`anon key` e URL do projeto) no painel do Supabase.
- [ ] Acessar a Planilha de Respostas atrelada ao Google Forms.
- [ ] Abrir o Editor de Apps Script no Google Sheets (Extensões > Apps Script).
- [ ] Desenvolver o código JavaScript para capturar o evento `onSubmit` da planilha.
- [ ] O script deve transformar a linha recebida em um objeto JSON.
- [ ] O script deve fazer uma requisição `HTTP POST` para a API REST do Supabase contendo o JSON e utilizando os cabeçalhos de autenticação (apikey, Authorization).
- [ ] Configurar os Acionadores (Triggers) no Google Apps Script para rodar a função ao enviar o formulário.
- [ ] Testar com um preenchimento falso no Forms para verificar se a linha aparece no banco do Supabase e, em seguida, se é refletida no Painel Desktop.

## Contexto e Referências
- **Decisão:** Veja o ADR-05 em `[[05 - Decisões Arquiteturais (ADRs)]]`
- **Fluxo de API:** Detalhado em `[[03 - API e Serviços]]`
