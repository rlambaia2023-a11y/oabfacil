"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiGet, apiPatch, apiPost } from "@/lib/tego-api";

type Tarefa = {
  id: string; dia: string; data: string; tipo: string; titulo: string; descricao: string; minutos: number;
  acao: string; area_id: number | null; concluida: boolean;
};
type Plano = {
  semana_inicio: string; semana_fim: string; config: { horas?: Record<string, number> };
  resumo: { horas_semana?: number; questoes_previstas?: number; areas_foco?: string[]; reta_final?: boolean; aviso?: string };
  tarefas: Tarefa[]; progresso: { tarefas: number; concluidas: number; percentual: number };
  dias: { id: string; nome: string; data: string }[];
};

const ICONE: Record<string, string> = { simulado: "🏁", peca: "⚖️", flashcards: "📖", estudo: "📚", questoes: "📝", revisao: "🔁" };

function link(t: Tarefa) {
  if (t.acao === "estudo" && t.area_id) return `/primeira-fase/${t.area_id}`;
  if (t.acao === "segunda-fase") return "/segunda-fase";
  if (t.acao === "historico") return "/historico";
  return "/simulado";
}

export default function Cronograma() {
  const [p, setP] = useState<Plano | null>(null);
  const [editar, setEditar] = useState(false);
  const [horas, setHoras] = useState<Record<string, number>>({});
  const [erro, setErro] = useState("");
  const [salvando, setSalvando] = useState(false);

  useEffect(() => {
    apiGet<Plano>("/api/cronograma/atual").then((r) => { setP(r); setHoras(r.config.horas ?? {}); })
      .catch((e) => setErro(e?.message || "Não foi possível carregar o plano."));
  }, []);

  async function marcar(t: Tarefa) {
    try { setP(await apiPatch<Plano>("/api/cronograma/tarefa", { tarefa_id: t.id, concluida: !t.concluida })); }
    catch (e) { setErro(e instanceof Error ? e.message : "Erro ao marcar."); }
  }

  async function gerar() {
    setSalvando(true); setErro("");
    try { const r = await apiPost<Plano>("/api/cronograma/gerar", { horas }); setP(r); setEditar(false); }
    catch (e) { setErro(e instanceof Error ? e.message : "Erro ao montar o plano."); }
    finally { setSalvando(false); }
  }

  if (!p) return <div className="card">{erro ? <span style={{ color: "var(--bad)" }}>{erro}</span> : "Carregando o plano da semana…"}</div>;

  return (
    <div className="card">
      <div className="section-title">
        Plano da semana
        <button className="btn ghost sm" onClick={() => setEditar((v) => !v)}>{editar ? "Fechar" : "Ajustar horas"}</button>
      </div>
      <p className="small muted" style={{ margin: "0 0 10px" }}>
        Montado com o seu desempenho: as matérias que mais caem e onde você erra mais ganham mais tempo.
        {p.resumo.areas_foco?.length ? ` Foco: ${p.resumo.areas_foco.join(", ")}.` : ""}
      </p>
      {editar && (
        <div style={{ marginBottom: 12, padding: 12, background: "var(--brand-50)", borderRadius: 10 }}>
          <div className="small" style={{ fontWeight: 600, marginBottom: 6 }}>Horas livres por dia</div>
          <div className="row">
            {p.dias.map((d) => (
              <label key={d.id} className="small" style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 2 }}>
                {d.nome.slice(0, 3)}
                <input type="number" min={0} max={14} step={0.5} value={horas[d.id] ?? 0}
                  onChange={(e) => setHoras({ ...horas, [d.id]: Number(e.target.value) })}
                  style={{ width: 54, padding: 4, border: "1px solid var(--line)", borderRadius: 6, textAlign: "center" }} />
              </label>
            ))}
            <button className="btn primary sm" onClick={gerar} disabled={salvando}>{salvando ? "Montando…" : "Refazer plano"}</button>
          </div>
        </div>
      )}
      {p.resumo.aviso && <p className="small" style={{ color: "var(--warn)" }}>{p.resumo.aviso}</p>}
      <div className="bar" style={{ marginBottom: 10 }}><i style={{ width: `${p.progresso.percentual}%`, background: "var(--ok)" }} /></div>
      <div className="small muted" style={{ marginBottom: 6 }}>{p.progresso.concluidas} de {p.progresso.tarefas} tarefas · {p.progresso.percentual}% do tempo planejado</div>
      {p.dias.map((d) => {
        const doDia = p.tarefas.filter((t) => t.dia === d.id);
        if (!doDia.length) return null;
        return (
          <div key={d.id} style={{ marginTop: 10 }}>
            <div className="tiny muted" style={{ fontWeight: 700, textTransform: "uppercase", letterSpacing: ".04em" }}>
              {d.nome} · {new Date(d.data + "T12:00:00").toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit" })}
            </div>
            {doDia.map((t) => (
              <div key={t.id} className="row" style={{ padding: "6px 0", borderBottom: "1px solid var(--line)", flexWrap: "nowrap", alignItems: "flex-start" }}>
                <input type="checkbox" checked={t.concluida} onChange={() => marcar(t)} aria-label={`Concluir ${t.titulo}`} style={{ marginTop: 4 }} />
                <div style={{ flex: 1, minWidth: 0, opacity: t.concluida ? 0.55 : 1 }}>
                  <div style={{ fontWeight: 600, fontSize: ".88rem", textDecoration: t.concluida ? "line-through" : "none" }}>
                    {ICONE[t.tipo] ?? "•"} {t.titulo} <span className="tiny muted">· {t.minutos} min</span>
                  </div>
                  <div className="tiny muted">{t.descricao}</div>
                </div>
                <Link href={link(t)} className="btn ghost sm">Abrir</Link>
              </div>
            ))}
          </div>
        );
      })}
      {erro && <p className="small" style={{ color: "var(--bad)" }}>{erro}</p>}
    </div>
  );
}
