"use client";

import ComentariosAlternativas from "@/components/ComentariosAlternativas";
import FonteTag from "@/components/FonteTag";
import { useCallback, useEffect, useState } from "react";
import { apiGet, apiPost } from "@/lib/tego-api";

type Item = {
  questao_id: string; disciplina: string; topico: string | null; enunciado: string; alternativas: Record<string, string>;
  gabarito: string; marcou: string | null; explicacao: string; fundamento: string | null; anotacao: string | null; comentarios?: Record<string, string> | null;
  revisoes: number; proxima: string; atrasada: boolean; fonte?: string; exame?: string | null;
};
type Caderno = { hoje: Item[]; proximas: Item[]; total_proximas: number; dominadas: number; intervalos: number[] };

function Cartao({ q, intervalos, onFeito }: { q: Item; intervalos: number[]; onFeito: () => void }) {
  const [ver, setVer] = useState(false);
  const [nota, setNota] = useState(q.anotacao ?? "");
  const [salvando, setSalvando] = useState(false);

  async function revisei() {
    setSalvando(true);
    try { await apiPost(`/api/oab/caderno/${q.questao_id}`, { revisei: true, anotacao: nota }); onFeito(); }
    finally { setSalvando(false); }
  }

  return (
    <div className="card">
      <div className="row" style={{ gap: 6, marginBottom: 6 }}>
        <span className="pill gray">{q.disciplina}</span>
        <FonteTag fonte={q.fonte} exame={q.exame} />
        {q.topico && <span className="pill gray">{q.topico}</span>}
        <span className="pill accent">revisão {q.revisoes + 1} de {intervalos.length}</span>
        {q.atrasada && <span className="pill warn">atrasada</span>}
      </div>
      <p style={{ whiteSpace: "pre-wrap", lineHeight: 1.6, margin: "0 0 8px" }}>{q.enunciado}</p>
      {!ver ? (
        <>
          {Object.entries(q.alternativas).map(([l, t]) => <div key={l} className="small" style={{ padding: "3px 0" }}>{l}) {t}</div>)}
          <button className="btn primary sm" style={{ marginTop: 10 }} onClick={() => setVer(true)}>Pensei na resposta — mostrar</button>
        </>
      ) : (
        <>
          {Object.entries(q.alternativas).map(([l, t]) => (
            <div key={l} className="small" style={{ padding: "4px 8px", borderRadius: 6, marginBottom: 2,
              background: l === q.gabarito ? "var(--ok-50)" : l === q.marcou ? "var(--bad-50)" : "transparent", fontWeight: l === q.gabarito ? 700 : 400 }}>
              {l}) {t}{l === q.marcou ? "  ← você marcou" : ""}
            </div>
          ))}
          <p className="small" style={{ lineHeight: 1.6 }}><strong>Por quê:</strong> {q.explicacao}</p>
          {q.fundamento && <p className="small">📖 <strong>Lei seca:</strong> {q.fundamento}</p>}
          <ComentariosAlternativas comentarios={q.comentarios} gabarito={q.gabarito} marcou={q.marcou} />
          <label className="small" style={{ fontWeight: 600 }}>A regra numa frase (o que diferenciava a certa):</label>
          <input className="in" style={{ marginTop: 4 }} value={nota} onChange={(e) => setNota(e.target.value)} maxLength={1000}
            placeholder="Ex.: prescrição disciplinar = 5 anos da constatação oficial, não do fato" />
          <button className="btn ok sm" style={{ marginTop: 10 }} disabled={salvando} onClick={revisei}>
            {q.revisoes + 1 >= intervalos.length ? "Revisei — dominei esta" : `Revisei — volta em ${intervalos[q.revisoes + 1]} dias do erro`}
          </button>
        </>
      )}
    </div>
  );
}

export default function CadernoPage() {
  const [c, setC] = useState<Caderno | null>(null);
  const [erro, setErro] = useState("");
  const carregar = useCallback(() => {
    apiGet<Caderno>("/api/oab/caderno").then(setC).catch((e) => setErro(e?.message || "Erro ao carregar."));
  }, []);
  useEffect(() => { carregar(); }, [carregar]);

  if (!c) return <div className="loading">{erro || "Abrindo o caderno de erros…"}</div>;
  return (
    <div style={{ maxWidth: 860, margin: "0 auto" }}>
      <h1 style={{ fontSize: "1.4rem", margin: "0 0 4px" }}>📒 Caderno de erros</h1>
      <p className="small muted" style={{ marginTop: 0 }}>
        Toda questão que você erra entra aqui e volta para revisão {c.intervalos.join(", ")} dias depois do erro.
        Escreva a regra numa frase: na revisão de sexta e antes de cada simulado, é ela que você relê.
      </p>
      <div className="grid g3 g-stack-m" style={{ marginBottom: 6 }}>
        <div className="card" style={{ marginTop: 0 }}><div className="kpi-label">Para revisar hoje</div><div className="kpi-value">{c.hoje.length}</div></div>
        <div className="card" style={{ marginTop: 0 }}><div className="kpi-label">Próximas revisões</div><div className="kpi-value">{c.total_proximas}</div></div>
        <div className="card" style={{ marginTop: 0 }}><div className="kpi-label">Dominadas</div><div className="kpi-value" style={{ color: "var(--ok)" }}>{c.dominadas}</div></div>
      </div>
      {c.hoje.length === 0 ? (
        <div className="card empty">Nada para revisar hoje. 👏 {c.total_proximas ? "As próximas aparecem abaixo." : "Erre à vontade nos treinos: é assim que o caderno se enche."}</div>
      ) : c.hoje.map((q) => <Cartao key={q.questao_id} q={q} intervalos={c.intervalos} onFeito={carregar} />)}
      {c.proximas.length > 0 && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Próximas revisões</h3>
          <div className="list">
            {c.proximas.map((q) => (
              <div key={q.questao_id} className="li">
                <div className="grow">
                  <div className="small" style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{q.enunciado}</div>
                  <div className="tiny muted">{q.disciplina}{q.anotacao ? ` · “${q.anotacao}”` : ""}</div>
                </div>
                <span className="pill gray">{new Date(q.proxima + "T12:00:00").toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit" })}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
