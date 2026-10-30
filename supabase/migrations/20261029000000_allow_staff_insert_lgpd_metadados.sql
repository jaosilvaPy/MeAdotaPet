-- =============================================================================
-- Migração: permite que a equipe autenticada registre o consentimento LGPD
-- no cadastro manual de adotantes feito pelo app Desktop.
-- Antes, apenas o webhook (anon) tinha política de INSERT em lgpd_metadados.
-- Idempotente: pode ser executada mais de uma vez no SQL Editor.
-- =============================================================================

DROP POLICY IF EXISTS "Equipe registra consentimento LGPD no cadastro manual" ON public.lgpd_metadados;
CREATE POLICY "Equipe registra consentimento LGPD no cadastro manual"
    ON public.lgpd_metadados FOR INSERT
    TO authenticated
    WITH CHECK (consentimento_lgpd = true);

GRANT INSERT ON public.lgpd_metadados TO authenticated;
