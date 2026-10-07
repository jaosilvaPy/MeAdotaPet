ALTER TABLE public.usuarios_ong ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Funcionários podem consultar o próprio perfil"
ON public.usuarios_ong
FOR SELECT
TO authenticated
USING (id = (SELECT auth.uid()));
