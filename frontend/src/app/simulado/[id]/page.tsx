"use client";

import ComentariosAlternativas from "@/components/ComentariosAlternativas";
import FonteTag from "@/components/FonteTag";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { apiGet, apiPost } from "@/lib/tego-api";
import { EstadoSimulado, ResultadoSimulado, corTaxa, fmtRelogio, restante } from "@/lib/oab";

const LETRAS = ["A", "B", "C", "D"] as const;

export default function SimuladoRunner() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [s, setS] = useState<EstadoSimulado | null>(null);
  const [res, setRes] = useState<ResultadoSimulado | null>(null);
  const [erro, setErro] = useState("");
  const [atual, setAtual] = useState(0);
  const [desloc, setDesloc] = useState(0);
  const [agora, setAgora] = useState(Date.now());
  const [filtro, setFiltro] = useState<"todas" | "erradas">("erradas");
  const [ocupado, setOcupado] = useState(false);
  const fechando = useRef(false);

  const carregar = useCallback(async () => {
    try {
      const e = await apiGet<EstadoSimulado>(`/api/oab/simulados/${id}`);
      setDesloc(new Date(e.agora).getTime() - Date.now());
      setS(e);
      if (e.status === "concluido") setRes(await apiGet<ResultadoSimulado>(`/api/oab/simulados/${id}/resultado`));
    } catch (e) { setErro(e instanceof Error ? e.message : "Erro ao carregar o simulado."); }
  }, [id]);

  useEffect(() => { carregar(); }, [carregar]);

  // enquanto prepara, consulta de 2 em 2 segundos
  useEffect(() => {
    if (s?.status !== "preparando") return;
    const t = setInterval(carregar, 2000);
    return () => clearInterval(t);
  }, [s?.status, carregar]);

  // relógio
  useEffect(() => {
    if (s?.status !== "em_andamento") return;
    const t = setInterval(() => setAgora(Date.now()), 1000);
    return () => clearInterval(t);
  }, [s?.status]);

  const falta = s?.status === "em_andamento" ? restante(s.prazo, desloc) : 0;
  useEffect(() => {
    if (s?.status === "em_andamento" && falta === 0 && !fechando.current) {
      fechando.current = true;
      setTimeout(() => { carregar(); fechando.current = false; }, 25000);   // o servidor entrega com 20 s de tolerância
    }
  }, [falta, s?.status, carregar, agora]);

  async function comecar() {
    setOcupado(true);
    try { const e = await apiPost<EstadoSimulado>(`/api/oab/simulados/${id}/comecar`, {}); setDesloc(new Date(e.agora).getTime() - Date.now()); setS(e); }
    catch (e) { setErro(e instanceof Error ? e.message : "Erro ao começar."); }
    finally { setOcupado(false); }
  }

  async function responder(ordem: number, campos: { resposta?: string | null; marcada?: boolean }) {
    if (!s) return;
    setS({ ...s, itens: s.itens.map((it) => it.ordem === ordem ? { ...it, ...campos } as typeof it : it) });
    try { await apiPost(`/api/oab/simulados/${id}/responder`, { ordem, ...campos }); }
    catch (e) { setErro(e instanceof Error ? e.message : "Resposta não salva."); carregar(); }
  }

  async function entregar() {
    const brancas = s?.itens.filter((i) => !i.resposta).length ?? 0;
    if (!confirm(brancas ? `Ainda há ${brancas} questão(ões) em branco. Entregar mesmo assim?` : "Entregar o simulado agora?")) return;
    setOcupado(true);
    try { await apiPost(`/api/oab/simulados/${id}/entregar`, {}); await carregar(); }
    finally { setOcupado(false); }
  }

  async function abandonar() {
    if (!confirm("Abandonar este simulado? Ele não conta no seu histórico.")) return;
    await apiPost(`/api/oab/simulados/${id}/abandonar`, {});
    router.push("/simulado");
  }

  if (!s) return <div className="loading">{erro || "Carregando…"}</div>;

  const titulo = s.modo === "completo" ? "Simulado completo — 1ª fase" : s.modo === "materia" ? `Simulado de ${s.disciplina}` : "Simulado misto";

  if (s.status === "preparando") {
    const p = s.preparo;
    return (
      <div className="card" style={{ maxWidth: 640, margin: "0 auto", textAlign: "center" }}>
        <h2 style={{ marginTop: 0 }}>{titulo}</h2>
        <p>Separando as questões{p.etapa === "gerando" && p.a_gerar ? " e criando as que faltam com a IA" : ""}…</p>
        {p.etapa === "gerando" && !!p.a_gerar && (
          <>
            <div className="bar"><i style={{ width: `${Math.min(100, ((p.geradas ?? 0) * 100) / p.a_gerar)}%` }} /></div>
            <p className="small muted">{p.geradas ?? 0} de {p.a_gerar} questões novas · pode levar alguns minutos. Pode sair desta página: o preparo continua.</p>
          </>
        )}
      </div>
    );
  }

  if (s.status === "erro" || s.status === "cancelado") {
    return (
      <div className="card" style={{ maxWidth: 640, margin: "0 auto" }}>
        <h2 style={{ marginTop: 0 }}>{titulo}</h2>
        <p style={{ color: "var(--bad)" }}>{s.status === "erro" ? (s.preparo.mensagem || "Não foi possível preparar o simulado.") : "Este simulado foi abandonado."}</p>
        <div className="row">
          {s.status === "erro" && <button className="btn" onClick={abandonar}>Descartar</button>}
          <Link href="/simulado" className="btn primary">Voltar aos simulados</Link>
        </div>
      </div>
    );
  }

  if (s.status === "pronto") {
    return (
      <div className="card" style={{ maxWidth: 640, margin: "0 auto" }}>
        <h2 style={{ marginTop: 0 }}>{titulo}</h2>
        <p><strong>{s.total_questoes} questões</strong> · tempo: <strong>{fmtRelogio(s.minutos * 60000)}</strong></p>
        {s.preparo.aviso && <p className="small" style={{ color: "var(--warn)" }}>{s.preparo.aviso}</p>}
        <ul className="small" style={{ lineHeight: 1.7 }}>
          <li>O cronômetro começa quando você tocar em Começar e continua correndo mesmo se fechar a página.</li>
          <li>Você pode marcar questões para revisar e trocar respostas até entregar.</li>
          <li>Quando o tempo acaba, o simulado é entregue automaticamente.</li>
        </ul>
        <div className="row">
          <button className="btn primary" onClick={comecar} disabled={ocupado}>Começar agora</button>
          <button className="btn ghost" onClick={abandonar}>Desistir</button>
        </div>
      </div>
    );
  }

  if (s.status === "em_andamento") {
    const it = s.itens[atual];
    const respondidas = s.itens.filter((i) => i.resposta).length;
    const pouco = falta < 10 * 60000;
    return (
      <div style={{ maxWidth: 900, margin: "0 auto" }}>
        <div className="card row between" style={{ position: "sticky", top: 60, zIndex: 5, marginBottom: 12 }}>
          <strong className="small">{titulo}</strong>
          <span className="small">{respondidas}/{s.itens.length} respondidas</span>
          <span style={{ fontWeight: 800, fontSize: "1.1rem", color: pouco ? "var(--bad)" : "var(--ink)", fontVariantNumeric: "tabular-nums" }}>
            ⏱ {fmtRelogio(falta)}
          </span>
          <button className="btn primary sm" onClick={entregar} disabled={ocupado}>Entregar</button>
        </div>

        {it && (
          <div className="card">
            <div className="row between" style={{ marginBottom: 8 }}>
              <span className="pill gray" style={{ whiteSpace: "normal" }}>Questão {it.ordem} · {it.disciplina}</span>
              <FonteTag fonte={it.fonte} exame={it.exame} />
              <button className={`btn sm ${it.marcada ? "accent" : ""}`} onClick={() => responder(it.ordem, { marcada: !it.marcada })}>
                {it.marcada ? "★ Marcada para revisar" : "☆ Marcar para revisar"}
              </button>
            </div>
            <p style={{ whiteSpace: "pre-wrap", lineHeight: 1.6 }}>{it.enunciado}</p>
            <div className="stack">
              {LETRAS.map((l) => {
                const sel = it.resposta === l;
                return (
                  <button key={l} type="button" onClick={() => responder(it.ordem, { resposta: sel ? null : l })}
                    style={{ display: "flex", gap: 10, textAlign: "left", width: "100%", padding: "10px 12px", borderRadius: 10, cursor: "pointer",
                      border: `2px solid ${sel ? "var(--brand)" : "var(--line)"}`, background: sel ? "var(--brand-50)" : "#fff",
                      color: "var(--ink)", font: "inherit", lineHeight: 1.5 }}>
                    <strong style={{ minWidth: 18 }}>{l})</strong><span>{it.alternativas[l]}</span>
                  </button>
                );
              })}
            </div>
            <div className="row between" style={{ marginTop: 14 }}>
              <button className="btn" disabled={atual === 0} onClick={() => setAtual(atual - 1)}>← Anterior</button>
              <button className="btn primary" disabled={atual >= s.itens.length - 1} onClick={() => setAtual(atual + 1)}>Próxima →</button>
            </div>
          </div>
        )}

        <div className="card">
          <div className="small muted" style={{ marginBottom: 8 }}>Toque no número para ir à questão. Azul = respondida · ★ = marcada.</div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
            {s.itens.map((q, i) => (
              <button key={q.ordem} type="button" onClick={() => setAtual(i)} title={q.disciplina}
                style={{ width: 38, height: 34, borderRadius: 8, cursor: "pointer", fontWeight: 700, fontSize: ".8rem",
                  border: i === atual ? "2px solid var(--ink)" : "1px solid var(--line)",
                  background: q.resposta ? "var(--brand)" : "#fff", color: q.resposta ? "#fff" : "var(--ink)", position: "relative" }}>
                {q.ordem}{q.marcada && <span style={{ position: "absolute", top: -6, right: -4, color: "var(--accent)" }}>★</span>}
              </button>
            ))}
          </div>
        </div>
        {erro && <p className="small" style={{ color: "var(--bad)" }}>{erro}</p>}
      </div>
    );
  }

  // concluído
  if (!res) return <div className="loading">Corrigindo…</div>;
  const lista = res.itens.filter((i) => filtro === "todas" || !i.correta);
  return (
    <div style={{ maxWidth: 900, margin: "0 auto" }}>
      <Link href="/simulado" className="small" style={{ color: "var(--brand)" }}>← Simulados</Link>
      <div className="card" style={{ marginTop: 8, textAlign: "center" }}>
        <div className="small muted">{titulo}</div>
        <div style={{ fontSize: "2.4rem", fontWeight: 800, color: res.aprovado ? "var(--ok)" : "var(--bad)" }}>{res.acertos}/{res.total}</div>
        <div><strong>{res.nota}%</strong> de acerto · {res.respondidas} respondidas · meta: {res.meta}</div>
        <div className={`pill ${res.aprovado ? "ok" : "bad"}`} style={{ marginTop: 8 }}>{res.aprovado ? "Você passaria na 1ª fase" : "Ainda abaixo da meta"}</div>
      </div>

      {res.por_disciplina.length > 1 && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Por matéria</h3>
          {res.por_disciplina.map((p) => (
            <div key={p.disciplina} className="row" style={{ marginBottom: 6, flexWrap: "nowrap" }}>
              <span className="small" style={{ width: "45%", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{p.disciplina}</span>
              <div className="bar" style={{ flex: 1 }}><i style={{ width: `${p.taxa ?? 0}%`, background: corTaxa(p.taxa) }} /></div>
              <strong className="small" style={{ minWidth: 48, textAlign: "right" }}>{p.acertos}/{p.total}</strong>
            </div>
          ))}
        </div>
      )}

      <div className="card">
        <div className="row between">
          <h3 style={{ margin: 0 }}>Gabarito comentado</h3>
          <div className="row">
            <button className={`btn sm ${filtro === "erradas" ? "primary" : ""}`} onClick={() => setFiltro("erradas")}>Só as erradas</button>
            <button className={`btn sm ${filtro === "todas" ? "primary" : ""}`} onClick={() => setFiltro("todas")}>Todas</button>
          </div>
        </div>
        {lista.length === 0 && <p className="small muted">Nenhuma questão errada. 👏</p>}
        {lista.map((q) => (
          <div key={q.ordem} style={{ borderTop: "1px solid var(--line)", paddingTop: 12, marginTop: 12 }}>
            <div className="row" style={{ gap: 6, marginBottom: 6 }}>
              <span className={`pill ${q.correta ? "ok" : "bad"}`}>{q.ordem}. {q.correta ? "Acertou" : q.resposta ? `Marcou ${q.resposta}` : "Em branco"}</span>
              <span className="pill gray">{q.disciplina}</span>
              <FonteTag fonte={q.fonte} exame={q.exame} />
              {q.marcada && <span className="pill accent">★ marcada</span>}
            </div>
            <p style={{ whiteSpace: "pre-wrap", lineHeight: 1.55, margin: "0 0 8px" }}>{q.enunciado}</p>
            {LETRAS.map((l) => (
              <div key={l} className="small" style={{ padding: "4px 8px", borderRadius: 6, marginBottom: 2,
                background: l === q.gabarito ? "var(--ok-50)" : l === q.resposta ? "var(--bad-50)" : "transparent",
                fontWeight: l === q.gabarito ? 700 : 400 }}>
                {l}) {q.alternativas[l]}
              </div>
            ))}
            <p className="small" style={{ margin: "8px 0 0", lineHeight: 1.6 }}><strong>Comentário:</strong> {q.explicacao}</p>
            {q.fundamento && <p className="small" style={{ margin: "4px 0 0" }}>📖 <strong>Fundamento:</strong> {q.fundamento}</p>}
            <ComentariosAlternativas comentarios={q.comentarios} gabarito={q.gabarito} marcou={q.resposta} />
          </div>
        ))}
      </div>
    </div>
  );
}
