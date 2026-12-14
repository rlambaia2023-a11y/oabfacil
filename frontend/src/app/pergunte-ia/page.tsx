"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { apiDelete, apiGet, apiPost } from "@/lib/tego-api";
import Markdown from "@/components/Markdown";

type Fonte = { titulo: string; url: string; oficial?: boolean };
type Item = {
  id?: string;
  pergunta: string;
  resposta: string;
  fontes: Fonte[];
  origem?: string;
  conferida_na_web?: boolean;
  created_at?: string;
};

const DOCENTES = ["admin", "professor", "mentor"];

const SUGESTOES = [
  "Qual a diferença entre impedimento e incompatibilidade no Estatuto da OAB?",
  "Quando cabe agravo de instrumento depois do Tema 988 do STJ?",
  "Resposta à acusação x memoriais: como identificar a peça no enunciado da FGV?",
  "Prescrição retroativa: como calcular e qual o termo inicial depois da Lei 12.234/2010?",
  "O que mudou nas modalidades de licitação com a Lei 14.133/2021?",
  "Embargos à execução fiscal ou exceção de pré-executividade: quando usar cada um?",
];

function Resposta({ item, onApagar }: { item: Item; onApagar?: () => void }) {
  const [copiado, setCopiado] = useState(false);
  async function copiar() {
    const fontes = item.fontes.length ? "\n\nFontes:\n" + item.fontes.map((f) => `- ${f.titulo}: ${f.url}`).join("\n") : "";
    try {
      await navigator.clipboard.writeText(`${item.pergunta}\n\n${item.resposta.replace(/\*\*/g, "")}${fontes}`);
      setCopiado(true);
      setTimeout(() => setCopiado(false), 2000);
    } catch { /* sem permissão de cópia */ }
  }
  return (
    <div className="card" style={{ marginBottom: 14 }}>
      <div style={{ background: "var(--brand-50)", borderRadius: 10, padding: "10px 12px", marginBottom: 12, fontWeight: 600 }}>
        {item.pergunta}
      </div>
      <Markdown texto={item.resposta} />
      {item.fontes.length > 0 && (
        <div style={{ borderTop: "1px solid var(--line)", marginTop: 10, paddingTop: 10 }}>
          <div style={{ marginBottom: 6 }}>
            <span className="pill ok">Conferida na web</span>
          </div>
          <div className="tiny" style={{ fontWeight: 700, color: "var(--ink-2)", marginBottom: 6 }}>
            Fontes consultadas ({item.fontes.length})
          </div>
          <ol style={{ margin: 0, paddingLeft: 18 }} className="small">
            {item.fontes.map((f) => (
              <li key={f.url} style={{ marginBottom: 3, wordBreak: "break-word" }}>
                <a href={f.url} target="_blank" rel="noopener noreferrer">{f.titulo}</a>
                {f.oficial && (
                  <>
                    {" "}
                    <span className="pill ok">oficial</span>
                  </>
                )}
              </li>
            ))}
          </ol>
        </div>
      )}
      {item.fontes.length === 0 && (
        <div className="tiny" style={{ marginTop: 10, background: "var(--warn-50)", color: "var(--warn)", borderRadius: 8, padding: "6px 10px" }}>
          Sem fontes conferidas nesta resposta: a busca na web não retornou fontes, então ela veio só do conhecimento da IA. Vale checar a lei seca antes de usar em aula.
        </div>
      )}
      <div className="row between" style={{ marginTop: 10 }}>
        <span className="tiny muted">
          {item.created_at ? new Date(item.created_at).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" }) : ""}
        </span>
        <div className="row" style={{ gap: 6 }}>
          <button className="btn sm" onClick={copiar}>{copiado ? "Copiado ✓" : "Copiar"}</button>
          {onApagar && <button className="btn sm danger" onClick={onApagar}>Apagar</button>}
        </div>
      </div>
    </div>
  );
}

export default function PergunteIaPage() {
  const [role, setRole] = useState<string | null>(null);
  const [pergunta, setPergunta] = useState("");
  const [conversa, setConversa] = useState<Item[]>([]);
  const [historico, setHistorico] = useState<Item[]>([]);
  const [verHistorico, setVerHistorico] = useState(false);
  const [carregando, setCarregando] = useState(false);
  const [erro, setErro] = useState("");
  const fimRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    try {
      const u = JSON.parse(localStorage.getItem("mt_user") || "null");
      setRole(u?.role ?? "aluno");
    } catch { setRole("aluno"); }
  }, []);

  const docente = role !== null;  // aberto a todos os perfis no OAB Fácil

  const carregarHistorico = useCallback(async () => {
    try {
      const r = await apiGet<{ itens: Item[] }>("/api/pergunte-ia/historico?limite=50");
      setHistorico(r.itens);
    } catch { /* histórico é opcional */ }
  }, []);

  useEffect(() => { if (docente) carregarHistorico(); }, [docente, carregarHistorico]);

  async function perguntar(texto?: string) {
    const q = (texto ?? pergunta).trim();
    if (q.length < 3 || carregando) return;
    setCarregando(true);
    setErro("");
    try {
      const r = await apiPost<Item>("/api/pergunte-ia/perguntar", {
        pergunta: q,
        historico: conversa.slice(-3).map((c) => ({ pergunta: c.pergunta, resposta: c.resposta })),
      });
      setConversa((c) => [...c, { ...r, pergunta: q }]);
      setPergunta("");
      carregarHistorico();
      setTimeout(() => fimRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
    } catch (e) {
      setErro(e instanceof Error ? e.message : "Não foi possível responder agora.");
    } finally {
      setCarregando(false);
    }
  }

  async function apagar(id?: string) {
    if (!id) return;
    try {
      await apiDelete(`/api/pergunte-ia/historico/${id}`);
      setHistorico((h) => h.filter((i) => i.id !== id));
      setConversa((c) => c.filter((i) => i.id !== id));
    } catch (e) {
      setErro(e instanceof Error ? e.message : "Não foi possível apagar.");
    }
  }

  if (role === null) return <div className="loading">Carregando…</div>;

  if (!docente) {
    return (
      <div style={{ maxWidth: 700, margin: "0 auto" }}>
        <div className="card empty">
          <div style={{ fontSize: "2rem" }}>🔒</div>
          <p style={{ fontWeight: 700, margin: "6px 0" }}>Página exclusiva para professores e mentores</p>
          <p className="small muted" style={{ margin: 0 }}>O &quot;Pergunte à IA&quot; fica disponível só para quem dá aula na plataforma.</p>
        </div>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: 900, margin: "0 auto" }}>
      <div className="pagehead">
        <div>
          <h1 style={{ margin: 0, fontSize: "1.4rem" }}>💬 Tira-dúvidas jurídico</h1>
          <p style={{ margin: "2px 0 0", color: "var(--ink-3)", fontSize: ".85rem" }}>
            Dúvidas de Direito para a 1ª e a 2ª fase, respondidas cruzando lei, súmulas e jurisprudência (STF, STJ, TST)
          </p>
        </div>
        <div className="row">
          <button className={`btn sm ${!verHistorico ? "primary" : ""}`} onClick={() => setVerHistorico(false)}>Conversa</button>
          <button className={`btn sm ${verHistorico ? "primary" : ""}`} onClick={() => setVerHistorico(true)}>
            Minhas perguntas{historico.length ? ` (${historico.length})` : ""}
          </button>
        </div>
      </div>

      {erro && (
        <div className="card" style={{ background: "var(--bad-50)", borderColor: "var(--bad)", color: "var(--bad)", marginBottom: 14 }}>
          {erro}
        </div>
      )}

      {verHistorico ? (
        historico.length === 0
          ? <div className="card empty">Você ainda não fez nenhuma pergunta.</div>
          : historico.map((item) => <Resposta key={item.id} item={item} onApagar={() => apagar(item.id)} />)
      ) : (
        <>
          {conversa.length === 0 && !carregando && (
            <div className="card" style={{ marginBottom: 14 }}>
              <p style={{ margin: "0 0 10px", fontWeight: 600 }}>Algumas ideias para começar:</p>
              <div style={{ display: "grid", gap: 8 }}>
                {SUGESTOES.map((s) => (
                  <button key={s} className="btn" onClick={() => perguntar(s)}
                    style={{ height: "auto", padding: "10px 12px", whiteSpace: "normal", textAlign: "left", justifyContent: "flex-start", fontWeight: 500 }}>
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}

          {conversa.map((item, i) => (
            <div key={item.id ?? i} ref={i === conversa.length - 1 ? fimRef : undefined}>
              <Resposta item={item} onApagar={item.id ? () => apagar(item.id) : undefined} />
            </div>
          ))}

          {carregando && (
            <div className="card" style={{ marginBottom: 14 }}>
              <div className="small muted">⏳ Pesquisando e cruzando as fontes… pode levar até 1 minuto.</div>
            </div>
          )}

          <div className="card" style={{ position: "sticky", bottom: 10 }}>
            <textarea
              className="in"
              value={pergunta}
              onChange={(e) => setPergunta(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) perguntar(); }}
              placeholder="Escreva sua dúvida… (ex.: cabe RESE contra a pronúncia?)"
              maxLength={4000}
              style={{ minHeight: 80 }}
            />
            <div className="row between" style={{ marginTop: 8 }}>
              <span className="tiny muted">
                {conversa.length > 0 ? "A IA lembra das últimas perguntas desta conversa. " : ""}
                Confira sempre a conduta antes de aplicar.
              </span>
              <div className="row" style={{ gap: 6 }}>
                {conversa.length > 0 && (
                  <button className="btn sm" onClick={() => { setConversa([]); setErro(""); }} disabled={carregando}>Nova conversa</button>
                )}
                <button className="btn primary" onClick={() => perguntar()} disabled={carregando || pergunta.trim().length < 3}>
                  {carregando ? "Pensando…" : "Perguntar"}
                </button>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
