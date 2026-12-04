import React, { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";

type Resumo = {
  valores: Record<string, number | null> | null;
  status?: "calculado" | "erro";
  aviso?: string;
  completo: boolean;
  nutrientes_indisponiveis?: string[];
};

const NOMES: Record<string, string> = {
  energia_kcal: "Energia", energia_kj: "Energia", proteina_g: "Proteínas",
  carboidratos_g: "Carboidratos", lipidios_g: "Gorduras", fibra_g: "Fibras",
  umidade_g: "Umidade", colesterol_mg: "Colesterol", cinzas_g: "Cinzas",
  calcio_mg: "Cálcio", magnesio_mg: "Magnésio", manganes_mg: "Manganês",
  fosforo_mg: "Fósforo", ferro_mg: "Ferro", sodio_mg: "Sódio", potassio_mg: "Potássio",
  cobre_mg: "Cobre", zinco_mg: "Zinco", retinol_mcg: "Retinol",
  vitamina_a_re_mcg: "Vitamina A (RE)", vitamina_a_rae_mcg: "Vitamina A (RAE)",
  tiamina_mg: "Tiamina", riboflavina_mg: "Riboflavina", piridoxina_mg: "Piridoxina",
  niacina_mg: "Niacina", vitamina_c_mg: "Vitamina C",
};
const PRINCIPAIS = ["energia_kcal", "proteina_g", "carboidratos_g", "lipidios_g", "fibra_g"];

export default function ResumoNutricional({ resumo, titulo = "Nutrientes da porção", diferenca = false }: {
  resumo?: Resumo; titulo?: string; diferenca?: boolean;
}) {
  const [expandido, setExpandido] = useState(false);
  if (resumo?.status === "erro") return <View accessibilityRole="alert" style={styles.erro}>
    <Text style={styles.titulo}>Valores nutricionais não calculados</Text>
    <Text>{resumo.aviso || "Não foi possível calcular os valores nutricionais."}</Text>
  </View>;
  const valores = resumo?.valores;
  if (!valores) return <Text style={styles.aviso}>Sem cálculo nutricional. Identifique os alimentos TACO e as porções em gramas para calcular.</Text>;
  const campos = expandido ? Object.keys(valores) : PRINCIPAIS;
  return <View style={styles.container}>
    <Text style={styles.titulo}>{titulo}</Text>
    {campos.map(campo => {
      const valor = valores[campo];
      const unidade = campo.split("_").pop();
      return <Text key={campo} style={styles.valor}>{NOMES[campo] || campo}: {valor == null ? "Indisponível" : `${diferenca && valor > 0 ? "+" : ""}${valor.toLocaleString("pt-BR", { maximumFractionDigits: 2 })} ${unidade === "mcg" ? "µg" : unidade}`}</Text>;
    })}
    {!resumo?.completo && <Text style={styles.aviso}>Há nutrientes sem dados na TACO. Totais desses nutrientes estão indisponíveis.</Text>}
    {diferenca && <Text style={styles.aviso}>Diferença: substituto menos porção original. Não representa aprovação de equivalência.</Text>}
    <Pressable accessibilityRole="button" onPress={() => setExpandido(!expandido)}>
      <Text style={styles.link}>{expandido ? "Mostrar principais nutrientes" : "Ver todos os nutrientes"}</Text>
    </Pressable>
  </View>;
}

const styles = StyleSheet.create({
  container: { backgroundColor: "#EFF6FF", padding: 10, borderRadius: 8, gap: 3, marginVertical: 6 },
  erro: { backgroundColor: "#FEF3C7", padding: 12, borderRadius: 8, gap: 5, marginVertical: 8 },
  titulo: { fontWeight: "700", color: "#1F2937" },
  valor: { color: "#374151", fontSize: 13 },
  aviso: { color: "#6B7280", fontSize: 12, marginVertical: 4 },
  link: { color: "#1D4ED8", paddingVertical: 8, fontWeight: "600" },
});
