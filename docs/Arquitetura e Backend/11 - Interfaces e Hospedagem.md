

# Interfaces, Hospedagem e Distribuição

Para manter o custo de infraestrutura da ONG estritamente em **zero**, o sistema adota uma separação física entre a interface do público e a interface da equipe.

## 1. Interface do Adotante (Público) 
* **Plataforma:** Aplicação Web (Single Page Application). 
* **Hospedagem:** Camada gratuita da Vercel (ou Cloudflare Pages). 
* **Domínio:** Subdomínio gratuito fornecido pela plataforma (ex: `ong-meadota.vercel.app`), com HTTPS nativo. 
* **Responsabilidade:** Exibir catálogo de animais disponíveis, coletar os dados do formulário dinâmico e fazer o upload do PDF de Antecedentes Criminais diretamente para o Supabase Storage. ## 2. Interface da Equipe (Gestão da ONG)
## 2. Interface da Equipe (Gestão da ONG) 
* **Plataforma:** Aplicativo Desktop (Windows `.exe`).
* * **Tecnologia Sugerida:** Python com bibliotecas de interface gráfica (ex: CustomTkinter, PyQt ou Flet) compilado via PyInstaller. 
* **Hospedagem:** Nenhuma. Roda localmente (on-premise) nos computadores físicos da sede da ONG ou nos notebooks dos voluntários autorizados. 
* **Responsabilidade:** 
* Autenticação via Supabase Auth (Magic Link ou Email/Senha). 
* Consumo da API do Supabase para listar solicitações pendentes. 
* Exibição do "semáforo" de segurança do *background check* (resultado da leitura do PDF). 
* Aprovação ou reprovação manual dos perfis. 
* **Vantagem de Segurança:** Por ser um `.exe` fechado e distribuído internamente, reduz a superfície de ataque que um painel web aberto na internet sofreria, além de não expor as rotas administrativas para *scanners* web.