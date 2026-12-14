"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { apiGet, apiPost } from "@/lib/tego-api";
import { AreaMapa, ETAPAS, Estatisticas, ItemDesafio, corVade } from "@/lib/vade";

type Resultado = { item_id: string; segundos: number; acertou: boolean };

function Treino({ area, pecas, onFim }: { area: string; pecas: { id: string; peca: string }[]; onFim: () => void }) {
  const [peca, setPeca] = useState("");
  const [n, setN] = useState(10);
  const [itens, setItens] = useState<ItemDesafio[] | null>(null);
  const [i, setI] = useState(0);
  const [revelado, setRevelado] = useState(false);
  const [seg, setSeg] = useState(0);
  const [res, setRes] = useState<Resultado[]>([]);
  const [salvo, setSalvo] = useState(false);
  const [erro, setErro] = useState("");
  const inicio = useRef(0);
  const parado = useRef(0);

  useEffect(() => {
    if (!itens || revelado || i >= itens.length) return;
    const t = setInterval(() => setSeg((Date.now() - inicio.current) / 1000), 200);
    return () => clearInterval(t);
  }, [itens, i, revelado]);

  async function comecar() {
    setErro("");
    try {
      const d = await apiGet<{ itens: ItemDesafio[] }>(`/api/oab/vade/${area}/desafio?n=${n}${peca ? `&peca=${peca}` : ""}`);
      setItens(d.itens); setI(0); setRes([]); setSalvo(false); setRevelado(false);
      inicio.current = Date.now(); setSeg(0);
    } catch (e: unknown) { setErro((e as Error)?.message || "Não deu para sortear."); }
  }

  function achei() { parado.current = (Date.now() - inicio.current) / 1000; setSeg(parado.current); setRevelado(true); }

  async function marcar(acertou: boolean) {
    if (!itens) return;
    const novo = [...res, { item_id: itens[i].id, segundos: Math.round(parado.current * 10) / 10, acertou }];
    setRes(novo);
    if (i + 1 < itens.length) {
      setI(i + 1); setRevelado(false); inicio.current = Date.now(); setSeg(0);
    } else {
      setI(itens.length);
      try { await apiPost(`/api/oab/vade/${area}/treino`, { itens: novo }); setSalvo(true); onFim(); }
      catch { setErro("A rodada terminou, mas não foi possível salvar. Tente de novo mais tarde."); }
    }
  }

  if (!itens) {
    return (
      <div className="card">
        <strong>⏱️ Treino de busca no Vade</strong>
        <p className="small" style={{ lineHeight: 1.6 }}>
          Pegue o seu Vade de verdade. O sistema mostra o que procurar, você acha o artigo no livro e aperta “Achei”.
          Depois confira e diga se acertou. Os itens em que você erra ou demora voltam mais vezes.
        </p>
        <div className="row" style={{ gap: 8, flexWrap: "wrap" }}>
          <select className="in" style={{ maxWidth: 260 }} value={peca} onChange={(e) => setPeca(e.target.value)} aria-label="Peça">
            <option value="">Todas as peças</option>
            {pecas.map((p) => <option key={p.id} value={p.id}>{p.peca}</option>)}
          </select>
          <select className="in" style={{ maxWidth: 140 }} value={n} onChange={(e) => setN(Number(e.target.value))} aria-label="Quantidade">
            {[5, 10, 20].map((x) => <option key={x} value={x}>{x} buscas</option>)}
          </select>
          <button className="btn primary" onClick={comecar}>Começar</button>
        </div>
        {erro && <p className="small" style={{ color: "var(--bad)" }}>{erro}</p>}
      </div>
    );
  }

  if (i >= itens.length) {
    const ac = res.filter((r) => r.acertou).length;
    const media = res.reduce((s, r) => s + r.segundos, 0) / res.length;
    return (
      <div className="card">
        <strong>Rodada encerrada</strong>
        <p style={{ margin: "6px 0" }}>Acertou <strong>{ac} de {res.length}</strong>, com média de <strong>{media.toFixed(0)} s</strong> por busca.</p>
        <p className="small muted">{media <= 30 ? "Ritmo de prova: na hora H você vai achar rápido." : "Meta: chegar perto de 30 s por busca. Repita a rodada até o tempo cair."}</p>
        {erro ? <p className="small" style={{ color: "var(--bad)" }}>{erro}</p> : salvo && <p className="small muted">Resultado salvo.</p>}
        <div className="row" style={{ gap: 8 }}>
          <button className="btn primary" onClick={comecar}>Nova rodada</button>
          <button className="btn" onClick={() => setItens(null)}>Mudar a peça</button>
        </div>
      </div>
    );
  }

  const it = itens[i];
  return (
    <div className="card" aria-live="polite">
      <div className="row" style={{ justifyContent: "space-between" }}>
        <span className="small muted">Busca {i + 1} de {itens.length}</span>
        <span style={{ fontVariantNumeric: "tabular-nums", fontWeight: 700 }}>⏱️ {seg.toFixed(0)} s</span>
      </div>
      <div className="row" style={{ gap: 6, margin: "8px 0" }}>
        <span className="pill gray">{it.peca}</span>
        <span className="pill accent">{ETAPAS[it.etapa] ?? it.etapa}</span>
      </div>
      <p style={{ fontSize: "1.08rem", fontWeight: 600, margin: "4px 0 12px" }}>Onde está: {it.tema}?</p>
      {!revelado ? (
        <button className="btn primary block" onClick={achei}>Achei no Vade</button>
      ) : (
        <>
          <div style={{ background: "var(--accent-50)", padding: "10px 12px", borderRadius: 8 }}>
            <div className="small muted">Resposta</div>
            <div style={{ fontWeight: 700 }}>{it.onde}</div>
            {it.nota && <div className="small" style={{ marginTop: 4, lineHeight: 1.5 }}>{it.nota}</div>}
          </div>
          <div className="row" style={{ gap: 8, marginTop: 10 }}>
            <button className="btn ok" onClick={() => marcar(true)}>Achei o mesmo</button>
            <button className="btn danger" onClick={() => marcar(false)}>Errei ou não achei</button>
          </div>
        </>
      )}
    </div>
  );
}

interface QuestaoVade { id: string; enunciado: string; alternativas: { letra: string; texto: string }[]; gabarito: string; topico: string; }

function LeiEmQuestao({ area, tema }: { area: string; tema: string }) {
  const [questoes, setQuestoes] = useState<QuestaoVade[] | null>(null);
  const [aberto, setAberto] = useState(false);
  const [carregando, setCarregando] = useState(false);
  const [reveladas, setReveladas] = useState<Set<string>>(new Set());

  async function abrir() {
    if (questoes) { setAberto((v) => !v); return; }
    setAberto(true);
    setCarregando(true);
    try {
      const r = await apiGet<{ questoes: QuestaoVade[] }>(`/api/oab/vade/${area}/questoes?tema=${encodeURIComponent(tema)}`);
      setQuestoes(r.questoes);
    } catch { setQuestoes([]); }
    finally { setCarregando(false); }
  }

  return (
    <div style={{ marginTop: 6 }}>
      <button onClick={abrir} style={{ background: "none", border: "1px solid #1e3a8a", color: "#1e3a8a", borderRadius: 6, padding: "2px 10px", fontSize: ".72rem", fontWeight: 700, cursor: "pointer" }}>
        📚 Lei em Questão {aberto ? "▾" : "▸"}
      </button>
      {aberto && (
        <div style={{ marginTop: 8, paddingLeft: 8, borderLeft: "2px solid #1e3a8a" }}>
          {carregando && <div style={{ fontSize: ".75rem", color: "var(--muted)" }}>Buscando questões…</div>}
          {questoes && questoes.length === 0 && <div style={{ fontSize: ".75rem", color: "var(--muted)" }}>Nenhuma questão encontrada.</div>}
          {questoes && questoes.map((q) => (
            <div key={q.id} style={{ marginBottom: 10, background: "var(--card,#f8fafc)", borderRadius: 8, padding: "8px 10px", border: "1px solid var(--border,#e5e7eb)" }}>
              <div style={{ fontSize: ".78rem", lineHeight: 1.5, marginBottom: 6, fontWeight: 500 }}>{q.enunciado}</div>
              {!reveladas.has(q.id) ? (
                <button onClick={() => setReveladas((s) => new Set([...s, q.id]))}
                  style={{ background: "#1e3a8a", color: "#fff", border: "none", borderRadius: 6, padding: "3px 10px", fontSize: ".7rem", cursor: "pointer" }}>
                  Ver gabarito
                </button>
              ) : (
                <div style={{ fontSize: ".75rem" }}>
                  {q.alternativas.map((a) => (
                    <div key={a.letra} style={{ color: a.letra === q.gabarito ? "#16a34a" : "var(--fg)", fontWeight: a.letra === q.gabarito ? 700 : 400, marginBottom: 2 }}>
                      {a.letra === q.gabarito ? "✓ " : ""}{a.letra}) {a.texto}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function VadeAreaPage() {
  const { area } = useParams<{ area: string }>();
  const [m, setM] = useState<AreaMapa | null>(null);
  const [st, setSt] = useState<Estatisticas | null>(null);
  const [aberta, setAberta] = useState<string | null>(null);
  const [aba, setAba] = useState<"mapa" | "treino">("mapa");
  const [erro, setErro] = useState("");

  const carregarSt = useCallback(() => {
    apiGet<Estatisticas>(`/api/oab/vade/${area}/estatisticas`).then(setSt).catch(() => {});
  }, [area]);
  useEffect(() => {
    apiGet<AreaMapa>(`/api/oab/vade/${area}`).then((d) => { setM(d); setAberta(d.pecas[0]?.id ?? null); })
      .catch((e) => setErro(e?.message || "Erro ao carregar."));
    carregarSt();
  }, [area, carregarSt]);

  if (!m) return <div className="loading">{erro || "Abrindo o mapa…"}</div>;
  return (
    <div style={{ maxWidth: 900, margin: "0 auto" }}>
      <Link href="/vade" className="small">← Todas as áreas</Link>
      <div className="row" style={{ justifyContent: "space-between", alignItems: "center", gap: 8, marginTop: 6 }}>
        <h1 style={{ fontSize: "1.35rem", margin: 0 }}>📘 {m.nome}</h1>
        <span className={`pill ${corVade(m.escolha.vade)}`}>Vade: {m.escolha.vade}</span>
      </div>
      <p className="small muted" style={{ lineHeight: 1.6 }}>{m.escolha.resumo}</p>

      <div className="tabs" role="tablist">
        <a role="tab" aria-selected={aba === "mapa"} className={aba === "mapa" ? "on" : ""} href="#" onClick={(e) => { e.preventDefault(); setAba("mapa"); }}>Mapa das peças</a>
        <a role="tab" aria-selected={aba === "treino"} className={aba === "treino" ? "on" : ""} href="#" onClick={(e) => { e.preventDefault(); setAba("treino"); }}>Treino contra o relógio</a>
      </div>

      {aba === "treino" ? (
        <>
          <Treino area={area} pecas={m.pecas.map((p) => ({ id: p.id, peca: p.peca }))} onFim={carregarSt} />
          {st && st.buscas > 0 && (
            <div className="card">
              <strong>Seu desempenho nesta área</strong>
              <div className="grid g3 g-stack-m" style={{ marginTop: 8 }}>
                <div><div className="kpi-label">Tempo médio</div><div className="kpi-value">{st.media_segundos.toFixed(0)} s</div></div>
                <div><div className="kpi-label">Acerto</div><div className="kpi-value">{st.acerto}%</div></div>
                <div><div className="kpi-label">Pontos treinados</div><div className="kpi-value">{st.itens_treinados}/{st.itens_total}</div></div>
              </div>
              {st.travam.some((t) => t.acerto < 100 || t.media_segundos > 30) && (
                <>
                  <div className="small" style={{ fontWeight: 700, marginTop: 10 }}>Onde você mais trava</div>
                  {st.travam.filter((t) => t.acerto < 100 || t.media_segundos > 30).map((t) => (
                    <div key={t.id} className="small" style={{ padding: "6px 0", borderTop: "1px solid var(--line)" }}>
                      <strong>{t.tema}</strong> <span className="muted">({t.peca})</span><br />
                      {t.onde} · {t.media_segundos.toFixed(0)} s · {t.acerto}% de acerto
                    </div>
                  ))}
                </>
              )}
            </div>
          )}
        </>
      ) : (
        <>
          {m.pecas.map((p) => (
            <div key={p.id} className="card">
              <button style={{ display: "flex", width: "100%", justifyContent: "space-between", alignItems: "flex-start", gap: 10, padding: 0,
                background: "none", border: 0, cursor: "pointer", textAlign: "left", whiteSpace: "normal", color: "inherit", font: "inherit" }}
                aria-expanded={aberta === p.id} onClick={() => setAberta(aberta === p.id ? null : p.id)}>
                <span><strong>{p.peca}</strong><br /><span className="small muted" style={{ fontWeight: 400 }}>Quando cabe: {p.quando_cabe}</span></span>
                <span aria-hidden="true">{aberta === p.id ? "▾" : "▸"}</span>
              </button>
              {aberta === p.id && (
                <div style={{ marginTop: 10 }}>
                  {p.itens.map((it) => (
                    <div key={it.id} style={{ padding: "8px 0", borderTop: "1px solid var(--line)" }}>
                      <div className="row" style={{ gap: 8, alignItems: "baseline", flexWrap: "wrap" }}>
                        <span className={`pill ${it.etapa === "atenção" ? "warn" : "gray"}`}>{ETAPAS[it.etapa] ?? it.etapa}</span>
                        <span className="small">{it.tema}</span>
                      </div>
                      <div style={{ fontWeight: 700, marginTop: 3 }}>{it.onde}</div>
                      {it.nota && <div className="small muted" style={{ lineHeight: 1.5 }}>{it.nota}</div>}
                      <LeiEmQuestao area={area} tema={it.tema} />
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
          <div className="card">
            <strong>Súmulas para marcar no Vade</strong>
            {m.sumulas.map((s) => <div key={s.ref} className="small" style={{ padding: "4px 0" }}><strong>{s.ref}</strong>: {s.tema}</div>)}
          </div>
          <div className="card">
            <strong>Leis que precisam estar no seu Vade</strong>
            <ul className="small" style={{ margin: "6px 0 0", paddingLeft: 18, lineHeight: 1.7 }}>{m.leis_base.map((l) => <li key={l}>{l}</li>)}</ul>
          </div>
          <p className="small muted" style={{ lineHeight: 1.6 }}>{m.aviso} Só marca-texto, traços e remissões simples a artigos são aceitos no Vade da prova.</p>
        </>
      )}
    </div>
  );
}
