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
  const SUPABASE_URL = "https://SEU_PROJETO.supabase.co/rest/v1/adotantes";
  const SUPABASE_ANON_KEY = "SUA_CHAVE_ANON_KEY_AQUI";
  
  try {
    // 2. Extrai os dados do envio do formulário
    // e.namedValues contém as perguntas do Forms como chaves e as respostas como valores (em array)
    const respostas = e.namedValues;
    
    // 3. Monta o payload (JSON) para o banco de dados
    // ATENÇÃO: As chaves do objeto abaixo devem corresponder EXATAMENTE 
    // aos nomes das colunas na sua tabela 'adotantes' no Supabase.
    const payload = {
      // Exemplos de mapeamento:
      // nome_completo: respostas["Qual o seu nome completo?"][0],
      // email: respostas["Endereço de e-mail"][0],
      // telefone: respostas["WhatsApp para contato"][0],
      // data_nascimento: respostas["Data de Nascimento"][0]
      // Adicione os demais campos conforme o Dicionário de Dados...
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
    const response = UrlFetchApp.fetch(SUPABASE_URL, options);
    Logger.log("Enviado com sucesso: " + response.getContentText());

  } catch (error) {
    // Em caso de falha, o erro ficará registrado nos logs de execução do Apps Script
    Logger.log("Erro ao enviar dados para o Supabase: " + error.toString());
  }
}
