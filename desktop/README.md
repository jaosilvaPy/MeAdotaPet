# MeAdotaPet Desktop

Aplicativo desktop para a equipe da ONG acompanhar formulários, animais e análises de adoção.

## Executar

```powershell
py -3 -m pip install -r requirements.txt
py -3 app.py
```

O projeto usa PySide6. Sem um `.env` preenchido, o aplicativo inicia em modo mock com dados fictícios. Integrações externas ficam em `services/`.

## Estrutura

- `app.py`: entrada da aplicação e navegação entre telas.
- `qt_app.py`: janela, navegação e telas complementares PySide6.
- `screens/home.py`: tela principal de visão geral.
- `services/`: integrações com Supabase e outros serviços.
- `assets/`: imagens, ícones e demais recursos visuais.