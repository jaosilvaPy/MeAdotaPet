# MeAdotaPet - Sistema de Gestão de Adoção Responsável (ONG Abrace)

Sistema completo de custo zero (Serverless + Desktop Nativo) para triagem inteligente de adotantes, catálogo de animais e conformidade com a LGPD.

---

## Arquitetura Geral do Projeto

1. **Coleta Pública (`Google Forms`):** Formulário público preenchido pelos candidatos à adoção.
2. **Automação, Balanceamento de Carga e Triagem IA (`Google Apps Script` + `Gemini API`):** Script [`forms_integration/supabase_webhook.js`](./forms_integration/supabase_webhook.js) que intercepta os envios, gerencia a fila e os limites de taxa via `LockService`, avalia as respostas em 3 dimensões (Estrutural, Financeira e Comportamental) com a família Gemini Flash e envia os dados para o banco.
3. **Backend e Banco de Dados (`Supabase PostgreSQL` + `Edge Functions` + `Storage`):** Armazena `interessados`, `animais`, `lgpd_metadados` e `usuarios_ong` sob políticas estritas de *Row Level Security (RLS)*.
4. **Aplicativo Desktop da Equipe (`Python` + `PySide6`):** Interface gráfica nativa em [`desktop/`](./desktop/) para gestão de formulários, entrevistas, catálogo de pets e administração de funcionários.

---

## Balanceamento de Carga com `LockService` e Fila Persistente Anti-Pico

Para garantir que **100% dos usuários sejam salvos no Supabase COM a análise completa da IA** mesmo durante picos de tráfego (como campanhas em redes sociais com 100+ formulários enviados simultaneamente), foi implementada uma arquitetura de escalonamento e fila persistente de custo zero.

### 1. Onde foi implementado
- **Arquivo principal:** [`forms_integration/supabase_webhook.js`](./forms_integration/supabase_webhook.js)
- **Guia de configuração detalhado:** [`forms_integration/README.md`](./forms_integration/README.md)
- **Funções responsáveis dentro de `supabase_webhook.js`:**
  - `reservarSlotGemini()` *(Linhas 104–154)*: Escalonador atômico de chamadas usando `LockService.getScriptLock()` e `PropertiesService`.
  - `enfileirarSubmissaoParaIA()` *(Linhas 157–184)*: Gravação segura na fila persistente `FILA_SUBMISSOES_IA_V1` sob exclusão mútua (`LockService`).
  - `garantirGatilhoFilaIA()` e `removerGatilhoFilaSeVazia()` *(Linhas 186–214)*: Criação e limpeza automática do gatilho de segundo plano (`ScriptApp.newTrigger`) a cada 1 minuto.
  - `processarFilaSubmissoesIA()` *(Linhas 220–285)*: Worker assíncrono que drena a fila respeitando o limite de requisições por minuto da API Gemini.
  - `avaliarComGemini()` *(Linhas 415–497)*: Avaliação com rotação entre modelos Flash (`GEMINI_MODELS_POOL`) e *Exponential Backoff + Jitter*.
  - `fetchSupabaseComRetry()` *(Linhas 553–569)*: Envio HTTP resiliente com retentativa automática para `/rest/v1/interessados` e `/rest/v1/lgpd_metadados`.

### 2. O que o `LockService` faz e como funciona
1. **Controle de Vazão Atômico (Pacing de 15 RPM por chave):**
   - A camada gratuita do Google Gemini permite **15 requisições por minuto (RPM)** por chave de API (1 chamada a cada `4.100 ms`).
   - Quando múltiplos candidatos enviam o formulário ao mesmo tempo, `reservarSlotGemini()` usa `LockService.getScriptLock()` por poucos milissegundos apenas para ler e atualizar a propriedade `PROXIMO_SLOT_GEMINI_MS` e o índice `INDICE_RR_GEMINI`, liberando o lock imediatamente antes do `Utilities.sleep()`. Dessa forma, as execuções concorrentes não bloqueiam umas às outras e disparam de forma ordenada.
2. **Round-Robin entre Chaves e Modelos (`GEMINI_MODELS_POOL`):**
   - Se mais de uma chave for informada em `GEMINI_API_KEYS` (separadas por vírgula), o escalonador alterna entre elas em *Round-Robin*, multiplicando a vazão imediata (ex.: 2 chaves = 30 RPM; 3 chaves = 45 RPM).
   - Caso um modelo retorne `HTTP 429` (cota excedida) ou `HTTP 503` (sobrecarga), `avaliarComGemini()` alterna automaticamente entre `gemini-flash-latest`, `gemini-2.5-flash` e `gemini-2.0-flash`.
3. **Transbordo para a Fila Persistente (`FILA_SUBMISSOES_IA_V1`):**
   - Se o pico de envios simultâneos ultrapassar a janela segura de espera direta (`180 segundos`) ou se a API Gemini estiver temporariamente indisponível após os retries imediatos, `enfileirarSubmissaoParaIA()` usa o `LockService` para salvar os dados da submissão na fila `FILA_SUBMISSOES_IA_V1` (`PropertiesService`).
   - O gatilho automático `processarFilaSubmissoesIA` é ativado e executa a cada 1 minuto em segundo plano, processando cada submissão da fila na velocidade permitida pela API Gemini e salvando o registro completo (com score e análise detalhada da IA) no Supabase. Quando a fila esvazia, o gatilho é removido automaticamente.

---

## Estrutura de Pastas

- [`desktop/`](./desktop/): Aplicativo Desktop em Python + PySide6 (consulte [`desktop/README.md`](./desktop/README.md)).
- [`forms_integration/`](./forms_integration/): Webhook do Google Apps Script com integração Gemini AI, `LockService` e Supabase (consulte [`forms_integration/README.md`](./forms_integration/README.md)).
- [`supabase/`](./supabase/): Migrations SQL (`20261009000000_create_dicionario_de_dados_schema.sql`) e Edge Functions (`admin-funcionarios`).
- [`docs/`](./docs/): Documentação de Arquitetura, Dados, Produto, LGPD e Pendências (espelhada com o cofre do Obsidian).
