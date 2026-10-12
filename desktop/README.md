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