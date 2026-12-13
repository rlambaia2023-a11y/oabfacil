"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { apiGet, apiPost } from "@/lib/tego-api";

type Tarefa = { id: string; tipo: string; texto: string; disciplina?: string; disciplina_nome?: string | null; topico?: string | null; concluida: boolean };
type Semana = { semana: number; fase: string; carga: string; inicio: string; fim: string; foco: string; tarefas: Tarefa[]; concluidas: number; situacao: string };
type Plano = {
  slug: string; titulo: string; data_prova: string; data_2fase: string; meta: string; ritmo: string[]; regras: string[]; fonte: string;
  hoje: string; semana_atual: number; dias_ate_prova: number; ativo: boolean;
  progresso: { total: number; concluidas: number; percentual: number; atrasadas: number }; semanas: Semana[];
};
type AlunoPlano = { id: string; nome: string; total: number; concluidas: number; percentual: number; atrasadas: number };

const ICONE: Record<string, string> = { simulado: "🏁", estudo: "📚", revisao: "🔁", marco: "📌" };
const dm = (iso: string) => new Date(iso + "T12:00:00").toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit" });

function link(t: Tarefa) {
  if (t.tipo === "estudo" && t.disciplina) return `/primeira-fase/${t.disciplina}${t.topico ? `?topico=${encodeURIComponent(t.topico)}` : ""}`;
  if (t.tipo === "simulado") return "/simulado";
  if (t.tipo === "revisao") return "/caderno";
  return null;
}

export default function PlanoPage() {
  const [p, setP] = useState<Plano | null>(null);
  const [aberta, setAberta] = useState<number | null>(null);
  const [turma, setTurma] = useState<AlunoPlano[] | null>(null);
  const [docente, setDocente] = useState(false);
  const [erro, setErro] = useState("");

  const carregar = useCallback(() => {
    apiGet<Plano>("/api/oab/plano").then((x) => { setP(x); setAberta((a) => a ?? (x.semana_atual >= 1 && x.semana_atual <= x.semanas.length ? x.semana_atual : 1)); })
      .catch((e) => setErro(e?.message || "Erro ao carregar o plano."));
  }, []);

  useEffect(() => {
    carregar();
    try {
      const d = ["admin", "professor", "mentor"].includes(JSON.parse(localStorage.getItem("mt_user") || "{}").role);
      setDocente(d);
      if (d) apiGet<{ alunos: AlunoPlano[] }>("/api/oab/plano/turma").then((r) => setTurma(r.alunos)).catch(() => {});
    } catch {}
  }, [carregar]);

  async function marcar(t: Tarefa) {
    if (!p) return;
    setP({ ...p, semanas: p.semanas.map((s) => ({ ...s, tarefas: s.tarefas.map((x) => x.id === t.id ? { ...x, concluida: !x.concluida } : x) })) });
    try { await apiPost("/api/oab/plano/tarefa", { tarefa_id: t.id, concluida: !t.concluida }); carregar(); }
    catch (e) { setErro(e instanceof Error ? e.message : "Erro ao salvar."); carregar(); }
  }

  async function ativar() {
    await apiPost("/api/oab/plano/ativar", {});
    carregar();
  }

  if (!p) return <div className="loading">{erro || "Carregando o plano…"}</div>;
  const atual = p.semanas.find((s) => s.semana === p.semana_atual);

  return (
    <div style={{ maxWidth: 940, margin: "0 auto" }}>
      <div className="pagehead">
        <div>
          <h1 style={{ margin: 0, fontSize: "1.4rem" }}>🗓️ {p.titulo}</h1>
          <p className="small muted" style={{ margin: "2px 0 0" }}>
            21 semanas até a 1ª fase em {new Date(p.data_prova + "T12:00:00").toLocaleDateString("pt-BR")} · faltam <strong>{p.dias_ate_prova} dias</strong>
          </p>
        </div>
        {!p.ativo && <button className="btn primary" onClick={ativar}>Seguir este plano</button>}
      </div>

      <div className="grid g3 g-stack-m">
        <div className="card" style={{ marginTop: 0 }}>
          <div className="kpi-label">Progresso</div>
          <div className="kpi-value">{p.progresso.percentual}%</div>
          <div className="bar" style={{ marginTop: 6 }}><i style={{ width: `${p.progresso.percentual}%`, background: "var(--ok)" }} /></div>
          <div className="tiny muted" style={{ marginTop: 4 }}>{p.progresso.concluidas} de {p.progresso.total} tarefas</div>
        </div>
        <div className="card" style={{ marginTop: 0 }}>
          <div className="kpi-label">Semana atual</div>
          <div className="kpi-value">{p.semana_atual >= 1 && p.semana_atual <= 21 ? `${p.semana_atual} de 21` : p.semana_atual < 1 ? "começa em breve" : "concluído"}</div>
          <div className="tiny muted">{atual?.fase}</div>
        </div>
        <div className="card" style={{ marginTop: 0 }}>
          <div className="kpi-label">Em atraso</div>
          <div className="kpi-value" style={{ color: p.progresso.atrasadas ? "var(--warn)" : "var(--ok)" }}>{p.progresso.atrasadas}</div>
          <div className="tiny muted">{p.progresso.atrasadas ? "se atrasar, corte teoria nova, nunca questões e revisão" : "em dia"}</div>
        </div>
      </div>

      <div className="tip" style={{ margin: "14px 0" }}>
        <span>🎯</span><span className="small"><strong>Meta:</strong> {p.meta}</span>
      </div>

      {p.semanas.map((s) => {
        const aberto = aberta === s.semana;
        const ok = s.concluidas === s.tarefas.length;
        return (
          <div key={s.semana} className="card" style={{ marginTop: 10, borderColor: s.situacao === "atual" ? "var(--brand)" : undefined, opacity: s.situacao === "passada" && ok ? 0.7 : 1 }}>
            <button type="button" onClick={() => setAberta(aberto ? null : s.semana)}
              style={{ width: "100%", background: "none", border: 0, padding: 0, cursor: "pointer", font: "inherit", color: "inherit", textAlign: "left" }}>
              <div className="row between" style={{ flexWrap: "nowrap" }}>
                <div style={{ minWidth: 0 }}>
                  <div className="tiny muted" style={{ fontWeight: 700, textTransform: "uppercase", letterSpacing: ".04em" }}>
                    Semana {s.semana} · {dm(s.inicio)} a {dm(s.fim)} · {s.fase}{s.carga === "leve" ? " · semana leve" : ""}
                  </div>
                  <div style={{ fontWeight: 700, marginTop: 2 }}>{s.foco}</div>
                </div>
                <span className={`pill ${ok ? "ok" : s.situacao === "atual" ? "" : s.situacao === "passada" ? "warn" : "gray"}`} style={{ flexShrink: 0 }}>
                  {s.situacao === "atual" ? "esta semana · " : ""}{s.concluidas}/{s.tarefas.length}
                </span>
              </div>
            </button>
            {aberto && (
              <div style={{ marginTop: 10 }}>
                {s.tarefas.map((t) => {
                  const l = link(t);
                  return (
                    <div key={t.id} className="row" style={{ padding: "7px 0", borderTop: "1px solid var(--line)", flexWrap: "nowrap", alignItems: "flex-start" }}>
                      <input type="checkbox" checked={t.concluida} onChange={() => marcar(t)} aria-label={`Concluir: ${t.texto}`} style={{ marginTop: 4 }} />
                      <div style={{ flex: 1, minWidth: 0, textDecoration: t.concluida ? "line-through" : "none", opacity: t.concluida ? 0.6 : 1 }}>
                        <span className="small">{ICONE[t.tipo] ?? "•"} {t.texto}</span>
                      </div>
                      {l && <Link href={l} className="btn ghost sm">{t.tipo === "estudo" ? "Estudar" : t.tipo === "simulado" ? "Abrir" : "Revisar"}</Link>}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        );
      })}

      <div className="grid g2 g-stack-m" style={{ marginTop: 14 }}>
        <div className="card" style={{ marginTop: 0 }}>
          <h3 style={{ marginTop: 0 }}>⏱️ Ritmo</h3>
          <ul className="small" style={{ paddingLeft: 18, lineHeight: 1.7, margin: 0 }}>{p.ritmo.map((r) => <li key={r}>{r}</li>)}</ul>
        </div>
        <div className="card" style={{ marginTop: 0 }}>
          <h3 style={{ marginTop: 0 }}>📏 Regras do plano</h3>
          <ol className="small" style={{ paddingLeft: 18, lineHeight: 1.7, margin: 0 }}>{p.regras.map((r) => <li key={r}>{r}</li>)}</ol>
        </div>
      </div>

      {docente && turma && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>👥 Progresso dos alunos no plano</h3>
          {turma.length === 0 ? <p className="small muted">Nenhum aluno nas suas turmas ainda.</p> : (
            <div className="list">
              {turma.map((a) => (
                <div key={a.id} className="li">
                  <div className="grow">
                    <div className="t">{a.nome}</div>
                    <div className="bar" style={{ marginTop: 4 }}><i style={{ width: `${a.percentual}%`, background: "var(--ok)" }} /></div>
                  </div>
                  <span className="small">{a.percentual}%</span>
                  {a.atrasadas > 0 && <span className="pill warn">{a.atrasadas} em atraso</span>}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
      <p className="tiny muted">{p.fonte}</p>
    </div>
  );
}
