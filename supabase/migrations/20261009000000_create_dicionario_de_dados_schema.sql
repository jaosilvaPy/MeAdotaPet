-- =============================================================================
-- Migração: Schema do Dicionário de Dados (docs/Dados/08 - Dicionário de Dados)
-- Tabelas: interessados, animais, lgpd_metadados, usuarios_ong
-- Observação: as migrations antigas (perfil_interessado / animais_adocao) não
-- foram aplicadas a este banco; este script é o fonte único do schema atual.
-- Idempotente: pode ser executado mais de vez no SQL Editor sem erro.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. interessados (Processos de Adoção e Triagem)
--    Recebe os envios do Google Forms (INSERT anônimo via webhook) e é lido
--    pelo app Desktop após o login da equipe.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.interessados (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    protocolo TEXT UNIQUE,
    nome TEXT NOT NULL,
    email TEXT NOT NULL,
    telefone TEXT NOT NULL,
    animal_interesse TEXT,
    animal_detalhes TEXT,
    respostas_formulario JSONB DEFAULT '{}'::jsonb,
    nivel_risco_ia_score INTEGER CHECK (
        nivel_risco_ia_score IS NULL
        OR (nivel_risco_ia_score >= 0 AND nivel_risco_ia_score <= 100)
    ),
    nivel_risco_ia TEXT,
    analise_ia_detalhada JSONB,
    status_triagem TEXT NOT NULL DEFAULT 'pendente',
    status TEXT NOT NULL DEFAULT 'em_analise',
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE public.interessados IS
    'Processos de adoção/triagem. Chaves de respostas_formulario conforme o Formulário Abrace (docs/12).';

-- Sequência para o protocolo amigável (ex.: 202600001)
CREATE SEQUENCE IF NOT EXISTS public.interessados_protocolo_seq;

CREATE OR REPLACE FUNCTION public.gerar_protocolo_interessado()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    IF NEW.protocolo IS NULL OR NEW.protocolo = '' THEN
        NEW.protocolo := to_char(NOW(), 'YYYY')
            || lpad(nextval('public.interessados_protocolo_seq')::text, 5, '0');
    END IF;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_gerar_protocolo_interessado ON public.interessados;
CREATE TRIGGER trg_gerar_protocolo_interessado
    BEFORE INSERT ON public.interessados
    FOR EACH ROW
    EXECUTE FUNCTION public.gerar_protocolo_interessado();

-- -----------------------------------------------------------------------------
-- 2. animais (Animais para Adoção — controle interno da ONG)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.animais (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nome TEXT NOT NULL,
    especie TEXT NOT NULL,
    status_disponibilidade BOOLEAN NOT NULL DEFAULT TRUE,
    castrado BOOLEAN NOT NULL DEFAULT FALSE,
    historico_vacinas JSONB NOT NULL DEFAULT '[]'::jsonb,
    data_entrada DATE,
    foto_url TEXT,
    tutor_temporario_nome TEXT,
    tutor_temporario_telefone TEXT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE public.animais IS 'Pets da ONG; visível apenas no painel interno (app Desktop).';

-- -----------------------------------------------------------------------------
-- 3. lgpd_metadados (Validação LGPD e auditoria)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.lgpd_metadados (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    interessado_id UUID NOT NULL REFERENCES public.interessados(id) ON DELETE CASCADE,
    data_verificacao TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    consentimento_lgpd BOOLEAN NOT NULL CHECK (consentimento_lgpd = TRUE)
);

COMMENT ON TABLE public.lgpd_metadados IS
    'Auditoria de consentimento LGPD; o CHECK exige consentimento_lgpd = TRUE.';

-- -----------------------------------------------------------------------------
-- 4. usuarios_ong (Equipe/Gestores — vinculada ao Supabase Auth)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.usuarios_ong (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    nome TEXT NOT NULL,
    cargo TEXT,
    role TEXT NOT NULL DEFAULT 'atendente',
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    deve_redefinir_senha BOOLEAN NOT NULL DEFAULT TRUE,
    solicitou_redefinicao_senha BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

ALTER TABLE public.usuarios_ong
    ADD COLUMN IF NOT EXISTS ativo BOOLEAN NOT NULL DEFAULT TRUE,
    ADD COLUMN IF NOT EXISTS deve_redefinir_senha BOOLEAN NOT NULL DEFAULT TRUE,
    ADD COLUMN IF NOT EXISTS solicitou_redefinicao_senha BOOLEAN NOT NULL DEFAULT FALSE;

-- -----------------------------------------------------------------------------
-- Row Level Security (conforme docs/Arquitetura e Backend/09 - Autenticação)
--   * anon (webhook Google Forms): apenas INSERT em interessados/lgpd_metadados.
--   * authenticated (equipe logada no Desktop): leitura e gestão.
--   * service_role (Edge Functions): bypassa o RLS.
-- -----------------------------------------------------------------------------
ALTER TABLE public.interessados ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.animais ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.lgpd_metadados ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.usuarios_ong ENABLE ROW LEVEL SECURITY;

-- interessados: webhook insere; equipe lê e atualiza
DROP POLICY IF EXISTS "Webhook do formulário insere submissões" ON public.interessados;
CREATE POLICY "Webhook do formulário insere submissões"
    ON public.interessados FOR INSERT
    TO anon
    WITH CHECK (true);

DROP POLICY IF EXISTS "Equipe lê submissões" ON public.interessados;
CREATE POLICY "Equipe lê submissões"
    ON public.interessados FOR SELECT
    TO authenticated
    USING (true);

DROP POLICY IF EXISTS "Equipe atualiza submissões" ON public.interessados;
CREATE POLICY "Equipe atualiza submissões"
    ON public.interessados FOR UPDATE
    TO authenticated
    USING (true)
    WITH CHECK (true);

DROP POLICY IF EXISTS "Equipe cadastra submissões manualmente" ON public.interessados;
CREATE POLICY "Equipe cadastra submissões manualmente"
    ON public.interessados FOR INSERT
    TO authenticated
    WITH CHECK (true);

DROP POLICY IF EXISTS "Equipe exclui submissões sob requisição (LGPD)" ON public.interessados;
CREATE POLICY "Equipe exclui submissões sob requisição (LGPD)"
    ON public.interessados FOR DELETE
    TO authenticated
    USING (true);

-- animais: somente a equipe autenticada
DROP POLICY IF EXISTS "Equipe gerencia animais" ON public.animais;
CREATE POLICY "Equipe gerencia animais"
    ON public.animais FOR ALL
    TO authenticated
    USING (true)
    WITH CHECK (true);

-- lgpd_metadados: anônimo grava o consentimento no envio; equipe audita
DROP POLICY IF EXISTS "Webhook registra consentimento LGPD" ON public.lgpd_metadados;
CREATE POLICY "Webhook registra consentimento LGPD"
    ON public.lgpd_metadados FOR INSERT
    TO anon
    WITH CHECK (consentimento_lgpd = true);

DROP POLICY IF EXISTS "Equipe audita consentimento LGPD" ON public.lgpd_metadados;
CREATE POLICY "Equipe audita consentimento LGPD"
    ON public.lgpd_metadados FOR SELECT
    TO authenticated
    USING (true);

-- usuarios_ong: cada funcionário lê apenas o próprio perfil
DROP POLICY IF EXISTS "Funcionários podem consultar o próprio perfil" ON public.usuarios_ong;
CREATE POLICY "Funcionários podem consultar o próprio perfil"
    ON public.usuarios_ong FOR SELECT
    TO authenticated
    USING (id = (SELECT auth.uid()));

-- -----------------------------------------------------------------------------
-- Grants explícitos (independem das default privileges do projeto)
-- -----------------------------------------------------------------------------
GRANT SELECT, INSERT, UPDATE, DELETE ON public.interessados TO authenticated;
GRANT INSERT ON public.interessados TO anon;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.animais TO authenticated;
GRANT SELECT, INSERT ON public.lgpd_metadados TO authenticated;
GRANT INSERT ON public.lgpd_metadados TO anon;
GRANT SELECT ON public.usuarios_ong TO authenticated;
GRANT USAGE, SELECT ON SEQUENCE public.interessados_protocolo_seq TO anon, authenticated;

-- -----------------------------------------------------------------------------
-- Storage: bucket público 'animais' (usado por services/animais_service.py)
-- -----------------------------------------------------------------------------
INSERT INTO storage.buckets (id, name, public)
VALUES ('animais', 'animais', TRUE)
ON CONFLICT (id) DO NOTHING;

DROP POLICY IF EXISTS "Equipe gerencia fotos dos animais" ON storage.objects;
CREATE POLICY "Equipe gerencia fotos dos animais"
    ON storage.objects FOR ALL
    TO authenticated
    USING (bucket_id = 'animais')
    WITH CHECK (bucket_id = 'animais');

