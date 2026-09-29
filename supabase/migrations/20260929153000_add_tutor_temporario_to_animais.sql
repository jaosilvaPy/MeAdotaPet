-- Add tutor_temporario_nome and tutor_temporario_telefone to animais_adocao table
ALTER TABLE public.animais_adocao
ADD COLUMN tutor_temporario_nome TEXT,
ADD COLUMN tutor_temporario_telefone TEXT;

-- Add a comment to describe the new columns
COMMENT ON COLUMN public.animais_adocao.tutor_temporario_nome IS 'Nome do responsável pelo lar temporário onde o pet se encontra';
COMMENT ON COLUMN public.animais_adocao.tutor_temporario_telefone IS 'Telefone/WhatsApp do tutor temporário para contato sobre possível adoção';
