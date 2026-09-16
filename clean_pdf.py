import os
import re

base_dir = r"C:\Users\João Gabriel\OneDrive\Documentos\Segundo Cerebro\Projeto\Sistema_Adocao_ONG"

def process_file(rel_path, replacements=None, drop_patterns=None):
    full_path = os.path.join(base_dir, rel_path)
    if not os.path.exists(full_path):
        return
    with open(full_path, "r", encoding="utf-8") as f:
        content = f.read()

    if replacements:
        for old, new in replacements:
            content = content.replace(old, new)

    if drop_patterns:
        lines = content.split('\n')
        new_lines = []
        for line in lines:
            if not any(re.search(pat, line, re.IGNORECASE) for pat in drop_patterns):
                new_lines.append(line)
        content = '\n'.join(new_lines)

    # Some multiline regex removals specifically for ADR and API sections
    content = re.sub(r"\*\*ADR-02: Por que optamos por ler o PDF da Polícia Federal em vez de buscar uma API de terceiros\?\*\*.*?\(desde que seguindo o descarte imediato pela LGPD\)\.\n", "", content, flags=re.DOTALL)
    content = re.sub(r"## 1\. Processamento de Antecedentes Criminais \(Background Check\).*?\(\"catraca\" de segurança\)\.", "", content, flags=re.DOTALL)

    with open(full_path, "w", encoding="utf-8") as f:
        f.write(content)

# 06 - Segurança e Privacidade
process_file(r"Qualidade e Seguranca\06 - Segurança e Privacidade.md", 
             replacements=[(", especialmente lidando com antecedentes criminais.", ".")],
             drop_patterns=[r"Falha no Parsing", r"status_antecedentes", r"O upload do PDF falha na metade", r"Não deve ser criado o registro do .* até o PDF subir"])

# 02 - Banco de Dados
process_file(r"Dados\02 - Banco de Dados.md", 
             replacements=[("Registra status de antecedentes, código de validação da PF, data de verificação e consentimento LGPD. Armazenamento perene do status; exclusão imediata do arquivo PDF.", "Registra data de verificação e consentimento LGPD.")])

# 04 - Regras e LGPD
process_file(r"Produto e Negocio\04 - Regras e LGPD.md", 
             replacements=[(" (especialmente em relação à checagem de antecedentes)", "")],
             drop_patterns=[r"Validação de Antecedentes", r"NADA CONSTA", r"Exceções \(Homônimos\)", r"Validade do Documento: A certidão", r"PDF de Antecedentes Criminais: Fica retido"])

# 03 - API e Serviços (handled by multiline regex in function)
process_file(r"Arquitetura e Backend\03 - API e Serviços.md")

# 05 - ADRs
process_file(r"Arquitetura e Backend\05 - Decisões Arquiteturais (ADRs).md",
             replacements=[(", além de ter ferramentas nativas de Storage para os PDFs da Polícia Federal", "")])

# 08 - Dicionário de Dados
process_file(r"Dados\08 - Dicionário de Dados.md",
             drop_patterns=[r"status_antecedentes", r"codigo_validacao_pf"])

# 07 - Fluxos de Usuário
process_file(r"Produto e Negocio\07 - Fluxos de Usuário.md",
             drop_patterns=[r"Anexa o PDF de Antecedentes Criminais"])

# 09 - Autenticação e Controle de Acesso
process_file(r"Arquitetura e Backend\09 - Autenticação e Controle de Acesso.md",
             replacements=[(" e fazer **upload (POST)** do PDF no Storage", "")])

# 11 - Interfaces e Hospedagem
process_file(r"Arquitetura e Backend\11 - Interfaces e Hospedagem.md",
             drop_patterns=[r"semáforo.*background check"])

print("Doc cleanup complete.")
