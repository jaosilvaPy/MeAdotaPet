# Integração Google Forms com Supabase e Gemini AI

## Descrição da Pendência
Desenvolver e configurar o script de automação (webhook) que avaliará as respostas dos adotantes usando o Google Gemini e enviará os dados e o parecer diretamente para o banco de dados Supabase em tempo real.

## Tarefas a realizar:
- [x] Criar a tabela `interessados` no banco de dados Supabase com suporte aos campos de IA (`nivel_risco_ia_score`, `nivel_risco_ia`, `analise_ia_detalhada`) conforme [[08 - Dicionário de Dados]].
- [x] Desenvolver o código JavaScript (`forms_integration/supabase_webhook.js`) para capturar o evento `onSubmit` (direto no formulário ou na planilha).
- [x] Integrar a avaliação automatizada via Gemini API com schema estrito nas 3 dimensões (Estrutural, Financeira, Emocional/Comportamental).
- [x] Estruturar a requisição HTTP POST para a API REST do Supabase (/rest/v1/interessados) contendo as respostas brutas e o parecer da IA.
- [x] Ajustar permissões públicas de visualização para anexos do Google Drive (Cartão de Vacinação).
- [x] Normalização de 'animal_interesse' e 'animal_detalhes': adotantes sem pet específico recebem 'Sem preferência' e os detalhes capturam o tipo desejado (ex: Cachorro adulto, Gato filhote).
- [x] Implementar escalonador de taxa (`LockService` + Round-Robin entre chaves/modelos Flash) e Fila Persistente Anti-Pico (`FILA_SUBMISSOES_IA_V1`) em `forms_integration/supabase_webhook.js` para garantir que 100% dos usuários sejam salvos no Supabase com a análise da IA mesmo sob picos de 100+ envios simultâneos.
- [x] Gerar as credenciais de acesso (`anon key` e URL do projeto) no painel do Supabase.
- [x] Obter a chave de API do Gemini (`GEMINI_API_KEY`) no Google AI Studio.
- [x] Colar o código no Apps Script do formulário e salvar as chaves nas Propriedades do Script.
- [x] Executar a função `configurarGatilho` no Apps Script para instalar o acionador automático.
- [x] Testar com um preenchimento no Forms para verificar se a linha aparece no banco do Supabase e, em seguida, se é refletida no Painel Desktop.

## Capacidade Operacional e Cotas (Conta Gratuita da ONG)
* **Modelo Utilizado:** Linha Gemini Flash (ex: `gemini-2.5-flash`, `gemini-1.5-flash`). *Não utilizar Gemini Pro devido ao limite estrito de 50 req/dia no Free Tier.*
* **Cota Diária da IA (Free Tier):** 1.500 requisições/dia (RPD) e 15 requisições/minuto (RPM).
* **Capacidade Mensal:** Entre **15.000 e 45.000 avaliações/mês** com custo zero.
* **Consumo por Envio:** ~1.200 tokens (850-1050 tokens de entrada / 150-250 de saída).
* **Gatilhos Apps Script:** Até ~2.160 envios/dia (limite de 90 min diários de tempo de execução).
* **Armazenamento no Supabase:** ~100.000 cadastros acumulados no banco de 500 MB.

## Contexto e Referências
- **Decisão:** Veja o ADR-05 em [[05 - Decisões Arquiteturais (ADRs)]]
- **Fluxo de API e Dimensionamento:** Detalhado em [[03 - API e Serviços]]
- **Instruções de Uso:** Consulte `forms_integration/README.md`
