"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import { apiGet, apiPost } from "@/lib/tego-api";

type QuestaoProva = {
  id: string;
  numero_questao: number | null;
  disciplina: string;
  topico: string | null;
  enunciado: string;
  alternativa_a: string;
  alternativa_b: string;
  alternativa_c: string;
  alternativa_d: string;
  macete: string | null;
  dicas_eliminacao: Record<string, string> | string | null;
  taxa_acerto: number | null;
};

type Prova = { exame: string; aplicada_em?: string | null; observacoes?: string | null };

type Correcao = { correta: boolean; gabarito: string; explicacao: string; fundamento: string | null };

const POR_PAGINA = 10;

export default function ExameDetalhe() {
  const { exame } = useParams<{ exame: string }>();
  const [prova, setProva] = useState<Prova | null>(null);
  const [questoes, setQuestoes] = useState<QuestaoProva[]>([]);
  const [erro, setErro] = useState("");
  const [disc, setDisc] = useState("todas");
  const [visiveis, setVisiveis] = useState(POR_PAGINA);
  const [placar, setPlacar] = useState({ certas: 0, total: 0 });

  useEffect(() => {
    apiGet<{ prova: Prova; questoes: QuestaoProva[] }>(`/api/oab/provas-antigas/${exame}`)
      .then((r) => { setProva(r.prova); setQuestoes(r.questoes); })
      .catch((e) => setErro(e instanceof Error ? e.message : "Não foi possível carregar o exame."));
  }, [exame]);

  const disciplinas = useMemo(() => Array.from(new Set(questoes.map((q) => q.disciplina))).sort(), [questoes]);
  const filtradas = disc === "todas" ? questoes : questoes.filter((q) => q.disciplina === disc);

  if (!prova) return <div className="loading">{erro || "Carregando exame…"}</div>;

  const data = prova.aplicada_em ? new Date(`${prova.aplicada_em.slice(0, 10)}T12:00:00`).toLocaleDateString("pt-BR") : null;
  const preliminar = prova.observacoes?.includes("gabarito preliminar");
  const tipoCaderno = prova.observacoes?.match(/conforme o caderno Tipo (\d)/)?.[1];

  return (
    <div className="stack">
      <div className="pagehead">
        <div>
          <Link href="/provas-antigas" className="small">← Provas anteriores</Link>
          <h1 style={{ marginTop: 4 }}>{prova.exame} de Ordem Unificado</h1>
          <p className="muted">
            {data && <>Aplicado em {data} · </>}{questoes.length} questões oficiais
            {tipoCaderno && <> · numeração do caderno Tipo {tipoCaderno}</>}
            {placar.total > 0 && <> · você acertou <strong>{placar.certas}/{placar.total}</strong></>}
          </p>
        </div>
      </div>

      {preliminar && (
        <div className="card small" style={{ background: "var(--warn-50)", borderColor: "transparent" }}>
          A FGV publicou só o gabarito preliminar deste exame. Uma questão anulada depois dos recursos pode ainda aparecer aqui.
        </div>
      )}

      <select value={disc} onChange={(e) => { setDisc(e.target.value); setVisiveis(POR_PAGINA); }} style={{ maxWidth: 360 }}>
        <option value="todas">Todas as disciplinas ({questoes.length})</option>
        {disciplinas.map((d) => (
          <option key={d} value={d}>{d} ({questoes.filter((q) => q.disciplina === d).length})</option>
        ))}
      </select>

      {filtradas.slice(0, visiveis).map((q) => (
        <QuestaoCard key={q.id} q={q} onRespondeu={(ok) => setPlacar((p) => ({ certas: p.certas + (ok ? 1 : 0), total: p.total + 1 }))} />
      ))}

      {visiveis < filtradas.length && (
        <button className="btn" onClick={() => setVisiveis((v) => v + POR_PAGINA)}>
          Mostrar mais ({filtradas.length - visiveis} restantes)
        </button>
      )}
    </div>
  );
}

function QuestaoCard({ q, onRespondeu }: { q: QuestaoProva; onRespondeu: (ok: boolean) => void }) {
  const [escolha, setEscolha] = useState<string | null>(null);
  const [cor, setCor] = useState<Correcao | null>(null);
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState("");
  const inicio = useRef(Date.now());

  const alternativas: [string, string][] = [
    ["A", q.alternativa_a], ["B", q.alternativa_b], ["C", q.alternativa_c], ["D", q.alternativa_d],
  ];
  let dicas: Record<string, string> = {};
  try {
    dicas = typeof q.dicas_eliminacao === "string" ? JSON.parse(q.dicas_eliminacao) : q.dicas_eliminacao || {};
  } catch { /* sem dicas */ }

  async function responder() {
    if (!escolha) return;
    setEnviando(true); setErro("");
    try {
      const r = await apiPost<Correcao>(`/api/oab/treino/${q.id}/responder`, {
        resposta: escolha, tempo_segundos: Math.round((Date.now() - inicio.current) / 1000),
      });
      setCor(r);
      onRespondeu(r.correta);
    } catch (e) {
      setErro(e instanceof Error ? e.message : "Erro ao enviar a resposta.");
    } finally { setEnviando(false); }
  }

  return (
    <div className="card">
      <div className="row" style={{ gap: 6, marginBottom: 8, flexWrap: "wrap" }}>
        <span className="pill">Questão {q.numero_questao}</span>
        <span className="pill gray">{q.disciplina}</span>
        {q.topico && <span className="pill gray">{q.topico}</span>}
      </div>
      <p style={{ whiteSpace: "pre-wrap", lineHeight: 1.6, margin: "0 0 12px" }}>{q.enunciado}</p>
      <div className="stack">
        {alternativas.map(([letra, texto]) => {
          const marcada = escolha === letra;
          const certa = cor && cor.gabarito === letra;
          const errada = cor && marcada && !cor.correta;
          return (
            <button key={letra} type="button" disabled={!!cor} onClick={() => setEscolha(letra)}
              style={{
                display: "flex", gap: 10, textAlign: "left", width: "100%", padding: "10px 12px", borderRadius: 10,
                cursor: cor ? "default" : "pointer", color: "var(--ink)", font: "inherit", lineHeight: 1.5,
                border: `2px solid ${certa ? "var(--ok)" : errada ? "var(--bad)" : marcada ? "var(--brand)" : "var(--line)"}`,
                background: certa ? "var(--ok-50)" : errada ? "var(--bad-50)" : marcada ? "var(--brand-50)" : "#fff",
              }}>
              <strong style={{ minWidth: 18 }}>{letra})</strong><span>{texto}</span>
            </button>
          );
        })}
      </div>

      {!cor ? (
        <button className="btn primary" style={{ marginTop: 14 }} disabled={!escolha || enviando} onClick={responder}>
          {enviando ? "Corrigindo…" : "Responder"}
        </button>
      ) : (
        <div className="card" style={{ marginTop: 14, background: cor.correta ? "var(--ok-50)" : "var(--bad-50)", borderColor: "transparent", boxShadow: "none" }}>
          <strong style={{ color: cor.correta ? "var(--ok)" : "var(--bad)" }}>
            {cor.correta ? "✓ Isso mesmo!" : `✗ O gabarito oficial é a letra ${cor.gabarito}.`}
          </strong>
          <p style={{ margin: "6px 0 0", lineHeight: 1.6 }}>{cor.explicacao}</p>
          {cor.fundamento && <p className="small" style={{ margin: "6px 0 0" }}><strong>Fundamento:</strong> {cor.fundamento}</p>}
          {q.macete && <p className="small" style={{ margin: "8px 0 0" }}>💡 <strong>Macete:</strong> {q.macete}</p>}
          {Object.keys(dicas).length > 0 && (
            <div className="small" style={{ marginTop: 8 }}>
              <strong>Como eliminar as erradas:</strong>
              <ul style={{ margin: "4px 0 0", paddingLeft: 18 }}>
                {Object.entries(dicas).sort().map(([l, d]) => <li key={l}><strong>{l})</strong> {d}</li>)}
              </ul>
            </div>
          )}
          {q.taxa_acerto !== null && <p className="tiny muted" style={{ margin: "6px 0 0" }}>{q.taxa_acerto}% dos alunos acertam esta questão.</p>}
        </div>
      )}
      {erro && <p className="small" style={{ color: "var(--bad)" }}>{erro}</p>}
    </div>
  );
}
