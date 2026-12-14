"use client";

import ComentariosAlternativas from "@/components/ComentariosAlternativas";
import FonteTag from "@/components/FonteTag";
import { useCallback, useEffect, useRef, useState } from "react";
import { apiGet, apiPost } from "@/lib/tego-api";
import { Questao } from "@/lib/oab";

type Correcao = { correta: boolean; gabarito: string; explicacao: string; comentarios?: Record<string, string> | null; fundamento: string | null; taxa_acerto_geral: number | null };

export default function Treino({ disciplina, topico, onRespondeu }: {
  disciplina: string; topico?: string | null; onRespondeu?: () => void;
}) {
  const [q, setQ] = useState<Questao | null>(null);
  const [aviso, setAviso] = useState("");
  const [escolha, setEscolha] = useState<string | null>(null);
  const [cor, setCor] = useState<Correcao | null>(null);
  const [carregando, setCarregando] = useState(false);
  const [erro, setErro] = useState("");
  const [placar, setPlacar] = useState({ certas: 0, total: 0 });
  const inicio = useRef(Date.now());

  const proxima = useCallback(async () => {
    setCarregando(true); setErro(""); setCor(null); setEscolha(null); setAviso("");
    try {
      const params = new URLSearchParams({ disciplina });
      if (topico) params.set("topico", topico);
      const r = await apiGet<{ questao: Questao; repetida: boolean; gerada_agora?: boolean }>(`/api/oab/treino/proxima?${params}`);
      setQ(r.questao);
      if (r.repetida) setAviso("Você já respondeu todas as questões inéditas daqui. Esta é uma revisão de questão que você errou ou já viu.");
      inicio.current = Date.now();
    } catch (e) {
      setErro(e instanceof Error ? e.message : "Não foi possível carregar a questão.");
    } finally { setCarregando(false); }
  }, [disciplina, topico]);

  useEffect(() => { proxima(); }, [proxima]);

  async function responder() {
    if (!q || !escolha) return;
    setCarregando(true);
    try {
      const r = await apiPost<Correcao>(`/api/oab/treino/${q.id}/responder`, {
        resposta: escolha, tempo_segundos: Math.round((Date.now() - inicio.current) / 1000),
      });
      setCor(r);
      setPlacar((p) => ({ certas: p.certas + (r.correta ? 1 : 0), total: p.total + 1 }));
      onRespondeu?.();
    } catch (e) {
      setErro(e instanceof Error ? e.message : "Erro ao enviar a resposta.");
    } finally { setCarregando(false); }
  }

  if (erro && !q) return <div className="card" style={{ color: "var(--bad)" }}>{erro} <button className="btn sm" onClick={proxima}>Tentar de novo</button></div>;
  if (!q) return <div className="card loading">Buscando questão… {carregando ? "(se a IA estiver criando novas, pode levar até 1 minuto)" : ""}</div>;

  return (
    <div className="card">
      <div className="row between" style={{ marginBottom: 8 }}>
        <span className="row" style={{ gap: 6 }}>
          {q.topico && <span className="pill gray">{q.topico}</span>}
          <FonteTag fonte={q.fonte} exame={q.exame} />
        </span>
        {placar.total > 0 && <span className="small muted">Nesta sessão: <strong>{placar.certas}/{placar.total}</strong></span>}
      </div>
      {aviso && <p className="small" style={{ color: "var(--warn)", margin: "0 0 8px" }}>{aviso}</p>}
      <p style={{ whiteSpace: "pre-wrap", lineHeight: 1.6, margin: "0 0 12px" }}>{q.enunciado}</p>
      <div className="stack">
        {(Object.entries(q.alternativas) as [string, string][]).map(([letra, texto]) => {
          const marcada = escolha === letra;
          const certa = cor && cor.gabarito === letra;
          const errada = cor && marcada && !cor.correta;
          return (
            <button key={letra} type="button" disabled={!!cor} onClick={() => setEscolha(letra)}
              style={{
                display: "flex", gap: 10, textAlign: "left", width: "100%", padding: "10px 12px", borderRadius: 10, cursor: cor ? "default" : "pointer",
                border: `2px solid ${certa ? "var(--ok)" : errada ? "var(--bad)" : marcada ? "var(--brand)" : "var(--line)"}`,
                background: certa ? "var(--ok-50)" : errada ? "var(--bad-50)" : marcada ? "var(--brand-50)" : "#fff",
                color: "var(--ink)", font: "inherit", lineHeight: 1.5,
              }}>
              <strong style={{ minWidth: 18 }}>{letra})</strong><span>{texto}</span>
            </button>
          );
        })}
      </div>

      {!cor ? (
        <div className="row" style={{ marginTop: 14 }}>
          <button className="btn primary" disabled={!escolha || carregando} onClick={responder}>Responder</button>
          <button className="btn ghost" onClick={proxima} disabled={carregando}>Pular</button>
        </div>
      ) : (
        <div style={{ marginTop: 14 }}>
          <div className="card" style={{ background: cor.correta ? "var(--ok-50)" : "var(--bad-50)", borderColor: "transparent", boxShadow: "none" }}>
            <strong style={{ color: cor.correta ? "var(--ok)" : "var(--bad)" }}>
              {cor.correta ? "✓ Isso mesmo!" : `✗ A resposta certa é a letra ${cor.gabarito}.`}
            </strong>
            <p style={{ margin: "6px 0 0", lineHeight: 1.6 }}>{cor.explicacao}</p>
            {cor.fundamento && <p className="small" style={{ margin: "6px 0 0" }}>📖 <strong>Fundamento:</strong> {cor.fundamento}</p>}
            <ComentariosAlternativas comentarios={cor.comentarios} gabarito={cor.gabarito} marcou={escolha} />
            {cor.taxa_acerto_geral !== null && <p className="tiny muted" style={{ margin: "6px 0 0" }}>{cor.taxa_acerto_geral}% dos alunos acertam esta questão.</p>}
          </div>
          <button className="btn primary" style={{ marginTop: 12 }} onClick={proxima} disabled={carregando}>
            {carregando ? "Carregando…" : "Próxima questão →"}
          </button>
        </div>
      )}
      {erro && <p className="small" style={{ color: "var(--bad)" }}>{erro}</p>}
    </div>
  );
}
