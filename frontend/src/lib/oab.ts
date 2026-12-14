// Tipos e utilitários do OAB Fácil (1ª e 2ª fase)

export type Disciplina = {
  id: number; slug: string; nome: string; questoes_prova: number; banco: number;
  respondidas: number; acertos: number; taxa: number | null; topicos: number;
};

export type Topico = { nome: string; respondidas: number; acertos: number; taxa: number | null; tem_resumo: boolean };

export type DisciplinaDetalhe = Omit<Disciplina, "topicos"> & { topicos: Topico[]; quantidades_simulado: number[] };

export type Questao = {
  id: string; disciplina_id: number; disciplina: string; topico: string | null; fonte: string; exame: string | null;
  enunciado: string; alternativas: Record<"A" | "B" | "C" | "D", string>;
};

export type ItemSimulado = {
  ordem: number; disciplina: string; fonte?: string; exame?: string | null; resposta: string | null; marcada: boolean; enunciado: string;
  alternativas: Record<"A" | "B" | "C" | "D", string>;
};

export type EstadoSimulado = {
  id: string; modo: "materia" | "completo" | "personalizado"; status: string; disciplina: string | null;
  total_questoes: number; minutos: number; agora: string; prazo: string | null;
  preparo: { etapa?: string; a_gerar?: number; geradas?: number; mensagem?: string; aviso?: string };
  itens: ItemSimulado[];
};

export type ResultadoSimulado = {
  id: string; modo: string; total: number; acertos: number; respondidas: number; nota: number; aprovado: boolean;
  meta: string; por_disciplina: { disciplina: string; total: number; acertos: number; taxa: number | null }[];
  itens: (ItemSimulado & { questao_id: string; topico: string | null; gabarito: string; correta: boolean;
    explicacao: string; fundamento: string | null; comentarios?: Record<string, string> | null })[];
};

export type Area2F = {
  id: number; slug: string; nome: string; pecas: number; discursivas: number;
  minhas_pecas: number; media_pecas: number | null; minhas_discursivas: number; media_discursivas: number | null;
};

export type ItemEspelho = { item: string; pontos: number; palavras_chave?: string[] };

export type Proposta = {
  id: string; area_id: number; area: string; tipo: "peca" | "discursiva"; titulo: string; enunciado: string;
  valor: number; fonte: string; exame: string | null; peca_esperada?: string | null; espelho?: ItemEspelho[];
  fonte_url?: string | null; observacao?: string | null;
  gabarito_comentado?: string | null; distribuicao_pontos?: string | null;
};

export type Correcao = {
  itens: { item: string; pontos_max: number; pontos: number; comentario: string }[];
  nota: number; peca_adequada: boolean; comentario_geral: string; pontos_fortes: string[]; melhorar: string[];
};

export type Resposta2F = {
  id: string; status: string; texto: string; aluno: string | null; simulado_id: string | null; ordem: number | null;
  iniciada_em: string; enviada_em: string | null; nota_ia: number | null; correcao_ia: Correcao | null;
  nota_final: number | null; comentario_mentor: string | null; revisado_por: string | null; revisado_em: string | null;
  prazo: string | null; agora: string; proposta: Proposta; pode_editar: boolean;
};

export type Simulado2F = {
  id: string; area: string; area_id: number; status: string; minutos: number; prazo: string; agora: string;
  nota_final: number | null; aprovado: boolean | null; nota_minima: number;
  partes: { resposta_id: string; ordem: number; titulo: string; tipo: string; valor: number; status: string;
    caracteres: number; nota: number | null }[];
};

export const STATUS_2F: Record<string, { rotulo: string; cor: string }> = {
  rascunho: { rotulo: "Rascunho", cor: "gray" },
  enviada: { rotulo: "Corrigindo…", cor: "warn" },
  corrigida_ia: { rotulo: "Corrigida pela IA", cor: "accent" },
  revisada: { rotulo: "Revisada pelo mentor", cor: "ok" },
  erro_correcao: { rotulo: "Correção pendente", cor: "bad" },
};

export const nota2 = (n: number | null | undefined) =>
  n === null || n === undefined ? "—" : n.toFixed(2).replace(".", ",");

export function corTaxa(t: number | null, meta = 50) {
  if (t === null) return "var(--ink-3)";
  return t >= meta + 20 ? "var(--ok)" : t >= meta ? "var(--warn)" : "var(--bad)";
}

/** Relógio que segue o horário do servidor (o prazo é do servidor). */
export function restante(prazo: string | null, deslocamentoMs: number) {
  if (!prazo) return 0;
  return Math.max(0, new Date(prazo).getTime() - (Date.now() + deslocamentoMs));
}

export function fmtRelogio(ms: number) {
  const t = Math.floor(ms / 1000);
  const h = Math.floor(t / 3600), m = Math.floor((t % 3600) / 60), s = t % 60;
  return `${h ? h + ":" : ""}${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}
