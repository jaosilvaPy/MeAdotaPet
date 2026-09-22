# Proposta de Formulário Simplificado - ONG Abrace

> **Contexto:** O formulário oficial (`12 - Formulário Abrace.md`) tem ~90 perguntas. Formulários extensos desincentivam adotantes em potencial. Esta é uma proposta de versão reduzida (~26 perguntas) que mantém o essencial para a ONG avaliar a idoneidade do adotante e cumprir as regras de LGPD documentadas em `Produto e Negocio/04 - Regras e LGPD.md`, sem exigir mudança de schema no Supabase (as respostas continuam indo para a coluna `respostas_formulario` em JSONB).
>
> **Pendência:** o texto exato de consentimento LGPD (seção 9) ainda não existe em nenhum doc do projeto — precisa ser escrito/validado com a ONG antes de ir para o Google Forms.

## 1. Identificação e Contato
### Nome completo
### Telefone/WhatsApp
### Email
### Idade
### Endereço
### Bairro/Cidade
### Instagram

## 2. Moradia
### Mora em:
- [ ] Apartamento
- [ ] Casa
### Sua moradia é:
- [ ] Própria
- [ ] Alugada
- [ ] De parentes
- [ ] Outros
### Se alugada, o proprietário permite animais?
- [ ] Sim
- [ ] Não
### Sua residência é segura contra fuga do animal? (telas de proteção, portão ou muro fechado)
- [ ] Sim
- [ ] Não
*(confirma ciência sobre telas de proteção — exigida em Regras e LGPD.md; substitui ~6 perguntas detalhadas do formulário original sobre tipo de portão/piso do quintal)*
### Tem quintal ou área externa?
- [ ] Sim
- [ ] Não
### O animal viverá preso/amarrado ou restrito exclusivamente a um canil?
- [ ] Não, terá livre acesso à casa e/ou quintal
- [ ] Sim, ficará preso/amarrado por algumas horas do dia
- [ ] Sim, ficará sempre preso/amarrado ou confinado ao canil
### Onde o animal vai dormir?
- [ ] Dentro de casa
- [ ] Em área externa coberta e protegida
- [ ] No quintal, sem proteção contra o clima
*(red flags de bem-estar animal — risco de confinamento e abrigo noturno inseguro — sinalizados como pontos críticos do formulário original que precisam ser mantidos)*

## 3. Convívio Familiar
### Quantas pessoas moram com você e todas estão de acordo com a adoção?
- [ ] Sim, moro só e/ou todos concordam
- [ ] Não, há discordância
(campo de texto opcional para detalhar)
### Há crianças, idosos ou pessoas alérgicas a animais na sua casa?
### Quem será o responsável financeiro pelo animal?

## 4. Experiência com Animais
### Já teve outros animais? O que houve com eles?
*(pergunta aberta curta — substitui 8 perguntas separadas do original: espécie, causa do fim, doença, vacinação, castração, filhotes, número de ninhadas)*
### Atualmente tem outros animais? Quantos e quais espécies?

## 5. Rotina e Disponibilidade
### Quantas horas por dia o animal ficará sozinho?
- [ ] Quase nunca — tem sempre alguém em casa
- [ ] Até 4h
- [ ] Até 8h
- [ ] Mais de 8h
### Tem veículo ou outro meio de levar o animal ao veterinário rapidamente em uma emergência?
- [ ] Sim
- [ ] Não
### Como serão os passeios do animal?
- [ ] Sempre acompanhado e com guia
- [ ] Ficará em quintal/área fechada, sem sair sozinho à rua
- [ ] Terá acesso livre à rua para passear/voltar sozinho
*(red flag — risco de atropelamento/acidente por acesso desacompanhado à rua, sinalizado como ponto crítico do formulário original)*

## 6. Sobre a Adoção Desejada
### Que tipo de animal você quer adotar?
- [ ] Cachorro filhote
- [ ] Cachorro adulto
- [ ] Gato filhote
- [ ] Gato adulto
- [ ] Animal idoso
- [ ] Sem preferência
### Já viu um animal específico nas redes sociais que te interessou? Qual?
*(opcional)*
### Pretende castrar o animal?
- [ ] Sim
- [ ] Não

## 7. Cuidados e Custos
### Qual valor mensal você consegue reservar para os cuidados do animal?
- [ ] Até 50 reais
- [ ] 50 - 150 reais
- [ ] Mais de 150 reais
### Tem veterinário de confiança ou conhece planos de saúde pet?
- [ ] Sim
- [ ] Não, mas tenho interesse em conhecer
- [ ] Não

## 8. Triagem Qualitativa
### Se o animal fosse diagnosticado com uma doença grave e de tratamento longo (ex: Leishmaniose/Calazar, Cinomose), o que você faria?
- [ ] Faria o tratamento até o fim
- [ ] Buscaria ajuda da ONG para conseguir tratar
- [ ] Não teria condições financeiras e devolveria para a ONG
- [ ] Não saberia o que fazer
### Por que você quer adotar um animal agora?
### Se o animal tivesse um comportamento inesperado (ex: destruísse algo) ou ficasse doente com um tratamento caro, como você agiria?
*(2 perguntas abertas — substituem os 18 checkboxes de "circunstâncias de devolução" e as perguntas sobre doenças específicas do formulário original)*

## 9. Consentimento (LGPD)
### [ ] Declaro que tenho conhecimento sobre as condições da minha residência informadas acima (incluindo telas de proteção) e autorizo o tratamento dos meus dados pessoais e das respostas deste formulário para fins de análise de adoção, conforme a LGPD.
*(checkbox obrigatório — bloqueia o envio se não marcado, conforme Regras e LGPD.md. Texto sujeito a revisão jurídica/da ONG.)*

---