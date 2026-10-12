# Integração Google Forms com Supabase e Gemini AI

## Descrição da Pendência
Desenvolver e configurar o script de automação (webhook) que avaliará as respostas dos adotantes usando o Google Gemini e enviará os dados e o parecer diretamente para o banco de dados Supabase em tempo real.

## Tarefas a realizar:
- [x] Criar a tabela `interessados` no banco de dados Supabase com suporte aos campos de IA (`nivel_risco_ia_score`, `nivel_risco_ia`, `analise_ia_detalhada`) conforme [[08 - Dicionário de Dados]].
- [x] Desenvolver o código JavaScript (`forms_integration/supabase_webhook.js`) para capturar o evento `onSubmit` (direto no formulário ou na planilha).
- [x] Integrar a avaliação automatizada via Gemini API com schema estrito nas 3 dimensões (Estrutural, Financeira, Emocional/Comportamental).
- [x] Estruturar a requisição `HTTP POST` para a API REST do Supabase (`/rest/v1/interessados`) contendo as respostas brutas e o parecer da IA.
- [ ] Gerar as credenciais de acesso (`anon key` e URL do projeto) no painel do Supabase.
- [ ] Obter a chave de API do Gemini (`GEMINI_API_KEY`) no Google AI Studio.
- [ ] Colar o código no Apps Script do formulário e salvar as chaves nas Propriedades do Script.
- [ ] Executar a função `configurarGatilho` no Apps Script para instalar o acionador automático.
- [ ] Testar com um preenchimento no Forms para verificar se a linha aparece no banco do Supabase e, em seguida, se é refletida no Painel Desktop.

## Contexto e Referências
- **Decisão:** Veja o ADR-05 em [[05 - Decisões Arquiteturais (ADRs)]]
- **Fluxo de API:** Detalhado em [[03 - API e Serviços]]
- **Instruções de Uso:** Consulte `forms_integration/README.md`
