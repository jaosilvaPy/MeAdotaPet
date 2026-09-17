# Riscos e Pontos de Atenção (Análise Sprints)

Durante a análise arquitetural e o planejamento *End-to-End* das Sprints, foram identificados riscos importantes que precisam ser acompanhados e mitigados pela equipe ao longo das 4 Sprints de desenvolvimento.

## 1. Quebra de Contrato de Dados (Pessoa 1 e Pessoa 3)
* **Contexto:** A comunicação principal entre o Forms público e o banco de dados depende do JSON gerado pelo Apps Script.
* **Risco:** Se o esquema de colunas no Supabase for alterado (Pessoa 1) e o JSON do Apps Script não for ajustado, ou se os tipos de dados divergirem (ex: string vs integer), a inserção falhará silenciosamente.
* **Mitigação:** 
  * Definir um "Contrato" de API estrito desde a Semana 1.
  * Implementar tratamento de erros e re-tentativas no Apps Script.

## 2. Instabilidade na API do WhatsApp (Pessoa 8)
* **Contexto:** A comunicação com os adotantes ocorrerá via WhatsApp em vez de e-mail.
* **Risco:** APIs gratuitas ou não-oficiais costumam deslogar ou exigir escaneamento frequente de QR Code. Caso haja desconexão, os adotantes deixarão de receber mensagens.
* **Mitigação:** 
  * Dedicar tempo na Sprint 4 para criar alertas (ex: aviso visual no Painel Desktop informando à ONG que o WhatsApp desconectou).

## 3. Falsos Positivos e Dependências do `.exe` (Pessoas 6 e 7)
* **Contexto:** O painel administrativo será desenvolvido em Python e distribuído como um executável (`.exe`) via PyInstaller.
* **Risco:** Executáveis locais podem ser bloqueados pelo Windows Defender das máquinas da ONG por falsos positivos. Além disso, máquinas antigas podem carecer de bibliotecas/DLLs nativas.
* **Mitigação:** 
  * Na Sprint 3, testar a execução desse `.exe` em um PC limpo (sem ambiente de desenvolvimento instalado) para validar e empacotar todas as dependências.

## 4. Segurança Local e Cache (LGPD)
* **Contexto:** Manuseio de dados sensíveis dos adotantes na máquina local da ONG.
* **Risco:** O sistema Desktop salvar *caches* indevidos ou manter relatórios locais e dados sensíveis de perfis recusados perdidos no HD da ONG.
* **Mitigação:** 
  * Auditoria do sistema na Sprint 4 para garantir que os relatórios sejam deletados do disco local após a leitura ou expurgados automaticamente.
