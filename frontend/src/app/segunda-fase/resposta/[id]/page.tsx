"use client";

import FonteTag from "@/components/FonteTag";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { apiGet, apiPatch, apiPost } from "@/lib/tego-api";
import { Resposta2F, STATUS_2F, fmtRelogio, nota2, restante } from "@/lib/oab";

const CARACTERES_POR_LINHA = 75;   // aproximação da folha de respostas da FGV

export default function RespostaPage() {
  const { id } = useParams<{ id: string }>();
  const [r, setR] = useState<Resposta2F | null>(null);
  const [texto, setTexto] = useState("");
  const [salvoEm, setSalvoEm] = useState<string>("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [docente, setDocente] = useState(false);
  const [notaMentor, setNotaMentor] = useState("");
  const [comentario, setComentario] = useState("");
  const [desloc, setDesloc] = useState(0);
  const [, setTick] = useState(0);
  const sujo = useRef(false);

  const carregar = useCallback(async (inicial = false) => {
    try {
      const x = await apiGet<Resposta2F>(`/api/oab/segunda-fase/respostas/${id}`);
      setR(x);
      setDesloc(new Date(x.agora).getTime() - Date.now());
      if (inicial) {
        setTexto(x.texto);
        setNotaMentor(x.nota_final !== null ? String(x.nota_final) : x.nota_ia !== null ? String(x.nota_ia) : "");
        setComentario(x.comentario_mentor ?? "");
      }
    } catch (e) { setErro(e instanceof Error ? e.message : "Erro ao carregar."); }
  }, [id]);

  useEffect(() => {
    carregar(true);
    try { setDocente(["admin", "professor", "mentor"].includes(JSON.parse(localStorage.getItem("mt_user") || "{}").role)); } catch {}
  }, [carregar]);

  // aguarda a correção da IA
  useEffect(() => {
    if (r?.status !== "enviada") return;
    const t = setInterval(() => carregar(), 3000);
    return () => clearInterval(t);
  }, [r?.status, carregar]);

  const salvar = useCallback(async () => {
    if (!sujo.current || !r?.pode_editar) return;
    sujo.current = false;
    try {
      await apiPatch(`/api/oab/segunda-fase/respostas/${id}`, { texto });
      setSalvoEm(new Date().toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit", second: "2-digit" }));
    } catch (e) {
      sujo.current = true;
      setErro(e instanceof Error ? e.message : "Não foi possível salvar.");
      carregar();
    }
  }, [id, texto, r?.pode_editar, carregar]);

  // salva sozinho a cada 4 segundos de pausa
  useEffect(() => {
    if (!sujo.current) return;
    const t = setTimeout(salvar, 4000);
    return () => clearTimeout(t);
  }, [texto, salvar]);

  // relógio do simulado
  useEffect(() => {
    if (!r?.prazo || !r.pode_editar) return;
    const t = setInterval(() => setTick((v) => v + 1), 1000);
    return () => clearInterval(t);
  }, [r?.prazo, r?.pode_editar]);

  async function enviar() {
    if (!confirm("Enviar para correção? Depois de enviada, a resposta não pode mais ser alterada.")) return;
    setEnviando(true); setErro("");
    try {
      sujo.current = true;
      await salvar();
      setR(await apiPost<Resposta2F>(`/api/oab/segunda-fase/respostas/${id}/enviar`, {}));
    } catch (e) { setErro(e instanceof Error ? e.message : "Erro ao enviar."); }
    finally { setEnviando(false); }
  }

  async function recorrigir() {
    try { await apiPost(`/api/oab/segunda-fase/respostas/${id}/recorrigir`, {}); carregar(); }
    catch (e) { setErro(e instanceof Error ? e.message : "Erro."); }
  }

  async function revisar() {
    const n = Number(notaMentor.replace(",", "."));
    if (Number.isNaN(n)) { setErro("Informe a nota final."); return; }
    try {
      setR(await apiPost<Resposta2F>(`/api/oab/segunda-fase/respostas/${id}/revisar`, { nota_final: n, comentario }));
      setErro("");
    } catch (e) { setErro(e instanceof Error ? e.message : "Erro ao revisar."); }
  }

  if (!r) return <div className="loading">{erro || "Carregando…"}</div>;
  const p = r.proposta;
  const linhas = Math.ceil(texto.split("\n").reduce((s, l) => s + Math.max(1, Math.ceil(l.length / CARACTERES_POR_LINHA)), 0));
  const limiteLinhas = p.tipo === "peca" ? 150 : 30;
  const falta = r.prazo ? restante(r.prazo, desloc) : null;
  const c = r.correcao_ia;
  const notaFinal = r.nota_final ?? r.nota_ia;

  return (
    <div style={{ maxWidth: 960, margin: "0 auto" }}>
      <Link href={r.simulado_id ? `/segunda-fase/simulado/${r.simulado_id}` : "/segunda-fase"} className="small" style={{ color: "var(--brand)" }}>
        ← {r.simulado_id ? "Voltar ao simulado" : "2ª fase"}
      </Link>

      <div className="card" style={{ marginTop: 8 }}>
        <div className="row between">
          <span className="row" style={{ gap: 6 }}>
            <span className="pill">{p.tipo === "peca" ? "Peça profissional" : "Questão discursiva"} · {nota2(p.valor)}</span>
            <span className="pill gray">{p.area}</span>
            <FonteTag fonte={p.fonte} exame={p.exame} />
            <span className={`pill ${STATUS_2F[r.status]?.cor ?? "gray"}`}>{STATUS_2F[r.status]?.rotulo ?? r.status}</span>
            {r.aluno && docente && <span className="pill gray">Aluno: {r.aluno}</span>}
          </span>
          {falta !== null && r.pode_editar && (
            <strong style={{ color: falta < 15 * 60000 ? "var(--bad)" : "var(--ink)", fontVariantNumeric: "tabular-nums" }}>⏱ {fmtRelogio(falta)}</strong>
          )}
        </div>
        <h2 style={{ margin: "10px 0 6px", fontSize: "1.1rem" }}>{p.titulo}</h2>
        <p style={{ whiteSpace: "pre-wrap", lineHeight: 1.65, margin: 0 }}>{p.enunciado}</p>
        {(p.observacao || p.fonte_url) && (
          <p className="tiny muted" style={{ margin: "10px 0 0" }}>
            {p.observacao}{p.observacao && p.fonte_url ? " " : ""}
            {p.fonte_url && <a href={p.fonte_url} target="_blank" rel="noopener noreferrer" style={{ color: "var(--brand)" }}>PDF oficial da FGV ↗</a>}
          </p>
        )}
      </div>

      {r.pode_editar ? (
        <div className="card">
          <div className="row between" style={{ marginBottom: 6 }}>
            <strong>Sua resposta</strong>
            <span className="tiny muted">
              ~{linhas} de {limiteLinhas} linhas{salvoEm ? ` · salvo às ${salvoEm}` : ""}
            </span>
          </div>
          <textarea value={texto} onChange={(e) => { setTexto(e.target.value); sujo.current = true; }} onBlur={salvar}
            spellCheck lang="pt-BR" placeholder={p.tipo === "peca"
              ? "EXCELENTÍSSIMO SENHOR DOUTOR JUIZ DE DIREITO DA ... VARA ...\n\nComece pelo endereçamento, qualifique as partes, indique o fundamento legal da peça, desenvolva as teses e termine com os pedidos."
              : "Responda o item A e depois o item B, sempre com o fundamento legal (artigo, súmula)."}
            style={{ width: "100%", minHeight: p.tipo === "peca" ? 520 : 260, border: "1px solid #d5dce5", borderRadius: 10, padding: 12,
                     font: "inherit", lineHeight: 1.6, fontSize: ".95rem", resize: "vertical" }} />
          {linhas > limiteLinhas && <p className="small" style={{ color: "var(--warn)" }}>Na prova, o que passar de {limiteLinhas} linhas não é corrigido.</p>}
          <div className="row" style={{ marginTop: 10 }}>
            {r.simulado_id
              ? <span className="small muted">No simulado, todas as respostas são entregues juntas na página do simulado.</span>
              : <button className="btn primary" onClick={enviar} disabled={enviando || texto.trim().length < 20}>{enviando ? "Enviando…" : "Enviar para correção"}</button>}
            <button className="btn ghost" onClick={() => { sujo.current = true; salvar(); }}>Salvar agora</button>
          </div>
        </div>
      ) : (
        <div className="card">
          <strong>Resposta enviada</strong>
          <div style={{ whiteSpace: "pre-wrap", lineHeight: 1.6, marginTop: 8, padding: 12, background: "#fafbfd", borderRadius: 10, border: "1px solid var(--line)", fontSize: ".92rem" }}>
            {r.texto || <em className="muted">Em branco</em>}
          </div>
        </div>
      )}

      {r.status === "enviada" && <div className="card loading">⏳ A IA está corrigindo pelo espelho… isso leva cerca de 1 minuto.</div>}
      {r.status === "erro_correcao" && (
        <div className="card">
          <p style={{ margin: 0 }}>A correção automática não ficou pronta agora (a IA pode estar indisponível). Seu mentor também pode corrigir.</p>
          <button className="btn sm" style={{ marginTop: 8 }} onClick={recorrigir}>Tentar corrigir de novo</button>
        </div>
      )}

      {(c || r.nota_final !== null) && (
        <div className="card">
          <div className="row between">
            <h3 style={{ margin: 0 }}>Correção</h3>
            <div style={{ textAlign: "right" }}>
              <div style={{ fontSize: "1.6rem", fontWeight: 800 }}>{nota2(notaFinal)} <span className="small muted">/ {nota2(p.valor)}</span></div>
              <div className="tiny muted">{r.nota_final !== null ? `nota do mentor${r.revisado_por ? " " + r.revisado_por : ""}` : "nota da IA, aguardando revisão do mentor"}</div>
            </div>
          </div>
          {r.comentario_mentor && (
            <div style={{ marginTop: 10, padding: 12, borderRadius: 10, background: "var(--ok-50)" }}>
              <strong>✍️ Comentário do mentor:</strong> <span style={{ whiteSpace: "pre-wrap" }}>{r.comentario_mentor}</span>
            </div>
          )}
          {c && (
            <>
              {p.tipo === "peca" && !c.peca_adequada && (
                <p style={{ color: "var(--bad)", fontWeight: 700 }}>
                  A peça escolhida não é a cabível. Pelo edital, peça inadequada leva nota zero na peça.
                </p>
              )}
              {c.comentario_geral && <p style={{ lineHeight: 1.6 }}>{c.comentario_geral}</p>}
              <div className="tblwrap" style={{ marginTop: 8 }}>
                <table className="tbl" style={{ width: "100%", fontSize: ".86rem" }}>
                  <thead><tr><th>Item do espelho</th><th style={{ width: 90 }}>Pontos</th></tr></thead>
                  <tbody>
                    {c.itens.map((it, i) => (
                      <tr key={i}>
                        <td>
                          <div>{it.item}</div>
                          {it.comentario && <div className="tiny" style={{ color: "var(--ink-2)", marginTop: 2 }}>💬 {it.comentario}</div>}
                        </td>
                        <td style={{ fontWeight: 700, color: it.pontos >= it.pontos_max ? "var(--ok)" : it.pontos > 0 ? "var(--warn)" : "var(--bad)" }}>
                          {nota2(it.pontos)} / {nota2(it.pontos_max)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="grid g2 g-stack-m" style={{ marginTop: 12 }}>
                {c.pontos_fortes.length > 0 && (
                  <div><strong className="small">👍 Pontos fortes</strong>
                    <ul className="small" style={{ margin: "4px 0", paddingLeft: 18 }}>{c.pontos_fortes.map((x, i) => <li key={i}>{x}</li>)}</ul></div>
                )}
                {c.melhorar.length > 0 && (
                  <div><strong className="small">🎯 Para melhorar</strong>
                    <ul className="small" style={{ margin: "4px 0", paddingLeft: 18 }}>{c.melhorar.map((x, i) => <li key={i}>{x}</li>)}</ul></div>
                )}
              </div>
            </>
          )}
        </div>
      )}

      {p.espelho && !r.pode_editar && (
        <details className="card">
          <summary style={{ cursor: "pointer", fontWeight: 700 }}>
            {p.gabarito_comentado ? "Ver o padrão de respostas oficial da FGV" : "Ver o padrão de resposta (espelho)"}
          </summary>
          {p.gabarito_comentado ? (
            <>
              <h4 style={{ margin: "12px 0 4px" }}>Gabarito comentado</h4>
              <p className="small" style={{ whiteSpace: "pre-wrap", lineHeight: 1.6, margin: 0 }}>{p.gabarito_comentado}</p>
              <h4 style={{ margin: "14px 0 4px" }}>Distribuição dos pontos</h4>
              <ol className="small" style={{ lineHeight: 1.6, paddingLeft: 18 }}>
                {(p.espelho ?? []).map((it, i) => <li key={i} style={{ whiteSpace: "pre-wrap" }}>{it.item} <strong>(até {nota2(it.pontos)})</strong></li>)}
              </ol>
              <p className="tiny muted" style={{ margin: 0 }}>
                Texto copiado do padrão de respostas publicado pela FGV.
                {p.fonte_url && <> <a href={p.fonte_url} target="_blank" rel="noopener noreferrer" style={{ color: "var(--brand)" }}>Abrir o PDF oficial ↗</a></>}
              </p>
            </>
          ) : (
            <>
              {p.peca_esperada && <p className="small" style={{ marginTop: 10 }}><strong>Peça cabível:</strong> {p.peca_esperada}</p>}
              <ol className="small" style={{ lineHeight: 1.6, paddingLeft: 18 }}>
                {p.espelho.map((it, i) => <li key={i}>{it.item} <strong>({nota2(it.pontos)})</strong></li>)}
              </ol>
            </>
          )}
        </details>
      )}

      {docente && r.status !== "rascunho" && (
        <div className="card" style={{ borderColor: "var(--brand-100)" }}>
          <h3 style={{ marginTop: 0 }}>Revisão do mentor</h3>
          <p className="small muted">Confira a correção da IA e ajuste a nota final (máximo {nota2(p.valor)}). O aluno vê a sua nota e o seu comentário.</p>
          <div className="row">
            <label className="small">Nota final
              <input className="in" style={{ width: 110, marginLeft: 6, display: "inline-block" }} inputMode="decimal"
                value={notaMentor} onChange={(e) => setNotaMentor(e.target.value)} />
            </label>
          </div>
          <textarea className="in" style={{ height: 110, marginTop: 8, padding: 10, fontFamily: "inherit" }} placeholder="Comentário para o aluno"
            value={comentario} onChange={(e) => setComentario(e.target.value)} />
          <button className="btn primary" style={{ marginTop: 8 }} onClick={revisar}>{r.status === "revisada" ? "Atualizar revisão" : "Salvar revisão"}</button>
        </div>
      )}

      {erro && <p className="small" style={{ color: "var(--bad)" }}>{erro}</p>}
    </div>
  );
}
