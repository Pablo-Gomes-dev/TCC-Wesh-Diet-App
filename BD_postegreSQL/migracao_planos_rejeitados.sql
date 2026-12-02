BEGIN;
ALTER TABLE planos_alimentares DROP CONSTRAINT IF EXISTS chk_plano_status;
ALTER TABLE planos_alimentares
  ADD CONSTRAINT chk_plano_status
  CHECK (status IN ('rascunho', 'revisao_solicitada', 'aprovado', 'arquivado', 'rejeitado'));
COMMIT;
