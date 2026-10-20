# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

- **Equipe Interna da ONG Abrace (Administradores, Atendentes e Voluntários):** Usuários primários do painel Desktop (`MeAdotaPet`). Atuam em computadores físicos da sede ou em notebooks autorizados para analisar formulários de adoção recebidos, verificar o parecer de risco gerado por IA, conduzir entrevistas, gerenciar o catálogo de animais acolhidos/lares temporários e administrar o acesso da equipe. Possuem diferentes níveis de familiaridade técnica, exigindo fluxos diretos, legíveis e sem ambiguidade.
- **Adotantes / Interessados (Público Externo):** Não possuem conta nem login no sistema. Interagem exclusivamente via formulário público (Google Forms) com consentimento expresso da LGPD e recebem comunicações padronizadas da equipe (ex.: agendamento de entrevista via WhatsApp/e-mail ou resposta neutra em caso de recusa).

## Product Purpose

O **MeAdotaPet (Abrace Gestão)** existe para descomplicar e estruturar o processo de triagem de adoção de animais da ONG Abrace sem abrir mão do rigor na análise de perfil (*background check*) e da conformidade estrita com a LGPD. O sucesso do produto significa reduzir o tempo e a carga cognitiva dos voluntários na avaliação de candidatos, destacar riscos reais antes da entrevista e manter o histórico de animais, adotantes e equipe organizado a **custo zero de infraestrutura**.

## Positioning

Diferente de plataformas genéricas de adoção abertas na web (que expõem rotas administrativas, exigem servidores pagos ou obrigam o adotante a criar conta), o MeAdotaPet separa fisicamente a coleta pública (Google Forms gratuito e familiar ao público) da operação interna (aplicativo Desktop `.exe` em Python/PySide6 rodando localmente nas máquinas da ONG), combinando triagem assistida por IA (`nivel_risco_ia_score` e parecer estruturado), indicadores visuais de segurança (semáforo/score) e proteção rigorosa de dados sensíveis sob a LGPD.

## Operating Context

- **Aplicativo Desktop (`desktop/qt_app.py`):** Interface gráfica nativa em Python (`PySide6`), distribuída como executável Windows (`.exe`) para a equipe da ONG.
- **Coleta Pública:** Formulário da ONG Abrace no Google Forms integrado ao banco via Google Apps Script (`INSERT` anônimo restrito por RLS).
- **Backend Serverless (Supabase):** PostgreSQL (`interessados`, `animais`, `lgpd_metadados`, `usuarios_ong`), Supabase Auth (exclusivo para a equipe interna) e Edge Functions (`supabase/functions/admin-funcionarios`).
- **Modo de Demonstração (`MOCK_MODE`):** Capacidade de execução local com dados simulados em memória quando variáveis de ambiente do Supabase não estão configuradas ou quando `MOCK_MODE` é ativado explicitamente para testes rápidos.
- **Documentação Espelhada:** Toda a arquitetura, regras de negócio, dicionário de dados e diretrizes de segurança são mantidos sincronizados entre a pasta `docs/` do repositório e o cofre do Obsidian do projeto.

## Capabilities and Constraints

- **Módulos Confirmados no Desktop:**
  - **Início (`screens/home.py`):** Visão consolidada de indicadores, fila prioritária de triagem e resumo operacional.
  - **Formulários Recebidos (`screens/formularios.py`):** Esteira de triagem (`pendente`, `iniciada`, `completa`, `Aguardando_confirmacao`), leitura das respostas dinâmicas do Google Forms, score e análise detalhada da IA (resumo, pontos positivos e pontos de atenção) e decisão manual de aprovação/reprovação.
  - **Histórico de Adotantes (`screens/adotantes.py`):** Consulta e gestão de processos analisados (`em_analise`, `aprovado`, `recusado`) e suporte aos direitos do titular (LGPD).
  - **Catálogo de Animais (`screens/animais.py`):** Cadastro e controle de pets para adoção, status de disponibilidade, castração, histórico de vacinas e dados de lar temporário.
  - **Administração da Equipe (`screens/admin.py`):** Exclusivo para perfil `admin`; gerencia contas em `usuarios_ong`, ativação/desativação sem exclusão histórica (`ativo`), redefinição obrigatória no 1º acesso (`deve_redefinir_senha`) e autorização de pedidos de troca de senha (`solicitou_redefinicao_senha`).
- **Restrições Arquiteturais e de Segurança Inegociáveis:**
  - **Custo Zero:** Proibido introduzir serviços ou dependências que gerem custos mensais fixos para a ONG.
  - **Zero `service_role` no Cliente:** O aplicativo Desktop jamais armazena chaves administrativas (`service_role`); utiliza apenas chave pública (`anon_key` / `sb_publishable_...`) + sessão JWT do funcionário logado, delegando ações privilegiadas para Edge Functions autenticadas.
  - **Conformidade LGPD e Sigilo:** Proibido criar contas para adotantes; obrigatório consentimento LGPD para submissão; proibido expor motivos internos de reprovação ao candidato (usar sempre comunicação neutra padronizada); suporte à exclusão mediante solicitação do titular.

## Brand Commitments

- **Identidade Nominal:** **Abrace** / **MeAdotaPet** (*Abrace Gestão* no cabeçalho operacional).
- **Voz e Comunicação:** Toda a interface, mensagens de erro, confirmações e orientações ao usuário final devem estar em **Português claro, acolhedor e objetivo**.

## Evidence on Hand

- **Documentação Oficial (`docs/`):**
  - Visão geral, regras de negócio e LGPD: `docs/Produto e Negocio/01 - Visão Geral.md`, `docs/Produto e Negocio/04 - Regras e LGPD.md`, `docs/Produto e Negocio/07 - Fluxos de Usuário.md`, `docs/Produto e Negocio/12.5 - Formulário Abrace Atualizado.md`.
  - Arquitetura, autenticação e banco de dados: `docs/Arquitetura e Backend/03 - API e Serviços.md`, `docs/Arquitetura e Backend/05 - Decisões Arquiteturais (ADRs).md`, `docs/Arquitetura e Backend/09 - Autenticação e Controle de Acesso.md`, `docs/Arquitetura e Backend/11 - Interfaces e Hospedagem.md`, `docs/Dados/02 - Banco de Dados.md`, `docs/Dados/08 - Dicionário de Dados.md`.
- **Implementação Atual (`desktop/` e `supabase/`):**
  - Telas PySide6 funcionais em `desktop/qt_app.py` e `desktop/screens/` (`login.py`, `home.py`, `formularios.py`, `adotantes.py`, `animais.py`, `admin.py`).
  - Serviços integrados ao Supabase + `MOCK_MODE` em `desktop/services/`.
  - Migrations SQL e Edge Function administrativa em `supabase/`.
- **Ausências que não devem ser fabricadas:** Não inventar depoimentos públicos, métricas financeiras, integrações pagas ou portais de login para adotantes.

## Product Principles

1. **Clareza Operacional para Voluntários:** Cada tela deve permitir que um voluntário ou atendente compreenda rapidamente o estado de uma solicitação, o nível de risco e a próxima ação necessária, sem jargões técnicos.
2. **Privacidade e Segurança por Design (LGPD):** Dados sensíveis de candidatos e credenciais administrativas são protegidos por limites estritos de acesso (RLS, Edge Functions e respostas neutras), nunca dependendo apenas de ocultação visual no cliente.
3. **Sustentabilidade de Custo Zero:** Toda decisão técnica ou de interface deve preservar a operação gratuita e leve em máquinas locais da ONG.
4. **Resiliência Offline/Teste (`MOCK_MODE`):** O sistema deve manter paridade funcional no modo de teste local para permitir validação, treinamento de voluntários e desenvolvimento sem depender de conexão constante.
5. **Preservação de Histórico sem Perda de Controle:** Ações administrativas (como desligamento de voluntários ou recusa de triagem) priorizam rastreabilidade e desativação segura em vez de exclusões destrutivas acidentais.

## Accessibility & Inclusion

- **Legibilidade e Contraste Elevados:** A interface é utilizada por voluntários e gestores com diferentes faixas etárias e níveis de familiaridade digital, em monitores variados na sede ou notebooks pessoais; textos, badges de status e botões de ação precisam de contraste forte, tamanhos confortáveis de clique e estados visuais explícitos (ativo, desativado, pendente, erro).
- **Feedback Explícito e Prevenção de Erros:** Ações críticas (aprovar/reprovar adoção, desativar conta, solicitar/autorizar troca de senha) devem sempre exibir confirmações claras em Português e mensagens de erro compreensíveis.
