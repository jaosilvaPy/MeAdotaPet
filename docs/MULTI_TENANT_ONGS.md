# Arquitetura Multi-Tenant (Multi-ONG)

O MeAdotaPet atende várias ONGs no **mesmo** projeto Supabase. Cada ONG só enxerga os próprios dados. Quem garante isso é o banco (Row-Level Security), não o app.

> ## ⚠️ AVISO IMPORTANTE PARA A EQUIPE: contas provisórias
>
> Foram criadas **3 ONGs provisórias** e **1 conta de administrador provisória para cada uma**. Os dados abaixo são **temporários** e conhecidos por toda a equipe. **Não use essas contas em produção** do jeito que estão.
>
> | ONG (`public.ongs`) | Slug | E-mail do admin | Senha provisória |
> |---|---|---|---|
> | ONG Parceira 02 (Provisória) | `ong-02` | `admin.ong02@meadotapet.local` | `<SENHA_PROVISORIA_DEFINIDA_NO_PAINEL>` |
> | ONG Parceira 03 (Provisória) | `ong-03` | `admin.ong03@meadotapet.local` | `<SENHA_PROVISORIA_DEFINIDA_NO_PAINEL>` |
> | ONG Parceira 04 (Provisória) | `ong-04` | `admin.ong04@meadotapet.local` | `<SENHA_PROVISORIA_DEFINIDA_NO_PAINEL>` |
>
> **Antes do uso oficial, cada ONG parceira deve:**
> 1. **Atualizar o nome e o slug** da ONG na tabela `public.ongs` (SQL Editor ou Table Editor do Supabase). O novo slug é propagado automaticamente para todas as tabelas.
>    ```sql
>    UPDATE public.ongs SET nome = 'Nome Real da ONG', slug = 'nome-real' WHERE slug = 'ong-02';
>    ```
>    O slug aceita apenas letras minúsculas, números e hífens (ex.: `amigos-de-patas`).
> 2. **Trocar o e-mail do administrador** (Supabase → Authentication → Users, ou pelo app em "Meu perfil").
> 3. **Trocar a senha.** As contas já estão com `deve_redefinir_senha = true`, então o app pede uma senha nova no primeiro login.
>
> Os domínios `@meadotapet.local` não recebem e-mail. Por isso a recuperação de senha por e-mail não funciona até o passo 2.

## Como funciona a separação

### Tabela mestre `public.ongs`

| Coluna | Tipo | Observação |
|---|---|---|
| `id` | `uuid` PK | `gen_random_uuid()` |
| `nome` | `text` | Nome de exibição |
| `slug` | `text` único | Identificador legível (`abrace`, `ong-02`...) |
| `ativo` | `boolean` | ONG inativa = funcionários dela perdem o acesso |
| `created_at` | `timestamptz` | |

### Colunas discriminadoras

As tabelas `usuarios_ong`, `animais`, `interessados` e `lgpd_metadados` ganharam:

- **`ong_id`** (`uuid`, `NOT NULL`, FK → `ongs.id`, `ON DELETE RESTRICT`): a **fonte da verdade**. É a coluna que o RLS usa.
- **`ong_slug`** (`text`, `NOT NULL`): uma cópia legível, útil para filtros, relatórios e depuração. **Nunca é confiada para segurança.** O trigger sempre a recalcula a partir de `ong_id`.

As duas colunas têm índice. Todos os dados que já existiam (incluindo as contas iniciais da equipe) foram migrados para a ONG `abrace`.

### Trigger `public.sync_ong_slug()`

Roda `BEFORE INSERT OR UPDATE` nas 4 tabelas. Quando `ong_id` não é informado em um INSERT, ele resolve a ONG nesta ordem:

1. **`lgpd_metadados`**: herda sempre a ONG do `interessado_id` vinculado. Assim um consentimento nunca fica em ONG diferente da do adotante.
2. **Funcionário logado** (cadastro manual pelo app Desktop): usa `public.meu_ong_id()`.
3. **Payload com `ong_slug`** (ex.: formulário público de uma ONG): busca o `id` em `public.ongs`. Slug inexistente ou de ONG inativa gera erro.
4. **Transitório (legado):** um envio **anônimo** em `interessados` sem nenhuma ONG cai em `abrace`. Isso existe só porque o Apps Script da Abrace já publicado no Google ainda não manda `ong_slug`. **Remova este passo da função assim que o Apps Script atualizado estiver no ar.**

Depois disso, `ong_slug` é sempre sobrescrito com o slug de `ong_id`. Se mesmo assim não houver ONG, o INSERT falha com mensagem clara.

O trigger `trg_propagar_slug_ong` (em `public.ongs`) atualiza `ong_slug` em todas as tabelas quando o slug de uma ONG muda.

### Funções auxiliares (`SECURITY DEFINER`, `search_path = public`)

| Função | Retorno |
|---|---|
| `public.meu_ong_id()` | `ong_id` do usuário logado. Retorna `NULL` se não houver login, se o usuário estiver inativo ou se a ONG estiver inativa |
| `public.eh_admin()` | `true` se o usuário logado for `admin` **e** estiver `ativo` |
| `public.ong_valida(uuid)` | `true` se a ONG existir e estiver ativa (usada nas políticas anônimas) |

Como são `SECURITY DEFINER`, elas leem `usuarios_ong` sem passar pelo RLS. Isso evita a recursão infinita (`42P17`) já corrigida antes.

### Políticas RLS

| Tabela | `anon` (formulário público) | `authenticated` (equipe) |
|---|---|---|
| `ongs` | sem acesso | `SELECT` só da própria ONG |
| `usuarios_ong` | sem acesso | `SELECT` do próprio perfil. Admin: `SELECT/INSERT/UPDATE/DELETE` da equipe da **própria** ONG (não pode excluir a si mesmo) |
| `animais` | sem acesso | `ALL` onde `ong_id = meu_ong_id()` |
| `interessados` | só `INSERT`, com `ong_valida(ong_id)` | `SELECT/INSERT/UPDATE/DELETE` onde `ong_id = meu_ong_id()` |
| `lgpd_metadados` | só `INSERT`, com consentimento `true` e ONG válida | `SELECT/INSERT` onde `ong_id = meu_ong_id()` (sem UPDATE/DELETE: é trilha de auditoria) |

A migração **remove todas as políticas antigas** dessas tabelas antes de criar as novas. Isso inclui as criadas à mão pelo painel. Nenhuma regra `USING (true)` sobrevive.

O `service_role` (Edge Functions) ignora o RLS. Por isso as Edge Functions filtram por ONG no próprio código (ver abaixo).

## Backend

- **`cadastrar-usuario`**: lê `ong_id`/`ong_slug` do admin autenticado e grava esses valores no novo `usuarios_ong`. Qualquer `ong_id` enviado no corpo da requisição é ignorado. Se o perfil não puder ser gravado, a conta do Auth é desfeita.
- **`admin-funcionarios`**: `list`, `create`, `update`, `authorize_reset`, `set_active` e `delete` ficam restritas à ONG do admin que faz a chamada. Um membro de outra ONG responde "Funcionário não encontrado". A regra "manter ao menos um administrador" passa a valer **por ONG**.
- **App Desktop (`desktop/services/`)**: nenhuma query precisou mudar. O app usa a `anon key` com a sessão do funcionário, então o RLS filtra `animais`, `interessados` e `lgpd_metadados` sozinho. Nos INSERTs o trigger preenche `ong_id` pela ONG do usuário logado.
- **Formulário (`forms_integration/supabase_webhook.js`)**: envia `ong_slug`, lido da propriedade de script `ONG_SLUG` (padrão `abrace`). Cada ONG nova precisa do próprio formulário e Apps Script com o seu `ONG_SLUG`.

## Como adicionar uma nova ONG

1. `INSERT INTO public.ongs (nome, slug) VALUES ('Nome da ONG', 'slug-da-ong');`
2. Crie o primeiro admin com o service role. O `ong_id` deve vir da etapa 1:
   - `auth.admin.createUser({ email, password, email_confirm: true })`
   - `insert` em `usuarios_ong` com `role = 'admin'`, `deve_redefinir_senha = true` e o `ong_id`.
3. A partir daí, o admin cadastra a própria equipe pelo app (Edge Functions acima).
4. Se a ONG for receber adotantes, publique um Apps Script com `ONG_SLUG = slug-da-ong`.

## Validação (17/11/2026, banco de produção)

Os testes usaram registros marcados `TESTE-ISOLAMENTO`, apagados depois:

- **`admin.ong02`, via REST e via `desktop/services`:**
  - `SELECT` nas 5 tabelas retorna só linhas `ong-02`.
  - O animal da Abrace não aparece nem pelo `id`.
  - `INSERT` com `ong_id` da Abrace → `403 / 42501`.
  - `UPDATE` e `DELETE` em registros da Abrace afetam 0 linhas.
  - Não consegue desativar administradores da Abrace.
- **Edge Functions como `admin.ong02`:**
  - `admin-funcionarios list` retorna só a equipe da ong-02.
  - `set_active` e `delete` em usuário da Abrace → `404`.
  - `cadastrar-usuario` com `ong_id` da Abrace no corpo cria o usuário na `ong-02`.
- **`anon`:**
  - Insere `interessados` com `ong_slug`.
  - O envio legado sem ONG cai em `abrace`.
  - Slug inexistente é rejeitado.
  - Não lê nenhuma tabela.
- **Controle positivo:** com a sessão dos administradores da Abrace (JWT simulado), `meu_ong_id() = abrace`. Eles veem os registros da Abrace e nenhum da ong-02.

## Pendências conhecidas

- **Remover o fallback transitório** (passo 4 do trigger) depois que o Apps Script da Abrace com `ONG_SLUG` estiver publicado no Google.
- **Storage `animais`**: o bucket de fotos ainda é compartilhado. Qualquer funcionário autenticado pode gravar ou apagar arquivos de qualquer ONG. O próximo passo é separar por prefixo (`<ong_slug>/arquivo.jpg`) com políticas em `storage.objects`.
- **Telas (PySide6/Next.js)**: nenhuma tela foi alterada. Exibir o nome da ONG logada, por exemplo, fica para quando a equipe alinhar o frontend.
