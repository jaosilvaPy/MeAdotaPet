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
3. Adicione as três propriedades:
   * `GEMINI_API_KEY`: Sua chave de API do Google Gemini (obtida no Google AI Studio).
   * `SUPABASE_URL`: A URL da tabela do Supabase (ex.: `https://SEU_PROJETO.supabase.co/rest/v1/interessados`).
   * `SUPABASE_ANON_KEY`: A chave pública anônima (`anon key`) do Supabase.
4. Salve as propriedades.

### 3. Instalar o Gatilho (Trigger)
1. No menu suspenso de funções no topo do editor, selecione a função `configurarGatilho` e clique em **Executar**.
2. Conceda as permissões de acesso da conta Google (FormApp, UrlFetchApp, SpreadsheetApp).
3. O gatilho `onFormSubmitInstalled` será criado automaticamente para escutar novos envios do formulário.

### 4. Testar a Integração
* Para testar sem submeter o formulário real: selecione `testarComRespostaFicticia` e clique em **Executar**. Verifique a guia **Registro de Execução** para conferir a resposta do Gemini e a gravação no Supabase.
* Em seguida, envie uma submissão real pelo formulário público e confira a nova linha refletida na tela de Triagem do aplicativo Desktop da ONG.
