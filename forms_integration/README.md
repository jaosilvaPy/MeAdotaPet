# Integração Google Forms -> Gemini AI -> Supabase

Esta pasta contém os scripts e códigos referentes à integração direta entre o Google Forms (área pública), o modelo generativo Gemini (Google AI) e o Supabase (banco de dados), conforme a arquitetura de custo zero definida na **ADR-05**.

## Como utilizar

O arquivo `supabase_webhook.js` **não roda localmente** nesta máquina e não é empacotado no executável Python do Desktop. Ele deve ser hospedado no Google Apps Script vinculado ao seu formulário do Google Forms ou à planilha de respostas:

### 1. Configurar o Apps Script
1. Acesse o Google Forms do projeto (`1tFE3808-YcHDMoZuesn4baJ1z4SiMqg0y5ofeM6nd4c`).
2. Clique no menu de três pontos verticais no canto superior direito e selecione **Editor de script** (ou acesse a Planilha de Respostas vinculada > **Extensões > Apps Script**).
3. Copie o conteúdo inteiro de [`supabase_webhook.js`](./supabase_webhook.js) e cole no editor (`Código.gs`).

### 2. Configurar as Credenciais (Propriedades do Script)
Para segurança e boas práticas (evitando deixar chaves hardcoded no código):
1. No menu lateral esquerdo do Apps Script, clique no ícone de engrenagem (**Configurações do projeto**).
2. Role até a seção **Propriedades do script** e clique em **Editar propriedades do script**.
3. Adicione as propriedades abaixo:
   * `GEMINI_API_KEY`: Sua chave de API principal do Google Gemini (obtida no Google AI Studio).
   * `GEMINI_API_KEYS` *(Opcional - Recomendado para alto volume)*: Lista de chaves Gemini separadas por vírgula (ex.: `AIzaSyChave1, AIzaSyChave2`) para balanceamento de carga Round-Robin automático, multiplicando o limite de 15 RPM do plano gratuito.
   * `SUPABASE_URL`: A URL base ou endpoint da tabela do Supabase (ex.: `https://SEU_PROJETO.supabase.co`).
   * `SUPABASE_ANON_KEY`: A chave pública anônima (`anon key`) do Supabase.
4. Salve as propriedades.

### 3. Instalar o Gatilho (Trigger)
1. No menu suspenso de funções no topo do editor, selecione a função `configurarGatilho` e clique em **Executar**.
2. Conceda as permissões de acesso da conta Google (FormApp, UrlFetchApp, SpreadsheetApp).
3. O gatilho `onFormSubmitInstalled` será criado automaticamente para escutar novos envios do formulário.

### 4. Testar a Integração
* Para testar sem submeter o formulário real: selecione `testarComRespostaFicticia` e clique em **Executar**. Verifique a guia **Registro de Execução** para conferir a resposta do Gemini e a gravação no Supabase.
* Em seguida, envie uma submissão real pelo formulário público e confira a nova linha refletida na tela de Triagem do aplicativo Desktop da ONG.

### 5. Configuração de Arquivos Anexados (Cartão de Vacinação)
Quando o formulário contém upload de arquivos, o Google Forms cria automaticamente uma pasta no Google Drive do criador do formulário (ex.: `Formulário (File responses)`).
* **Para novas submissões:** O webhook atualizado ajusta automaticamente a permissão dos arquivos para visualização com link.
* **Para arquivos já recebidos:** No Google Drive, localize a pasta de respostas de arquivos do formulário, clique com o botão direito em **Compartilhar** e configure o **Acesso geral** para **Qualquer pessoa com o link (Leitor)**. Isso permite que o aplicativo Desktop baixe e exiba as miniaturas e ampliações de imagens e PDFs dos comprovantes diretamente.

### 6. Limites, Balanceamento de Carga e Fila Anti-Pico (Conta Gratuita da ONG)
* **Escalonador com `LockService` + Round-Robin:** O webhook utiliza `LockService.getScriptLock()` (`reservarSlotGemini`) para espaçar atomicamente as chamadas ao Gemini em intervalos de `4.100 ms` por chave e alternar em *Round-Robin* entre múltiplas chaves (`GEMINI_API_KEYS`) e modelos da família Flash (`gemini-flash-latest`, `gemini-2.5-flash`, `gemini-2.0-flash`).
* **Fila Persistente Anti-Pico (100% com análise da IA):** Se dezenas ou centenas de candidatos enviarem o formulário exatamente no mesmo segundo (ex.: campanha viral nas redes sociais) e o tempo de espera ultrapassar a janela da execução imediata ou ocorrer erro `429`/`503`, a submissão é armazenada com segurança em `FILA_SUBMISSOES_IA_V1` (`PropertiesService`) e processada em segundo plano pelo gatilho automático de 1 minuto (`processarFilaSubmissoesIA`) até que **100% dos candidatos sejam gravados no Supabase com o parecer completo da IA**.
* **Modelo da IA:** Sempre utilize a linha Gemini Flash (ex: `gemini-2.5-flash` ou `gemini-1.5-flash`). Evite o modelo Gemini Pro, que restringe a apenas 50 requisições diárias no plano gratuito.
* **Cota Gemini Free Tier:** 1.500 requisições/dia (RPD) e 15 requisições/minuto (RPM) por chave. Capacidade de processamento de até **45.000 cadastros/mês** por chave com custo zero.
* **Apps Script Free Tier:** 90 minutos de execução de gatilhos por dia (~2.160 envios/dia).
* **Supabase Free Tier:** 500 MB de armazenamento (~100.000 cadastros completos armazenados na tabela `interessados`).
