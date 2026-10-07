# Relatório Geral de Pendências (Análise Completa)

Este documento centraliza todas as pendências de desenvolvimento, arquitetura e segurança identificadas no projeto **MeAdotaPet**.

## 1. Pendências de Desenvolvimento Direto

### 1.1 Integração Google Forms ↔ Supabase (Pessoas 1, 2 e 3)
*   **Banco de Dados:** Criar a tabela `adotantes` (ou equivalente) no Supabase contendo exatamente as colunas refletidas no formulário público.
*   **Credenciais:** Gerar e inserir as credenciais (`anon key` e URL do projeto) no script do webhook.
*   **Webhook (Apps Script):** Implementar e testar o gatilho (`Trigger`) final no Google Apps Script (`supabase_webhook.js`). Realizar testes de envio com `HTTP POST` para verificar a inserção dos dados na base do Supabase em tempo real.

### 1.2 Integração Front-end Desktop ↔ Supabase (Pessoas 6 e 7)
*   **Autenticação:** Conectar o fluxo de login no aplicativo Python (`qt_app.py`) com a SDK do Supabase.
*   **Adoções:** Implementar o *fetch* em tempo real das respostas de adoção do banco para a interface de avaliação.
*   **Animais:** Finalizar o CRUD (Create, Read, Update, Delete) do catálogo de animais, conectando-o ao Supabase.
*   **Storage:** Criar a rotina de upload de fotos do desktop diretamente para o *Supabase Storage* na tela de cadastro de um novo pet.

### 1.3 Módulo de Notificações Automáticas (Pessoa 8)
*   **Motor de Disparo:** Desenvolver o script que fará o envio ativo de mensagens via API do WhatsApp (ou e-mail) para os adotantes baseando-se na mudança de status do pedido aprovado/reprovado no painel Desktop.

---

## 2. Pendências de Qualidade, Segurança e Riscos (Arquitetura)

### 2.1 Auditoria LGPD e Cache Local
*   **Risco:** Dados sensíveis dos adotantes (principalmente os reprovados) podem permanecer em cache ou salvos indevidamente no HD da ONG.
*   **Mitigação:** Implementar rotinas de exclusão de dados e auditoria para garantir a destruição local de laudos, PDFs ou dados sensíveis após sua visualização no Desktop.

### 2.2 Garantia de Contrato de Dados (Forms vs BD)
*   **Risco:** Tipos de dados divergentes entre a resposta do Google Forms e a coluna no Supabase (ex: string enviada para coluna integer) causarão falha silenciosa no `INSERT`.
*   **Mitigação:** Documentar rigorosamente o contrato de dados. Implementar blocos `try/catch` no `supabase_webhook.js` para tratamento visível de erros.

### 2.3 Falsos Positivos do Executável (.exe)
*   **Risco:** O *Windows Defender* frequentemente bloqueia empacotamentos do *PyInstaller* como falsos positivos. Faltas de DLL também podem impedir a abertura do sistema.
*   **Mitigação:** Realizar homologação (teste prático) em uma máquina "limpa" (sem ambiente de desenvolvimento Python) para garantir a abertura correta do arquivo `.exe`.

### 2.4 Resiliência e Desconexão do WhatsApp
*   **Risco:** APIs informais do WhatsApp podem deslogar sem aviso prévio.
*   **Mitigação:** Programar um componente ou alerta visual no painel Desktop informando caso a sessão do WhatsApp tenha sido encerrada, solicitando novo escaneamento de QR Code.
