/**
 * =============================================================================
 * MeAdotaPet - Integração Google Forms -> Gemini AI -> Supabase
 * Com Balanceamento de Carga (Load Balance), Controle de Taxa via LockService
 * e Fila Persistente Anti-Pico (100% de Entrega com Análise da IA)
 * =============================================================================
 * Local de uso: Google Apps Script vinculado ao Formulário ou Planilha de Respostas.
 *
 * Fluxo de Execução:
 * 1. O candidato submete o formulário de adoção da ONG Abrace.
 * 2. O Apps Script captura as respostas no evento onSubmit.
 * 3. O escalonador via `LockService` reserva um slot de execução (Token Bucket /
 *    Pacing) e faz rotação Round-Robin entre chaves (`GEMINI_API_KEYS`) e
 *    modelos da família Gemini Flash para absorver picos de tráfego sem erro 429.
 * 4. Caso o pico ultrapasse a janela imediata de execução ou a API esteja
 *    momentaneamente indisponível, a submissão entra na Fila Persistente
 *    (`FILA_SUBMISSOES_IA`) e um gatilho automático em segundo plano conclui
 *    a avaliação da IA e o envio ao Supabase sem perder nenhum candidato.
 * 5. O script envia o cadastro completo + respostas brutas + avaliação da IA
 *    via HTTP POST (com retry automático) para `public.interessados` e grava
 *    o aceite em `public.lgpd_metadados`.
 *
 * Multi-Database (um projeto Supabase por ONG):
 *   O destino é escolhido por submissão, a partir da pergunta "ONG de destino"
 *   (pré-preenchida pelo link `<Web App>/exec?ong=<slug>`, ver doGet). Sem
 *   parâmetro, vale a ONG padrão (`ONG_SLUG`, padrão 'abrace'). Como a ONG faz
 *   parte das respostas, a fila anti-pico preserva o destino automaticamente.
 *   Docs: docs/ARQUITETURA_MULTI_BANCO.md
 *
 * Referência: ADR-05, Dicionário de Dados (docs/Dados/08 - Dicionário de Dados.md)
 * =============================================================================
 */

// ===== CONFIGURAÇÕES GERAIS E DE BALANCEAMENTO DE CARGA =====
const FORM_ID = '1tFE3808-YcHDMoZuesn4baJ1z4SiMqg0y5ofeM6nd4c';
const GEMINI_MODEL = 'gemini-flash-latest';

// Pool de modelos Flash para fallback automático caso um modelo específico sofra sobrecarga (503/429)
const GEMINI_MODELS_POOL = [
  'gemini-flash-latest',
  'gemini-2.5-flash',
  'gemini-2.0-flash'
];

// Controle de vazão (Rate Limiting Free Tier: 15 RPM = 1 requisição a cada 4.100 ms por chave)
const INTERVALO_BASE_GEMINI_MS = 4100;
const LIMITE_ESPERA_DIRETA_MS = 180000; // Até 3 minutos aguarda no próprio processo; acima disso vai para a fila persistente
const MAX_TENTATIVAS_FILA = 5;
const CHAVE_FILA_SUBMISSOES = 'FILA_SUBMISSOES_IA_V1';

// Credenciais (Recomendado: definir em Arquivo > Configurações do projeto > Propriedades do script)
function obterConfiguracoes() {
  const props = PropertiesService.getScriptProperties();

  const MINHA_CHAVE_GEMINI = 'SUA_GEMINI_API_KEY_AQUI';
  const MEU_SUPABASE_URL = 'https://SEU_PROJETO.supabase.co';
  const MEU_SUPABASE_KEY = 'SUA_ANON_KEY_AQUI';

  const propKey = (props.getProperty('GEMINI_API_KEY') || '').trim();
  const chaveUnica = propKey.indexOf('AIza') === 0 ? propKey : MINHA_CHAVE_GEMINI.trim();

  const multiplasChavesRaw = props.getProperty('GEMINI_API_KEYS') || '';
  const listaChaves = multiplasChavesRaw
    .split(',')
    .map(function (k) { return k.trim(); })
    .filter(function (k) { return k.indexOf('AIza') === 0; });

  if (listaChaves.length === 0 && chaveUnica && chaveUnica.indexOf('AIza') === 0) {
    listaChaves.push(chaveUnica);
  }

  return {
    // Banco da ABRACE (mantido nas propriedades já existentes do script)
    SUPABASE_URL: props.getProperty('SUPABASE_URL') || MEU_SUPABASE_URL,
    SUPABASE_ANON_KEY: props.getProperty('SUPABASE_ANON_KEY') || MEU_SUPABASE_KEY,
    // ONG usada quando a submissão não informa destino (padrão: 'abrace')
    ONG_SLUG: (props.getProperty('ONG_SLUG') || ONG_PADRAO).trim().toLowerCase(),
    GEMINI_API_KEY: chaveUnica,
    GEMINI_API_KEYS: listaChaves
  };
}

// ===== MULTI-DATABASE: UM PROJETO SUPABASE POR ONG =====
const ONG_PADRAO = 'abrace';
// Título da pergunta do formulário que guarda a ONG de destino (pode ser
// sobrescrito pela propriedade PERGUNTA_ONG). Deve ser pré-preenchida pelo link.
const PERGUNTA_ONG_PADRAO = 'ONG de destino';

// Bancos conhecidos. Somente chaves PÚBLICAS (anon / sb_publishable_), que são
// protegidas pelo RLS. A ABRACE usa SUPABASE_URL/SUPABASE_ANON_KEY das
// propriedades; outras ONGs podem ser incluídas/sobrescritas pela propriedade
// ONGS_SUPABASE (JSON: {"slug": {"nome": "...", "url": "...", "anonKey": "..."}}).
const ONGS_SUPABASE_PADRAO = {
  // Configure a URL e a chave pública (anon/publishable) via Propriedades do Script (ONGS_SUPABASE)
  // Exemplo:
  // 'bola-de-pelo': {
  //   nome: 'Bola de Pelo Fortaleza',
  //   url: 'https://SEU_PROJETO_BOLA_DE_PELO.supabase.co',
  //   anonKey: 'SUA_ANON_KEY_BOLA_DE_PELO'
  // }
};

function obterOngsSupabase() {
  const props = PropertiesService.getScriptProperties();
  const config = obterConfiguracoes();
  const ongs = {};
  ongs[ONG_PADRAO] = { nome: 'ABRACE', url: config.SUPABASE_URL, anonKey: config.SUPABASE_ANON_KEY };
  Object.keys(ONGS_SUPABASE_PADRAO).forEach(function (slug) {
    ongs[slug] = ONGS_SUPABASE_PADRAO[slug];
  });
  const extraRaw = props.getProperty('ONGS_SUPABASE');
  if (extraRaw) {
    try {
      const extra = JSON.parse(extraRaw);
      Object.keys(extra).forEach(function (slug) {
        ongs[String(slug).trim().toLowerCase()] = extra[slug];
      });
    } catch (err) {
      Logger.log('Aviso: propriedade ONGS_SUPABASE inválida (JSON): ' + err.toString());
    }
  }
  return ongs;
}

// Aceita o slug ('bola-de-pelo') ou o nome exibido ('Bola de Pelo Fortaleza')
function normalizarSlugOng(valor, ongs) {
  const texto = String(valor || '').trim().toLowerCase();
  if (!texto) return '';
  if (ongs[texto]) return texto;
  const porNome = Object.keys(ongs).filter(function (slug) {
    return String(ongs[slug].nome || '').trim().toLowerCase() === texto;
  });
  return porNome.length ? porNome[0] : '';
}

/**
 * Decide em qual banco a submissão será gravada.
 * Ordem: resposta da pergunta "ONG de destino" -> propriedade ONG_SLUG -> 'abrace'.
 */
function obterDestinoOng(namedValues) {
  const props = PropertiesService.getScriptProperties();
  const ongs = obterOngsSupabase();
  const pergunta = String(props.getProperty('PERGUNTA_ONG') || PERGUNTA_ONG_PADRAO).trim().toLowerCase();

  let informado = '';
  for (const chave in namedValues || {}) {
    if (String(chave).trim().toLowerCase() === pergunta) {
      const valor = namedValues[chave];
      informado = Array.isArray(valor) ? String(valor[0] || '') : String(valor || '');
      break;
    }
  }

  let slug = normalizarSlugOng(informado, ongs);
  if (informado && !slug) {
    Logger.log('Aviso: ONG de destino desconhecida ("' + informado + '"); usando a ONG padrão.');
  }
  if (!slug) slug = normalizarSlugOng(obterConfiguracoes().ONG_SLUG, ongs) || ONG_PADRAO;

  const ong = ongs[slug];
  if (!ong || !ong.url || !ong.anonKey) {
    throw new Error('Banco Supabase da ONG "' + slug + '" não está configurado no Apps Script.');
  }
  if (String(ong.anonKey).indexOf('sb_secret_') === 0) {
    throw new Error('A ONG "' + slug + '" está configurada com chave secreta; use apenas a chave pública.');
  }
  return { slug: slug, nome: ong.nome || slug, url: ong.url, anonKey: ong.anonKey };
}

const SYSTEM_PROMPT = `
Você é um assistente de triagem de uma ONG de proteção animal, especializada em adoção responsável de animais.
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

// ===== ESCALONADOR E BALANCEADOR DE CARGA (LOCK SERVICE + ROUND-ROBIN) =====
/**
 * Reserva atomicamente um slot de tempo para chamada à API Gemini e seleciona
 * a próxima chave disponível em Round-Robin. Libera o Lock imediatamente para
 * que dezenas de submissões simultâneas não bloqueiem umas às outras.
 */
function reservarSlotGemini() {
  const config = obterConfiguracoes();
  const chaves = config.GEMINI_API_KEYS;
  if (!chaves || chaves.length === 0) {
    throw new Error('GEMINI_API_KEY não configurada nas Propriedades do Script.');
  }

  const numChaves = Math.max(1, chaves.length);
  const intervaloEfetivoMs = Math.ceil(INTERVALO_BASE_GEMINI_MS / numChaves);

  const lock = LockService.getScriptLock();
  let obteveLock = false;
  try {
    obteveLock = lock.tryLock(10000);
  } catch (e) {
    obteveLock = false;
  }

  const agora = Date.now();
  let esperaMs = 0;
  let indiceChave = 0;

  if (obteveLock) {
    try {
      const props = PropertiesService.getScriptProperties();
      const proximoSlotSalvo = parseInt(props.getProperty('PROXIMO_SLOT_GEMINI_MS') || '0', 10);
      const rrSalvo = parseInt(props.getProperty('INDICE_RR_GEMINI') || '0', 10);

      const slotAlocado = Math.max(agora, proximoSlotSalvo);
      esperaMs = Math.max(0, slotAlocado - agora);
      indiceChave = rrSalvo % numChaves;

      props.setProperties({
        PROXIMO_SLOT_GEMINI_MS: String(slotAlocado + intervaloEfetivoMs),
        INDICE_RR_GEMINI: String((rrSalvo + 1) % 100000)
      });
    } finally {
      lock.releaseLock();
    }
  } else {
    // Caso o lock esteja sob alta contenção, aplica jitter aleatório para espalhar a carga
    esperaMs = Math.floor(Math.random() * 3500) + 500;
    indiceChave = Math.floor(Math.random() * numChaves);
  }

  return {
    apiKey: chaves[indiceChave],
    esperaMs: esperaMs,
    indiceChave: indiceChave
  };
}

// ===== FILA PERSISTENTE ANTI-PICO (GARANTIA DE 100% DE ANÁLISE IA) =====
function enfileirarSubmissaoParaIA(namedValues, motivo) {
  const lock = LockService.getScriptLock();
  lock.waitLock(15000);
  try {
    const props = PropertiesService.getScriptProperties();
    const filaRaw = props.getProperty(CHAVE_FILA_SUBMISSOES);
    const fila = filaRaw ? JSON.parse(filaRaw) : [];

    fila.push({
      namedValues: namedValues,
      tentativas: 0,
      criadoEm: new Date().toISOString(),
      ultimoMotivo: String(motivo || 'Pico de tráfego')
    });

    props.setProperty(CHAVE_FILA_SUBMISSOES, JSON.stringify(fila));
    Logger.log(
      'Submissão enfileirada com segurança para análise da IA (Total na fila: ' +
        fila.length +
        '). Motivo: ' +
        motivo
    );
  } finally {
    lock.releaseLock();
  }

  garantirGatilhoFilaIA();
}

function garantirGatilhoFilaIA() {
  try {
    const triggers = ScriptApp.getProjectTriggers();
    const jaExiste = triggers.some(function (t) {
      return t.getHandlerFunction() === 'processarFilaSubmissoesIA';
    });
    if (!jaExiste) {
      ScriptApp.newTrigger('processarFilaSubmissoesIA')
        .timeBased()
        .everyMinutes(1)
        .create();
      Logger.log('Gatilho de drenagem de fila (processarFilaSubmissoesIA) ativado.');
    }
  } catch (err) {
    Logger.log('Aviso ao verificar/criar gatilho de fila: ' + err.toString());
  }
}

function removerGatilhoFilaSeVazia() {
  try {
    ScriptApp.getProjectTriggers().forEach(function (t) {
      if (t.getHandlerFunction() === 'processarFilaSubmissoesIA') {
        ScriptApp.deleteTrigger(t);
      }
    });
  } catch (err) {
    Logger.log('Aviso ao limpar gatilho de fila: ' + err.toString());
  }
}

/**
 * Processa em segundo plano os formulários retidos durante picos extremos de tráfego,
 * respeitando o limite de requisições por minuto da API Gemini até zerar a fila.
 */
function processarFilaSubmissoesIA() {
  const inicioExecucao = Date.now();
  const TEMPO_MAXIMO_WORKER_MS = 240000; // 4 minutos por ciclo de worker

  while (Date.now() - inicioExecucao < TEMPO_MAXIMO_WORKER_MS) {
    let itemFila = null;
    let tamanhoRestante = 0;

    const lock = LockService.getScriptLock();
    if (!lock.tryLock(5000)) {
      break;
    }
    try {
      const props = PropertiesService.getScriptProperties();
      const filaRaw = props.getProperty(CHAVE_FILA_SUBMISSOES);
      const fila = filaRaw ? JSON.parse(filaRaw) : [];
      if (fila.length === 0) {
        removerGatilhoFilaSeVazia();
        return;
      }
      itemFila = fila.shift();
      tamanhoRestante = fila.length;
      props.setProperty(CHAVE_FILA_SUBMISSOES, JSON.stringify(fila));
    } finally {
      lock.releaseLock();
    }

    if (!itemFila) {
      break;
    }

    const namedValues = itemFila.namedValues || {};
    const respostasTexto = formatarRespostas(namedValues);

    try {
      const resultadoIA = avaliarComGemini(respostasTexto, 1, true);
      enviarParaSupabase(namedValues, resultadoIA);
      salvarResultadoSheet(namedValues, resultadoIA);
      Logger.log('Item da fila processado e salvo no Supabase com análise da IA! Restantes: ' + tamanhoRestante);
    } catch (err) {
      itemFila.tentativas = (itemFila.tentativas || 0) + 1;
      itemFila.ultimoMotivo = err.toString();

      if (itemFila.tentativas < MAX_TENTATIVAS_FILA) {
        // Devolve para a fila para tentar no próximo minuto
        const lockRequeue = LockService.getScriptLock();
        lockRequeue.waitLock(10000);
        try {
          const props = PropertiesService.getScriptProperties();
          const filaAtual = JSON.parse(props.getProperty(CHAVE_FILA_SUBMISSOES) || '[]');
          filaAtual.push(itemFila);
          props.setProperty(CHAVE_FILA_SUBMISSOES, JSON.stringify(filaAtual));
        } finally {
          lockRequeue.releaseLock();
        }
        Utilities.sleep(4500);
      } else {
        // Após esgotar todas as 5 rodadas de fila, salva no Supabase com aviso para não perder o candidato
        Logger.log('Limite máximo de ciclos da fila atingido; salvando com fallback de segurança: ' + err.toString());
        const fallbackIA = criarResultadoFallbackIA();
        enviarParaSupabase(namedValues, fallbackIA);
        salvarResultadoSheet(namedValues, fallbackIA);
      }
    }
  }
}

function criarResultadoFallbackIA() {
  return {
    nivel_risco_ia_score: null,
    nivel_risco_ia: 'Medio',
    analise_ia_detalhada: {
      resumo: 'Avaliação da IA temporariamente indisponível no momento do envio. Realizar análise manual.',
      pontos_positivos: ['Aguardando análise da equipe'],
      pontos_negativos: ['Avaliação automática indisponível']
    }
  };
}

// ===== GATILHO PRINCIPAL (onSubmit) =====
function onFormSubmitInstalled(e) {
  try {
    const namedValues = extrairRespostas(e);
    const respostasTexto = formatarRespostas(namedValues);

    // 1. Verifica slot no balanceador de carga
    let slot;
    try {
      slot = reservarSlotGemini();
    } catch (configErr) {
      Logger.log('Aviso de configuração Gemini: ' + configErr.toString());
      slot = { apiKey: null, esperaMs: 0, indiceChave: 0 };
    }

    // Se a fila imediata ultrapassar a janela segura do processo (pico massivo),
    // enfileira imediatamente para processamento garantido em segundo plano
    if (slot.esperaMs > LIMITE_ESPERA_DIRETA_MS) {
      enfileirarSubmissaoParaIA(
        namedValues,
        'Pico de tráfego (espera estimada de ' + Math.round(slot.esperaMs / 1000) + 's)'
      );
      return;
    }

    if (slot.esperaMs > 0) {
      Utilities.sleep(slot.esperaMs);
    }

    // 2. Processa a avaliação com a IA (com balanceamento de modelos e retry exponencial)
    let resultadoIA;
    try {
      resultadoIA = avaliarComGemini(respostasTexto, 1, true, slot.apiKey);
    } catch (iaError) {
      const msgErro = iaError.toString();
      Logger.log('Aviso ao chamar Gemini API no envio imediato: ' + msgErro);

      // Se a falha foi por limite de taxa (429) ou sobrecarga temporária (503/timeout),
      // coloca na fila persistente para garantir que o candidato receba a análise real da IA!
      if (
        msgErro.indexOf('429') !== -1 ||
        msgErro.indexOf('503') !== -1 ||
        msgErro.indexOf('RESOURCE_EXHAUSTED') !== -1 ||
        msgErro.indexOf('Timed out') !== -1
      ) {
        enfileirarSubmissaoParaIA(namedValues, msgErro);
        return;
      }

      resultadoIA = criarResultadoFallbackIA();
    }

    // 3. Envia para as tabelas `interessados` e `lgpd_metadados` do Supabase
    enviarParaSupabase(namedValues, resultadoIA);

    // 4. Salva cópia na planilha do Google Sheets (backup/auditoria)
    salvarResultadoSheet(namedValues, resultadoIA);

  } catch (err) {
    Logger.log('Erro crítico no onFormSubmitInstalled: ' + err.toString());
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
    if (pergunta === '_webhook_drive_url') continue;
    const valor = namedValues[pergunta];
    const linhaValor = Array.isArray(valor) ? valor.join(', ') : String(valor);
    texto += `- ${pergunta}: ${linhaValor}\n`;
  }
  return texto;
}

// ===== AVALIAÇÃO COM A API DO GEMINI (COM FALLBACK DE MODELOS E BACKOFF) =====
function avaliarComGemini(respostasTexto, tentativa, usarSlotControlado, apiKeyForcada) {
  tentativa = tentativa || 1;
  const config = obterConfiguracoes();

  let apiKey = apiKeyForcada;
  if (!apiKey) {
    if (usarSlotControlado) {
      const slot = reservarSlotGemini();
      if (slot.esperaMs > 0 && slot.esperaMs <= 30000) {
        Utilities.sleep(slot.esperaMs);
      }
      apiKey = slot.apiKey;
    } else {
      apiKey = (config.GEMINI_API_KEYS && config.GEMINI_API_KEYS[0]) || String(config.GEMINI_API_KEY || '').trim();
    }
  }

  if (!apiKey || apiKey.indexOf('AIza') !== 0) {
    throw new Error('GEMINI_API_KEY não configurada nas Propriedades do Script.');
  }

  // Rotaciona entre os modelos Flash disponíveis em caso de retentativa (Load Balance entre modelos)
  const modeloAtual = GEMINI_MODELS_POOL[(tentativa - 1) % GEMINI_MODELS_POOL.length] || GEMINI_MODEL;
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${modeloAtual}:generateContent`;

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

  // Retry com Exponential Backoff + Jitter + Troca de Modelo/Chave para 503 ou 429
  if ((code === 503 || code === 429) && tentativa < 5) {
    const jitterMs = Math.floor(Math.random() * 1200);
    const backoffMs = Math.pow(2, tentativa) * 2000 + jitterMs;
    Utilities.sleep(backoffMs);
    const proximaChave =
      config.GEMINI_API_KEYS && config.GEMINI_API_KEYS.length > 1
        ? config.GEMINI_API_KEYS[tentativa % config.GEMINI_API_KEYS.length]
        : apiKey;
    return avaliarComGemini(respostasTexto, tentativa + 1, false, proximaChave);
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

// ===== REQUISIÇÃO HTTP COM RETRY AUTOMÁTICO PARA O SUPABASE =====
function fetchSupabaseComRetry(url, options, maxTentativas) {
  maxTentativas = maxTentativas || 3;
  let ultimaResposta = null;
  for (let t = 1; t <= maxTentativas; t++) {
    ultimaResposta = UrlFetchApp.fetch(url, options);
    const status = ultimaResposta.getResponseCode();
    if (status >= 200 && status < 300) {
      return ultimaResposta;
    }
    if ((status === 429 || status >= 500) && t < maxTentativas) {
      Utilities.sleep(t * 1500 + Math.floor(Math.random() * 500));
      continue;
    }
    break;
  }
  return ultimaResposta;
}

// ===== ENVIO DE DADOS PARA O SUPABASE =====
function enviarParaSupabase(namedValues, resultadoIA) {
  // Multi-Database: cada ONG tem o próprio projeto Supabase
  const destino = obterDestinoOng(namedValues);
  Logger.log('Destino da submissão: ' + destino.nome + ' (' + destino.slug + ')');

  // Normaliza a URL base do REST para montar os endpoints de `interessados` e `lgpd_metadados`
  let baseRestUrl = String(destino.url).trim().replace(/\/+$/, '');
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
    status_triagem: 'pendente',
    // O banco resolve ong_id a partir do slug (trigger public.sync_ong_slug)
    ong_slug: destino.slug
  };

  const headers = {
    'apikey': destino.anonKey,
    'Authorization': 'Bearer ' + destino.anonKey,
    'Prefer': 'return=minimal'
  };

  // 1. POST em /rest/v1/interessados (com retry automático contra picos de rede)
  const res = fetchSupabaseComRetry(interessadosUrl, {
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

  const resLgpd = fetchSupabaseComRetry(lgpdMetadadosUrl, {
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
      ['Data/Hora', 'Nome', 'Email', 'Score', 'Risco', 'Resumo', 'Pontos Positivos', 'Pontos Negativos', 'ONG']
    );
  }
  return ss;
}

function salvarResultadoSheet(namedValues, resultado) {
  try {
    const sheet = getOrCreateScoresSpreadsheet().getSheets()[0];
    const analise = resultado.analise_ia_detalhada || {};
    let ongSlug = '';
    try {
      ongSlug = obterDestinoOng(namedValues).slug;
    } catch (ongErr) {
      ongSlug = 'desconhecida';
    }
    sheet.appendRow([
      new Date(),
      (namedValues['Nome Completo'] || [''])[0],
      (namedValues['Email'] || [''])[0],
      resultado.nivel_risco_ia_score,
      resultado.nivel_risco_ia,
      analise.resumo || '',
      (analise.pontos_positivos || []).join(' | '),
      (analise.pontos_negativos || []).join(' | '),
      ongSlug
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

// ===== LINK PÚBLICO POR ONG: <URL do Web App>/exec?ong=bola-de-pelo =====
/**
 * O Google Forms não repassa parâmetros da URL para o gatilho onSubmit.
 * Por isso o link divulgado é o do Web App: ele valida `?ong=` e redireciona
 * para o formulário com a pergunta "ONG de destino" já preenchida.
 * Requer a propriedade FORM_ENTRY_ONG (ex.: entry.123456789), obtida em
 * Formulário > ⋮ > "Gerar link pré-preenchido".
 */
function doGet(e) {
  const props = PropertiesService.getScriptProperties();
  const ongs = obterOngsSupabase();
  const pedido = e && e.parameter ? e.parameter.ong : '';
  const slug =
    normalizarSlugOng(pedido, ongs) ||
    normalizarSlugOng(obterConfiguracoes().ONG_SLUG, ongs) ||
    ONG_PADRAO;

  let destino = FormApp.openById(FORM_ID).getPublishedUrl();
  const entryOng = String(props.getProperty('FORM_ENTRY_ONG') || '').trim();
  if (/^entry\.\d+$/.test(entryOng)) {
    destino +=
      (destino.indexOf('?') === -1 ? '?' : '&') +
      'usp=pp_url&' + entryOng + '=' + encodeURIComponent(slug);
  } else {
    Logger.log('Aviso: FORM_ENTRY_ONG não configurada; o formulário abrirá sem a ONG pré-preenchida.');
  }

  const hrefSeguro = destino.replace(/&/g, '&amp;').replace(/"/g, '&quot;');
  return HtmlService.createHtmlOutput(
    '<script>window.top.location.href = ' + JSON.stringify(destino) + ';</script>' +
      '<p style="font-family:sans-serif">Abrindo o formulário de adoção... ' +
      '<a href="' + hrefSeguro + '" target="_top">Clique aqui se não abrir.</a></p>'
  ).setTitle('Formulário de adoção');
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
    resultado = criarResultadoFallbackIA();
  }

  Logger.log('Enviando para Supabase...');
  enviarParaSupabase(respostasTeste, resultado);
  Logger.log('Teste concluído com sucesso!');
}
