import React from "react";
import { Text } from "react-native";
import { STATUS_PLANO, StatusPlano as Status } from "@/services/planos";

const cores: Record<Status, [string, string]> = {
  rascunho: ["#DBEAFE", "#1D4ED8"], revisao_solicitada: ["#FEF3C7", "#92400E"],
  aprovado: ["#DCFCE7", "#166534"], rejeitado: ["#FEE2E2", "#991B1B"], arquivado: ["#E5E7EB", "#374151"],
};
export default function StatusPlano({ status }: { status: Status }) {
  const [fundo, texto] = cores[status] || cores.arquivado;
  return <Text style={{ backgroundColor: fundo, color: texto, fontWeight: "700", alignSelf: "flex-start", paddingVertical: 6, paddingHorizontal: 12, borderRadius: 20 }}>{STATUS_PLANO[status] || status}</Text>;
}
