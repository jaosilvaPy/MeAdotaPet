# API e Serviços Adjacentes

## 1. Processamento de Antecedentes Criminais (Background Check)
Devido à falta de API pública da Polícia Federal, o fluxo será:
- **Upload e Armazenamento Temporário**: O usuário faz upload do PDF para um bucket provisório no Supabase Storage.
- **Extração de Texto (Parsing)**: O back-end busca a expressão "NADA CONSTA" e o código autenticador.
- **Descarte Automático**: Após a extração, o PDF é destruído permanentemente ("catraca" de segurança).

## 2. Integração de Mensageria
Comunicação passiva nos seguintes momentos-chave:
- **Submissão do Formulário**: "Em Análise".
- **Aprovado pelo Backend**: Agendamento de entrevista online.
- **Recusado (Background Check)**: Mensagem neutra (ex: "Perfil não compatível com nossas diretrizes.").
- **Decisão Final**: Concretização ou recusa pós-entrevista.
