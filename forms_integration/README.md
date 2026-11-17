# Integração Google Forms -> Gemini AI -> Supabase

Esta pasta contém os scripts e códigos referentes à integração direta entre o Google Forms (área pública), o modelo generativo Gemini (Google AI) e o Supabase (banco de dados), conforme a arquitetura de custo zero definida na **ADR-05**.

---

## Balanceamento de Carga (`LockService`) e Fila Persistente Anti-Pico

Para garantir que **100% dos candidatos sejam salvos no Supabase COM a análise completa da IA** mesmo durante picos extremos de acesso (ex.: campanhas virais nas redes sociais com 100+ formulários enviados no mesmo segundo), o arquivo [`forms_integration/supabase_webhook.js`](./supabase_webhook.js) implementa uma arquitetura de **Escalonamento de Taxa (Rate-Limit Pacing) + Balanceamento de Carga (Round-Robin) + Fila Persistente Anti-Pico**, sem nenhum custo de infraestrutura:

### Onde foi implementado
Todo o mecanismo está contido diretamente em [`forms_integration/supabase_webhook.js`](./supabase_webhook.js), dividido nas seguintes funções principais:
1. **`reservarSlotGemini()` (Linhas 104–154):** Escalonador atômico baseado em `LockService.getScriptLock()` e `PropertiesService`.
2. **`avaliarComGemini()` (Linhas 415–497):** Cliente da API Gemini com *Round-Robin* de modelos (`GEMINI_MODELS_POOL`) e *Exponential Backoff + Jitter*.
3. **`enfileirarSubmissaoParaIA()` e `processarFilaSubmissoesIA()` (Linhas 157–285):** Fila persistente `FILA_SUBMISSOES_IA_V1` e worker assíncrono acionado por gatilho temporal (`ScriptApp.newTrigger`) a cada 1 minuto.
4. **`fetchSupabaseComRetry()` (Linhas 553–569):** Cliente HTTP com retentativa automática para gravação em `/rest/v1/interessados` e `/rest/v1/lgpd_metadados`.

### O que o `LockService` e a Fila Anti-Pico fazem na prática
1. **Reserva Atômica de Slot (`LockService.getScriptLock()`):**
   - No plano gratuito do Google AI Studio, a API Gemini possui limite de **15 requisições por minuto (RPM)** por chave (1 chamada a cada `4.100 ms`).
   - Quando vários usuários enviam o formulário simultaneamente, `reservarSlotGemini()` adquire um bloqueio rápido (`tryLock(10000)`), calcula o próximo instante livre (`PROXIMO_SLOT_GEMINI_MS`), seleciona a próxima chave em *Round-Robin* (`INDICE_RR_GEMINI`) e **libera o lock imediatamente** antes de aguardar (`Utilities.sleep`). Assim, uma execução nunca trava as demais.
2. **Rotação de Chaves e Modelos Flash (`GEMINI_MODELS_POOL`):**
   - Suporta múltiplas chaves gratuitas configuradas em `GEMINI_API_KEYS` (separadas por vírgula), dividindo o intervalo de espera pelo número de chaves.
   - Caso um modelo apresente erro temporário (`HTTP 429` ou `HTTP 503`), `avaliarComGemini()` rotaciona automaticamente entre `gemini-flash-latest`, `gemini-2.5-flash` e `gemini-2.0-flash` com *Exponential Backoff + Jitter*.
3. **Fila Persistente Anti-Pico (`FILA_SUBMISSOES_IA_V1`):**
   - Se o pico de tráfego for tão alto que o tempo de espera ultrapasse a janela segura de execução imediata (`180s`) ou se a API retornar `429`/`503` após as tentativas imediatas, a submissão **não é descartada nem salva sem IA**: ela é gravada com segurança em `FILA_SUBMISSOES_IA_V1` (`PropertiesService`) protegida por `LockService`.
   - O script cria automaticamente um gatilho de segundo plano (`processarFilaSubmissoesIA`) que roda a cada 1 minuto, avaliando os candidatos retidos no ritmo exato da cota gratuita da API Gemini e inserindo-os em `public.interessados` e `public.lgpd_metadados` com o score e parecer completos.
   - Assim que a fila zera, o gatilho de segundo plano é **removido automaticamente** (`removerGatilhoFilaSeVazia()`), preservando a cota diária do Google Apps Script.

---

## Como utilizar

O arquivo `supabase_webhook.js` **não roda localmente** nesta máquina e não é empacotado no executável Python do Desktop. Ele deve ser hospedado no Google Apps Script vinculado ao seu formulário do Google Forms ou à planilha de respostas:

### 1. Configurar o Apps Script
1. Acesse o Google Forms do projeto (`1tFE3808-YcHDMoZuesn4baJ1z4SiMqg0y5ofeM6nd4c`).
2. Clique no menu de três pontos verticais no canto superior direito e selecione **Editor de script** (ou acesse a Planilha de Respostas vinculada > **Extensões > Apps Script**).
3. Copie o conteúdo inteiro de [`supabase_webhook.js`](./supabase_webhook.js) e cole no editor (`Código.gs`). *(Importante: mantenha apenas um arquivo `.gs` no projeto do Apps Script para evitar conflito de variáveis globais).*

### 2. Configurar as Credenciais (Propriedades do Script)
Para segurança e boas práticas (evitando deixar chaves hardcoded no código):
1. No menu lateral esquerdo do Apps Script, clique no ícone de engrenagem (**Configurações do projeto**).
2. Role até a seção **Propriedades do script** e clique em **Editar propriedades do script**.
3. Adicione as propriedades abaixo:
   * `GEMINI_API_KEY`: Sua chave de API principal do Google Gemini (obtida no Google AI Studio, iniciada por `AIzaSy...`).
   * `GEMINI_API_KEYS` *(Opcional - Recomendado para alto volume)*: Lista de chaves Gemini separadas por vírgula (ex.: `AIzaSyChave1, AIzaSyChave2`) para balanceamento de carga Round-Robin automático, multiplicando o limite de 15 RPM do plano gratuito.
   * `SUPABASE_URL`: A URL base do projeto Supabase **da ABRACE** (ex.: `https://SEU_PROJETO.supabase.co`).
   * `SUPABASE_ANON_KEY`: A chave pública anônima (`anon key`) do Supabase **da ABRACE**.
   * `ONG_SLUG`: A ONG padrão, usada quando a submissão não informa destino (ex.: `abrace`). Se omitido, usa `abrace`. Veja [docs/MULTI_TENANT_ONGS.md](../docs/MULTI_TENANT_ONGS.md).
   * `FORM_ENTRY_ONG`, `PERGUNTA_ONG` e `ONGS_SUPABASE` *(roteamento por ONG)*: veja a seção [Multi-Database](#multi-database-roteamento-por-ong) abaixo.
4. Salve as propriedades.

### 3. Instalar o Gatilho (Trigger)
1. No menu suspenso de funções no topo do editor, selecione a função `configurarGatilho` e clique em **Executar**.
2. Conceda as permissões de acesso da conta Google (FormApp, UrlFetchApp, SpreadsheetApp).
3. O gatilho `onFormSubmitInstalled` será criado automaticamente para escutar novos envios do formulário.

### 4. Testar a Integração
* Para testar sem submeter o formulário real: selecione `testarComRespostaFicticia` e clique em **Executar**. Verifique a guia **Registro de Execução** para conferir a resposta do Gemini e a gravação no Supabase (`Status: 201`).
* Em seguida, envie uma submissão real pelo formulário público e confira a nova linha refletida na tela de Triagem do aplicativo Desktop da ONG.

### 5. Configuração de Arquivos Anexados (Cartão de Vacinação)
Quando o formulário contém upload de arquivos, o Google Forms cria automaticamente uma pasta no Google Drive do criador do formulário (ex.: `Formulário (File responses)`).
* **Para novas submissões:** O webhook atualizado ajusta automaticamente a permissão dos arquivos para visualização com link.
* **Para arquivos já recebidos:** No Google Drive, localize a pasta de respostas de arquivos do formulário, clique com o botão direito em **Compartilhar** e configure o **Acesso geral** para **Qualquer pessoa com o link (Leitor)**. Isso permite que o aplicativo Desktop baixe e exiba as miniaturas e ampliações de imagens e PDFs dos comprovantes diretamente.

### 6. Limites e Capacidade Operacional (Conta Gratuita da ONG)
* **Modelo da IA:** Utiliza o pool da linha Gemini Flash (`gemini-flash-latest`, `gemini-2.5-flash`, `gemini-2.0-flash`). Evite o modelo Gemini Pro, que restringe a apenas 50 requisições diárias no plano gratuito.
* **Cota Gemini Free Tier:** 1.500 requisições/dia (RPD) e 15 requisições/minuto (RPM) por chave. Capacidade de processamento de até **45.000 cadastros/mês** por chave com custo zero.
* **Apps Script Free Tier:** 90 minutos de execução de gatilhos por dia (~2.160 envios/dia).
* **Supabase Free Tier:** 500 MB de armazenamento (~100.000 cadastros completos armazenados na tabela `interessados`).

## Multi-Database: roteamento por ONG

Cada ONG tem o próprio projeto Supabase (veja [docs/ARQUITETURA_MULTI_BANCO.md](../docs/ARQUITETURA_MULTI_BANCO.md)). O script escolhe o banco **por submissão**:

| Link divulgado | Banco de destino |
|---|---|
| `<URL do Web App>/exec?ong=abrace` ou sem `?ong=` | ABRACE (`SUPABASE_URL` / `SUPABASE_ANON_KEY`) |
| `<URL do Web App>/exec?ong=bola-de-pelo` | Bola de Pelo Fortaleza (`wtadzslcgppoyitwqmcz`) |

O Google Forms não repassa parâmetros da URL para o gatilho de envio. Por isso, o link do Web App redireciona para o formulário com a pergunta **"ONG de destino"** já preenchida, e o gatilho lê essa resposta.

### Configuração (uma vez)
1. **Pergunta no formulário:** crie uma pergunta de **resposta curta** chamada exatamente `ONG de destino`. O título pode ser outro se você definir a propriedade `PERGUNTA_ONG`. Deixe-a no fim do formulário, com uma descrição como "preenchido automaticamente, não altere". Ela aceita o slug (`bola-de-pelo`) ou o nome (`Bola de Pelo Fortaleza`). Um valor desconhecido cai na ONG padrão.
2. **ID da pergunta:** no formulário, abra **⋮ → Gerar link pré-preenchido**, preencha a pergunta com `abrace` e copie o link. O trecho `entry.NNNNNNNNN=abrace` contém o ID. Salve `entry.NNNNNNNNN` na propriedade `FORM_ENTRY_ONG`.
3. **Web App:** em **Implantar → Gerenciar implantações**, edite a implantação do Web App, que já é usada para a exclusão de arquivos do Drive, e publique uma **nova versão** para ativar o `doGet`. Use **Executar como: eu** e **Quem pode acessar: qualquer pessoa**.
4. **Bancos das ONGs:** a Bola de Pelo Fortaleza já vem configurada no código (`ONGS_SUPABASE_PADRAO`, só com a chave pública). Para outras ONGs, ou para sobrescrever valores, use a propriedade `ONGS_SUPABASE` em JSON:
   ```json
   {"nova-ong": {"nome": "Nova ONG", "url": "https://<ref>.supabase.co", "anonKey": "sb_publishable_..."}}
   ```
   Nunca use a `service_role` ou uma chave `sb_secret_`. O script recusa chaves secretas.
5. **Teste:** abra `<URL do Web App>/exec?ong=bola-de-pelo`, confira que a pergunta veio preenchida e envie. No **Registro de execução** deve aparecer `Destino da submissão: Bola de Pelo Fortaleza (bola-de-pelo)`.

> **LGPD:** com um formulário compartilhado, as respostas e a planilha de backup de todas as ONGs ficam na mesma conta Google. Para isolamento total, publique um formulário e um Apps Script por ONG, com o mesmo código e `ONG_SLUG=<slug-da-ong>`, sem precisar da pergunta "ONG de destino".
