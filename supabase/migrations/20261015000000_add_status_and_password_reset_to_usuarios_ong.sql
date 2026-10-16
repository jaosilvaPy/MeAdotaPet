-- =============================================================================
-- Migração: Controle de redefinição de senha, solicitação e desativação de funcionários
-- =============================================================================

ALTER TABLE public.usuarios_ong
    ADD COLUMN IF NOT EXISTS ativo BOOLEAN NOT NULL DEFAULT TRUE,
    ADD COLUMN IF NOT EXISTS deve_redefinir_senha BOOLEAN NOT NULL DEFAULT TRUE,
    ADD COLUMN IF NOT EXISTS solicitou_redefinicao_senha BOOLEAN NOT NULL DEFAULT FALSE;
