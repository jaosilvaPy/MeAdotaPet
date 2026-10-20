# Relatório Geral de Pendências (Análise Completa)

Este documento centraliza todas as pendências de desenvolvimento, arquitetura e segurança identificadas no projeto **MeAdotaPet**.

## 1. Pendências de Desenvolvimento Direto

### 1.1 Integração Google Forms ↔ Supabase (Pessoas 1, 2 e 3)
*   **Banco de Dados:** Criar a tabela `adotantes` (ou equivalente) no Supabase contendo exatamente as colunas refletidas no formulário público.
*   **Credenciais:** Gerar e inserir as credenciais (`anon key` e URL do projeto) no script do webhook.
*   **Webhook (Apps Script):** Implementar e testar o gatilho (`Trigger`) final no Google Apps Script (`supabase_webhook.js`). Realizar testes de envio com `HTTP POST` para verificar a inserção dos dados na base do Supabase em tempo real.

### 1.2 Integração Front-end Desktop ↔ Supabase (Pessoas 6 e 7) [CONCLUÍDO]
*   [x] **Autenticação e RBAC:** Conexão do fluxo de login no aplicativo Desktop com o Supabase Auth, validação do perfil na tabela `usuarios_ong` e restrição estrita de visualização da tela administrativa e lista de funcionários apenas para quem possui o atributo `role = 'admin'`.
*   [x] **Adoções:** Implementação do *fetch* das respostas de adoção e triagem diretamente do Supabase (`interessados_service.py`), exibindo os scores e pareceres gerados pela IA.
*   [x] **Animais:** CRUD completo do catálogo de animais integrado ao Supabase via `animais_service.py`.
*   [x] **Storage:** Rotina de upload de fotos do desktop diretamente para o bucket público `animais` do *Supabase Storage*.

### 1.3 Módulo de Notificações Automáticas (Pessoa 8)
*   **Motor de Disparo:** Desenvolver o script que fará o envio ativo de mensagens via API do WhatsApp (ou e-mail) para os adotantes baseando-se na mudança de status do pedido aprovado/reprovado no painel Desktop.

### 1.4 Infraestrutura e Banco de Dados Supabase (Homologação e Produção)
*   **Aplicação de Migrations no SQL Editor:** Executar no painel remoto do Supabase as migrations necessárias:
    *   `20261009000000_create_dicionario_de_dados_schema.sql` (schema principal: tabelas `interessados`, `animais`, `lgpd_metadados`, `usuarios_ong`, RLS, sequências e bucket `animais`).
    *   `20261015000000_add_status_and_password_reset_to_usuarios_ong.sql` (colunas `ativo`, `deve_redefinir_senha`, `solicitou_redefinicao_senha` na tabela `usuarios_ong`).
*   **Gatilho de Sincronização Automática (`auth.users` ↔ `usuarios_ong`):** Criar a função e trigger `handle_new_auth_user()` no PostgreSQL para evitar contas no Auth sem perfil vinculado em `usuarios_ong`.
*   **Deploy da Edge Function `admin-funcionarios`:** Publicar a função serverless (`supabase functions deploy admin-funcionarios`) com a configuração `verify_jwt = false` (`supabase/config.toml`) e secrets configurados (`SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`) para viabilizar as chamadas pré-login (redefinição de senha) e administrativas.
*   **Configuração do Primeiro Administrador:** Criar o usuário gestor inicial no Supabase com `role = 'admin'` em `usuarios_ong` para permitir a gestão dos demais membros e liberação de acessos no Desktop.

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
