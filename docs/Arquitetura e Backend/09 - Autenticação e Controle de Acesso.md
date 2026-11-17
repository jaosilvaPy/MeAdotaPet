# Autenticação e Controle de Acesso

## 1. Estratégia Geral

O sistema utilizará **Supabase Auth** como provedor de identidade **exclusivamente para a equipe da ONG** (funcionários, administradores e voluntários). 

Como o sistema **não possui contas para adotantes** (eles interagem apenas por um formulário público via Google Forms), a autenticação restringe-se ao aplicativo administrativo (Desktop).

|Perfil|Método|Justificativa|
|---|---|---|
|Gestor da ONG|Email e Senha|Garante segurança máxima para o aplicativo Desktop (on-premise), evitando a exposição de chaves privilegiadas (`service_role`) no código cliente.|

A arquitetura é multi-tenant: cada registro pertence a uma ONG (`ong_id` + `ong_slug`, tabela mestre `public.ongs`) e o RLS isola os dados entre instituições. Detalhes em [MULTI_TENANT_ONGS.md](../MULTI_TENANT_ONGS.md).

## 2. Abandono do Magic Link para o App Desktop

Em versões anteriores do planejamento, considerou-se o uso de *Magic Link* gerado por um backend Python. No entanto, com a decisão arquitetural (ADR-03) de transformar o backend em um aplicativo **Desktop `.exe`** distribuído nas máquinas da ONG, o uso de fluxos que dependem da `service_role key` (como a geração de tokens customizados) tornou-se inviável. 

**Princípio de Segurança Crítico:** Aplicativos client-side (como um `.exe`) nunca devem armazenar chaves de administrador, pois podem ser facilmente descompilados. O aplicativo Desktop utilizará apenas a chave pública (`anon_key`) e a comunicação se dará via login tradicional com Email e Senha.

## 3. Controle de Papéis (RBAC) e Políticas (RLS)

1. **Camada Pública (Adotante):** O script do formulário (Google Forms via Apps Script) utiliza a chave anônima apenas para **inserir (INSERT)** registros no banco. É terminantemente proibido pela política RLS listar ou ler dados.
2. **Camada Administrativa (Gestores):**
   * O funcionário abre o `.exe` e faz login.
   * O Supabase emite uma sessão (JWT) com os metadados do usuário.
   * Será mantida uma tabela `usuarios_ong` vinculada a `auth.users`, contendo o `role` (ex: `admin`, `atendente`). 
   * As políticas de RLS garantem que a conta autenticada do funcionário tenha permissão de leitura sobre as submissões e permissão para baixar e deletar o arquivo do bucket seguro do Storage.

## 4. Proteção contra Brute Force (Bloqueio de Conta)

Para garantir que senhas não sejam descobertas por ataques de força bruta, a autenticação da equipe conta com regras rígidas:
* **Limite de Tentativas:** O sistema bloqueará temporária ou definitivamente a conta do funcionário no Supabase após **5 tentativas falhas** consecutivas de login.
* **Fluxo de Recuperação e Auditoria:** O usuário não poderá desbloquear a conta de forma autônoma. A tela do aplicativo (.exe) o instruirá a entrar em contato com os responsáveis pela TI/Gestão da ONG.
* **Desbloqueio Manual:** O administrador fará uma averiguação de segurança junto ao voluntário (ex: esquecimento legítimo de senha vs. tentativa externa não autorizada) e só então fará o desbloqueio no painel de controle do Supabase, solicitando a alteração imediata da senha.

## 5. Redefinição de Senha no Primeiro Acesso e Desativação de Funcionários

* **Redefinição no Primeiro Login (`deve_redefinir_senha`):** Todo novo funcionário inicia com `deve_redefinir_senha = true`. Na primeira tentativa de login, o próprio usuário define sua senha pessoal e o campo passa para `false`.
* **Solicitação de Troca de Senha (`solicitou_redefinicao_senha`):** Caso o usuário aperte em "Trocar senha" (no menu do perfil ou na tela de login após o primeiro acesso), exibe-se uma tela de confirmação. Ao confirmar, `solicitou_redefinicao_senha` passa para `true`, destacando o pedido para o Administrador na tela de Administração.
* **Autorização pelo Administrador:** Na tela de Administração, o aviso e o botão para autorizar a redefinição aparecem somente quando o usuário solicita a troca de senha (`solicitou_redefinicao_senha = true`). Ao autorizar, `deve_redefinir_senha` passa para `true`; o administrador não define a senha pelo usuário, e o próprio funcionário a redefinirá no próximo login (quando ambos os campos voltam a `false` e o botão desaparece).
* **Desativação sem Exclusão (`ativo`):** O administrador pode desativar ou reativar funcionários (`ativo = false/true`) preservando o registro histórico em `usuarios_ong` e filtrando por Ativos e Desativados.

