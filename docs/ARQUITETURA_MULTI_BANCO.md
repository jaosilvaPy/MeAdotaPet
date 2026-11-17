# Arquitetura Multi-Database (um banco Supabase por ONG)

Cada ONG tem o **próprio projeto Supabase**: banco, Auth, Storage e Edge Functions separados. O app Desktop e o formulário público usam o **mesmo código-fonte**. A ONG escolhida define com qual banco eles conversam.

| ONG | Slug | Projeto Supabase | URL |
|---|---|---|---|
| ABRACE | `abrace` | `vvjposuzyezgvpaklnyb` (MeAdotaPets_ABRACE) | lida do `.env` (`SUPABASE_URL`) |
| Bola de Pelo Fortaleza | `bola-de-pelo` | `wtadzslcgppoyitwqmcz` (MeAdotaPets_BOLADEPELOFORTALEZA) | `https://wtadzslcgppoyitwqmcz.supabase.co` |

Os dados de uma ONG nunca passam pelo banco da outra. Isso vale para adotantes (LGPD), equipe, animais e fotos.

> O schema de todos os bancos é **idêntico**, inclusive as colunas `ong_id`/`ong_slug` da [arquitetura multi-tenant](MULTI_TENANT_ONGS.md). No banco da Bola de Pelo, a tabela `public.ongs` tem uma única linha. Assim as mesmas Edge Functions, o mesmo app e o mesmo webhook funcionam em qualquer banco sem adaptação.

## Como funciona a comunicação com os dois bancos

### App Desktop

1. **Configuração:** [`desktop/config/ongs_config.json`](../desktop/config/ongs_config.json) lista as ONGs. Cada entrada tem `slug`, `nome`, `marca`, `project_ref`, `supabase_url` e `supabase_anon_key`.
   - Valores no formato `${VARIAVEL}` são lidos do `.env`. A ABRACE continua usando `SUPABASE_URL` e `SUPABASE_ANON_KEY`, exatamente como antes.
   - Use **somente a chave pública** (`anon` ou `sb_publishable_...`). Ela foi feita para ir no app cliente, e quem protege os dados é o RLS. Se alguém colocar uma `service_role` ou `sb_secret_`, o app recusa a entrada.
   - Ordem de busca do arquivo: variável `MEADOTAPET_ONGS_CONFIG` → `config/ongs_config.json` ao lado do `.exe` → `desktop/config/` → cópia empacotada no `.exe`.
2. **Clientes:** [`services/supabase_client.py`](../desktop/services/supabase_client.py) cria um cliente Supabase por ONG ao iniciar. O objeto `supabase` exportado é um **proxy**: cada `supabase.table(...)`, `.auth`, `.functions` e `.storage` vai para o cliente da **ONG ativa**. Por isso nenhum serviço (`animais_service`, `interessados_service`, `funcionarios_service`, `usuario_service`) precisou mudar.
3. **Login:** a tela de login tem o seletor **"Selecione a ONG"** (ABRACE | Bola de Pelo Fortaleza). Ao trocar, `selecionar_ong(slug)` ativa o banco correspondente. A marca do login, da barra lateral, do cabeçalho e do título da janela passa a mostrar a ONG ativa. A seleção é aplicada de novo antes de cada login e de cada redefinição de senha.
4. **Sessões separadas:** cada banco tem o próprio Auth. Uma conta da Bola de Pelo não existe no banco da ABRACE, e o contrário também vale.

### Formulário público (Google Forms + Apps Script)

O Google Forms não repassa parâmetros da URL para o gatilho de envio. Por isso o roteamento funciona assim:

1. O link divulgado é o do **Web App** do Apps Script: `<URL do Web App>/exec?ong=bola-de-pelo`, ou `?ong=abrace`.
2. O `doGet` valida o parâmetro e redireciona para o formulário com a pergunta **"ONG de destino"** já preenchida. Sem parâmetro, ou com um valor desconhecido, ele usa `abrace`.
3. No envio, `obterDestinoOng()` lê essa resposta e escolhe a URL e a chave pública do banco certo. As submissões da Bola de Pelo vão **exclusivamente** para `wtadzslcgppoyitwqmcz`.
4. A ONG faz parte das respostas, então a fila anti-pico da IA preserva o destino mesmo quando o envio é processado minutos depois.

Configuração no Apps Script: veja [`forms_integration/README.md`](../forms_integration/README.md#multi-database-roteamento-por-ong).

> **LGPD:** com um único Google Form servindo duas ONGs, as respostas, a planilha de backup e os arquivos enviados ficam todos na conta Google de quem é dono do formulário. Para isolamento total, o recomendado é cada ONG ter **o próprio formulário e Apps Script**, com o mesmo código e a propriedade `ONG_SLUG` da ONG. O roteamento por `?ong=` serve para quando as ONGs aceitam compartilhar o formulário.

## Banco da Bola de Pelo Fortaleza (provisionado em 17/11/2026)

- **Schema:** [`supabase/setup_nova_ong.sql`](../supabase/setup_nova_ong.sql) aplicado. São 5 tabelas, o trigger de protocolo, o trigger de sincronização de ONG, 14 políticas RLS sem recursão e o bucket `animais`. O banco nasceu sem dados de exemplo.
- **Edge Functions:** `cadastrar-usuario` e `admin-funcionarios` implantadas. A `admin-funcionarios` é obrigatória, porque o login usa essa função para o bloqueio por tentativas e para a redefinição de senha.

### Usuário administrador inicial

| Campo | Valor |
|---|---|
| E-mail | `usuario.teste.bolapelo@exemplo.com` (confirmado) |
| UUID (`auth.users` = `usuarios_ong`) | `07d8b698-9621-4c99-91a5-d397f2d5aca2` |
| Nome | `Administrador Bola de Pelo` |
| Papel | `admin` (`ativo = true`) |
| Senha | provisória, combinada com a equipe fora do repositório |
| `deve_redefinir_senha` | `true`: no primeiro login o app pede uma senha nova |

> ⚠️ É uma **conta de teste com senha fraca**. Antes de cadastrar dados reais, troque o e-mail para o do responsável na ONG (app → "Meu perfil") e defina uma senha forte no primeiro acesso.

## Como adicionar uma nova ONG

1. **Crie o projeto** no Supabase (ex.: `MeAdotaPets_<NOME>`) e anote o `project_ref` e a chave **publishable**.
2. **Crie o schema:** no `supabase/setup_nova_ong.sql`, edite o bloco **PASSO 0** com o nome e o slug da ONG e rode o arquivo inteiro no SQL Editor do projeto novo. Se preferir o CLI:
   ```bash
   npx supabase db query --remote=<project_ref> -f supabase/setup_nova_ong.sql
   ```
   O script pode ser rodado mais de uma vez.
3. **Faça o deploy das Edge Functions** (as duas são necessárias):
   ```bash
   npx supabase functions deploy cadastrar-usuario admin-funcionarios --remote=<project_ref> --use-api
   ```
4. **Crie o primeiro admin:** no painel (Authentication → Add user, com "Auto Confirm"), ou com `auth.admin.createUser` usando a service role **fora do repositório**. Depois:
   ```sql
   INSERT INTO public.usuarios_ong (id, nome, role, ativo)
   VALUES ('<uuid do auth.users>', 'Administrador <ONG>', 'admin', true);
   ```
   O `ong_id` é preenchido automaticamente, porque o banco tem uma única ONG.
5. **Registre a ONG no app:** adicione uma entrada em `desktop/config/ongs_config.json`, só com a chave pública, e gere o `.exe` de novo.
6. **Formulário:** adicione a ONG em `ONGS_SUPABASE_PADRAO` no `supabase_webhook.js`, ou na propriedade de script `ONGS_SUPABASE`, e divulgue o link `.../exec?ong=<slug>`. Outra opção é publicar um formulário próprio com `ONG_SLUG=<slug>`.

## Pendências

- **Logo:** a logo da tela de login e da barra lateral ainda é a da Abrace (`abrace-ong.png`). Um campo `logo` por ONG no `ongs_config.json` pode resolver isso quando a equipe definir a identidade visual.
- **Migrations futuras** precisam ser aplicadas em **todos** os bancos de ONG, e o `setup_nova_ong.sql` precisa ser atualizado junto.
- **`.venv` local:** o `requirements.txt` exige `supabase==2.32.0`. Versões antigas (ex.: 2.7.4) recusam chaves `sb_publishable_` e fazem o app cair em modo de teste.
