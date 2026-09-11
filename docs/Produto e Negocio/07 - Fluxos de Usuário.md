# Jornada e Fluxos de Usuário (User Flows)

Este documento mapeia o caminho que cada tipo de usuário faz dentro do sistema.

## 1. Fluxo do Interessado (Adotante)
1. Acessa o site da ONG e escolhe um animal disponível.
2. Preenche o formulário dinâmico com dados de contato e de perfil.
3. Aceita obrigatoriamente os termos de uso (Consentimento Expresso LGPD).
4. Anexa o PDF de Antecedentes Criminais gerado no site da Polícia Federal.
5. Submete a requisição e recebe a notificação inicial "Em Análise".
6. Aguarda o processamento do Backend:
   * **Se aprovado no *background check*:** Recebe link ou contato para agendar entrevista online com a ONG.
   * **Se reprovado:** Recebe uma mensagem neutra padrão (ex: "Perfil não compatível neste momento").

## 2. Fluxo do Gestor da ONG (Painel Dashboard)
1. Faz login e acessa o painel de gestão interno.
2. Visualiza a fila de solicitações e abre um resumo das respostas do adotante.
3. Consulta o **Indicador de Segurança** visual (semáforo verde/vermelho), sem ler os motivos da aprovação/reprovação do background check (abstração de dados sensíveis).
4. Toma a decisão manual clicando nos botões de ação final: "Aprovar para Entrevista" ou "Reprovar Perfil".
