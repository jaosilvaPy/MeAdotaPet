-- =============================================================================
-- MeAdotaPet — Setup completo de um banco NOVO para uma ONG (Multi-Database)
--
-- Uso: abra o SQL Editor do projeto Supabase recém-criado da ONG, ajuste o
-- bloco "PASSO 0" (nome e slug da ONG) e execute o arquivo inteiro.
--
-- Consolida o estado final de supabase/migrations/ (até 20261117000000):
--   * tabelas interessados, animais, lgpd_metadados, usuarios_ong e ongs
--   * protocolo amigável (sequência + trigger trg_gerar_protocolo_interessado)
--   * colunas ong_id/ong_slug (mesmo schema do banco da ABRACE, para que as
--     Edge Functions, o app Desktop e o webhook funcionem sem diferenças)
--   * RLS sem recursão (funções SECURITY DEFINER) e bucket de fotos 'animais'
-- Não insere dados de exemplo: o banco nasce limpo, só com a linha da ONG.
-- Idempotente: pode ser executado mais de uma vez.
-- Docs: docs/ARQUITETURA_MULTI_BANCO.md
-- =============================================================================

BEGIN;

-- -----------------------------------------------------------------------------
-- PASSO 0 — Dados da ONG dona deste banco  ✏️ EDITE PARA CADA NOVA ONG
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.ongs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nome TEXT NOT NULL,
    slug TEXT UNIQUE NOT NULL,
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ongs_slug_formato CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$')
);

COMMENT ON TABLE public.ongs IS
    'ONG dona deste banco. No modelo multi-database cada projeto Supabase tem uma única linha aqui.';

INSERT INTO public.ongs (nome, slug)
VALUES ('Bola de Pelo Fortaleza', 'bola-de-pelo')   -- ✏️ nome e slug da ONG
ON CONFLICT (slug) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 1. interessados (processos de adoção e triagem; recebe o formulário público)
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
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ong_id UUID NOT NULL REFERENCES public.ongs(id) ON DELETE RESTRICT,
    ong_slug TEXT NOT NULL
);

COMMENT ON TABLE public.interessados IS
    'Processos de adoção/triagem. Chaves de respostas_formulario conforme o formulário da ONG.';

-- Protocolo amigável (ex.: 202600001)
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
    FOR EACH ROW EXECUTE FUNCTION public.gerar_protocolo_interessado();

-- -----------------------------------------------------------------------------
-- 2. animais (controle interno da ONG)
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
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ong_id UUID NOT NULL REFERENCES public.ongs(id) ON DELETE RESTRICT,
    ong_slug TEXT NOT NULL
);

COMMENT ON TABLE public.animais IS 'Pets da ONG; visível apenas no painel interno (app Desktop).';
COMMENT ON COLUMN public.animais.tutor_temporario_nome IS 'Nome do responsável pelo lar temporário onde o pet se encontra';
COMMENT ON COLUMN public.animais.tutor_temporario_telefone IS 'Telefone/WhatsApp do tutor temporário para contato sobre possível adoção';

-- -----------------------------------------------------------------------------
-- 3. lgpd_metadados (auditoria de consentimento LGPD)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.lgpd_metadados (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    interessado_id UUID NOT NULL REFERENCES public.interessados(id) ON DELETE CASCADE,
    data_verificacao TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    consentimento_lgpd BOOLEAN NOT NULL CHECK (consentimento_lgpd = TRUE),
    ong_id UUID NOT NULL REFERENCES public.ongs(id) ON DELETE RESTRICT,
    ong_slug TEXT NOT NULL
);

COMMENT ON TABLE public.lgpd_metadados IS
    'Auditoria de consentimento LGPD; o CHECK exige consentimento_lgpd = TRUE.';

-- -----------------------------------------------------------------------------
-- 4. usuarios_ong (equipe vinculada ao Supabase Auth)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS public.usuarios_ong (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    nome TEXT NOT NULL,
    cargo TEXT,
    role TEXT NOT NULL DEFAULT 'atendente',
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    deve_redefinir_senha BOOLEAN NOT NULL DEFAULT TRUE,
    solicitou_redefinicao_senha BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ong_id UUID NOT NULL REFERENCES public.ongs(id) ON DELETE RESTRICT,
    ong_slug TEXT NOT NULL
);

-- Índices de ONG
CREATE INDEX IF NOT EXISTS idx_usuarios_ong_ong_id     ON public.usuarios_ong (ong_id);
CREATE INDEX IF NOT EXISTS idx_usuarios_ong_ong_slug   ON public.usuarios_ong (ong_slug);
CREATE INDEX IF NOT EXISTS idx_animais_ong_id          ON public.animais (ong_id);
CREATE INDEX IF NOT EXISTS idx_animais_ong_slug        ON public.animais (ong_slug);
CREATE INDEX IF NOT EXISTS idx_interessados_ong_id     ON public.interessados (ong_id);
CREATE INDEX IF NOT EXISTS idx_interessados_ong_slug   ON public.interessados (ong_slug);
CREATE INDEX IF NOT EXISTS idx_lgpd_metadados_ong_id   ON public.lgpd_metadados (ong_id);
CREATE INDEX IF NOT EXISTS idx_lgpd_metadados_ong_slug ON public.lgpd_metadados (ong_slug);

-- -----------------------------------------------------------------------------
-- 5. Funções auxiliares (SECURITY DEFINER: leem usuarios_ong/ongs ignorando o
--    RLS e evitam a recursão 42P17 nas políticas de usuarios_ong)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.meu_ong_id()
RETURNS UUID
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT u.ong_id
      FROM public.usuarios_ong u
      JOIN public.ongs o ON o.id = u.ong_id AND o.ativo = TRUE
     WHERE u.id = auth.uid()
       AND u.ativo = TRUE;
$$;

CREATE OR REPLACE FUNCTION public.eh_admin()
RETURNS BOOLEAN
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (
        SELECT 1
          FROM public.usuarios_ong
         WHERE id = auth.uid()
           AND role = 'admin'
           AND ativo = TRUE
    );
$$;

CREATE OR REPLACE FUNCTION public.ong_valida(p_ong_id UUID)
RETURNS BOOLEAN
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT EXISTS (SELECT 1 FROM public.ongs WHERE id = p_ong_id AND ativo = TRUE);
$$;

-- -----------------------------------------------------------------------------
-- 6. Trigger de sincronização ong_id <-> ong_slug
--   a) lgpd_metadados herda a ONG do interessado vinculado;
--   b) funcionário logado: public.meu_ong_id();
--   c) payload com ong_slug (formulário público);
--   d) banco de uma ONG só: se nada foi informado e existe exatamente UMA ONG
--      ativa, usa essa ONG (formulários antigos sem ong_slug continuam funcionando).
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.sync_ong_slug()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_ong_id UUID;
    v_slug TEXT;
BEGIN
    -- IFs aninhados de propósito: o PL/pgSQL não garante curto-circuito no AND,
    -- e NEW.interessado_id não existe nas outras tabelas.
    IF TG_TABLE_NAME = 'lgpd_metadados' THEN
        IF NEW.interessado_id IS NOT NULL THEN
            SELECT ong_id INTO v_ong_id FROM public.interessados WHERE id = NEW.interessado_id;
            IF v_ong_id IS NOT NULL THEN
                NEW.ong_id := v_ong_id;
            END IF;
        END IF;
    END IF;

    IF TG_OP = 'INSERT' AND NEW.ong_id IS NULL THEN
        IF auth.uid() IS NOT NULL THEN
            NEW.ong_id := public.meu_ong_id();
        END IF;

        IF NEW.ong_id IS NULL AND NULLIF(btrim(NEW.ong_slug), '') IS NOT NULL THEN
            SELECT id INTO NEW.ong_id
              FROM public.ongs
             WHERE slug = lower(btrim(NEW.ong_slug))
               AND ativo = TRUE;
            IF NEW.ong_id IS NULL THEN
                RAISE EXCEPTION 'ONG informada (ong_slug = %) não existe ou está inativa neste banco.', NEW.ong_slug
                    USING ERRCODE = 'foreign_key_violation';
            END IF;
        END IF;

        IF NEW.ong_id IS NULL AND (SELECT count(*) FROM public.ongs WHERE ativo = TRUE) = 1 THEN
            SELECT id INTO NEW.ong_id FROM public.ongs WHERE ativo = TRUE;
        END IF;
    END IF;

    IF NEW.ong_id IS NULL THEN
        RAISE EXCEPTION 'Não foi possível identificar a ONG do registro em %. Informe ong_id ou ong_slug.', TG_TABLE_NAME
            USING ERRCODE = 'not_null_violation';
    END IF;

    SELECT slug INTO v_slug FROM public.ongs WHERE id = NEW.ong_id;
    IF v_slug IS NULL THEN
        RAISE EXCEPTION 'ONG informada (ong_id = %) não existe.', NEW.ong_id
            USING ERRCODE = 'foreign_key_violation';
    END IF;
    NEW.ong_slug := v_slug;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_sync_ong_slug ON public.usuarios_ong;
CREATE TRIGGER trg_sync_ong_slug
    BEFORE INSERT OR UPDATE ON public.usuarios_ong
    FOR EACH ROW EXECUTE FUNCTION public.sync_ong_slug();

DROP TRIGGER IF EXISTS trg_sync_ong_slug ON public.animais;
CREATE TRIGGER trg_sync_ong_slug
    BEFORE INSERT OR UPDATE ON public.animais
    FOR EACH ROW EXECUTE FUNCTION public.sync_ong_slug();

DROP TRIGGER IF EXISTS trg_sync_ong_slug ON public.interessados;
CREATE TRIGGER trg_sync_ong_slug
    BEFORE INSERT OR UPDATE ON public.interessados
    FOR EACH ROW EXECUTE FUNCTION public.sync_ong_slug();

DROP TRIGGER IF EXISTS trg_sync_ong_slug ON public.lgpd_metadados;
CREATE TRIGGER trg_sync_ong_slug
    BEFORE INSERT OR UPDATE ON public.lgpd_metadados
    FOR EACH ROW EXECUTE FUNCTION public.sync_ong_slug();

-- Renomear o slug em public.ongs propaga para as demais tabelas
CREATE OR REPLACE FUNCTION public.propagar_slug_ong()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    UPDATE public.usuarios_ong   SET ong_slug = NEW.slug WHERE ong_id = NEW.id;
    UPDATE public.animais        SET ong_slug = NEW.slug WHERE ong_id = NEW.id;
    UPDATE public.interessados   SET ong_slug = NEW.slug WHERE ong_id = NEW.id;
    UPDATE public.lgpd_metadados SET ong_slug = NEW.slug WHERE ong_id = NEW.id;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_propagar_slug_ong ON public.ongs;
CREATE TRIGGER trg_propagar_slug_ong
    AFTER UPDATE OF slug ON public.ongs
    FOR EACH ROW
    WHEN (OLD.slug IS DISTINCT FROM NEW.slug)
    EXECUTE FUNCTION public.propagar_slug_ong();

-- -----------------------------------------------------------------------------
-- 7. Row Level Security (recria todas as políticas das 5 tabelas)
-- -----------------------------------------------------------------------------
DO $$
DECLARE
    pol RECORD;
BEGIN
    FOR pol IN
        SELECT policyname, tablename
          FROM pg_policies
         WHERE schemaname = 'public'
           AND tablename IN ('ongs', 'usuarios_ong', 'animais', 'interessados', 'lgpd_metadados')
    LOOP
        EXECUTE format('DROP POLICY IF EXISTS %I ON public.%I', pol.policyname, pol.tablename);
    END LOOP;
END
$$;

ALTER TABLE public.ongs           ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.usuarios_ong   ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.animais        ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.interessados   ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.lgpd_metadados ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Funcionário lê a própria ONG"
    ON public.ongs FOR SELECT
    TO authenticated
    USING (id = public.meu_ong_id());

CREATE POLICY "Funcionário lê o próprio perfil e admin lê a equipe da ONG"
    ON public.usuarios_ong FOR SELECT
    TO authenticated
    USING (
        id = auth.uid()
        OR (public.eh_admin() AND ong_id = public.meu_ong_id())
    );

CREATE POLICY "Admin cadastra membros na própria ONG"
    ON public.usuarios_ong FOR INSERT
    TO authenticated
    WITH CHECK (public.eh_admin() AND ong_id = public.meu_ong_id());

CREATE POLICY "Admin edita e desativa membros da própria ONG"
    ON public.usuarios_ong FOR UPDATE
    TO authenticated
    USING (public.eh_admin() AND ong_id = public.meu_ong_id())
    WITH CHECK (public.eh_admin() AND ong_id = public.meu_ong_id());

CREATE POLICY "Admin remove membros da própria ONG"
    ON public.usuarios_ong FOR DELETE
    TO authenticated
    USING (public.eh_admin() AND ong_id = public.meu_ong_id() AND id <> auth.uid());

CREATE POLICY "Equipe gerencia animais da própria ONG"
    ON public.animais FOR ALL
    TO authenticated
    USING (ong_id = public.meu_ong_id())
    WITH CHECK (ong_id = public.meu_ong_id());

CREATE POLICY "Formulário público insere submissão para ONG válida"
    ON public.interessados FOR INSERT
    TO anon
    WITH CHECK (public.ong_valida(ong_id));

CREATE POLICY "Equipe lê submissões da própria ONG"
    ON public.interessados FOR SELECT
    TO authenticated
    USING (ong_id = public.meu_ong_id());

CREATE POLICY "Equipe cadastra submissões na própria ONG"
    ON public.interessados FOR INSERT
    TO authenticated
    WITH CHECK (ong_id = public.meu_ong_id());

CREATE POLICY "Equipe atualiza submissões da própria ONG"
    ON public.interessados FOR UPDATE
    TO authenticated
    USING (ong_id = public.meu_ong_id())
    WITH CHECK (ong_id = public.meu_ong_id());

CREATE POLICY "Equipe exclui submissões da própria ONG (LGPD)"
    ON public.interessados FOR DELETE
    TO authenticated
    USING (ong_id = public.meu_ong_id());

CREATE POLICY "Formulário público registra consentimento LGPD"
    ON public.lgpd_metadados FOR INSERT
    TO anon
    WITH CHECK (consentimento_lgpd = TRUE AND public.ong_valida(ong_id));

CREATE POLICY "Equipe registra consentimento LGPD na própria ONG"
    ON public.lgpd_metadados FOR INSERT
    TO authenticated
    WITH CHECK (consentimento_lgpd = TRUE AND ong_id = public.meu_ong_id());

CREATE POLICY "Equipe audita consentimento LGPD da própria ONG"
    ON public.lgpd_metadados FOR SELECT
    TO authenticated
    USING (ong_id = public.meu_ong_id());

-- -----------------------------------------------------------------------------
-- 8. Grants (o RLS acima restringe as linhas)
-- -----------------------------------------------------------------------------
GRANT SELECT ON public.ongs TO authenticated;
REVOKE ALL ON public.ongs FROM anon;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.usuarios_ong TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.animais TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.interessados TO authenticated;
GRANT INSERT ON public.interessados TO anon;
GRANT SELECT, INSERT ON public.lgpd_metadados TO authenticated;
GRANT INSERT ON public.lgpd_metadados TO anon;
GRANT USAGE, SELECT ON SEQUENCE public.interessados_protocolo_seq TO anon, authenticated;

GRANT EXECUTE ON FUNCTION public.meu_ong_id() TO authenticated;
GRANT EXECUTE ON FUNCTION public.eh_admin() TO authenticated;
GRANT EXECUTE ON FUNCTION public.ong_valida(UUID) TO anon, authenticated;

-- -----------------------------------------------------------------------------
-- 9. Storage: bucket público 'animais' (fotos; usado por animais_service.py)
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

COMMIT;
