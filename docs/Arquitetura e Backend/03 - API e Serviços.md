# API e Serviços Adjacentes

## 2. Integração de Mensageria
Comunicação passiva nos seguintes momentos-chave:
- **Submissão do Formulário**: "Em Análise".
- **Aprovado pelo Backend**: Agendamento de entrevista online.
- **Recusado (Background Check)**: Mensagem neutra (ex: "Perfil não compatível com nossas diretrizes.").
- **Decisão Final**: Concretização ou recusa pós-entrevista.

## 3. Ingestão de Dados via Google Forms (Webhook/Apps Script)
A coleta dos dados do público ocorre no Google Forms. Para transportá-los para o nosso banco em tempo real:
- **Disparo**: Um gatilho `onSubmit` roda um código em Google Apps Script anexado à planilha de respostas.
- **Processamento**: O script formata os dados capturados e efetua uma requisição HTTP POST (Webhook).
- **Destino**: A API REST nativa do Supabase recebe o POST, validando as chaves de acesso, inserindo o registro nas tabelas e disparando atualizações para o Painel Desktop da Equipe.

## 4. Capacidade e Limites Operacionais (Cota Gratuita / Free Tier)
Dimensionamento da arquitetura de custo zero considerando a conta Google da ONG (@gmail.com gratuito) e as camadas da integração:

### 4.1. Estimativa de Consumo por Submissão
* **Tokens de Entrada:** ~850 a 1.050 tokens (Prompt do sistema + ~25 perguntas do formulário simplificado).
* **Tokens de Saída:** ~150 a 250 tokens (Parecer JSON estruturado com score, nível de risco e análises).
* **Consumo Total:** ~1.100 a 1.300 tokens por avaliação.

### 4.2. Cotas e Gargalos por Camada
* **Google Gemini API (Modelos Flash - Free Tier):**
  * **1.500 requisições/dia** (RPD) e 15 requisições/minuto (RPM).
  * **Capacidade Mensal:** **Até 45.000 análises/mês** (ou 15.000/mês no cenário conservador de 500 RPD).
  * *Observação arquitetural:* A escolha da linha Flash evita as restrições severas do modelo Pro (que limita a apenas 50 requisições/dia no plano gratuito).
* **Google Apps Script (Conta Google gratuita):**
  * **Tempo de Gatilhos:** Limite de 90 min/dia (~2.160 execuções/dia ou ~64.800/mês a 2,5s por envio).
  * **Chamadas de Rede (`UrlFetchApp`):** 20.000 chamadas/dia (10.000 envios/dia).
* **Banco de Dados Supabase (Free Tier - 500 MB):**
  * Cada registro na tabela `interessados` ocupa cerca de 4,5 KB (contatos + JSONB das respostas + JSONB da IA).
  * Capacidade de armazenamento acumulado de cerca de **100.000 cadastros**.

### 4.3. Comparativo com a Demanda Real da ONG
* **Demanda esperada da ONG:** 50 a 500 formulários/mês.
* **Capacidade disponível:** Cobre com folga de mais de 90x o volume mensal sem qualquer cobrança financeira para a instituição.
