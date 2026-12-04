import React, { useEffect, useRef, useState } from "react";
import { ActivityIndicator, Modal, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import { apiFetch } from "@/services/api";
import type { AlimentoTaco } from "@/services/planos";
import { useSafeAreaInsets } from "react-native-safe-area-context";

export default function BuscaAlimento({ onSelect, onClose }: { onSelect: (alimento: AlimentoTaco) => void; onClose: () => void }) {
  const [busca, setBusca] = useState("");
  const [alimentos, setAlimentos] = useState<AlimentoTaco[]>([]);
  const [erro, setErro] = useState("");
  const [loading, setLoading] = useState(false);
  const sequencia = useRef(0);
  const insets = useSafeAreaInsets();
  useEffect(() => {
    const seq = ++sequencia.current;
    setAlimentos([]); setErro(""); setLoading(false);
    if (busca.trim().length < 2) return;
    setLoading(true);
    const timer = setTimeout(() => {
      apiFetch<{ alimentos: AlimentoTaco[] }>(`/nutricionista/taco/alimentos?q=${encodeURIComponent(busca.trim())}&limite=50`)
        .then(r => { if (seq === sequencia.current) setAlimentos(r.alimentos); })
        .catch((e: Error) => { if (seq === sequencia.current) setErro(e.message); })
        .finally(() => { if (seq === sequencia.current) setLoading(false); });
    }, 300);
    return () => { clearTimeout(timer); sequencia.current++; };
  }, [busca]);
  return <Modal visible animationType="slide" onRequestClose={onClose}>
    <View style={[styles.page, { paddingTop: insets.top + 16, paddingBottom: insets.bottom + 16 }]}>
      <Pressable accessibilityRole="button" onPress={onClose}><Text style={styles.link}>Fechar busca</Text></Pressable>
      <Text style={styles.title}>Selecionar alimento TACO</Text>
      <Text>Após selecionar, informe o peso da porção em gramas.</Text>
      <TextInput accessibilityLabel="Buscar alimento TACO" autoFocus style={styles.input} value={busca} onChangeText={setBusca} placeholder="Digite pelo menos 2 caracteres" maxLength={120}/>
      {loading && <ActivityIndicator color="#2562EB"/>}
      {!!erro && <Text accessibilityRole="alert">Não foi possível consultar o catálogo: {erro}</Text>}
      {!loading && !erro && busca.trim().length >= 2 && !alimentos.length && <Text>Nenhum alimento encontrado no catálogo aprovado.</Text>}
      <ScrollView keyboardShouldPersistTaps="handled">
        {alimentos.map(a => <Pressable accessibilityRole="button" key={a.codigo_taco} style={styles.item} onPress={() => onSelect(a)}>
          <Text style={styles.name}>{a.nome}</Text><Text>{a.categoria}</Text>
        </Pressable>)}
      </ScrollView>
    </View>
  </Modal>;
}
const styles = StyleSheet.create({ page: { flex: 1, padding: 20, gap: 12, backgroundColor: "#FFF" }, title: { fontSize: 23, fontWeight: "700" }, link: { color: "#1D4ED8", paddingVertical: 10 }, input: { borderWidth: 1, borderColor: "#CBD5E1", padding: 12, borderRadius: 8 }, item: { paddingVertical: 16, borderBottomWidth: 1, borderColor: "#E5E7EB" }, name: { fontWeight: "700" } });
