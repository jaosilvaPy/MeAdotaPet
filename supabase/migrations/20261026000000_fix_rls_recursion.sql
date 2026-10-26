-- ==============================================================================
-- Migração: Corrige recursão infinita nas políticas RLS de 'usuarios_ong' (42P17)
--
-- Problema: as políticas do PASSO 5 do guia consultavam 'usuarios_ong' dentro
-- de políticas da própria tabela, gerando "infinite recursion detected in
-- policy for relation usuarios_ong". Isso impedia qualquer leitura autenticada
-- e fazia a Edge Function bloquear indevidamente administradores.
--
-- Solução: função SECURITY DEFINER (public.eh_admin()) que checa o papel
-- ignorando o RLS, quebrando o loop. As políticas passam a usá-la.
-- ==============================================================================

-- 1. Cria uma função que ignora o RLS para checar se é admin
CREATE OR REPLACE FUNCTION public.eh_admin()
RETURNS BOOLEAN
LANGUAGE sql
SECURITY DEFINER
SET search_path = public
AS $$SELECT EXISTS ( SELECT 1 FROM public.usuarios_ong WHERE id = auth.uid() AND role = 'admin' );$$;

-- 2. Corrige as políticas usando a nova função
DROP POLICY IF EXISTS "Leitura de perfil em usuarios_ong" ON public.usuarios_ong;
CREATE POLICY "Leitura de perfil em usuarios_ong"
    ON public.usuarios_ong FOR SELECT
    TO authenticated
    USING (id = auth.uid() OR public.eh_admin());

DROP POLICY IF EXISTS "Admin atualiza membros da equipe" ON public.usuarios_ong;
CREATE POLICY "Admin atualiza membros da equipe"
    ON public.usuarios_ong FOR UPDATE
    TO authenticated
    USING (public.eh_admin())
    WITH CHECK (public.eh_admin());

DROP POLICY IF EXISTS "Admin remove membros da equipe" ON public.usuarios_ong;
CREATE POLICY "Admin remove membros da equipe"
    ON public.usuarios_ong FOR DELETE
    TO authenticated
    USING (public.eh_admin());
