# Cronograma de Sprints

Este documento detalha o planejamento do desenvolvimento de ponta a ponta (End-to-End), onde o ciclo de vida do software é distribuído ao longo das Sprints. O objetivo é garantir que **toda a equipe (Pessoas 1 a 8) permaneça ativa em todas as Sprints**, avançando pelas fases de Desenvolvimento, Integração, Correção de Bugs e Testes progressivamente.

## 🏃 Sprint 1: Desenvolvimento Core (Semana 1)
**Foco:** Construção bruta do código e estruturação das bases de cada módulo de forma isolada.

* **Pessoa 1 (DBA / Backend):** Modelagem das tabelas no Supabase, criação das colunas baseadas no dicionário de dados.
* **Pessoa 2 (Interface Pública):** Desenvolvimento da interface estrutural do Google Forms (texto base e perguntas em rascunho).
* **Pessoa 3 (Webhook):** Desenvolvimento do código inicial JavaScript no Apps Script (estruturação do modelo JSON sem conexão).
* **Pessoa 4 (Front-end A):** Codificação visual bruta (Tkinter/PyQt) da tela de Login e do esqueleto da área de Adoções.
* **Pessoa 5 (Front-end B):** Codificação visual bruta do catálogo de animais e do formulário nativo de cadastro do Desktop.
* **Pessoa 6 (Back-end A):** Desenvolvimento da lógica Python (classes e funções base) com simulação local de dados (*mock*).
* **Pessoa 7 (Back-end B):** Desenvolvimento das funções Python CRUD locais (como organizar leitura e escrita em memória/mock).
* **Pessoa 8 (Notificações):** Desenvolvimento do módulo Python isolado de conexão com a API do WhatsApp (ex: autenticação no provedor).

## 🏃 Sprint 2: Desenvolvimento Complementar (Semana 2)
**Foco:** Finalização das funcionalidades e preparação para a união dos módulos.

* **Pessoa 1 (DBA / Backend):** Programação das restrições de segurança RLS (Row Level Security) no banco.
* **Pessoa 2 (Interface Pública):** Inserção dos termos definitivos da LGPD, restrições e lógicas de salto/recusa no Forms.
* **Pessoa 3 (Webhook):** Refinamento do Apps Script para capturar com exatidão o evento `onSubmit` e empacotar dados.
* **Pessoa 4 (Front-end A):** Finalização da navegação de janelas e experiência de usuário (UX) do Módulo A.
* **Pessoa 5 (Front-end B):** Finalização da experiência de usuário (UX) e do modal de seleção de arquivos (foto) do Módulo B.
* **Pessoa 6 (Back-end A):** Implementação completa do SDK do Supabase no código Python (lógica de Auth e Fetch).
* **Pessoa 7 (Back-end B):** Implementação do código de upload direcionado ao *Storage* SDK do Supabase.
* **Pessoa 8 (Notificações):** Codificação das lógicas de templates textuais dinâmicos (injetando o nome do adotante, pet, etc).

## 🏃 Sprint 3: Integração de Sistemas e Correção de Bugs (Semana 3)
**Foco:** Juntar as peças construídas. Fazer os sistemas conversarem, caçar falhas de comunicação e corrigir *bugs* decorrentes.

* **Pessoa 1 (DBA / Backend):** Correção de tipos de dados inconsistentes gerados pela integração. Criação de *Triggers* SQL (ex: salvar timestamp exato) para cobrir falhas de sincronismo.
* **Pessoa 2 (Interface Pública):** Alinhamento prático de colunas. Identificar *bugs* onde as respostas do Forms não batem com os tipos do banco.
* **Pessoa 3 (Webhook):** Ligar efetivamente o Apps Script ao Supabase. Corrigir *bugs* de requisição (erros HTTP POST, JSON malformado).
* **Pessoa 4 & 6 (Módulo A):** Integrar o Front (Pessoa 4) com o Back (Pessoa 6). Corrigir travamentos quando o botão "Aprovar" é clicado e o banco demora a responder.
* **Pessoa 5 & 7 (Módulo B):** Integrar o Front (Pessoa 5) com o Back (Pessoa 7). Corrigir *bugs* de caminhos de arquivos nulos ou problemas no upload da imagem do animal.
* **Pessoa 8 (Notificações):** Integrar o envio do WhatsApp aos gatilhos do Back-end. Corrigir *bugs* de quebra de formatação de mensagens (emojis/linhas).

## 🏃 Sprint 4: Testes Unitários e Testes de Integração End-to-End (Semana 4)
**Foco:** Estabilização total, garantia de qualidade (QA) e simulação do ciclo de vida completo pelo usuário final.

* **Pessoa 1 (DBA / Backend):** Testes de invasão nas políticas RLS simulando usuários anônimos tentando acessar dados sensíveis.
* **Pessoa 2 (Interface Pública):** Testes de Aceitação (UAT) diretos com os voluntários da ONG operando o sistema do início ao fim.
* **Pessoa 3 (Webhook):** Testes de *stress* no script do Forms enviando dezenas de respostas simultâneas para validar gargalos.
* **Pessoa 4 & 5 (UX Front):** Testes exaustivos nas interfaces. Clicar em fluxos imprevistos para garantir que alertas e modais tratem os erros em vez de o aplicativo fechar.
* **Pessoa 6 & 7 (Back Python):** Criação de testes unitários formais no código (ex: usando `pytest`). Teste real do empacotamento do arquivo `.exe` simulando a instalação em máquinas limpas da ONG.
* **Pessoa 8 (Notificações):** Conduzir o Teste *End-to-End* final. Preencher o forms público, aprovar o cadastro pelo app Desktop, e validar a recepção perfeitamente íntegra da mensagem no WhatsApp do celular de teste.
