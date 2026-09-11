# Dicionário e Modelo de Dados (Supabase)

Visão estrutural inicial de como as informações serão armazenadas no banco de dados.

## Perfil do Interessado
Armazena dados gerais de contato e respostas da triagem. 
*(Nota: Esta tabela **não possui** relação com `auth.users`, pois os interessados não possuem contas no sistema).*
* `id`: UUID (Primary Key, gerado automaticamente)
* `nome`: Text
* `email`: Text
* `telefone`: Text
* `respostas_formulario`: JSONB (para formulários dinâmicos)
* `created_at`: Timestamp

## Animais para Adoção
Catálogo de pets da ONG.
* `id`: UUID (Primary Key)
* `nome`: Text
* `especie`: Text
* `status_disponibilidade`: Boolean
* `historico_pedidos`: Relação (Foreign Key para tabela de Pedidos, se houver)

## Metadados de Validação (LGPD e Segurança)
Tabela restrita e isolada para auditoria do background check.
* `id`: UUID (Primary Key)
* `perfil_id`: Relação (Foreign Key para Perfil do Interessado)
* `status_antecedentes`: Boolean ou Enum (Aprovado/Reprovado/Falha)
* `codigo_validacao_pf`: Text (Extraído do PDF para eventual auditoria legal)
* `data_verificacao`: Timestamp
* `consentimento_lgpd`: Boolean (True obrigatório)

## Usuários da ONG (Equipe/Gestores)
Tabela vinculada ao sistema de autenticação para controle de acesso (RBAC).
* `id`: UUID (Primary Key, Foreign Key para `auth.users.id`)
* `nome`: Text
* `cargo`: Text
* `role`: Text (ex: `admin`, `atendente`, `voluntario` - Usado no RLS)
* `created_at`: Timestamp
