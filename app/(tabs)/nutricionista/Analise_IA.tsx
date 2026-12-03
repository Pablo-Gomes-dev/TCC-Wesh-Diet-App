import { apiFetch } from "@/services/api";
import { router } from "expo-router";
import React, { useEffect, useState } from "react";
import { ActivityIndicator, Alert, Pressable, ScrollView, StyleSheet, Text, TouchableOpacity, View } from "react-native";

type Paciente = { id: number; nome: string; email: string };
type PlanoResumo = { id: number; status: string; modelo?: string; criado_em?: string };

export default function AssistenteIAScreen() {
  const [pacientes, setPacientes] = useState<Paciente[]>([]);
  const [selecionado, setSelecionado] = useState<number | null>(null);
  const [planos, setPlanos] = useState<PlanoResumo[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [carregandoPlanos, setCarregandoPlanos] = useState(false);

  useEffect(() => {
    apiFetch<{ pacientes: Paciente[] }>("/nutricionista/planos/pacientes")
      .then((r) => setPacientes(r.pacientes ?? []))
      .catch((e: Error) => Alert.alert("Pacientes", e.message))
      .finally(() => setCarregando(false));
  }, []);

  async function selecionarPaciente(id: number) {
    setSelecionado(id);
    setPlanos([]);
    setCarregandoPlanos(true);
    try {
      const resposta = await apiFetch<{ planos: PlanoResumo[] }>(`/nutricionista/planos/pacientes/${id}/lista`);
      setPlanos(resposta.planos ?? []);
    } catch (e) {
      Alert.alert("Planos", e instanceof Error ? e.message : "N?o foi poss?vel carregar os planos.");
    } finally {
      setCarregandoPlanos(false);
    }
  }

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <TouchableOpacity style={styles.back} onPress={() => router.back()}><Text style={styles.backText}>? Voltar</Text></TouchableOpacity>
      <Text style={styles.title}>Plano alimentar</Text>
      <Text style={styles.subtitle}>Selecione um paciente vinculado para consultar os planos gerados.</Text>
      <View style={styles.box}>
        <Text style={styles.sectionTitle}>Paciente vinculado</Text>
        {carregando ? <ActivityIndicator color="#2563EB" /> : pacientes.length === 0 ? <Text style={styles.empty}>Nenhum paciente vinculado encontrado.</Text> : pacientes.map((p) => (
          <Pressable key={p.id} style={[styles.patient, selecionado === p.id && styles.selected]} onPress={() => selecionarPaciente(p.id)}>
            <Text style={styles.patientName}>{p.nome}</Text><Text style={styles.email}>{p.email}</Text>
          </Pressable>
        ))}
      </View>
      {selecionado !== null && <View style={styles.box}>
        <Text style={styles.sectionTitle}>Planos gerados</Text>
        {carregandoPlanos ? <ActivityIndicator color="#2563EB" /> : planos.length === 0 ? <Text style={styles.empty}>Este paciente ainda n?o possui planos gerados.</Text> : planos.map((plano) => (
          <Pressable key={plano.id} style={styles.plan} onPress={() => router.push({ pathname: "/(nutricionista)/plano", params: { planoId: String(plano.id) } })}>
            <View><Text style={styles.patientName}>Plano #{plano.id}</Text><Text style={styles.email}>{plano.criado_em ? new Date(plano.criado_em).toLocaleDateString("pt-BR") : "Data n?o informada"} ? {plano.status}</Text></View>
            <Text style={styles.access}>Abrir ?</Text>
          </Pressable>
        ))}
      </View>}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "#F5F7FA" }, content: { padding: 20, paddingTop: 60, paddingBottom: 40 },
  back: { alignSelf: "flex-start", marginBottom: 14 }, backText: { fontSize: 16, fontWeight: "600", color: "#2563EB" },
  title: { fontSize: 26, fontWeight: "bold", color: "#1F2937", marginBottom: 8 }, subtitle: { fontSize: 15, lineHeight: 22, color: "#4B5563", marginBottom: 20 },
  box: { backgroundColor: "#FFF", borderRadius: 12, padding: 16, borderWidth: 1, borderColor: "#E5E7EB", marginBottom: 14 },
  sectionTitle: { fontSize: 18, fontWeight: "700", color: "#1F2937", marginBottom: 12 },
  patient: { paddingVertical: 12, paddingHorizontal: 10, borderTopWidth: 1, borderTopColor: "#E5E7EB" }, selected: { backgroundColor: "#EFF6FF", borderRadius: 8 },
  patientName: { fontSize: 15, fontWeight: "700", color: "#1F2937" }, email: { fontSize: 13, color: "#6B7280", marginTop: 3 },
  plan: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", paddingVertical: 12, borderTopWidth: 1, borderTopColor: "#E5E7EB" },
  access: { color: "#2563EB", fontWeight: "700" }, empty: { color: "#6B7280", paddingVertical: 12 },
});
