# Dicionário e Modelo de Dados (Supabase)

Visão estrutural atualizada de como as informações serão armazenadas no banco de dados, baseada nas necessidades reais do Dashboard de Triagem e análise via IA que temos atualmente.

## Tabela: interessados (Processos de Adoção e Triagem)
Armazena dados gerais de contato, informações do pet desejado, as respostas brutas do formulário (Google Forms) e todo o processamento de risco realizado pela Inteligência Artificial.
*(Nota: Esta tabela **não possui** relação com uth.users, pois os interessados não criam contas no sistema).*

* id: UUID (Primary Key, gerado automaticamente)
* protocolo: Text (Identificador amigável para a ONG e para o adotante, ex: "2026001")
* 
ome: Text (Nome completo do interessado)
* email: Text (E-mail de contato)
* 	elefone: Text (Telefone/WhatsApp para envio de notificações, ex: Agendamento de Entrevista)
* nimal_interesse: Text (Nome do pet que o adotante tem interesse)
* nimal_detalhes: Text (Breves detalhes do pet para o card, ex: "Poodle, 4 anos")
* espostas_formulario: JSONB (Armazena as perguntas e respostas dinâmicas vindas da integração com o formulário)
* 
ivel_risco_ia_score: Integer (Pontuação de 0 a 100 processada pela IA com base nas respostas. Score menor = Risco maior)
* 
ivel_risco_ia: Text (Classificação textual do risco: "Baixo", "Medio", "Alto")
* nalise_ia_detalhada: JSONB (Objeto estruturado contendo o parecer da IA com as chaves: esumo, pontos_positivos, pontos_negativos)
* status_triagem: Text (Estado atual na esteira de atendimento. Ex: pendente, iniciada, completa, Aguardando_confirmacao)
* status: Text (Resultado macro do processo. Ex: em_analise, provado, ecusado)
* created_at: Timestamp (Data e hora do preenchimento e recebimento do formulário)

## Tabela: nimais (Animais para Adoção)
Controle interno de pets da ONG.
* id: UUID (Primary Key)
* 
ome: Text, not null
* especie: Text, not null
* status_disponibilidade: Boolean, not null
* castrado: Boolean, not null
* historico_vacinas: JSONB (Ex: [{ "vacina": "V10", "data": "2023-01-01" }])
* data_entrada: Date (Data em que o animal foi acolhido pela ONG)
* oto_url: Text (Recomendado o uso do logo da ONG como placeholder na falta de imagem)
* 	utor_temporario_nome: Text (Nome do responsável pelo lar temporário, se aplicável)
* 	utor_temporario_telefone: Text (Telefone/WhatsApp do tutor temporário)

## Tabela: lgpd_metadados (Validação LGPD e Segurança)
Tabela restrita para auditoria do background check e aceite de termos.
* id: UUID (Primary Key)
* interessado_id: UUID (Foreign Key para a tabela interessados)
* data_verificacao: Timestamp
* consentimento_lgpd: Boolean (True obrigatório para prosseguir com a triagem)

## Tabela: usuarios_ong (Equipe/Gestores)
Tabela vinculada ao Supabase Auth para controle de acesso (RBAC).
* id: UUID (Primary Key, Foreign Key para uth.users.id)
* 
ome: Text
* cargo: Text
* ole: Text (ex: dmin, tendente, oluntario - Usado nas políticas RLS)
* created_at: Timestamp
