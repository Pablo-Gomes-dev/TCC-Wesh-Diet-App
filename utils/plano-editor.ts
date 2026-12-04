import type { ConteudoPlano, ItemPlano, RefeicaoPlano, SubstituicaoPlano } from "@/services/planos";

export type ItemEdicao = Omit<ItemPlano, "quantidade" | "nutricao"> & { quantidade: string };
export type SubstituicaoEdicao = Omit<SubstituicaoPlano, "quantidade_substituto" | "nutricao" | "diferenca_nutricional"> & { quantidade_substituto: string };
export type RefeicaoEdicao = Omit<RefeicaoPlano, "itens" | "substituicoes" | "nutricao"> & { itens: ItemEdicao[]; substituicoes: SubstituicaoEdicao[] };
export type PlanoEdicao = Omit<ConteudoPlano, "refeicoes" | "nutricao"> & { refeicoes: RefeicaoEdicao[] };

export const novoItem = (): ItemEdicao => ({ codigo_taco: null, alimento: "", quantidade: "", unidade: "g", observacao: null });
export const novaSubstituicao = (): SubstituicaoEdicao => ({
  indice_item_original: null, codigo_taco_substituto: null, alimento_original: "", alimento_substituto: "",
  quantidade_substituto: "", unidade_substituto: "g", justificativa: "", equivalencia_nutricional: "Requer revisão profissional.",
});
export const novaRefeicao = (): RefeicaoEdicao => ({ nome: "", horario_sugerido: "", itens: [novoItem()], substituicoes: [novaSubstituicao(), novaSubstituicao()] });

export function criarEdicao(conteudo: ConteudoPlano): PlanoEdicao {
  return {
    objetivo_nutricional: conteudo.objetivo_nutricional, observacoes: [...conteudo.observacoes],
    restricoes_consideradas: [...conteudo.restricoes_consideradas], requer_revisao_profissional: true,
    refeicoes: conteudo.refeicoes.map(r => ({ nome: r.nome, horario_sugerido: r.horario_sugerido,
      itens: r.itens.map(({ nutricao: _, ...item }) => ({ ...item, quantidade: String(item.quantidade) })),
      substituicoes: r.substituicoes.map(({ nutricao: _, diferenca_nutricional: __, ...sub }) => {
        const candidatos = r.itens.map((item, i) => item.alimento === sub.alimento_original ? i : -1).filter(i => i >= 0);
        return { ...sub, quantidade_substituto: String(sub.quantidade_substituto),
          indice_item_original: sub.indice_item_original ?? (candidatos.length === 1 ? candidatos[0] : null) };
      }),
    })),
  };
}

export function removerItem(refeicao: RefeicaoEdicao, indice: number): RefeicaoEdicao {
  return { ...refeicao, itens: refeicao.itens.filter((_, i) => i !== indice),
    substituicoes: refeicao.substituicoes.map(s => ({ ...s,
      indice_item_original: s.indice_item_original == null || s.indice_item_original === indice ? null :
        s.indice_item_original > indice ? s.indice_item_original - 1 : s.indice_item_original,
      alimento_original: s.indice_item_original === indice ? "" : s.alimento_original,
    })) };
}

function quantidade(texto: string) {
  const limpo = texto.trim();
  if (!/^\d+(?:[.,]\d+)?$/.test(limpo)) throw new Error("Informe quantidades numéricas positivas, sem unidades no campo de quantidade.");
  const valor = Number(limpo.replace(",", "."));
  if (!Number.isFinite(valor) || valor <= 0) throw new Error("Todas as quantidades devem ser maiores que zero.");
  return valor;
}

export function prepararConteudo(edicao: PlanoEdicao): ConteudoPlano {
  if (!edicao.objetivo_nutricional.trim()) throw new Error("Informe o objetivo do plano.");
  if (!edicao.refeicoes.length) throw new Error("Inclua ao menos uma refeição.");
  return { ...edicao, requer_revisao_profissional: true,
    refeicoes: edicao.refeicoes.map(r => {
      if (!r.nome.trim() || !r.itens.length) throw new Error("Cada refeição precisa ter nome e ao menos um alimento.");
      const cafe = r.nome.normalize("NFD").replace(/[\u0300-\u036f]/g, "").trim().toLowerCase() === "cafe da manha";
      if (!cafe && r.substituicoes.length !== 2) throw new Error(`Inclua duas substituições em ${r.nome}.`);
      const itens = r.itens.map(item => {
        if (!item.alimento.trim() || !item.unidade.trim()) throw new Error("Identifique cada alimento e sua unidade.");
        return { ...item, quantidade: quantidade(item.quantidade) };
      });
      const substituicoes = r.substituicoes.map(s => {
        const indice = s.indice_item_original;
        if (indice == null || !itens[indice]) throw new Error("Selecione o alimento original de cada substituição.");
        if (!s.alimento_substituto.trim() || !s.unidade_substituto.trim() || !s.justificativa.trim()) throw new Error("Complete o alimento, a unidade e a justificativa de cada substituição.");
        return { ...s, alimento_original: itens[indice].alimento, quantidade_substituto: quantidade(s.quantidade_substituto),
          equivalencia_nutricional: "Requer revisão profissional." };
      });
      return { ...r, itens, substituicoes };
    }),
  };
}
