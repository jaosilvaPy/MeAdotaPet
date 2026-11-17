import { serve } from "https://deno.land/std@0.168.0/http/server.ts"
import { createClient } from "https://esm.sh/@supabase/supabase-js@2"

const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
}

const allowedRoles = new Set(["admin", "atendente", "voluntario"])

function json(status: number, body: Record<string, unknown>) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { ...corsHeaders, "Content-Type": "application/json" },
  })
}

serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: corsHeaders })

  try {
    const url = Deno.env.get("SUPABASE_URL") ?? ""
    const anonKey = Deno.env.get("SUPABASE_ANON_KEY") ?? ""
    const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ?? ""
    if (!url || !anonKey || !serviceRoleKey) {
      console.error("Configuração de ambiente incompleta em cadastrar-usuario.")
      return json(500, { error: "Serviço de cadastro indisponível." })
    }

    const authHeader = req.headers.get("Authorization")
    if (!authHeader) return json(401, { error: "Não autenticado." })

    const supabaseClient = createClient(url, anonKey, {
      global: { headers: { Authorization: authHeader } },
      auth: { persistSession: false },
    })

    // Cliente administrativo (service_role): só existe no servidor e ignora o
    // RLS. Por isso a ONG do novo usuário NUNCA vem do corpo da requisição:
    // ela é sempre herdada do admin autenticado (isolamento multi-tenant).
    const supabaseAdmin = createClient(url, serviceRoleKey, {
      auth: { persistSession: false },
    })

    // 1. Quem está chamando a função
    const { data: { user }, error: userError } = await supabaseClient.auth.getUser()
    if (userError || !user) return json(401, { error: "Não autenticado." })

    // 2. Perfil do chamador: precisa ser admin ativo e vinculado a uma ONG
    const { data: perfil, error: perfilError } = await supabaseAdmin
      .from("usuarios_ong")
      .select("role, ativo, ong_id, ong_slug")
      .eq("id", user.id)
      .maybeSingle()

    if (perfilError) {
      console.error("Erro ao consultar o perfil do administrador:", perfilError.message)
      return json(500, { error: "Não foi possível validar o perfil administrativo." })
    }
    if (!perfil || perfil.role !== "admin" || perfil.ativo === false) {
      return json(403, { error: "Apenas administradores ativos podem cadastrar usuários." })
    }
    if (!perfil.ong_id || !perfil.ong_slug) {
      return json(403, { error: "Seu perfil não está vinculado a nenhuma ONG." })
    }

    // 3. Dados do novo usuário enviados pelo app Desktop (ong_id/ong_slug do
    //    corpo são ignorados de propósito)
    const { email, password, nome, cargo, role } = await req.json()
    const papel = role || "atendente"
    if (!String(email ?? "").includes("@") || !String(nome ?? "").trim()) {
      return json(400, { error: "Informe nome e e-mail válidos." })
    }
    if (!allowedRoles.has(papel)) {
      return json(400, { error: "Perfil de acesso inválido." })
    }
    if (!password || String(password).length < 6) {
      return json(400, { error: "A senha provisória deve ter pelo menos 6 caracteres." })
    }

    // 4. Cria a conta no Supabase Auth
    const { data: novoUsuario, error: createError } = await supabaseAdmin.auth.admin.createUser({
      email: String(email).trim(),
      password,
      email_confirm: true,
      user_metadata: {
        nome: String(nome).trim(),
        cargo: cargo ?? "",
        role: papel,
        ong_slug: perfil.ong_slug,
      },
    })
    if (createError || !novoUsuario.user) {
      return json(400, { error: createError?.message ?? "Não foi possível criar a conta." })
    }

    // 5. Cria o perfil na MESMA ONG do admin
    const { error: profileError } = await supabaseAdmin.from("usuarios_ong").upsert({
      id: novoUsuario.user.id,
      nome: String(nome).trim(),
      cargo: cargo ? String(cargo).trim() : null,
      role: papel,
      ativo: true,
      deve_redefinir_senha: true,
      solicitou_redefinicao_senha: false,
      ong_id: perfil.ong_id,
      ong_slug: perfil.ong_slug,
    })
    if (profileError) {
      console.error("Erro ao gravar usuarios_ong:", profileError.message)
      const { error: rollbackError } = await supabaseAdmin.auth.admin.deleteUser(novoUsuario.user.id)
      if (rollbackError) console.error("Falha ao desfazer a criação da conta no Auth.")
      return json(500, { error: "A conta não pôde ser vinculada à ONG. Nenhum acesso foi criado." })
    }

    return json(200, {
      success: true,
      user: { id: novoUsuario.user.id, email: novoUsuario.user.email },
      ong_slug: perfil.ong_slug,
    })
  } catch (err) {
    console.error("Falha em cadastrar-usuario:", err instanceof Error ? err.message : String(err))
    return json(400, { error: err instanceof Error ? err.message : "Falha ao cadastrar usuário." })
  }
})
