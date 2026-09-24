-- 1. Perfil do Interessado
CREATE TABLE public.perfil_interessado (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nome TEXT NOT NULL,
    email TEXT NOT NULL,
    telefone TEXT NOT NULL,
    respostas_formulario JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 2. Animais para Adoção (Controle interno)
CREATE TABLE public.animais_adocao (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nome TEXT NOT NULL,
    especie TEXT NOT NULL,
    status_disponibilidade BOOLEAN DEFAULT TRUE,
    historico_vacinas JSONB DEFAULT '[]'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 3. Metadados de Validação (LGPD e Segurança)
CREATE TABLE public.metadados_validacao (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    perfil_id UUID NOT NULL REFERENCES public.perfil_interessado(id) ON DELETE CASCADE,
    data_verificacao TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    consentimento_lgpd BOOLEAN NOT NULL CHECK (consentimento_lgpd = TRUE)
);

-- 4. Usuários da ONG (Equipe/Gestores)
CREATE TABLE public.usuarios_ong (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    nome TEXT NOT NULL,
    cargo TEXT,
    role TEXT NOT NULL DEFAULT 'atendente',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
