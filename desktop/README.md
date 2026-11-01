# MeAdotaPet Desktop

Aplicativo desktop para a equipe da ONG acompanhar formulários, animais e análises de adoção.

## Executar

```powershell
py -3 -m pip install -r requirements.txt
py -3 app.py
```

O projeto usa PySide6. Sem um `.env` preenchido, o aplicativo inicia em modo mock com dados fictícios. Integrações externas ficam em `services/`.

## Configuração do Supabase

1. Na raiz do repositório, copie `.env.example` para `.env` (ou crie `desktop/.env`) e preencha:
   - `SUPABASE_URL`: Project Settings > API > Project URL
   - `SUPABASE_ANON_KEY`: Project Settings > API > anon public
2. Rode a migration do schema (fonte: `docs/Dados/08 - Dicionário de Dados.md`):
   abra o SQL Editor do Supabase e execute o arquivo
   `supabase/migrations/20261009000000_create_dicionario_de_dados_schema.sql`
   (cria `interessados`, `animais`, `lgpd_metadados`, `usuarios_ong`, políticas RLS e o bucket `animais`).
3. Valide a conexão e as consultas:

   ```powershell
   py -3 scripts\testar_conexao.py
   ```

   O script apenas consulta (SELECT/COUNT) e diz, tabela a tabela, se a leitura
   está funcionando ou se falta rodar a migration / fazer login.

Sem `.env` (ou com os valores de exemplo), tudo continua rodando em modo mock.

## Estrutura

- `app.py`: entrada da aplicação e navegação entre telas.
- `qt_app.py`: janela, navegação e telas complementares PySide6.
- `screens/home.py`: tela principal de visão geral.
- `services/`: integrações com Supabase e outros serviços.
- `assets/`: imagens, ícones e demais recursos visuais.

## Integração Google Forms -> Gemini AI -> Supabase (`LockService` e Fila Anti-Pico)

A ingestão pública dos formulários de adoção ocorre via Google Apps Script no arquivo [`../forms_integration/supabase_webhook.js`](../forms_integration/supabase_webhook.js) (documentado em detalhes em [`../forms_integration/README.md`](../forms_integration/README.md)):

- **Onde foi implementado:** diretamente em [`forms_integration/supabase_webhook.js`](../forms_integration/supabase_webhook.js), nas funções `reservarSlotGemini()`, `avaliarComGemini()`, `enfileirarSubmissaoParaIA()` e `processarFilaSubmissoesIA()`.
- **O que o `LockService` faz:** utiliza `LockService.getScriptLock()` junto ao `PropertiesService` para reservar atomicamente slots de tempo (`4.100 ms` por chave para respeitar os 15 RPM gratuitos do Gemini) e alternar em *Round-Robin* entre chaves (`GEMINI_API_KEYS`) e modelos da família Flash (`gemini-flash-latest`, `gemini-2.5-flash`, `gemini-2.0-flash`), liberando o lock imediatamente antes do `Utilities.sleep()` para não bloquear execuções concorrentes.
- **Garantia de 100% de Análise da IA em Picos:** caso um pico massivo de envios simultâneos ultrapasse a janela imediata de execução (`180s`) ou atinja rate-limit temporário (`HTTP 429`/`503`), a submissão é armazenada na fila persistente `FILA_SUBMISSOES_IA_V1` e processada em segundo plano por um gatilho automático de 1 minuto (`processarFilaSubmissoesIA`), garantindo que 100% dos candidatos sejam salvos em `public.interessados` e `public.lgpd_metadados` com o parecer completo da IA.
