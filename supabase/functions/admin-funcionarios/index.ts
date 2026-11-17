import { createClient } from "https://esm.sh/@supabase/supabase-js@2";

const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

const allowedRoles = new Set(["admin", "atendente", "voluntario"]);
const MAX_LOGIN_ATTEMPTS = 5;
const BLOCKED_ACCOUNT_MESSAGE =
  "Conta bloqueada por segurança após 5 tentativas falhas consecutivas de login. " +
  "Entre em contato com os responsáveis pela TI/Gestão da ONG para averiguação e desbloqueio.";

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
    const url = Deno.env.get("SUPABASE_URL");
    const anonKey = Deno.env.get("SUPABASE_ANON_KEY");
    const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
    if (!url || !anonKey || !serviceRoleKey) {
      console.error("Configuração de ambiente administrativa incompleta.");
      return response(500, { error: "Serviço administrativo indisponível." });
    }

    const adminClient = createClient(url, serviceRoleKey, {
      auth: { persistSession: false },
    });

    const body = await request.json();

    const findAuthUserByEmail = async (email: string) => {
      const normalized = email.trim().toLowerCase();
      for (let page = 1; ; page += 1) {
        const { data: result, error: usersError } =
          await adminClient.auth.admin.listUsers({ page, perPage: 100 });
        if (usersError) {
          console.error("Erro listUsers:", usersError);
          throw new Error(`Não foi possível consultar os usuários: ${usersError.message || JSON.stringify(usersError)}`);
        }
        const match = result.users.find((u) => (u.email ?? "").toLowerCase() === normalized);
        if (match) return match;
        if (result.users.length < 100) break;
      }
      return null;
    };

    if (body.action === "register_failed_login") {
      const email = String(body.email ?? "").trim();
      if (!email) {
        return response(400, { error: "Informe o e-mail." });
      }
      const authUser = await findAuthUserByEmail(email);
      if (!authUser) {
        return response(200, {
          data: {
            tentativas: 0,
            max_tentativas: MAX_LOGIN_ATTEMPTS,
            bloqueado: false,
          },
        });
      }

      const currentMeta = (authUser.user_metadata ?? {}) as Record<string, unknown>;
      const tentativasAnteriores = Number(currentMeta.tentativas_falhas_login ?? 0);
      const tentativas = tentativasAnteriores + 1;
      const bloqueado = tentativas >= MAX_LOGIN_ATTEMPTS || Boolean(currentMeta.bloqueado_brute_force);

      const { error: metaError } = await adminClient.auth.admin.updateUserById(authUser.id, {
        user_metadata: {
          ...currentMeta,
          tentativas_falhas_login: tentativas,
          bloqueado_brute_force: bloqueado,
        },
      });
      if (metaError) {
        console.error("Erro ao registrar tentativa falha em user_metadata:", metaError);
      }

      if (bloqueado) {
        const { error: blockError } = await adminClient
          .from("usuarios_ong")
          .update({
            ativo: false,
            solicitou_redefinicao_senha: false,
          })
          .eq("id", authUser.id);
        if (blockError) {
          console.error("Erro ao bloquear conta em usuarios_ong:", blockError);
        }
      }

      return response(200, {
        data: {
          tentativas,
          max_tentativas: MAX_LOGIN_ATTEMPTS,
          bloqueado,
        },
      });
    }

    if (body.action === "clear_failed_login") {
      const email = String(body.email ?? "").trim();
      if (!email) {
        return response(200, { data: { tentativas: 0, bloqueado: false } });
      }
      const authUser = await findAuthUserByEmail(email);
      if (authUser) {
        const currentMeta = (authUser.user_metadata ?? {}) as Record<string, unknown>;
        if (currentMeta.tentativas_falhas_login || currentMeta.bloqueado_brute_force) {
          await adminClient.auth.admin.updateUserById(authUser.id, {
            user_metadata: {
              ...currentMeta,
              tentativas_falhas_login: 0,
              bloqueado_brute_force: false,
            },
          });
        }
      }
      return response(200, { data: { tentativas: 0, bloqueado: false } });
    }

    if (
      body.action === "check_reset_status" ||
      body.action === "reset_password" ||
      body.action === "request_reset"
    ) {
      const email = String(body.email ?? "").trim();
      if (!email) {
        return response(400, { error: "Informe o seu e-mail." });
      }
      const authUser = await findAuthUserByEmail(email);
      if (!authUser) {
        return response(404, { error: "Nenhum funcionário encontrado com este e-mail." });
      }
      const currentMeta = (authUser.user_metadata ?? {}) as Record<string, unknown>;
      const bloqueadoBruteForce =
        Boolean(currentMeta.bloqueado_brute_force) ||
        Number(currentMeta.tentativas_falhas_login ?? 0) >= MAX_LOGIN_ATTEMPTS;

      const { data: profile, error: profileError } = await adminClient
        .from("usuarios_ong")
        .select("id, ativo, deve_redefinir_senha, solicitou_redefinicao_senha")
        .eq("id", authUser.id)
        .maybeSingle();
      if (profileError || !profile) {
        return response(404, { error: "Perfil de funcionário não localizado em usuarios_ong." });
      }
      if (bloqueadoBruteForce) {
        return response(403, {
          error: BLOCKED_ACCOUNT_MESSAGE,
        });
      }
      if (profile.ativo === false) {
        return response(403, {
          error: "Sua conta está desativada. Entre em contato com a Administração da ONG.",
        });
      }

      if (body.action === "check_reset_status") {
        return response(200, {
          data: {
            ativo: profile.ativo !== false,
            deve_redefinir_senha: Boolean(profile.deve_redefinir_senha),
            solicitou_redefinicao_senha: Boolean(profile.solicitou_redefinicao_senha),
          },
        });
      }

      if (body.action === "request_reset") {
        const { error: reqError } = await adminClient
          .from("usuarios_ong")
          .update({ solicitou_redefinicao_senha: true })
          .eq("id", authUser.id);
        if (reqError) {
          throw new Error("Não foi possível registrar a solicitação de redefinição de senha.");
        }
        return response(200, { data: { id: authUser.id, solicitou_redefinicao_senha: true } });
      }

      if (!profile.deve_redefinir_senha) {
        return response(403, {
          error:
            "Você já redefiniu sua senha anteriormente. Entre em contato com a Administração para autorizar uma nova redefinição.",
        });
      }

      const newPassword = String(body.new_password ?? "");
      if (newPassword.length < 6) {
        return response(400, { error: "A nova senha deve ter pelo menos 6 caracteres." });
      }

      const { error: updateAuthError } = await adminClient.auth.admin.updateUserById(authUser.id, {
        password: newPassword,
        user_metadata: {
          ...currentMeta,
          tentativas_falhas_login: 0,
          bloqueado_brute_force: false,
        },
      });
      if (updateAuthError) {
        return response(400, { error: updateAuthError.message });
      }

      const { error: updateProfileError } = await adminClient
        .from("usuarios_ong")
        .update({ deve_redefinir_senha: false, solicitou_redefinicao_senha: false })
        .eq("id", authUser.id);
      if (updateProfileError) {
        throw new Error("A senha foi alterada, mas não foi possível atualizar o status de redefinição.");
      }

      return response(200, { data: { id: authUser.id } });
    }

    const authorization = request.headers.get("Authorization");
    const token = authorization?.replace(/^Bearer\s+/i, "");
    if (!token || token === authorization) {
      return response(401, { error: "Autenticação necessária." });
    }

    const authClient = createClient(url, anonKey, {
      auth: { persistSession: false },
    });
    const { data: authData, error: authError } = await authClient.auth.getUser(token);
    if (authError || !authData.user) {
      return response(401, { error: "Sessão inválida ou expirada." });
    }

    const { data: caller, error: callerError } = await adminClient
      .from("usuarios_ong")
      .select("role, ativo, ong_id, ong_slug")
      .eq("id", authData.user.id)
      .maybeSingle();
    if (callerError) throw new Error("Não foi possível validar o perfil administrativo.");
    if (caller?.ativo === false) {
      return response(403, { error: "Sua conta está desativada." });
    }

    // Multi-tenant: este cliente usa service_role (ignora o RLS), então toda
    // consulta/alteração de equipe abaixo é filtrada explicitamente pela ONG
    // do chamador. Um admin nunca enxerga nem altera membros de outra ONG.
    const callerOngId: string | null = caller?.ong_id ?? null;

    // Busca um membro da equipe garantindo que pertence à ONG do chamador
    const findTeamMember = async (id: string) => {
      const { data: target, error: targetError } = await adminClient
        .from("usuarios_ong")
        .select("id, role, ativo")
        .eq("id", id)
        .eq("ong_id", callerOngId)
        .maybeSingle();
      if (targetError) throw new Error("Não foi possível validar o funcionário.");
      return target;
    };

    // Quantidade de administradores da ONG do chamador
    const countOngAdmins = async (onlyActive: boolean) => {
      let query = adminClient
        .from("usuarios_ong")
        .select("id", { count: "exact", head: true })
        .eq("ong_id", callerOngId)
        .eq("role", "admin");
      if (onlyActive) query = query.eq("ativo", true);
      const { count, error } = await query;
      if (error) throw new Error("Não foi possível validar os administradores.");
      return count ?? 0;
    };

    if (body.action === "update_self") {
      const { nome, email } = body;
      if (!nome?.trim() || !email?.trim() || !String(email).includes("@")) {
        return response(400, { error: "Informe um nome e um e-mail válidos." });
      }
      const { error: authUpdateError } = await adminClient.auth.admin.updateUserById(
        authData.user.id,
        {
          email: email.trim(),
          email_confirm: true,
          user_metadata: {
            ...(authData.user.user_metadata ?? {}),
            nome: nome.trim(),
          },
        },
      );
      if (authUpdateError) {
        return response(400, { error: authUpdateError.message });
      }
      const { error: profileError } = await adminClient
        .from("usuarios_ong")
        .update({ nome: nome.trim() })
        .eq("id", authData.user.id);
      if (profileError) {
        throw new Error("Não foi possível atualizar seu perfil na tabela usuarios_ong.");
      }
      return response(200, {
        data: { id: authData.user.id, nome: nome.trim(), email: email.trim() },
      });
    }

    if (caller?.role !== "admin") {
      return response(403, { error: "Apenas administradores podem gerenciar a equipe." });
    }
    if (!callerOngId) {
      return response(403, { error: "Seu perfil não está vinculado a nenhuma ONG." });
    }

    if (body.action === "list") {
      const { data, error } = await adminClient
        .from("usuarios_ong")
        .select(
          "id, nome, cargo, role, ativo, deve_redefinir_senha, solicitou_redefinicao_senha, created_at, ong_slug"
        )
        .eq("ong_id", callerOngId)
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
        data: data.map((profile) => ({
          ...profile,
          ativo: profile.ativo !== false,
          deve_redefinir_senha: Boolean(profile.deve_redefinir_senha),
          solicitou_redefinicao_senha: Boolean(profile.solicitou_redefinicao_senha),
          email: emails.get(profile.id) ?? "",
        })),
      });
    }

    if (body.action === "create") {
      const { nome, email, cargo, role, password } = body;
      if (!nome?.trim() || !email?.trim() || !allowedRoles.has(role)) {
        return response(400, { error: "Informe nome, e-mail e perfil válidos." });
      }
      const initialPassword = password || `${crypto.randomUUID()}Aa1!`;
      const { data: created, error: createError } = await adminClient.auth.admin.createUser({
        email: email.trim(),
        password: initialPassword,
        email_confirm: true,
        user_metadata: {
          nome: nome.trim(),
          cargo: cargo?.trim() ?? "",
          tentativas_falhas_login: 0,
          bloqueado_brute_force: false,
        },
      });
      if (createError || !created.user) {
        return response(400, { error: createError?.message ?? "Não foi possível criar o acesso." });
      }
      const { error: profileError } = await adminClient.from("usuarios_ong").insert({
        id: created.user.id,
        nome: nome.trim(),
        cargo: cargo?.trim() || null,
        role,
        ativo: true,
        deve_redefinir_senha: true,
        solicitou_redefinicao_senha: false,
        // O novo membro herda sempre a ONG do admin (nunca do corpo da requisição)
        ong_id: callerOngId,
        ong_slug: caller?.ong_slug,
      });
      if (profileError) {
        const { error: rollbackError } = await adminClient.auth.admin.deleteUser(created.user.id);
        if (rollbackError) console.error("Falha ao desfazer criação de usuário.");
        throw new Error("A conta foi criada, mas o perfil não pôde ser salvo.");
      }
      return response(200, { data: { id: created.user.id } });
    }

    if (body.action === "update") {
      const { id, nome, email, cargo, role } = body;
      if (!id || !nome?.trim() || !email?.trim() || !allowedRoles.has(role)) {
        return response(400, { error: "Dados do funcionário inválidos." });
      }
      const target = await findTeamMember(id);
      if (!target) return response(404, { error: "Funcionário não encontrado." });
      if (target.role === "admin" && role !== "admin" && target.ativo !== false) {
        if ((await countOngAdmins(true)) <= 1) {
          return response(409, { error: "O sistema precisa manter ao menos um administrador ativo." });
        }
      }

      const authUpdate: Record<string, unknown> = {
        email: email.trim(),
        email_confirm: true,
        user_metadata: { nome: nome.trim(), cargo: cargo?.trim() ?? "" },
      };
      const { error: authUpdateError } = await adminClient.auth.admin.updateUserById(id, authUpdate);
      if (authUpdateError) return response(400, { error: authUpdateError.message });

      const { error: profileError } = await adminClient
        .from("usuarios_ong")
        .update({ nome: nome.trim(), cargo: cargo?.trim() || null, role })
        .eq("id", id)
        .eq("ong_id", callerOngId);
      if (profileError) {
        throw new Error(
          "O acesso foi atualizado, mas o perfil não foi salvo. "
          + "Tente atualizar os dados do funcionário novamente.",
        );
      }
      return response(200, { data: { id } });
    }

    if (body.action === "authorize_reset") {
      const { id } = body;
      if (!id) return response(400, { error: "Funcionário inválido." });
      if (!(await findTeamMember(id))) {
        return response(404, { error: "Funcionário não encontrado." });
      }
      const { data: targetUser } = await adminClient.auth.admin.getUserById(id);
      if (targetUser?.user) {
        const currentMeta = (targetUser.user.user_metadata ?? {}) as Record<string, unknown>;
        await adminClient.auth.admin.updateUserById(id, {
          user_metadata: {
            ...currentMeta,
            tentativas_falhas_login: 0,
            bloqueado_brute_force: false,
          },
        });
      }
      const { error } = await adminClient
        .from("usuarios_ong")
        .update({ deve_redefinir_senha: true })
        .eq("id", id)
        .eq("ong_id", callerOngId);
      if (error) throw new Error("Não foi possível autorizar a redefinição de senha.");
      return response(200, {
        data: { id, deve_redefinir_senha: true },
      });
    }

    if (body.action === "set_active") {
      const { id, ativo } = body;
      const novoAtivo = Boolean(ativo);
      if (!id) return response(400, { error: "Funcionário inválido." });
      if (!novoAtivo && id === authData.user.id) {
        return response(400, { error: "Não é possível desativar sua própria conta." });
      }
      const target = await findTeamMember(id);
      if (!target) return response(404, { error: "Funcionário não encontrado." });
      if (!novoAtivo && target.role === "admin" && target.ativo !== false) {
        if ((await countOngAdmins(true)) <= 1) {
          return response(409, { error: "O sistema precisa manter ao menos um administrador ativo." });
        }
      }
      const updateFields: Record<string, unknown> = { ativo: novoAtivo };
      if (!novoAtivo) {
        updateFields.solicitou_redefinicao_senha = false;
      } else {
        // Ao desbloquear/reativar manualmente a conta, exige alteração imediata da senha no próximo login
        // e zera o contador de tentativas falhas de brute force.
        updateFields.deve_redefinir_senha = true;
        const { data: targetUser } = await adminClient.auth.admin.getUserById(id);
        if (targetUser?.user) {
          const currentMeta = (targetUser.user.user_metadata ?? {}) as Record<string, unknown>;
          await adminClient.auth.admin.updateUserById(id, {
            user_metadata: {
              ...currentMeta,
              tentativas_falhas_login: 0,
              bloqueado_brute_force: false,
            },
          });
        }
      }
      const { error } = await adminClient
        .from("usuarios_ong")
        .update(updateFields)
        .eq("id", id)
        .eq("ong_id", callerOngId);
      if (error) throw new Error("Não foi possível alterar o status do funcionário.");
      return response(200, { data: { id, ativo: novoAtivo } });
    }

    if (body.action === "delete") {
      const { id } = body;
      if (!id || id === authData.user.id) {
        return response(400, { error: "Não é possível remover sua própria conta." });
      }
      const target = await findTeamMember(id);
      if (!target) return response(404, { error: "Funcionário não encontrado." });
      if (target.role === "admin") {
        if ((await countOngAdmins(false)) <= 1) {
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
