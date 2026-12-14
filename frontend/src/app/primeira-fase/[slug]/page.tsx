"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { apiGet, apiPost, apiPut } from "@/lib/tego-api";
import { DisciplinaDetalhe, corTaxa } from "@/lib/oab";
import Treino from "@/components/Treino";
import Markdown from "@/components/Markdown";

type Aba = "topicos" | "treino" | "simulado";

export default function Materia() {
  const { slug } = useParams<{ slug: string }>();
  const router = useRouter();
  const [d, setD] = useState<DisciplinaDetalhe | null>(null);
  const [erro, setErro] = useState("");
  const [aba, setAba] = useState<Aba>("topicos");
  const [topicoTreino, setTopicoTreino] = useState<string | null>(null);
  const [resumo, setResumo] = useState<{ topico: string; conteudo: string; fonte: string } | null>(null);
  const [carregandoResumo, setCarregandoResumo] = useState<string | null>(null);
  const [editando, setEditando] = useState(false);
  const [textoEdit, setTextoEdit] = useState("");
  const [qtd, setQtd] = useState(10);
  const [criando, setCriando] = useState(false);
  const [docente, setDocente] = useState(false);

  const carregar = useCallback(() => {
    apiGet<DisciplinaDetalhe>(`/api/oab/disciplinas/${slug}`).then(setD).catch((e) => setErro(e?.message || "Erro ao carregar."));
  }, [slug]);

  useEffect(() => {
    carregar();
    try {
      const t = new URLSearchParams(window.location.search).get("topico");
      if (t) { setTopicoTreino(t); setAba("treino"); }
    } catch {}
    try { setDocente(["admin", "professor", "mentor"].includes(JSON.parse(localStorage.getItem("mt_user") || "{}").role)); } catch {}
  }, [carregar]);

  async function abrirResumo(topico: string) {
    setCarregandoResumo(topico); setErro(""); setEditando(false);
    try {
      const r = await apiGet<{ topico: string; conteudo: string; fonte: string }>(
        `/api/oab/disciplinas/${slug}/resumo?topico=${encodeURIComponent(topico)}`);
      setResumo(r);
      carregar();
    } catch (e) {
      setErro(e instanceof Error ? e.message : "Não foi possível abrir o resumo.");
    } finally { setCarregandoResumo(null); }
  }

  async function salvarResumo() {
    if (!resumo) return;
    try {
      await apiPut(`/api/oab/disciplinas/${slug}/resumo`, { topico: resumo.topico, conteudo: textoEdit });
      setResumo({ ...resumo, conteudo: textoEdit, fonte: "professor" });
      setEditando(false);
    } catch (e) { setErro(e instanceof Error ? e.message : "Erro ao salvar."); }
  }

  async function criarSimulado() {
    setCriando(true); setErro("");
    try {
      const r = await apiPost<{ id: string }>("/api/oab/simulados", { modo: "materia", disciplina: slug, quantidade: qtd });
      router.push(`/simulado/${r.id}`);
    } catch (e) {
      setErro(e instanceof Error ? e.message : "Não foi possível criar o simulado.");
      setCriando(false);
    }
  }

  if (!d) return <div className="loading">{erro || "Carregando matéria…"}</div>;

  const tab = (id: Aba, rotulo: string) => (
    <button type="button" onClick={() => { setAba(id); setErro(""); }} className={aba === id ? "on" : ""}
      style={{ background: "none", border: 0, borderBottom: `2px solid ${aba === id ? "var(--brand)" : "transparent"}`,
               padding: "8px 4px", marginRight: 16, fontWeight: 700, cursor: "pointer", color: aba === id ? "var(--brand)" : "var(--ink-2)", font: "inherit" }}>
      {rotulo}
    </button>
  );

  return (
    <div style={{ maxWidth: 900, margin: "0 auto" }}>
      <Link href="/primeira-fase" className="small" style={{ color: "var(--brand)" }}>← Todas as matérias</Link>
      <div className="pagehead" style={{ marginTop: 6 }}>
        <div>
          <h1 style={{ margin: 0, fontSize: "1.35rem" }}>{d.nome}</h1>
          <p className="small muted" style={{ margin: "2px 0 0" }}>
            {d.questoes_prova} questões na prova · {d.banco} no banco ·{" "}
            {d.respondidas ? <>você acertou <strong style={{ color: corTaxa(d.taxa) }}>{d.taxa}%</strong> de {d.respondidas}</> : "ainda não estudada"}
          </p>
        </div>
      </div>

      <div style={{ borderBottom: "1px solid var(--line)", marginBottom: 14 }}>
        {tab("topicos", "📚 Tópicos e resumos")}
        {tab("treino", "📝 Treinar questões")}
        {tab("simulado", "🏁 Simulado da matéria")}
      </div>

      {erro && (
        <div className="card" role="alert" style={{ color: "var(--bad)", marginBottom: 12, display: "flex", gap: 12, alignItems: "center" }}>
          <span style={{ flex: 1 }}>{erro}</span>
          <button type="button" className="btn ghost sm" onClick={() => setErro("")} aria-label="Fechar aviso">✕</button>
        </div>
      )}

      {aba === "topicos" && (
        <div className="list">
          {d.topicos.map((t) => (
            <div key={t.nome} className="li" style={{ flexWrap: "wrap" }}>
              <div className="grow">
                <div className="t" style={{ whiteSpace: "normal" }}>{t.nome.charAt(0).toUpperCase() + t.nome.slice(1)}</div>
                <div className="tiny muted">
                  {t.respondidas ? <>acerto <strong style={{ color: corTaxa(t.taxa) }}>{t.taxa}%</strong> em {t.respondidas}</> : "sem questões respondidas"}
                  {t.tem_resumo ? " · resumo pronto" : ""}
                </div>
              </div>
              <button className="btn sm" onClick={() => abrirResumo(t.nome)} disabled={carregandoResumo !== null}>
                {carregandoResumo === t.nome ? "Abrindo…" : "Resumo"}
              </button>
              <button className="btn primary sm" onClick={() => { setTopicoTreino(t.nome); setAba("treino"); setErro(""); }}>Treinar</button>
            </div>
          ))}
        </div>
      )}

      {aba === "treino" && (
        <>
          <div className="row" style={{ marginBottom: 10 }}>
            <span className="small">Tópico:</span>
            <select className="in" style={{ width: "auto", height: 34 }} value={topicoTreino ?? ""}
              onChange={(e) => setTopicoTreino(e.target.value || null)}>
              <option value="">Todos os tópicos</option>
              {d.topicos.map((t) => <option key={t.nome} value={t.nome}>{t.nome}</option>)}
            </select>
          </div>
          <Treino key={topicoTreino ?? "todos"} disciplina={slug} topico={topicoTreino} onRespondeu={carregar} />
        </>
      )}

      {aba === "simulado" && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Simulado de {d.nome}</h3>
          <p className="small muted">
            Cronômetro no ritmo da prova (3 min 45 s por questão), sem ver a resposta na hora. No final, gabarito comentado
            com o fundamento de cada questão. Primeiro vêm as questões que você nunca fez; se faltarem, a IA cria novas.
          </p>
          <div className="row">
            {d.quantidades_simulado.map((n) => (
              <button key={n} type="button" className={`btn sm ${qtd === n ? "primary" : ""}`} onClick={() => setQtd(n)}>{n} questões</button>
            ))}
          </div>
          <button className="btn primary" style={{ marginTop: 14 }} disabled={criando} onClick={criarSimulado}>
            {criando ? "Preparando…" : `Começar simulado de ${qtd} questões`}
          </button>
        </div>
      )}

      {resumo && (
        <div role="dialog" aria-modal="true" onClick={() => setResumo(null)}
          style={{ position: "fixed", inset: 0, background: "rgba(15,23,42,.45)", zIndex: 50, display: "flex", alignItems: "flex-start", justifyContent: "center", padding: "4vh 12px", overflowY: "auto" }}>
          <div className="card" onClick={(e) => e.stopPropagation()} style={{ maxWidth: 760, width: "100%" }}>
            <div className="row between" style={{ marginBottom: 6 }}>
              <strong>{resumo.topico}</strong>
              <span className="row">
                {docente && !editando && <button className="btn sm" onClick={() => { setTextoEdit(resumo.conteudo); setEditando(true); }}>Editar</button>}
                <button className="btn sm" onClick={() => setResumo(null)} aria-label="Fechar">✕</button>
              </span>
            </div>
            <div className="tiny muted" style={{ marginBottom: 10 }}>
              {resumo.fonte === "professor" ? "Escrito pelo professor" : "Gerado pela IA e revisável pelos professores. Confira sempre a lei seca."}
            </div>
            {editando ? (
              <>
                <textarea className="in" style={{ height: 380, fontFamily: "inherit", padding: 10 }} value={textoEdit} onChange={(e) => setTextoEdit(e.target.value)} />
                <div className="row" style={{ marginTop: 8 }}>
                  <button className="btn primary sm" onClick={salvarResumo}>Salvar</button>
                  <button className="btn sm" onClick={() => setEditando(false)}>Cancelar</button>
                </div>
              </>
            ) : <Markdown texto={resumo.conteudo} />}
            <button className="btn primary block" style={{ marginTop: 12 }} onClick={() => { setTopicoTreino(resumo.topico); setResumo(null); setAba("treino"); }}>
              Treinar questões deste tópico →
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
