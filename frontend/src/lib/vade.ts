// Tipos do Mapa do Vade (2ª fase)
export type AreaResumo = {
  slug: string; nome: string; vade: "alta" | "média" | "baixa"; resumo: string;
  aprovacao_historica: string; pecas_dominantes: string; pecas: number; itens: number;
};
export type ItemMapa = { id: string; etapa: string; tema: string; onde: string; nota: string };
export type PecaMapa = { id: string; peca: string; quando_cabe: string; itens: ItemMapa[] };
export type AreaMapa = {
  slug: string; nome: string; aviso: string; leis_base: string[];
  sumulas: { ref: string; tema: string }[]; pecas: PecaMapa[];
  escolha: { vade: string; resumo: string; aprovacao_historica: string; pecas_dominantes: string };
};
export type ItemDesafio = ItemMapa & { peca: string };
export type Estatisticas = {
  buscas: number; media_segundos: number; acerto: number; itens_treinados: number; itens_total: number;
  travam: { id: string; tema: string; onde: string; peca: string; vezes: number; media_segundos: number; acerto: number }[];
};

export const ETAPAS: Record<string, string> = {
  cabimento: "Cabimento", competência: "Competência", endereçamento: "Endereçamento", prazo: "Prazo",
  partes: "Partes", requisitos: "Requisitos", pedidos: "Pedidos", fecho: "Fecho", atenção: "Atenção",
};

export const corVade = (v: string) => (v === "alta" ? "ok" : v === "média" ? "warn" : "bad");
