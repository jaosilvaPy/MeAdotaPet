import { serve } from "https://deno.land/std@0.168.0/http/server.ts"
import { createClient } from "https://esm.sh/@supabase/supabase-js@2"

const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
}

serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: corsHeaders })

  try {
    const authHeader = req.headers.get("Authorization")!
    const supabaseClient = createClient(
      Deno.env.get("SUPABASE_URL") ?? "",
      Deno.env.get("SUPABASE_ANON_KEY") ?? "",
      { global: { headers: { Authorization: authHeader } }, auth: { persistSession: false } }
    )

    // Cliente administrativo (service_role): só existe no servidor, ignora o
    // RLS e por isso é seguro usá-lo aqui para validar o perfil (ADR-03).
    const supabaseAdmin = createClient(
      Deno.env.get("SUPABASE_URL") ?? "",
      Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ?? "",
      { auth: { persistSession: false } }
    )

    // 1. Obtém quem está chamando a função
    const { data: { user }, error: userError } = await supabaseClient.auth.getUser()
    if (userError || !user) {
      return new Response(JSON.stringify({ error: "Não autenticado." }), { status: 401, headers: corsHeaders })
    }

    // 2. Valida se o usuário tem permissão de 'admin' na tabela usuarios_ong.
    //    A leitura é feita com service_role para não sofrer as políticas RLS
    //    (evita recursão infinita 42P17 e mantém a checagem só no backend).
    const { data: perfil, error: perfilError } = await supabaseAdmin
      .from("usuarios_ong")
      .select("role")
      .eq("id", user.id)
      .single()

    if (perfilError || perfil?.role !== "admin") {
      return new Response(JSON.stringify({ error: "Apenas administradores podem cadastrar usuários." }), { status: 403, headers: corsHeaders })
    }

    // 3. Lê os dados do novo usuário enviados pelo app Desktop
    const { email, password, nome, cargo, role } = await req.json()

    // 4. Cria o usuário com o cliente de Administrador (service_role seguro no servidor)

    const { data: novoUsuario, error: createError } = await supabaseAdmin.auth.admin.createUser({
      email,
      password,
      email_confirm: true,
      user_metadata: { nome, cargo, role: role || "atendente" }
    })

    if (createError) throw createError

    return new Response(JSON.stringify({ success: true, user: novoUsuario.user }), {
      headers: { ...corsHeaders, "Content-Type": "application/json" },
      status: 200,
    })
  } catch (err) {
    return new Response(JSON.stringify({ error: err instanceof Error ? err.message : String(err) }), {
      headers: { ...corsHeaders, "Content-Type": "application/json" },
      status: 400,
    })
  }
})