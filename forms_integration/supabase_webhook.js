/**
 * =============================================================================
 * MeAdotaPet - Integração Google Forms -> Gemini AI -> Supabase
 * =============================================================================
 * Local de uso: Google Apps Script vinculado ao Formulário ou Planilha de Respostas.
 * 
 * Fluxo de Execução:
 * 1. O candidato submete o formulário de adoção da ONG Abrace.
 * 2. O Apps Script captura as respostas no evento onSubmit.
 * 3. O modelo Gemini (Google AI) analisa o perfil em 3 dimensões (Estrutural,
 *    Financeira e Emocional/Comportamental) e gera um score e parecer detalhado.
 * 4. O script envia o cadastro completo + respostas brutas + avaliação da IA
 *    via HTTP POST diretamente para a tabela `public.interessados` do Supabase
 *    e em seguida grava o registro de consentimento em `public.lgpd_metadados`.
 * 5. (Opcional) Salva uma cópia na planilha Google Sheets para auditoria/backup.
 * 
 * Referência: ADR-05, Dicionário de Dados (docs/Dados/08 - Dicionário de Dados.md)
 * =============================================================================
 */

// ===== CONFIGURAÇÕES GERAIS =====
const FORM_ID = '1tFE3808-YcHDMoZuesn4baJ1z4SiMqg0y5ofeM6nd4c';
const GEMINI_MODEL = 'gemini-flash-latest';

// Credenciais (Recomendado: definir em Arquivo > Configurações do projeto > Propriedades do script)
function obterConfiguracoes() {
  const props = PropertiesService.getScriptProperties();
  return {
    SUPABASE_URL: props.getProperty('SUPABASE_URL') || 'https://SEU_PROJETO.supabase.co',
    SUPABASE_ANON_KEY: props.getProperty('SUPABASE_ANON_KEY') || 'SUA_ANON_KEY_AQUI',
    GEMINI_API_KEY: props.getProperty('GEMINI_API_KEY') || 'SUA_GEMINI_API_KEY_AQUI'
  };
}

const SYSTEM_PROMPT = `
Você é um assistente de triagem da ONG Abrace, especializada em adoção responsável de animais.
Sua tarefa é analisar as respostas de um candidato a adotante, enviadas pelo Formulário de Adoção,
e atribuir uma pontuação de compatibilidade (score de 0 a 100) indicando o quão preparado esse
candidato está para adotar um animal com responsabilidade.

Avalie três dimensões:
1. CAPACIDADE ESTRUTURAL (peso 35%): tipo de moradia, segurança contra fuga, quintal/área externa,
   onde o animal vai dormir, se o imóvel alugado permite animais, se o animal ficará preso/restrito.
2. CAPACIDADE FINANCEIRA (peso 30%): valor mensal reservado, acesso a veterinário/plano de saúde pet,
   disposição e capacidade de arcar com tratamentos de alto custo ou doenças crônicas/graves.
3. CAPACIDADE EMOCIONAL E COMPORTAMENTAL (peso 35%): motivação para adotar, reação a comportamentos
   inesperados, horas que o animal ficará sozinho, experiência prévia com animais, maturidade das
   respostas na triagem comportamental.

Além da pontuação, você deve:
- Identificar INCONSISTÊNCIAS entre respostas (ex: diz que a residência é segura contra fuga mas
  também que o animal viverá solto sem quintal algum; reserva pouco valor mas diz ter alta
  capacidade financeira; disponibilidade de tempo incompatível com a rotina descrita).
- Sinalizar PONTOS DE ATENÇÃO que merecem conversa humana antes da decisão final — a decisão
  final é sempre humana, você só apoia a triagem.
- Nunca reprovar por motivos que não tenham relação com o bem-estar do animal (ex: não julgue
  renda baixa isoladamente, julgue se o valor reservado é compatível com cuidados básicos).

Classifique o resultado no nível de risco:
- Score > 70: "Baixo" (candidato bem preparado)
- Score entre 31 e 70: "Medio" (pontos que necessitam esclarecimento humano)
- Score <= 30: "Alto" (riscos claros ao bem-estar do animal)

Responda SOMENTE em formato JSON compatível com o schema definido.
`;

// ===== GATILHO PRINCIPAL (onSubmit) =====
function onFormSubmitInstalled(e) {
  try {
    const namedValues = extrairRespostas(e);
    const respostasTexto = formatarRespostas(namedValues);
    
    // 1. Processa a avaliação com a IA (com fallback resiliente se a API falhar)
    let resultadoIA;
    try {
      resultadoIA = avaliarComGemini(respostasTexto);
    } catch (iaError) {
      Logger.log("Aviso: Falha ao chamar Gemini API: " + iaError.toString());
      resultadoIA = {
        nivel_risco_ia_score: null,
        nivel_risco_ia: "Medio",
        analise_ia_detalhada: {
          resumo: "Avaliação da IA temporariamente indisponível no momento do envio. Realizar análise manual.",
          pontos_positivos: ["Aguardando análise da equipe"],
          pontos_negativos: ["Avaliação automática indisponível"]
        }
      };
    }

    // 2. Envia para as tabelas `interessados` e `lgpd_metadados` do Supabase
    enviarParaSupabase(namedValues, resultadoIA);

    // 3. Salva cópia na planilha do Google Sheets (backup/auditoria)
    salvarResultadoSheet(namedValues, resultadoIA);

  } catch (err) {
    Logger.log("Erro crítico no onFormSubmitInstalled: " + err.toString());
  }
}

// ===== EXTRAÇÃO FLEXÍVEL DE RESPOSTAS (FormApp ou Sheets) =====
function extrairRespostas(e) {
  const namedValues = {};
  
  if (e && e.response && typeof e.response.getItemResponses === 'function') {
    e.response.getItemResponses().forEach(function (itemResponse) {
      const pergunta = itemResponse.getItem().getTitle();
      const resposta = itemResponse.getResponse();
      const valores = Array.isArray(resposta) ? resposta : [resposta];
      namedValues[pergunta] = valores;

      // Se for upload de arquivo (ex: cartão de vacinação), garante que o arquivo no Google Drive
      // tenha permissão de visualização pública por link, permitindo que o App Desktop carregue
      // a prévia e a imagem ampliada diretamente sem bloqueios de autenticação.
      try {
        if (itemResponse.getItem().getType() === FormApp.ItemType.FILE_UPLOAD) {
          valores.forEach(function (fileId) {
            if (fileId && typeof fileId === 'string' && fileId.length >= 10) {
              try {
                const file = DriveApp.getFileById(fileId);
                file.setSharing(DriveApp.Access.ANYONE_WITH_LINK, DriveApp.Permission.VIEW);
              } catch (driveErr) {
                Logger.log('Aviso ao ajustar permissão do arquivo ' + fileId + ': ' + driveErr.toString());
              }
            }
          });
        }
      } catch (typeErr) {
        // Ignora caso getType falhe ou DriveApp não esteja disponível
      }
    });
    return namedValues;
  }
  
  if (e && e.namedValues) {
    return e.namedValues;
  }

  return namedValues;
}

function formatarRespostas(namedValues) {
  let texto = '';
  for (const pergunta in namedValues) {
    const valor = namedValues[pergunta];
    const linhaValor = Array.isArray(valor) ? valor.join(', ') : String(valor);
    texto += `- ${pergunta}: ${linhaValor}\n`;
  }
  return texto;
}

// ===== AVALIAÇÃO COM A API DO GEMINI =====
function avaliarComGemini(respostasTexto, tentativa) {
  tentativa = tentativa || 1;
  const config = obterConfiguracoes();
  const apiKey = String(config.GEMINI_API_KEY || '').trim();
  if (!apiKey || apiKey === 'SUA_GEMINI_API_KEY_AQUI') {
    throw new Error('GEMINI_API_KEY não configurada nas Propriedades do Script.');
  }

  // A API Gemini aceita a chave no cabeçalho X-goog-api-key para todos os tipos de chave (AIza e AQ.)
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${GEMINI_MODEL}:generateContent`;

  const payload = {
    contents: [{ parts: [{ text: SYSTEM_PROMPT + '\n\nRESPOSTAS DO CANDIDATO:\n' + respostasTexto }] }],
    generationConfig: {
      responseMimeType: 'application/json',
      temperature: 0.3,
      // Schema compatível com a tabela interessados do Supabase
      responseSchema: {
        type: 'OBJECT',
        properties: {
          nivel_risco_ia_score: { type: 'INTEGER' },
          nivel_risco_ia: { type: 'STRING', enum: ['Baixo', 'Medio', 'Alto'] },
          analise_ia_detalhada: {
            type: 'OBJECT',
            properties: {
              resumo: { type: 'STRING' },
              pontos_positivos: { type: 'ARRAY', items: { type: 'STRING' } },
              pontos_negativos: { type: 'ARRAY', items: { type: 'STRING' } }
            },
            required: ['resumo', 'pontos_positivos', 'pontos_negativos']
          }
        },
        required: ['nivel_risco_ia_score', 'nivel_risco_ia', 'analise_ia_detalhada']
      }
    }
  };

  const options = {
    method: 'post',
    contentType: 'application/json',
    headers: {
      'X-goog-api-key': apiKey
    },
    payload: JSON.stringify(payload),
    muteHttpExceptions: true
  };

  const response = UrlFetchApp.fetch(url, options);
  const code = response.getResponseCode();

  // Retry com backoff para 503 (sobrecarga) ou 429 (rate limit)
  if ((code === 503 || code === 429) && tentativa < 4) {
    Utilities.sleep(tentativa * 3000);
    return avaliarComGemini(respostasTexto, tentativa + 1);
  }

  if (code !== 200) {
    throw new Error(`Erro na API Gemini (${code}): ${response.getContentText()}`);
  }

  const json = JSON.parse(response.getContentText());
  return JSON.parse(json.candidates[0].content.parts[0].text);
}

// ===== EXTRAÇÃO DOS DADOS DO PET (TIPO E ANIMAL DE INTERESSE) =====
function extrairDadosPet(namedValues) {
  const getValor = (termos) => {
    for (const termo of termos) {
      for (const k in namedValues) {
        if (k.toLowerCase().includes(termo.toLowerCase()) && namedValues[k] && namedValues[k][0]) {
          const v = String(namedValues[k][0]).trim();
          if (v) return v;
        }
      }
    }
    return '';
  };

  // 1. Tipo de animal selecionado no formulário (ex: "Cachorro adulto", "Gato filhote", "Sem preferência")
  const tipoAnimal = getValor([
    'que tipo de animal',
    'tipo de animal'
  ]);

  // 2. Animal específico visto nas redes sociais
  const animalEspecifico = getValor([
    'animal específico',
    'animal especifico',
    'viu nas redes sociais',
    'redes sociais que te interessou',
    'interessado em algum animal'
  ]);

  const respostasSemPreferencia = [
    'não', 'nao', 'n', 'nenhum', 'nenhuma', 'nada', 'ninguém', 'ninguem',
    'não tenho', 'nao tenho', 'não sei', 'nao sei', 'não vi', 'nao vi',
    'sem preferência', 'sem preferencia', 'tanto faz', 'qualquer um', 'qualquer',
    'sim', 's', 'nenhum específico', 'nenhum especifico'
  ];

  const limpoEspecifico = animalEspecifico.toLowerCase().replace(/[^a-z0-9áàâãéèêíïóôõöúçñ\s]/gi, '').trim();
  const temEspecifico = animalEspecifico && !respostasSemPreferencia.includes(limpoEspecifico);

  let animalInteresse = '';
  let animalDetalhes = '';

  if (temEspecifico) {
    animalInteresse = animalEspecifico;
    animalDetalhes = tipoAnimal || 'Não informado';
  } else {
    animalInteresse = 'Sem preferência';
    animalDetalhes = tipoAnimal || 'Sem preferência';
  }

  return { animalInteresse, animalDetalhes };
}

// ===== ENVIO DE DADOS PARA O SUPABASE =====
function enviarParaSupabase(namedValues, resultadoIA) {
  const config = obterConfiguracoes();

  // Normaliza a URL base do REST para montar os endpoints de `interessados` e `lgpd_metadados`
  let baseRestUrl = config.SUPABASE_URL.trim().replace(/\/+$/, '');
  if (baseRestUrl.endsWith('/rest/v1/interessados')) {
    baseRestUrl = baseRestUrl.replace(/\/rest\/v1\/interessados$/, '/rest/v1');
  } else if (baseRestUrl.endsWith('/rest/v1/lgpd_metadados')) {
    baseRestUrl = baseRestUrl.replace(/\/rest\/v1\/lgpd_metadados$/, '/rest/v1');
  } else if (!baseRestUrl.endsWith('/rest/v1')) {
    baseRestUrl = baseRestUrl + '/rest/v1';
  }

  const interessadosUrl = baseRestUrl + '/interessados';
  const lgpdMetadadosUrl = baseRestUrl + '/lgpd_metadados';

  const primeiro = (chave) => {
    if (namedValues[chave] && namedValues[chave][0]) {
      return String(namedValues[chave][0]).trim();
    }
    for (const k in namedValues) {
      if (k.toLowerCase().includes(chave.toLowerCase()) && namedValues[k] && namedValues[k][0]) {
        return String(namedValues[k][0]).trim();
      }
    }
    return null;
  };

  // Verifica se o candidato consentiu com o termo da LGPD no formulário
  const termosLgpd = [
    'lgpd',
    'consentimento',
    'autorizo o tratamento',
    'tratamento dos meus dados',
    'declaro que tenho conhecimento',
    'termo de consentimento'
  ];
  let consentimentoLgpd = true;
  for (const chave in namedValues) {
    const chaveLower = chave.toLowerCase();
    if (termosLgpd.some((termo) => chaveLower.includes(termo))) {
      const valores = namedValues[chave];
      const resposta = Array.isArray(valores) ? String(valores[0] || '').trim() : String(valores || '').trim();
      const respostaLower = resposta.toLowerCase();
      if (
        !respostaLower ||
        respostaLower === 'não' ||
        respostaLower === 'nao' ||
        respostaLower === 'false' ||
        respostaLower.startsWith('não ') ||
        respostaLower.startsWith('nao ') ||
        respostaLower.includes('recuso') ||
        respostaLower.includes('discordo')
      ) {
        consentimentoLgpd = false;
      }
      break;
    }
  }

  if (!consentimentoLgpd) {
    throw new Error(
      'Envio bloqueado: O consentimento com os termos da LGPD é obrigatório para prosseguir com a análise de adoção.'
    );
  }

  // Gera o UUID v4 do interessado para vincular na tabela `lgpd_metadados`
  const interessadoId =
    typeof Utilities !== 'undefined' && typeof Utilities.getUuid === 'function'
      ? Utilities.getUuid()
      : 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function (c) {
          const r = (Math.random() * 16) | 0;
          const v = c === 'x' ? r : (r & 0x3) | 0x8;
          return v.toString(16);
        });

  const petInfo = extrairDadosPet(namedValues);

  // Salva a URL do Web App do Apps Script (se publicado) para permitir exclusão automática
  // da foto do cartão de vacina no Google Drive quando o cadastro for excluído (LGPD)
  try {
    if (typeof ScriptApp !== 'undefined' && ScriptApp.getService) {
      const webappUrl = ScriptApp.getService().getUrl();
      if (webappUrl) {
        namedValues['_webhook_drive_url'] = [webappUrl];
      }
    }
  } catch (urlErr) {
    // Ignora caso não esteja publicado como Web App
  }

  const payload = {
    id: interessadoId,
    nome: primeiro('Nome Completo') || primeiro('Nome') || 'Não informado',
    email: primeiro('Email') || primeiro('Endereço de e-mail') || '',
    telefone: primeiro('Telefone') || primeiro('WhatsApp') || '',
    animal_interesse: petInfo.animalInteresse,
    animal_detalhes: petInfo.animalDetalhes,
    respostas_formulario: namedValues,
    nivel_risco_ia_score: resultadoIA.nivel_risco_ia_score,
    nivel_risco_ia: resultadoIA.nivel_risco_ia,
    analise_ia_detalhada: resultadoIA.analise_ia_detalhada,
    status: 'em_analise',
    status_triagem: 'pendente'
  };

  const headers = {
    'apikey': config.SUPABASE_ANON_KEY,
    'Authorization': 'Bearer ' + config.SUPABASE_ANON_KEY,
    'Prefer': 'return=minimal'
  };

  // 1. POST em /rest/v1/interessados
  const res = UrlFetchApp.fetch(interessadosUrl, {
    method: 'post',
    contentType: 'application/json',
    headers: headers,
    payload: JSON.stringify(payload),
    muteHttpExceptions: true
  });
  const status = res.getResponseCode();

  if (status >= 200 && status < 300) {
    Logger.log('Sucesso: Formulário e análise da IA gravados em interessados! Status: ' + status);
  } else {
    Logger.log('Erro ao gravar em interessados (' + status + '): ' + res.getContentText());
    throw new Error('Falha no envio para o Supabase (interessados): ' + res.getContentText());
  }

  // 2. POST em /rest/v1/lgpd_metadados
  const payloadLgpd = {
    interessado_id: interessadoId,
    data_verificacao: new Date().toISOString(),
    consentimento_lgpd: true
  };

  const resLgpd = UrlFetchApp.fetch(lgpdMetadadosUrl, {
    method: 'post',
    contentType: 'application/json',
    headers: headers,
    payload: JSON.stringify(payloadLgpd),
    muteHttpExceptions: true
  });
  const statusLgpd = resLgpd.getResponseCode();

  if (statusLgpd >= 200 && statusLgpd < 300) {
    Logger.log(
      'Sucesso: Consentimento LGPD gravado em lgpd_metadados (interessado_id=' +
        interessadoId +
        ')! Status: ' +
        statusLgpd
    );
  } else {
    Logger.log('Erro ao gravar em lgpd_metadados (' + statusLgpd + '): ' + resLgpd.getContentText());
    throw new Error('Falha no envio para o Supabase (lgpd_metadados): ' + resLgpd.getContentText());
  }
}

// ===== BACKUP / REGISTRO EM PLANILHA (GOOGLE SHEETS) =====
function getOrCreateScoresSpreadsheet() {
  const props = PropertiesService.getScriptProperties();
  let ss, sheetId = props.getProperty('SCORES_SHEET_ID');
  if (sheetId) {
    try { ss = SpreadsheetApp.openById(sheetId); } catch (e) { ss = null; }
  }
  if (!ss) {
    ss = SpreadsheetApp.create('Pet Score - Resultados');
    props.setProperty('SCORES_SHEET_ID', ss.getId());
    ss.getActiveSheet().appendRow(
      ['Data/Hora', 'Nome', 'Email', 'Score', 'Risco', 'Resumo', 'Pontos Positivos', 'Pontos Negativos']
    );
  }
  return ss;
}

function salvarResultadoSheet(namedValues, resultado) {
  try {
    const sheet = getOrCreateScoresSpreadsheet().getSheets()[0];
    const analise = resultado.analise_ia_detalhada || {};
    sheet.appendRow([
      new Date(),
      (namedValues['Nome Completo'] || [''])[0],
      (namedValues['Email'] || [''])[0],
      resultado.nivel_risco_ia_score,
      resultado.nivel_risco_ia,
      analise.resumo || '',
      (analise.pontos_positivos || []).join(' | '),
      (analise.pontos_negativos || []).join(' | ')
    ]);
  } catch (e) {
    Logger.log('Aviso: Não foi possível salvar na planilha Sheets: ' + e.toString());
  }
}

// ===== INSTALAÇÃO DO GATILHO AUTOMÁTICO =====
function configurarGatilho() {
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() === 'onFormSubmitInstalled') {
      ScriptApp.deleteTrigger(t);
    }
  });

  ScriptApp.newTrigger('onFormSubmitInstalled')
    .forForm(FormApp.openById(FORM_ID))
    .onFormSubmit()
    .create();

  Logger.log('Gatilho configurado com sucesso no formulário ' + FORM_ID);
}

// ===== EXCLUSÃO DE ARQUIVOS DO GOOGLE DRIVE (DIREITO AO ESQUECIMENTO - LGPD) =====
function excluirArquivosDrive(fileIds) {
  if (!Array.isArray(fileIds)) {
    return [];
  }
  const removidos = [];
  fileIds.forEach(function (rawId) {
    const fileId = String(rawId || '').trim();
    if (!fileId || fileId.length < 10) {
      return;
    }
    try {
      const file = DriveApp.getFileById(fileId);
      try {
        file.setSharing(DriveApp.Access.PRIVATE, DriveApp.Permission.NONE);
      } catch (shareErr) {
        Logger.log('Aviso ao revogar compartilhamento do arquivo ' + fileId + ': ' + shareErr.toString());
      }
      file.setTrashed(true);
      removidos.push(fileId);
      Logger.log('Arquivo do cartão de vacina enviado para a lixeira do Drive (LGPD): ' + fileId);
    } catch (err) {
      Logger.log('Erro ao excluir arquivo do Google Drive (' + fileId + '): ' + err.toString());
    }
  });
  return removidos;
}

function doPost(e) {
  try {
    const rawBody = e && e.postData && e.postData.contents ? e.postData.contents : '{}';
    const body = JSON.parse(rawBody);
    if (body && body.action === 'delete_drive_files') {
      const removidos = excluirArquivosDrive(body.file_ids || []);
      return ContentService.createTextOutput(
        JSON.stringify({ ok: true, removidos: removidos })
      ).setMimeType(ContentService.MimeType.JSON);
    }
    return ContentService.createTextOutput(
      JSON.stringify({ ok: false, error: 'Ação não reconhecida.' })
    ).setMimeType(ContentService.MimeType.JSON);
  } catch (err) {
    return ContentService.createTextOutput(
      JSON.stringify({ ok: false, error: err.toString() })
    ).setMimeType(ContentService.MimeType.JSON);
  }
}

// ===== TESTE MANUAL (SEM FORMULÁRIO REAL) =====
function testarComRespostaFicticia() {
  const respostasTeste = {
    'Nome Completo': ['Maria Teste da Silva'],
    'Email': ['maria.teste@example.com'],
    'Telefone': ['(11) 98765-4321'],
    'Já está interessado em algum animal que viu nas redes sociais? diga qual:': ['Bob (Cachorro)'],
    'Mora em:': ['Apartamento'],
    'Sua moradia é:': ['Alugada'],
    'Se alugada, o proprietário permite animais?': ['Sim'],
    'Sua residência é segura contra fuga do animal? (telas de proteção, portão ou muro fechado)': ['Sim'],
    'Possui Quintal ou área externa?': ['Não'],
    'Quantas pessoas moram com você?': ['2 a 4 pessoas'],
    'Todas estão de acordo com a adoção?': ['Sim'],
    'Quantas horas por dia o animal ficará sozinho?': ['4 a 6 horas'],
    'Qual valor mensal você consegue reservar para os cuidados do animal?': ['R$150 a R$300'],
    'O que motivou o desejo de adotar um animal agora?': ['Sempre quis ter um animal de estimação'],
    'Qual seria sua reação caso o animal tivesse um comportamento inesperado?': ['Teria paciência e buscaria entender a causa'],
    'Se o animal precisasse de um tratamento veterinário de custo alto, o que você faria?': ['Buscaria economizar ou parcelar para arcar com o tratamento'],
    'Consentimento (LGPD)': ['Declaro que tenho conhecimento e autorizo o tratamento dos meus dados pessoais conforme a LGPD.']
  };

  const respostasTexto = formatarRespostas(respostasTeste);
  Logger.log('Enviando para teste no Gemini...');
  let resultado;
  try {
    resultado = avaliarComGemini(respostasTexto);
    Logger.log('Resultado da IA recebido:\n' + JSON.stringify(resultado, null, 2));
  } catch (iaError) {
    Logger.log('Aviso: Falha ao chamar Gemini API no teste (' + iaError.toString() + '). Usando fallback para testar o Supabase...');
    resultado = {
      nivel_risco_ia_score: null,
      nivel_risco_ia: 'Medio',
      analise_ia_detalhada: {
        resumo: 'Avaliação da IA temporariamente indisponível no momento do envio. Realizar análise manual.',
        pontos_positivos: ['Aguardando análise da equipe'],
        pontos_negativos: ['Avaliação automática indisponível']
      }
    };
  }

  Logger.log('Enviando para Supabase...');
  enviarParaSupabase(respostasTeste, resultado);
  Logger.log('Teste concluído com sucesso!');
}
