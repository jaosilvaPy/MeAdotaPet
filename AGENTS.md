# Diretrizes do Projeto: Sistema de Adoção ONG (MeAdotaPet)

Sempre que solicitar alterações, refatorações ou criação de código para este projeto, você (o assistente) deve **obrigatoriamente primeiro** consultar a documentação oficial presente no cofre do Obsidian do usuário.

**Caminho do Cofre:** 
Consulte o arquivo `AGENTS.local.md` para obter o caminho absoluto local do cofre do Obsidian do desenvolvedor.

## Ações Obrigatórias do Assistente:
1. **Leia a Documentação:** Consulte o arquivo `00 - Índice do Projeto.md` ou os arquivos relevantes específicos (como Autenticação, Banco de Dados e ADRs) para obter o contexto *antes* de escrever qualquer código.
2. **Checagem de Conformidade:** Certifique-se de que o pedido do usuário NÃO viola as regras de negócio, a arquitetura do Supabase, as diretrizes de Segurança e, especialmente, as restrições da LGPD definidas no Obsidian.
3. **Em Caso de Divergência:** Se o que foi pedido entrar em conflito com o que está documentado, **interrompa a execução**. Avise o usuário sobre o conflito de forma clara e peça orientações sobre como prosseguir antes de fazer qualquer modificação no código.
4. **Sincronização da Documentação:** A documentação do projeto está espelhada em dois locais: no cofre do Obsidian e na pasta `docs` do projeto (os caminhos absolutos devem ser consultados no arquivo `AGENTS.local.md`). Sempre que alterar, criar ou excluir arquivos de documentação a pedido do usuário, você (o assistente) deve **obrigatoriamente** copiar as modificações de um local para o outro para mantê-los sincronizados.
5. **Verificação de Atualização do Repositório:** Antes de criar ou modificar qualquer arquivo no projeto, **obrigatoriamente verifique** se o repositório local está atualizado em relação ao remoto (usando `git fetch` e `git status`). Caso existam atualizações no remoto, faça um `git pull` para atualizar o repositório localmente antes de prosseguir com qualquer modificação. Isso previne edições em arquivos desatualizados e possíveis conflitos.
6. **Padrão de Commits (Conventional Commits):** Ao criar commits ou sugerir mudanças, utilize o padrão de *Conventional Commits* (ex: `feat:`, `fix:`, `docs:`, `refactor:`). Isso mantém o histórico de versão limpo e legível.
7. **Isolamento de Funcionalidades (Branches):** Para a criação de novas funcionalidades completas ou refatorações complexas, sugira ou crie uma nova branch (ex: `feature/nome-da-feature`) em vez de fazer alterações diretas na branch principal (`main`/`master`).
8. **Padronização de Idioma no Código:** Mantenha variáveis, funções e métodos preferencialmente no idioma padrão do projeto (geralmente Inglês ou Português de forma consistente), mas garanta que comentários explicativos e mensagens de erro voltadas para o usuário final estejam sempre em Português claro.
9. **Tratamento de Erros e Logs:** Sempre que criar novas funções (especialmente no backend ou integrações com o Supabase), inclua blocos `try/catch` adequados, com mensagens de erro claras que auxiliem na depuração, sem expor dados sensíveis do usuário.
