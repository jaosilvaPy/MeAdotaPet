# Banco de Dados (Supabase)

A fundação de dados do sistema será no **Supabase (PostgreSQL)**, gerenciando informações dos animais, status de adoção e segurança.

## Entidades Principais
- **Perfil do Interessado**: Armazena contato e respostas do formulário dinâmico. Mantido conforme as regras da ONG, passível de exclusão sob requisição.
- **Animais para Adoção**: Tabela com os pets da ONG, visível apenas no painel interno para controle e cruzamento com status dos pedidos ativos. Retenção permanente para histórico.
- **Metadados de Validação (LGPD)**: Registra data de verificação e consentimento LGPD.
