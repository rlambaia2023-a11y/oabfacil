"use client";
import React, { Suspense, useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import { apiGet, apiPost } from "@/lib/tego-api";
import Link from "next/link";

interface Alternativa { letra: string; texto: string; }
interface Flashcard {
  id: string; disciplina_id: number; disciplina_nome: string;
  topico: string; enunciado: string;
  alternativas: Alternativa[]; gabarito: string;
}

function FlashcardsContent() {
  const params = useSearchParams();
  const disciplinaParam = params.get("disciplina");
  const topicoParam = params.get("topico");

  const [cards, setCards] = useState<Flashcard[]>([]);
  const [idx, setIdx] = useState(0);
  const [virada, setVirada] = useState(false);
  const [respostaSel, setRespostaSel] = useState<string | null>(null);
  const [acertos, setAcertos] = useState(0);
  const [erros, setErros] = useState(0);
  const [terminado, setTerminado] = useState(false);
  const [carregando, setCarregando] = useState(true);
  const [err, setErr] = useState("");
  const tempoInicio = useRef<number>(Date.now());

  const carregar = useCallback(async () => {
    setCarregando(true);
    setErr("");
    setIdx(0);
    setVirada(false);
    setRespostaSel(null);
    setAcertos(0);
    setErros(0);
    setTerminado(false);
    tempoInicio.current = Date.now();
    try {
      const qs = new URLSearchParams({ limite: "15" });
      if (disciplinaParam) qs.set("disciplina", disciplinaParam);
      if (topicoParam) qs.set("topico", topicoParam);
      const r = await apiGet<{ flashcards: Flashcard[] }>(`/api/oab/flashcards?${qs}`);
      setCards(r.flashcards);
    } catch (e: unknown) {
      setErr((e as Error).message || "Erro ao carregar");
    } finally {
      setCarregando(false);
    }
  }, [disciplinaParam, topicoParam]);

  useEffect(() => { carregar(); }, [carregar]);

  if (err) return <div style={{ padding: "2rem", color: "#dc2626" }}>Erro: {err}</div>;
  if (carregando) return <div style={{ padding: "2rem", color: "var(--muted)" }}>Carregando flashcards…</div>;
  if (cards.length === 0) return (
    <div style={{ maxWidth: 600, margin: "2rem auto", padding: "1.5rem 1rem", textAlign: "center" }}>
      <p style={{ fontSize: "1.1rem", color: "var(--muted)" }}>Nenhuma questão encontrada para este filtro.</p>
      <Link href="/primeira-fase" style={{ color: "#1e3a8a", fontWeight: 700 }}>← Escolher matéria</Link>
    </div>
  );

  const card = cards[idx];

  async function responder(letra: string) {
    if (respostaSel) return;
    setRespostaSel(letra);
    setVirada(true);
    const correta = letra === card.gabarito;
    if (correta) setAcertos((a) => a + 1);
    else setErros((e) => e + 1);

    const tempo = Math.round((Date.now() - tempoInicio.current) / 1000);
    try {
      await apiPost(`/api/oab/treino/${card.id}/responder`, { resposta: letra, tempo_segundos: tempo });
    } catch { /* silencioso */ }
    tempoInicio.current = Date.now();
  }

  function proximo() {
    if (idx + 1 >= cards.length) { setTerminado(true); return; }
    setIdx((i) => i + 1);
    setVirada(false);
    setRespostaSel(null);
  }

  if (terminado) {
    const taxa = Math.round(acertos / cards.length * 100);
    return (
      <div style={{ maxWidth: 600, margin: "2rem auto", padding: "1.5rem 1rem", textAlign: "center" }}>
        <div style={{ fontSize: "3rem", marginBottom: ".5rem" }}>{taxa >= 70 ? "🎉" : taxa >= 50 ? "👍" : "📖"}</div>
        <h2 style={{ fontWeight: 800 }}>Sessão concluída!</h2>
        <p style={{ fontSize: "1.1rem", color: "var(--muted)" }}>{acertos}/{cards.length} corretas — {taxa}%</p>
        <div style={{ display: "flex", gap: 12, justifyContent: "center", flexWrap: "wrap", marginTop: "1.5rem" }}>
          <button onClick={carregar} style={{ background: "#1e3a8a", color: "#fff", border: "none", borderRadius: 8, padding: "10px 20px", fontWeight: 700, cursor: "pointer" }}>
            🔄 Nova rodada
          </button>
          <Link href="/raio-x" style={{ background: "var(--card,#f8fafc)", border: "1px solid var(--border)", color: "var(--fg)", borderRadius: 8, padding: "10px 20px", fontWeight: 700, textDecoration: "none" }}>
            ⚡ Ver Raio-X
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: 680, margin: "0 auto", padding: "1.5rem 1rem" }}>
      {/* Header */}
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "1rem" }}>
        <div>
          <h1 style={{ fontSize: "1.1rem", fontWeight: 800, margin: 0 }}>🃏 Flashcards</h1>
          {card.disciplina_nome && (
            <div style={{ fontSize: ".75rem", color: "var(--muted)", marginTop: 2 }}>
              {card.disciplina_nome}{card.topico && ` · ${card.topico}`}
            </div>
          )}
        </div>
        <div style={{ fontSize: ".8rem", color: "var(--muted)", textAlign: "right" }}>
          <div>{idx + 1}/{cards.length}</div>
          <div>✅ {acertos}  ❌ {erros}</div>
        </div>
      </div>

      {/* Barra de progresso */}
      <div style={{ background: "var(--border,#e5e7eb)", borderRadius: 4, height: 4, marginBottom: "1.5rem" }}>
        <div style={{ width: `${(idx / cards.length) * 100}%`, background: "#1e3a8a", height: 4, borderRadius: 4, transition: "width .3s" }} />
      </div>

      {/* Card */}
      <div style={{ background: "var(--card,#f8fafc)", border: "1px solid var(--border,#e5e7eb)", borderRadius: 14, padding: "1.5rem", marginBottom: "1rem", minHeight: 120 }}>
        <p style={{ fontSize: ".92rem", lineHeight: 1.6, margin: 0, fontWeight: 500 }}>{card.enunciado}</p>
      </div>

      {/* Alternativas */}
      <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
        {card.alternativas.map((alt) => {
          const selecionada = respostaSel === alt.letra;
          const correta = virada && alt.letra === card.gabarito;
          const errada = virada && selecionada && alt.letra !== card.gabarito;
          return (
            <button
              key={alt.letra}
              onClick={() => responder(alt.letra)}
              disabled={!!respostaSel}
              style={{
                display: "flex", alignItems: "flex-start", gap: 10, padding: "10px 14px",
                background: correta ? "#f0fdf4" : errada ? "#fef2f2" : selecionada ? "#eff6ff" : "var(--card,#f8fafc)",
                border: `2px solid ${correta ? "#16a34a" : errada ? "#dc2626" : selecionada ? "#3b82f6" : "var(--border,#e5e7eb)"}`,
                borderRadius: 10, cursor: respostaSel ? "default" : "pointer",
                textAlign: "left", fontSize: ".85rem", lineHeight: 1.5,
                transition: "all .15s",
              }}
            >
              <span style={{ fontWeight: 800, minWidth: 20, color: correta ? "#16a34a" : errada ? "#dc2626" : "inherit" }}>
                {correta ? "✓" : errada ? "✗" : alt.letra}
              </span>
              <span>{alt.texto}</span>
            </button>
          );
        })}
      </div>

      {/* Avançar */}
      {virada && (
        <div style={{ marginTop: "1rem", textAlign: "center" }}>
          <button
            onClick={proximo}
            style={{ background: "#1e3a8a", color: "#fff", border: "none", borderRadius: 8, padding: "10px 28px", fontWeight: 700, fontSize: ".9rem", cursor: "pointer" }}
          >
            {idx + 1 < cards.length ? "Próximo →" : "Ver resultado"}
          </button>
        </div>
      )}
    </div>
  );
}

export default function FlashcardsPage() {
  return (
    <Suspense fallback={<div style={{ padding: "2rem", color: "var(--muted)" }}>Carregando flashcards…</div>}>
      <FlashcardsContent />
    </Suspense>
  );
}
