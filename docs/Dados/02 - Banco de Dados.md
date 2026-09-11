# Banco de Dados (Supabase)

A fundação de dados do sistema será no **Supabase (PostgreSQL)**, gerenciando informações dos animais, status de adoção e segurança.

## Entidades Principais
- **Perfil do Interessado**: Armazena contato e respostas do formulário dinâmico. Mantido conforme as regras da ONG, passível de exclusão sob requisição.
- **Animais para Adoção**: Tabela com os pets disponíveis e cruzamento com status dos pedidos ativos. Retenção permanente para histórico.
- **Metadados de Validação (LGPD)**: Registra status de antecedentes, código de validação da PF, data de verificação e consentimento LGPD. Armazenamento perene do status; exclusão imediata do arquivo PDF.
