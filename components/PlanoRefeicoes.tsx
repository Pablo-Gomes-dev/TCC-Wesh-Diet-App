import React, { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import ResumoNutricional from "@/components/ResumoNutricional";

type Nutricao = React.ComponentProps<typeof ResumoNutricional>["resumo"];
type Conteudo = {
  nutricao?: Nutricao;
  refeicoes?: {
    nome: string;
    horario_sugerido?: string;
    nutricao?: Nutricao;
    itens: { alimento: string; quantidade: number; unidade: string; nutricao?: Nutricao }[];
    substituicoes: {
      alimento_original: string; alimento_substituto: string; quantidade_substituto: number;
      unidade_substituto: string; justificativa: string; equivalencia_nutricional: string;
      nutricao?: Nutricao; diferenca_nutricional?: Nutricao;
    }[];
  }[];
};

export default function PlanoRefeicoes({ conteudo }: { conteudo: Conteudo }) {
  const [abertas, setAbertas] = useState<number[]>([]);
  return <>
    <ResumoNutricional resumo={conteudo.nutricao} titulo="Resumo nutricional diário" />
    {(conteudo.refeicoes || []).map((refeicao, i) => {
      const aberta = abertas.includes(i);
      return <View key={i} style={styles.card}>
        <Pressable accessibilityRole="button" accessibilityState={{ expanded: aberta }} onPress={() => setAbertas((atual) => aberta ? atual.filter((item) => item !== i) : [...atual, i])} style={styles.cabecalho}>
          <View style={styles.cabecalhoTexto}>
            <Text style={styles.refeicao}>{refeicao.nome}</Text>
            {refeicao.horario_sugerido ? <Text style={styles.horario}>{refeicao.horario_sugerido}</Text> : null}
          </View>
          <Text style={styles.seta}>{aberta ? "⌃" : "⌄"}</Text>
        </Pressable>
        {aberta && <View style={styles.detalhes}>
          {refeicao.nutricao && <ResumoNutricional resumo={refeicao.nutricao} titulo="Total da refeição" />}
          {(refeicao.itens || []).map((item, j) => <View key={j}>
            <Text>• {item.alimento} — {item.quantidade} {item.unidade}</Text>
            {item.nutricao && <ResumoNutricional resumo={item.nutricao} />}
          </View>)}
          {(refeicao.substituicoes || []).length > 0 && <Text style={styles.titulo}>Opções de substituição</Text>}
          {(refeicao.substituicoes || []).map((sub, j) => <View key={j} style={styles.sub}>
            <Text style={styles.titulo}>{j + 1}. {sub.alimento_original} → {sub.alimento_substituto} ({sub.quantidade_substituto} {sub.unidade_substituto})</Text>
            <Text>{sub.justificativa}</Text>
            <Text>{sub.equivalencia_nutricional}</Text>
            {sub.nutricao && <ResumoNutricional resumo={sub.nutricao} titulo="Nutrientes da substituição" />}
            {sub.diferenca_nutricional && <ResumoNutricional resumo={sub.diferenca_nutricional} titulo="Diferença em relação ao item original" diferenca />}
          </View>)}
        </View>}
      </View>;
    })}
  </>;
}

const styles = StyleSheet.create({
  card: { backgroundColor: "#FFF", padding: 14, borderRadius: 12, marginBottom: 12, borderWidth: 1, borderColor: "#E5E7EB" },
  cabecalho: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", minHeight: 38 },
  cabecalhoTexto: { flex: 1 }, refeicao: { fontSize: 17, fontWeight: "800", color: "#1D4ED8" },
  horario: { fontSize: 13, color: "#6B7280", marginTop: 3 }, seta: { fontSize: 24, color: "#2563EB", paddingHorizontal: 8 },
  detalhes: { gap: 5, marginTop: 10, borderTopWidth: 1, borderTopColor: "#E5E7EB", paddingTop: 10 },
  titulo: { fontWeight: "700", marginTop: 10, color: "#1F2937" },
  sub: { backgroundColor: "#F8FAFC", padding: 10, borderRadius: 8, marginTop: 6, gap: 3 },
});
