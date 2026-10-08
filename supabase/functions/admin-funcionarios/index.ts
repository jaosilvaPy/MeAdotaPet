import { createClient } from "https://esm.sh/@supabase/supabase-js@2";

const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

const allowedRoles = new Set(["admin", "atendente", "voluntario"]);

function response(status: number, body: Record<string, unknown>) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { ...corsHeaders, "Content-Type": "application/json" },
  });
}

Deno.serve(async (request) => {
  if (request.method === "OPTIONS") {
    return new Response("ok", { headers: corsHeaders });
  }
  if (request.method !== "POST") {
    return response(405, { error: "Método não permitido." });
  }

  try {
    const authorization = request.headers.get("Authorization");
    const token = authorization?.replace(/^Bearer\s+/i, "");
    if (!token || token === authorization) {
      return response(401, { error: "Autenticação necessária." });
    }

    const url = Deno.env.get("SUPABASE_URL");
    const anonKey = Deno.env.get("SUPABASE_ANON_KEY");
    const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
    if (!url || !anonKey || !serviceRoleKey) {
      console.error("Configuração de ambiente administrativa incompleta.");
      return response(500, { error: "Serviço administrativo indisponível." });
    }

    const authClient = createClient(url, anonKey, {
      auth: { persistSession: false },
    });
    const { data: authData, error: authError } = await authClient.auth.getUser(token);
    if (authError || !authData.user) {
      return response(401, { error: "Sessão inválida ou expirada." });
    }

    const adminClient = createClient(url, serviceRoleKey, {
      auth: { persistSession: false },
    });
    const { data: caller, error: callerError } = await adminClient
      .from("usuarios_ong")
      .select("role")
      .eq("id", authData.user.id)
      .maybeSingle();
    if (callerError) throw new Error("Não foi possível validar o perfil administrativo.");
    if (caller?.role !== "admin") {
      return response(403, { error: "Apenas administradores podem gerenciar a equipe." });
    }

    const body = await request.json();
    if (body.action === "list") {
      const { data, error } = await adminClient
        .from("usuarios_ong")
        .select("id, nome, cargo, role, created_at")
        .order("nome");
      if (error) throw new Error("Não foi possível carregar a equipe.");
      const authUsers = [];
      for (let page = 1; ; page += 1) {
        const { data: result, error: usersError } =
          await adminClient.auth.admin.listUsers({ page, perPage: 100 });
        if (usersError) throw new Error("Não foi possível carregar os e-mails da equipe.");
        authUsers.push(...result.users);
        if (result.users.length < 100) break;
      }
      const emails = new Map(authUsers.map((user) => [user.id, user.email ?? ""]));
      return response(200, {
        data: data.map((profile) => ({ ...profile, email: emails.get(profile.id) ?? "" })),
      });
    }

    if (body.action === "create") {
      const { nome, email, cargo, role, password } = body;
      if (!nome?.trim() || !email?.trim() || !password || !allowedRoles.has(role)) {
        return response(400, { error: "Informe nome, e-mail, senha e perfil válidos." });
      }
      const { data: created, error: createError } = await adminClient.auth.admin.createUser({
        email: email.trim(),
        password,
        email_confirm: true,
        user_metadata: { nome: nome.trim(), cargo: cargo?.trim() ?? "" },
      });
      if (createError || !created.user) {
        return response(400, { error: createError?.message ?? "Não foi possível criar o acesso." });
      }
      const { error: profileError } = await adminClient.from("usuarios_ong").insert({
        id: created.user.id,
        nome: nome.trim(),
        cargo: cargo?.trim() || null,
        role,
      });
      if (profileError) {
        const { error: rollbackError } = await adminClient.auth.admin.deleteUser(created.user.id);
        if (rollbackError) console.error("Falha ao desfazer criação de usuário.");
        throw new Error("A conta foi criada, mas o perfil não pôde ser salvo.");
      }
      return response(200, { data: { id: created.user.id } });
    }

    if (body.action === "update") {
      const { id, nome, email, cargo, role, password } = body;
      if (!id || !nome?.trim() || !email?.trim() || !allowedRoles.has(role)) {
        return response(400, { error: "Dados do funcionário inválidos." });
      }
      const { data: target, error: targetError } = await adminClient
        .from("usuarios_ong")
        .select("id, role")
        .eq("id", id)
        .maybeSingle();
      if (targetError) throw new Error("Não foi possível validar o funcionário.");
      if (!target) return response(404, { error: "Funcionário não encontrado." });
      if (target.role === "admin" && role !== "admin") {
        const { count, error } = await adminClient
          .from("usuarios_ong")
          .select("id", { count: "exact", head: true })
          .eq("role", "admin");
        if (error) throw new Error("Não foi possível validar os administradores.");
        if ((count ?? 0) <= 1) {
          return response(409, { error: "O sistema precisa manter ao menos um administrador." });
        }
      }

      const authUpdate: Record<string, unknown> = {
        email: email.trim(),
        email_confirm: true,
        user_metadata: { nome: nome.trim(), cargo: cargo?.trim() ?? "" },
      };
      if (password) authUpdate.password = password;
      const { error: authUpdateError } = await adminClient.auth.admin.updateUserById(id, authUpdate);
      if (authUpdateError) return response(400, { error: authUpdateError.message });

      const { error: profileError } = await adminClient
        .from("usuarios_ong")
        .update({ nome: nome.trim(), cargo: cargo?.trim() || null, role })
        .eq("id", id);
      if (profileError) {
        throw new Error(
          "O acesso (e-mail/senha) foi atualizado, mas o perfil não foi salvo. "
          + "Tente atualizar os dados do funcionário novamente.",
        );
      }
      return response(200, { data: { id } });
    }

    if (body.action === "delete") {
      const { id } = body;
      if (!id || id === authData.user.id) {
        return response(400, { error: "Não é possível remover sua própria conta." });
      }
      const { data: target, error: targetError } = await adminClient
        .from("usuarios_ong")
        .select("id, role")
        .eq("id", id)
        .maybeSingle();
      if (targetError) throw new Error("Não foi possível validar o funcionário.");
      if (!target) return response(404, { error: "Funcionário não encontrado." });
      if (target.role === "admin") {
        const { count, error } = await adminClient
          .from("usuarios_ong")
          .select("id", { count: "exact", head: true })
          .eq("role", "admin");
        if (error) throw new Error("Não foi possível validar os administradores.");
        if ((count ?? 0) <= 1) {
          return response(409, { error: "O sistema precisa manter ao menos um administrador." });
        }
      }
      const { error } = await adminClient.auth.admin.deleteUser(id);
      if (error) return response(400, { error: error.message });
      return response(200, { data: { id } });
    }

    return response(400, { error: "Operação administrativa desconhecida." });
  } catch (error) {
    console.error("Falha na operação administrativa.");
    return response(500, {
      error: error instanceof Error ? error.message : "Falha na operação administrativa.",
    });
  }
});
