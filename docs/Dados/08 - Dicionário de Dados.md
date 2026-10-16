# Dicionário e Modelo de Dados (Supabase)

Visão estrutural atualizada de como as informações serão armazenadas no banco de dados, baseada nas necessidades reais do Dashboard de Triagem e análise via IA que temos atualmente.

## Tabela: interessados (Processos de Adoção e Triagem)
Armazena dados gerais de contato, informações do pet desejado, as respostas brutas do formulário (Google Forms) e todo o processamento de risco realizado pela Inteligência Artificial.
*(Nota: Esta tabela **não possui** relação com auth.users, pois os interessados não criam contas no sistema).*

* id: UUID (Primary Key, gerado automaticamente)
* protocolo: Text (Identificador amigável para a ONG e para o adotante, ex: "2026001")
* nome: Text (Nome completo do interessado)
* email: Text (E-mail de contato)
* telefone: Text (Telefone/WhatsApp para envio de notificações, ex: Agendamento de Entrevista)
* animal_interesse: Text (Nome do pet que o adotante tem interesse)
* animal_detalhes: Text (Breves detalhes do pet para o card, ex: "Poodle, 4 anos")
* respostas_formulario: JSONB (Armazena as perguntas e respostas dinâmicas vindas da integração com o formulário)
* nivel_risco_ia_score: Integer (Pontuação de 0 a 100 processada pela IA com base nas respostas. Score menor = Risco maior)
* nivel_risco_ia: Text (Classificação textual do risco: "Baixo", "Medio", "Alto")
* analise_ia_detalhada: JSONB (Objeto estruturado contendo o parecer da IA com as chaves: resumo, pontos_positivos, pontos_negativos)
* status_triagem: Text (Estado atual na esteira de atendimento. Ex: pendente, iniciada, completa, Aguardando_confirmacao)
* status: Text (Resultado macro do processo. Ex: em_analise, aprovado, recusado)
* created_at: Timestamp (Data e hora do preenchimento e recebimento do formulário)

## Tabela: animais (Animais para Adoção)
Controle interno de pets da ONG.
* id: UUID (Primary Key)
* nome: Text, not null
* especie: Text, not null
* status_disponibilidade: Boolean, not null
* castrado: Boolean, not null
* historico_vacinas: JSONB (Ex: [{ "vacina": "V10", "data": "2023-01-01" }])
* data_entrada: Date (Data em que o animal foi acolhido pela ONG)
* foto_url: Text (Recomendado o uso do logo da ONG como placeholder na falta de imagem)
* tutor_temporario_nome: Text (Nome do responsável pelo lar temporário, se aplicável)
* tutor_temporario_telefone: Text (Telefone/WhatsApp do tutor temporário)

## Tabela: lgpd_metadados (Validação LGPD e Segurança)
Tabela restrita para auditoria do background check e aceite de termos.
* id: UUID (Primary Key)
* interessado_id: UUID (Foreign Key para a tabela interessados)
* data_verificacao: Timestamp
* consentimento_lgpd: Boolean (True obrigatório para prosseguir com a triagem)

## Tabela: usuarios_ong (Equipe/Gestores)
Tabela vinculada ao Supabase Auth para controle de acesso (RBAC).
* id: UUID (Primary Key, Foreign Key para auth.users.id)
* nome: Text
* cargo: Text
* role: Text (ex: admin, atendente, voluntario - Usado nas políticas RLS)
* ativo: Boolean (Default: true - Permite desativar o funcionário sem excluí-lo do histórico)
* deve_redefinir_senha: Boolean (Default: true - Permite que o próprio usuário redefina a senha no primeiro login ou quando autorizado por um administrador)
* solicitou_redefinicao_senha: Boolean (Default: false - Indica na tela de Administração que o usuário solicitou autorização para trocar a senha)
* created_at: Timestamp
