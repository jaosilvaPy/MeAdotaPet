

# Interfaces, Hospedagem e Distribuição

Para manter o custo de infraestrutura da ONG estritamente em **zero**, o sistema adota uma separação física entre a interface do público e a interface da equipe.

## 1. Interface do Adotante (Público) 
* **Plataforma:** Formulário Online (Google Forms). 
* **Hospedagem:** Infraestrutura do Google. 
* **Domínio:** Link padrão do Google Forms. 
* **Responsabilidade:** Exibir catálogo de animais disponíveis, coletar os dados do formulário e possivelmente receber o upload de documentos necessários, delegando o processamento posterior à integração ou processo manual da equipe. Por enquanto, será mantido no Google Forms por ser mais conhecido e confiável para a ONG.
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