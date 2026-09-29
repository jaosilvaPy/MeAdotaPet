# Dicionário e Modelo de Dados (Supabase)

Visão estrutural inicial de como as informações serão armazenadas no banco de dados.

## Perfil do Interessado
Armazena dados gerais de contato e respostas da triagem. 
*(Nota: Esta tabela **não possui** relação com `auth.users`, pois os interessados não possuem contas no sistema).*
* `id`: UUID (Primary Key, gerado automaticamente)
* `nome`: Text
* `email`: Text
* `data_nascimento`: date
* `telefone`: Text
* `bairro` : Text
* `respostas_formulario`: JSONB (para formulários dinâmicos)
* `created_at`: Timestamp

## Animais para Adoção
Controle interno de pets da ONG, visível apenas no dashboard dos funcionários.
* `id`: UUID (Primary Key), not null
* `nome`: Text, not null
* `especie`: Text, not null
* `status_disponibilidade`: Boolean, not null
* `castrado`: Boolean, , not null
* `historico_vacinas`: JSONB (Ex: `[{ "vacina": "V10", "data": "2023-01-01" }]`), not null
* `historico_pedidos`: Relação (Foreign Key para tabela de Pedidos, se houver)
* `data_entrada`: date (a data que entrou na ONG/ esperando por uma pessoa interessada), not null
* `foto_url`: Text, not null  (no front é recomendado uma foto da logo da ONG em caso de cadastro de emergencia para nao travar o cadastro.)
* `tutor_temporario_nome`: Text (Nome do responsável pelo lar temporário onde o pet se encontra)
* `tutor_temporario_telefone`: Text (Telefone/WhatsApp do tutor temporário)
## Metadados de Validação (LGPD e Segurança)
Tabela restrita e isolada para auditoria do background check.
* `id`: UUID (Primary Key)
* `perfil_id`: Relação (Foreign Key para Perfil do Interessado)
* `data_verificacao`: Timestamp
* `consentimento_lgpd`: Boolean (True obrigatório)

## Usuários da ONG (Equipe/Gestores)
Tabela vinculada ao sistema de autenticação para controle de acesso (RBAC).
* `id`: UUID (Primary Key, Foreign Key para `auth.users.id`)
* `nome`: Text
* `cargo`: Text
* `role`: Text (ex: `admin`, `atendente`, `voluntario` - Usado no RLS)
* `created_at`: Timestamp
