# Log de Decisões Arquiteturais (ADRs)

**ADR-01: Por que escolhemos o Supabase ao invés do Firebase?**
* **Contexto:** Precisávamos de um banco de dados relacional robusto para manter o histórico de entidades e relacionar os Animais para Adoção com os Perfis dos Interessados de forma complexa, o que é mais difícil em bancos NoSQL como o Firebase. 
* **Decisão:** Optamos pelo Supabase por oferecer PostgreSQL puro (banco relacional) com as mesmas facilidades de Backend-as-a-Service (BaaS) do Firebase, além de ter ferramentas nativas de Storage para os PDFs da Polícia Federal e controle refinado de permissões (Row Level Security).

**ADR-02: Por que optamos por ler o PDF da Polícia Federal em vez de buscar uma API de terceiros?**
* **Contexto:** Não existem APIs públicas, abertas e gratuitas da Polícia Federal que permitam que nosso sistema de terceiros consulte antecedentes criminais diretamente via CPF.
* **Decisão:** Desenvolver uma rotina no back-end que extrai o texto do documento oficial submetido pelo usuário, garantindo a validação ao buscar por "NADA CONSTA" e o código autenticador, contornando a ausência da API de forma gratuita e legal (desde que seguindo o descarte imediato pela LGPD).


**ADR-03: Por que dividimos as interfaces entre Público e Desktop (.exe) em vez de um painel Web unificado?**
* **Contexto:** ONGs operam com orçamento restrito (frequentemente zero) para infraestrutura de TI. Precisávamos de uma solução que zerasse os custos mensais, garantindo uma boa experiência para o adotante e uma área administrativa funcional para a equipe.
* **Decisão:** Optamos por uma arquitetura híbrida. A parte pública (Formulário do Adotante) será mantida em plataformas gratuitas de formulário (Google Forms, veja ADR-04). A área administrativa (Painel do Gestor) será desenvolvida como um aplicativo Desktop em Python (empacotado como `.exe`), instalado nas máquinas locais da ONG, conectando-se diretamente ao Supabase. Isso elimina a necessidade de pagar por hospedagem de um painel admin web e centraliza o controle de acesso nos computadores físicos da instituição.

**ADR-04: Por que manter o formulário de adoção no Google Forms?**
* **Contexto:** Inicialmente, planejava-se criar uma interface web personalizada na Vercel para o adotante. No entanto, ONGs e usuários já estão altamente habituados e confiam em soluções estabelecidas para coleta de dados.
* **Decisão:** Manteremos, por enquanto, o formulário de adoção no Google Forms. Trata-se de uma plataforma amplamente conhecida, que transmite maior confiabilidade para os adotantes (e para a própria ONG) e elimina qualquer complexidade de desenvolvimento, manutenção e hospedagem da interface pública.

**ADR-05: Como os dados do Google Forms chegarão ao banco de dados (Supabase)?**
* **Contexto:** Com a escolha de manter o formulário no Google Forms, precisamos de uma forma de transportar essas respostas para o Supabase e exibi-las no Painel da Equipe de forma automática e com custo zero.
* **Decisão:** Utilizaremos um script escrito em Google Apps Script atrelado à planilha do Google Forms. Sempre que uma nova resposta for enviada, um gatilho de submissão (webhook interno) executará esse script para empacotar os dados em formato JSON e enviá-los via requisição HTTP POST diretamente para a API REST do Supabase. Essa abordagem garante sincronização em tempo real e não exige hospedagem de servidores intermediários, mantendo os custos do projeto em zero.