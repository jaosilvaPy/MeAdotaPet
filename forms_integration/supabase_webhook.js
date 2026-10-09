/**
 * Arquivo de Integração: Google Forms -> Supabase
 * 
 * Local de uso: Este código deve ser copiado e colado no Editor de Apps Script 
 * da Planilha vinculada ao Google Forms.
 * 
 * Referência: Pendência "01 - Integração Google Forms com Supabase" e ADR-05.
 */

function onSubmit(e) {
  // 1. Configurações da API do Supabase (Substitua pelas suas credenciais)
  //    Mesmas variáveis do arquivo .env.example na raiz do projeto.
  const SUPABASE_URL = "https://SEU_PROJETO.supabase.co/rest/v1/interessados";
  const SUPABASE_ANON_KEY = "SUA_CHAVE_ANON_KEY_AQUI";
  
  try {
    // 2. Extrai os dados do envio do formulário
    // e.namedValues contém as perguntas do Forms como chaves e as respostas como valores (em array)
    const respostas = e.namedValues;

    // Auxiliar: primeira resposta de uma pergunta (ou null se vazia)
    const primeiro = (pergunta) => {
      const valores = respostas[pergunta];
      const valor = valores && valores[0] ? String(valores[0]).trim() : "";
      return valor === "" ? null : valor;
    };

    // 3. Monta o payload (JSON) para a tabela `interessados`
    // ATENÇÃO: Ajuste os nomes das perguntas abaixo para baterem EXATAMENTE
    // com os títulos usados no Google Forms (docs/12 - Formulário Abrace).
    const payload = {
      nome: primeiro("Nome Completo"),
      email: primeiro("Email") || primeiro("Endereço de e-mail"),
      telefone: primeiro("Telefone"),
      animal_interesse: primeiro(
        "Já está interessado em algum animal que viu nas redes sociais? diga qual:"
      ),
      // Todas as perguntas/respostas ficam no JSONB (chave = título da pergunta)
      respostas_formulario: respostas,
      // Status iniciais da esteira de triagem
      status: "em_analise",
      status_triagem: "pendente"
    };

    // 4. Configura as opções da requisição HTTP POST
    const options = {
      method: "post",
      contentType: "application/json",
      headers: {
        "apikey": SUPABASE_ANON_KEY,
        "Authorization": "Bearer " + SUPABASE_ANON_KEY,
        "Prefer": "return=minimal" // Opcional, reduz tráfego de resposta
      },
      payload: JSON.stringify(payload)
    };
    
    // 5. Envia a requisição para a API REST do Supabase
    // (o protocolo é gerado automaticamente por trigger no banco)
    const response = UrlFetchApp.fetch(SUPABASE_URL, options);
    Logger.log("Enviado com sucesso: " + response.getContentText());

  } catch (error) {
    // Em caso de falha, o erro ficará registrado nos logs de execução do Apps Script
    Logger.log("Erro ao enviar dados para o Supabase: " + error.toString());
  }
}
