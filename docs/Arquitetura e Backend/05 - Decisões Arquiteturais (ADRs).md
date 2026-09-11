# Log de Decisões Arquiteturais (ADRs)

**ADR-01: Por que escolhemos o Supabase ao invés do Firebase?**
* **Contexto:** Precisávamos de um banco de dados relacional robusto para manter o histórico de entidades e relacionar os Animais para Adoção com os Perfis dos Interessados de forma complexa, o que é mais difícil em bancos NoSQL como o Firebase. 
* **Decisão:** Optamos pelo Supabase por oferecer PostgreSQL puro (banco relacional) com as mesmas facilidades de Backend-as-a-Service (BaaS) do Firebase, além de ter ferramentas nativas de Storage para os PDFs da Polícia Federal e controle refinado de permissões (Row Level Security).

**ADR-02: Por que optamos por ler o PDF da Polícia Federal em vez de buscar uma API de terceiros?**
* **Contexto:** Não existem APIs públicas, abertas e gratuitas da Polícia Federal que permitam que nosso sistema de terceiros consulte antecedentes criminais diretamente via CPF.
* **Decisão:** Desenvolver uma rotina no back-end que extrai o texto do documento oficial submetido pelo usuário, garantindo a validação ao buscar por "NADA CONSTA" e o código autenticador, contornando a ausência da API de forma gratuita e legal (desde que seguindo o descarte imediato pela LGPD).


**ADR-03: Por que dividimos as interfaces entre Web (Vercel) e Desktop (.exe) em vez de um painel Web unificado?**
* **Contexto:** ONGs operam com orçamento restrito (frequentemente zero) para infraestrutura de TI. Precisávamos de uma solução que zerasse os custos mensais de hospedagem de domínio e servidores, garantindo ao mesmo tempo uma boa experiência para o adotante e uma área administrativa rica em recursos visuais para a equipe (o que descartou o uso de Bots de Telegram).
* **Decisão:** Optamos por uma arquitetura de interfaces híbrida. A parte pública (Formulário do Adotante) será uma aplicação web *serverless* hospedada na camada gratuita da Vercel (custo zero, subdomínio gratuito e SSL automático). A área administrativa (Painel do Gestor) será desenvolvida como um aplicativo Desktop em Python (empacotado como `.exe`), instalado nas máquinas locais da ONG, conectando-se diretamente à API do Supabase. Isso elimina a necessidade de pagar por hospedagem de um painel admin web e centraliza o controle de acesso nos computadores físicos da instituição.