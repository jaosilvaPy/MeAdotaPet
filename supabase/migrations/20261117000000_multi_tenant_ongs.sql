-- =============================================================================
-- Migração: Arquitetura Multi-Tenant (Multi-ONG)
--
-- Cada registro de usuarios_ong, animais, interessados e lgpd_metadados passa a
-- pertencer a uma ONG (ong_id + ong_slug). O isolamento é garantido pelo RLS:
-- um funcionário autenticado só enxerga e altera dados da própria ONG.
--
--   * ong_id   -> fonte da verdade (FK para public.ongs)
--   * ong_slug -> cópia desnormalizada e legível, mantida SEMPRE em sincronia
--                 pelo trigger public.sync_ong_slug() (o cliente não a controla)
--
-- Docs: docs/MULTI_TENANT_ONGS.md
-- Idempotente: pode ser executada mais de uma vez no SQL Editor.
-- =============================================================================

BEGIN;

-- -----------------------------------------------------------------------------
-- 1. Tabela mestre de ONGs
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
    'Tabela mestre de instituições (tenants). ong_id/ong_slug das demais tabelas apontam para cá.';

INSERT INTO public.ongs (nome, slug) VALUES
    ('Abrace', 'abrace'),
    ('ONG Parceira 02 (Provisória)', 'ong-02'),
    ('ONG Parceira 03 (Provisória)', 'ong-03'),
    ('ONG Parceira 04 (Provisória)', 'ong-04')
ON CONFLICT (slug) DO NOTHING;

-- -----------------------------------------------------------------------------
-- 2. Colunas discriminadoras + backfill para a ONG 'abrace'
-- -----------------------------------------------------------------------------
ALTER TABLE public.usuarios_ong
    ADD COLUMN IF NOT EXISTS ong_id UUID REFERENCES public.ongs(id) ON DELETE RESTRICT,
    ADD COLUMN IF NOT EXISTS ong_slug TEXT;
ALTER TABLE public.animais
    ADD COLUMN IF NOT EXISTS ong_id UUID REFERENCES public.ongs(id) ON DELETE RESTRICT,
    ADD COLUMN IF NOT EXISTS ong_slug TEXT;
ALTER TABLE public.interessados
    ADD COLUMN IF NOT EXISTS ong_id UUID REFERENCES public.ongs(id) ON DELETE RESTRICT,
    ADD COLUMN IF NOT EXISTS ong_slug TEXT;
ALTER TABLE public.lgpd_metadados
    ADD COLUMN IF NOT EXISTS ong_id UUID REFERENCES public.ongs(id) ON DELETE RESTRICT,
    ADD COLUMN IF NOT EXISTS ong_slug TEXT;

-- Todos os dados existentes (incluindo Amanda 985a6bfb-... e João ee795618-...)
-- pertencem à ONG Abrace.
DO $$
DECLARE
    v_abrace UUID;
BEGIN
    SELECT id INTO v_abrace FROM public.ongs WHERE slug = 'abrace';

    UPDATE public.usuarios_ong   SET ong_id = v_abrace, ong_slug = 'abrace' WHERE ong_id IS NULL;
    UPDATE public.animais        SET ong_id = v_abrace, ong_slug = 'abrace' WHERE ong_id IS NULL;
    UPDATE public.interessados   SET ong_id = v_abrace, ong_slug = 'abrace' WHERE ong_id IS NULL;
    UPDATE public.lgpd_metadados SET ong_id = v_abrace, ong_slug = 'abrace' WHERE ong_id IS NULL;
END
$$;

ALTER TABLE public.usuarios_ong   ALTER COLUMN ong_id SET NOT NULL, ALTER COLUMN ong_slug SET NOT NULL;
ALTER TABLE public.animais        ALTER COLUMN ong_id SET NOT NULL, ALTER COLUMN ong_slug SET NOT NULL;
ALTER TABLE public.interessados   ALTER COLUMN ong_id SET NOT NULL, ALTER COLUMN ong_slug SET NOT NULL;
ALTER TABLE public.lgpd_metadados ALTER COLUMN ong_id SET NOT NULL, ALTER COLUMN ong_slug SET NOT NULL;

CREATE INDEX IF NOT EXISTS idx_usuarios_ong_ong_id     ON public.usuarios_ong (ong_id);
CREATE INDEX IF NOT EXISTS idx_usuarios_ong_ong_slug   ON public.usuarios_ong (ong_slug);
CREATE INDEX IF NOT EXISTS idx_animais_ong_id          ON public.animais (ong_id);
CREATE INDEX IF NOT EXISTS idx_animais_ong_slug        ON public.animais (ong_slug);
CREATE INDEX IF NOT EXISTS idx_interessados_ong_id     ON public.interessados (ong_id);
CREATE INDEX IF NOT EXISTS idx_interessados_ong_slug   ON public.interessados (ong_slug);
CREATE INDEX IF NOT EXISTS idx_lgpd_metadados_ong_id   ON public.lgpd_metadados (ong_id);
CREATE INDEX IF NOT EXISTS idx_lgpd_metadados_ong_slug ON public.lgpd_metadados (ong_slug);

-- -----------------------------------------------------------------------------
-- 3. Funções auxiliares (SECURITY DEFINER: leem usuarios_ong/ongs ignorando o
--    RLS, o que evita a recursão 42P17 nas políticas de usuarios_ong)
-- -----------------------------------------------------------------------------

-- ONG do funcionário logado (NULL se não autenticado, inativo ou ONG inativa)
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

-- Administrador ativo? (substitui a versão da migração 20261026, que não checava `ativo`)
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

-- Usada nas políticas anônimas: o anon não tem SELECT em public.ongs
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
-- 4. Trigger de sincronização ong_id <-> ong_slug
--
-- Ordem de resolução no INSERT quando ong_id vem nulo:
--   a) lgpd_metadados: herda SEMPRE a ONG do interessado vinculado;
--   b) funcionário autenticado: public.meu_ong_id();
--   c) payload com ong_slug (ex.: formulário público da ONG alvo);
--   d) LEGADO/TRANSITÓRIO: envio anônimo em `interessados` sem ONG -> 'abrace'
--      (o Apps Script já publicado no Google ainda não envia ong_slug).
--      Remover este passo assim que o Apps Script atualizado estiver no ar.
-- Depois disso, ong_slug é sempre recalculado a partir de ong_id.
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
    -- a) O consentimento LGPD pertence sempre à mesma ONG do interessado.
    --    IFs aninhados de propósito: o PL/pgSQL não garante curto-circuito no
    --    AND, e NEW.interessado_id não existe nas outras tabelas.
    IF TG_TABLE_NAME = 'lgpd_metadados' THEN
        IF NEW.interessado_id IS NOT NULL THEN
            SELECT ong_id INTO v_ong_id FROM public.interessados WHERE id = NEW.interessado_id;
            IF v_ong_id IS NOT NULL THEN
                NEW.ong_id := v_ong_id;
            END IF;
        END IF;
    END IF;

    IF TG_OP = 'INSERT' AND NEW.ong_id IS NULL THEN
        -- b) Cadastro feito por funcionário logado
        IF auth.uid() IS NOT NULL THEN
            NEW.ong_id := public.meu_ong_id();
        END IF;

        -- c) Payload informou a ONG alvo pelo slug
        IF NEW.ong_id IS NULL AND NULLIF(btrim(NEW.ong_slug), '') IS NOT NULL THEN
            SELECT id INTO NEW.ong_id
              FROM public.ongs
             WHERE slug = lower(btrim(NEW.ong_slug))
               AND ativo = TRUE;
            IF NEW.ong_id IS NULL THEN
                RAISE EXCEPTION 'ONG informada (ong_slug = %) não existe ou está inativa.', NEW.ong_slug
                    USING ERRCODE = 'foreign_key_violation';
            END IF;
        END IF;

        -- d) LEGADO: formulário público da Abrace publicado antes do multi-tenant
        IF NEW.ong_id IS NULL AND TG_TABLE_NAME = 'interessados' AND auth.uid() IS NULL THEN
            SELECT id INTO NEW.ong_id FROM public.ongs WHERE slug = 'abrace';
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

-- Quando uma ONG troca o slug em public.ongs, propaga para as 4 tabelas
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
-- 5. Row Level Security
--    Remove TODAS as políticas antigas das 4 tabelas (inclusive as criadas
--    manualmente pelo painel) e recria com isolamento por ong_id.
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

-- ongs: o funcionário enxerga apenas a própria ONG; escrita só via service_role
CREATE POLICY "Funcionário lê a própria ONG"
    ON public.ongs FOR SELECT
    TO authenticated
    USING (id = public.meu_ong_id());

-- usuarios_ong: próprio perfil sempre; equipe da mesma ONG só para admins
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

-- animais: somente a equipe da própria ONG (não há leitura anônima)
CREATE POLICY "Equipe gerencia animais da própria ONG"
    ON public.animais FOR ALL
    TO authenticated
    USING (ong_id = public.meu_ong_id())
    WITH CHECK (ong_id = public.meu_ong_id());

-- interessados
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

-- lgpd_metadados: trilha de auditoria (sem UPDATE/DELETE pela equipe;
-- a exclusão acontece em cascata ao excluir o interessado)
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
-- 6. Grants (o RLS acima é quem restringe as linhas)
-- -----------------------------------------------------------------------------
GRANT SELECT ON public.ongs TO authenticated;
REVOKE ALL ON public.ongs FROM anon;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.usuarios_ong TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.animais TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.interessados TO authenticated;
GRANT INSERT ON public.interessados TO anon;
GRANT SELECT, INSERT ON public.lgpd_metadados TO authenticated;
GRANT INSERT ON public.lgpd_metadados TO anon;

GRANT EXECUTE ON FUNCTION public.meu_ong_id() TO authenticated;
GRANT EXECUTE ON FUNCTION public.eh_admin() TO authenticated;
GRANT EXECUTE ON FUNCTION public.ong_valida(UUID) TO anon, authenticated;

COMMIT;
