# Motor de Regras e Conformidade (LGPD)

## 1. Contexto do Sistema e Atores
* **Ausência de Contas para Adotantes:** O sistema não possui criação de contas (login/senha) para o público externo. O interessado interage apenas por meio do preenchimento de um formulário de adoção.
* **Acesso Restrito:** Apenas funcionários e voluntários da ONG possuem contas e acesso ao painel administrativo (dashboard).
* **Armazenamento:** O banco de dados salva apenas os dados de contato principais do interessado e as respostas do formulário (em formato JSON).

## 2. Regras de Triagem e Adoção (Business Rules)
* **Pré-requisitos do Adotante:** É necessário atingir a maioridade e preencher todos os campos obrigatórios do formulário (ex: confirmação de residência fixa e ciência sobre telas de proteção).


## 3. Política de Retenção e Minimização (LGPD)
O ciclo de vida dos dados dos interessados segue regras rígidas:

* **Metadados e Respostas do Formulário:**
  * **Candidatos Reprovados:** Os dados são mantidos por um período curto (ex: 6 meses) para evitar submissões repetidas, sendo anonimizados ou apagados em seguida.
  * **Candidatos Aprovados/Adotantes:** Os dados de contato e o formulário são retidos a longo prazo para o acompanhamento pós-adoção (Base Legal: Execução de contrato e Legítimo Interesse).
* **Consentimento Prévio Expresso:** O interessado é bloqueado de enviar o formulário se não assinalar o *checkbox* de autorização para o tratamento e análise de dados.

## 4. Direitos do Titular e Comunicação
* **Sigilo e Respostas Neutras:** É estritamente proibido divulgar as razões exatas da recusa ao adotante. Devem ser utilizadas mensagens de recusa padronizadas.
* **Direito ao Esquecimento:** Como não há um portal do adotante, se o interessado solicitar a exclusão de seus dados, os administradores deverão ter uma função no painel interno para buscar e excluir o perfil, respeitando a LGPD.
