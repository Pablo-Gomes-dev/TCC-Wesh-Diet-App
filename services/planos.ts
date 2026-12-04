import { apiFetch } from "@/services/api";

export type StatusPlano = "rascunho" | "revisao_solicitada" | "aprovado" | "rejeitado" | "arquivado";
export const STATUS_PLANO: Record<StatusPlano, string> = {
  rascunho: "Rascunho", revisao_solicitada: "Revisão solicitada", aprovado: "Aprovado",
  rejeitado: "Rejeitado", arquivado: "Arquivado",
};
export const podeRevisar = (status: string) => status === "rascunho" || status === "revisao_solicitada";
export type Nutricao = {
  status?: "calculado" | "erro"; aviso?: string; valores: Record<string, number | null> | null;
  completo: boolean; nutrientes_indisponiveis?: string[];
};
export type ItemPlano = { codigo_taco?: number | null; alimento: string; quantidade: number; unidade: string; observacao?: string | null; nutricao?: Nutricao };
export type SubstituicaoPlano = {
  indice_item_original?: number | null; codigo_taco_substituto?: number | null;
  alimento_original: string; alimento_substituto: string; quantidade_substituto: number;
  unidade_substituto: string; justificativa: string; equivalencia_nutricional: string;
  nutricao?: Nutricao; diferenca_nutricional?: Nutricao;
};
export type RefeicaoPlano = { nome: string; horario_sugerido?: string | null; itens: ItemPlano[]; substituicoes: SubstituicaoPlano[]; nutricao?: Nutricao };
export type ConteudoPlano = {
  objetivo_nutricional: string; refeicoes: RefeicaoPlano[]; observacoes: string[];
  restricoes_consideradas: string[]; requer_revisao_profissional: boolean; nutricao?: Nutricao;
};
export type Plano = { id: number; paciente_id: number; status: StatusPlano; conteudo: ConteudoPlano; criado_em?: string; atualizado_em?: string; observacao_revisao?: string | null };
export type PacientePlano = { id: number; nome: string; email: string };
export type ContextoPlano = {
  paciente_id: number; nome: string; objetivo?: string; restricoes?: string; observacoes?: string;
  dados_iniciais?: { peso?: number }; ultima_evolucao?: { peso_kg?: number; adesao_percentual?: number; dificuldades?: string; observacoes?: string };
};
export type PlanoResumo = { id: number; status: StatusPlano; criado_em?: string; objetivo?: string; status_nutricional?: string; nutricicao_incompleta?: boolean };
export type AlimentoTaco = { codigo_taco: number; nome: string; categoria?: string };
export function dataPlano(data?: string) {
  return data ? new Date(data).toLocaleString("pt-BR") : "Data não informada";
}
export function avisoNutricional(conteudo: ConteudoPlano) {
  return conteudo.nutricao?.status === "erro" ? conteudo.nutricao.aviso || "Não foi possível calcular os valores nutricionais." : "";
}
export const obterPlano = (id: number) => apiFetch<Plano>(`/nutricionista/planos/${id}`);
