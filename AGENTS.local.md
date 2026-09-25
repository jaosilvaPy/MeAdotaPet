# Configurações Locais dos Agentes (NÃO ENVIAR PARA O GIT)

Este arquivo contém caminhos específicos do computador do desenvolvedor local e não deve ser versionado. 
A Inteligência Artificial deve ler esses caminhos para executar suas tarefas.

**Caminho do Cofre Obsidian:** 
`C:\Users\João Gabriel\OneDrive\Documentos\Segundo Cerebro\Projeto\Sistema_Adocao_ONG`

**Caminho da Pasta de Documentação do Projeto:** 
`C:\Users\João Gabriel\OneDrive\Área de Trabalho\MeAdotaPet\docs`

---
**REGRA CRÍTICA DE SINCRONIZAÇÃO:**
Sempre que você (IA) criar, alterar ou excluir qualquer arquivo dentro da pasta de documentação, você deve **obrigatoriamente** replicar a exata mesma ação no **Caminho do Cofre Obsidian**, utilizando os comandos apropriados (ex: `Copy-Item`, `Move-Item`, `Remove-Item`). Nunca realize uma alteração em um local sem espelhá-la imediatamente no outro.

Sempre que realizar um comando `git pull` para atualizar o repositório local, você (IA) deve **obrigatoriamente** sincronizar a documentação da pasta `docs` do projeto com o cofre do Obsidian, para garantir que quaisquer atualizações recebidas da nuvem sejam refletidas no cofre local e vice-versa.
