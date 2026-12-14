"use client";

import ComentariosAlternativas from "@/components/ComentariosAlternativas";
import { useCallback, useEffect, useState } from "react";
import { apiGet, apiPatch, apiPost } from "@/lib/tego-api";
import { Disciplina } from "@/lib/oab";
import { AREAS_2F } from "@/lib/historico-types";

type QBanco = {
  id: string; disciplina: string; topico: string | null; fonte: string; exame: string | null; enunciado: string;
  alternativas: Record<string, string>; gabarito: string; explicacao: string; fundamento: string | null; comentarios?: Record<string, string> | null;
  revisada: boolean; ativo: boolean; total_respostas: number; taxa: number | null;
};
type Aba = "questoes" | "importar" | "gerar" | "segunda";

const EXEMPLO = `DISCIPLINA: penal
EXAME: XLII Exame
1. Enunciado da questão...
A) primeira alternativa
B) segunda alternativa
C) terceira alternativa
D) quarta alternativa
GABARITO: C
COMENTÁRIO: por que a C está certa...
FUNDAMENTO: art. 70 do Código Penal`;

export default function Banco() {
  const [aba, setAba] = useState<Aba>("questoes");
  const [ds, setDs] = useState<Disciplina[]>([]);
  const [disc, setDisc] = useState("");
  const [busca, setBusca] = useState("");
  const [pagina, setPagina] = useState(1);
  const [lista, setLista] = useState<{ total: number; questoes: QBanco[] } | null>(null);
  const [aberta, setAberta] = useState<string | null>(null);
  const [msg, setMsg] = useState("");
  const [erro, setErro] = useState("");
  const [ocupado, setOcupado] = useState(false);
  // importar
  const [texto, setTexto] = useState("");
  const [fonte, setFonte] = useState("fgv");
  const [exame, setExame] = useState("");
  // gerar
  const [qtd, setQtd] = useState(5);
  const [topico, setTopico] = useState("");
  // 2ª fase
  const [area, setArea] = useState(5);
  const [tipo, setTipo] = useState<"peca" | "discursiva">("peca");
  const [prop, setProp] = useState({ titulo: "", enunciado: "", peca_esperada: "", espelho: "" });

  useEffect(() => { apiGet<{ disciplinas: Disciplina[] }>("/api/oab/disciplinas").then((r) => setDs(r.disciplinas)).catch(() => {}); }, []);

  const carregar = useCallback(() => {
    const p = new URLSearchParams({ pagina: String(pagina) });
    if (disc) p.set("disciplina", disc);
    if (busca.trim()) p.set("busca", busca.trim());
    apiGet<{ total: number; questoes: QBanco[] }>(`/api/oab/questoes?${p}`).then(setLista).catch((e) => setErro(e?.message || "Erro"));
  }, [disc, busca, pagina]);
  useEffect(() => { if (aba === "questoes") carregar(); }, [aba, carregar]);

  async function acao(fn: () => Promise<unknown>, ok: string) {
    setOcupado(true); setErro(""); setMsg("");
    try { await fn(); if (ok) setMsg(ok); } catch (e) { setErro(e instanceof Error ? e.message : "Erro."); }
    finally { setOcupado(false); }
  }

  async function alterar(q: QBanco, campos: Record<string, unknown>) {
    await acao(() => apiPatch(`/api/oab/questoes/${q.id}`, campos), "Questão atualizada.");
    carregar();
  }

  const tabBtn = (id: Aba, r: string) => <button key={id} className={`btn sm ${aba === id ? "primary" : ""}`} onClick={() => { setAba(id); setMsg(""); setErro(""); }}>{r}</button>;
  const selDisc = (valor: string, set: (v: string) => void, vazio = "Todas as matérias") => (
    <select className="in" style={{ width: "auto", height: 36 }} value={valor} onChange={(e) => set(e.target.value)}>
      <option value="">{vazio}</option>
      {ds.map((d) => <option key={d.id} value={d.slug}>{d.nome}</option>)}
    </select>
  );

  return (
    <div style={{ maxWidth: 1000, margin: "0 auto" }}>
      <h1 style={{ fontSize: "1.35rem", margin: "0 0 4px" }}>Banco de questões</h1>
      <p className="small muted" style={{ marginTop: 0 }}>Cadastre provas anteriores da FGV, revise as questões da IA e mantenha o banco das duas fases.</p>
      <div className="row" style={{ marginBottom: 12 }}>
        {tabBtn("questoes", "Questões da 1ª fase")}{tabBtn("importar", "Importar questões")}{tabBtn("gerar", "Gerar com IA")}{tabBtn("segunda", "Propostas da 2ª fase")}
      </div>
      {msg && <div className="card" style={{ color: "var(--ok)", marginBottom: 10 }}>{msg}</div>}
      {erro && <div className="card" style={{ color: "var(--bad)", marginBottom: 10 }}>{erro}</div>}

      {aba === "questoes" && (
        <>
          <div className="row" style={{ marginBottom: 10 }}>
            {selDisc(disc, (v) => { setDisc(v); setPagina(1); })}
            <input className="in" style={{ width: 240, height: 36 }} placeholder="Buscar no enunciado ou tópico" value={busca}
              onChange={(e) => setBusca(e.target.value)} onKeyDown={(e) => e.key === "Enter" && (setPagina(1), carregar())} />
            <button className="btn sm" onClick={() => { setPagina(1); carregar(); }}>Buscar</button>
            {lista && <span className="small muted">{lista.total} questões</span>}
          </div>
          <div className="list">
            {(lista?.questoes ?? []).map((q) => (
              <div key={q.id} className="li" style={{ display: "block", opacity: q.ativo ? 1 : 0.5 }}>
                <div className="row between" style={{ cursor: "pointer" }} onClick={() => setAberta(aberta === q.id ? null : q.id)}>
                  <div style={{ flex: 1, minWidth: 0 }}>
                    <div className="small" style={{ fontWeight: 600, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{q.enunciado}</div>
                    <div className="tiny muted">{q.disciplina} · {q.topico ?? "sem tópico"} · {q.fonte === "fgv" ? `FGV ${q.exame ?? ""}` : q.fonte}
                      {" · "}gabarito {q.gabarito} · {q.total_respostas} respostas{q.taxa !== null ? ` (${q.taxa}% de acerto)` : ""}</div>
                  </div>
                  <span className="row" style={{ gap: 4 }}>
                    {q.revisada ? <span className="pill ok">revisada</span> : <span className="pill warn">não revisada</span>}
                    {!q.ativo && <span className="pill bad">desativada</span>}
                  </span>
                </div>
                {aberta === q.id && (
                  <div style={{ marginTop: 10 }}>
                    <p className="small" style={{ whiteSpace: "pre-wrap" }}>{q.enunciado}</p>
                    {Object.entries(q.alternativas).map(([l, t]) => (
                      <div key={l} className="small" style={{ fontWeight: l === q.gabarito ? 700 : 400, color: l === q.gabarito ? "var(--ok)" : undefined }}>{l}) {t}</div>
                    ))}
                    <p className="small" style={{ marginTop: 8 }}><strong>Explicação:</strong> {q.explicacao}</p>
                    {q.fundamento && <p className="small"><strong>Fundamento:</strong> {q.fundamento}</p>}
                    <ComentariosAlternativas comentarios={q.comentarios} gabarito={q.gabarito} />
                    <div className="row">
                      <span className="small">Gabarito:</span>
                      {["A", "B", "C", "D"].map((l) => (
                        <button key={l} className={`btn sm ${q.gabarito === l ? "primary" : ""}`} disabled={ocupado} onClick={() => alterar(q, { gabarito: l })}>{l}</button>
                      ))}
                      <button className="btn sm ok" disabled={ocupado} onClick={() => alterar(q, { revisada: !q.revisada })}>{q.revisada ? "Marcar como não revisada" : "Marcar como revisada"}</button>
                      <button className="btn sm danger" disabled={ocupado} onClick={() => alterar(q, { ativo: !q.ativo })}>{q.ativo ? "Desativar" : "Reativar"}</button>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
          {lista && lista.total > 30 && (
            <div className="row" style={{ marginTop: 10 }}>
              <button className="btn sm" disabled={pagina === 1} onClick={() => setPagina(pagina - 1)}>← Anterior</button>
              <span className="small">Página {pagina} de {Math.ceil(lista.total / 30)}</span>
              <button className="btn sm" disabled={pagina * 30 >= lista.total} onClick={() => setPagina(pagina + 1)}>Próxima →</button>
            </div>
          )}
        </>
      )}

      {aba === "importar" && (
        <div className="card">
          <p className="small">Cole as questões no formato abaixo (uma prova inteira de uma vez, se quiser). Linhas DISCIPLINA: e EXAME: valem até aparecer outra.</p>
          <pre className="tiny" style={{ background: "#fafbfd", padding: 10, borderRadius: 8, border: "1px solid var(--line)", whiteSpace: "pre-wrap" }}>{EXEMPLO}</pre>
          <div className="row" style={{ marginBottom: 8 }}>
            <select className="in" style={{ width: "auto", height: 36 }} value={fonte} onChange={(e) => setFonte(e.target.value)}>
              <option value="fgv">Prova da FGV</option><option value="professor">Questão do professor</option><option value="inedita">Inédita</option>
            </select>
            <input className="in" style={{ width: 200, height: 36 }} placeholder="Exame (ex.: XLII Exame)" value={exame} onChange={(e) => setExame(e.target.value)} />
            {selDisc(disc, setDisc, "Matéria pelo texto")}
          </div>
          <textarea className="in" style={{ height: 320, padding: 10, fontFamily: "monospace", fontSize: ".85rem" }} value={texto} onChange={(e) => setTexto(e.target.value)} />
          <button className="btn primary" style={{ marginTop: 8 }} disabled={ocupado || texto.trim().length < 50}
            onClick={() => acao(async () => {
              const r = await apiPost<{ lidas: number; salvas: number; ignoradas: number }>("/api/oab/questoes/importar",
                { texto, fonte, exame: exame || null, disciplina: disc || null });
              setMsg(`${r.lidas} lidas · ${r.salvas} salvas · ${r.ignoradas} ignoradas (repetidas ou incompletas).`);
              if (r.salvas) setTexto("");
            }, "")}>
            {ocupado ? "Importando…" : "Importar"}
          </button>
        </div>
      )}

      {aba === "gerar" && (
        <div className="card">
          <p className="small">A IA cria questões inéditas no padrão FGV, com explicação e fundamento. Elas entram como “não revisadas”: confira antes de liberar para a turma.</p>
          <div className="row">
            {selDisc(disc, setDisc, "Escolha a matéria")}
            <input className="in" style={{ width: 220, height: 36 }} placeholder="Tópico (opcional)" value={topico} onChange={(e) => setTopico(e.target.value)} />
            <select className="in" style={{ width: "auto", height: 36 }} value={qtd} onChange={(e) => setQtd(Number(e.target.value))}>
              {[3, 5, 10].map((n) => <option key={n} value={n}>{n} questões</option>)}
            </select>
            <button className="btn primary" disabled={ocupado || !disc}
              onClick={() => acao(async () => {
                const r = await apiPost<{ geradas: number }>("/api/oab/questoes/gerar", { disciplina: disc, quantidade: qtd, topico: topico || null });
                setMsg(`${r.geradas} questões criadas. Veja na aba Questões da 1ª fase.`);
              }, "")}>
              {ocupado ? "Gerando… (até 1 min)" : "Gerar"}
            </button>
          </div>
        </div>
      )}

      {aba === "segunda" && (
        <div className="stack">
          <div className="card">
            <h3 style={{ marginTop: 0 }}>Gerar propostas com a IA</h3>
            <div className="row">
              <select className="in" style={{ width: "auto", height: 36 }} value={area} onChange={(e) => setArea(Number(e.target.value))}>
                {AREAS_2F.map((a) => <option key={a.id} value={a.id}>{a.nome}</option>)}
              </select>
              <select className="in" style={{ width: "auto", height: 36 }} value={tipo} onChange={(e) => setTipo(e.target.value as "peca" | "discursiva")}>
                <option value="peca">Peça</option><option value="discursiva">Discursiva</option>
              </select>
              <button className="btn primary" disabled={ocupado}
                onClick={() => acao(async () => {
                  const r = await apiPost<{ geradas: number }>("/api/oab/segunda-fase/propostas/gerar", { area, tipo, quantidade: 1 });
                  setMsg(`${r.geradas} proposta criada.`);
                }, "")}>{ocupado ? "Gerando…" : "Gerar 1 proposta"}</button>
            </div>
          </div>
          <div className="card">
            <h3 style={{ marginTop: 0 }}>Cadastrar proposta (ex.: prova anterior da FGV)</h3>
            <p className="tiny muted">Espelho: um item por linha, no formato “descrição do item | pontos”. Os pontos são ajustados para fechar 5,00 (peça) ou 1,25 (questão).</p>
            <input className="in" placeholder="Título" value={prop.titulo} onChange={(e) => setProp({ ...prop, titulo: e.target.value })} />
            <textarea className="in" style={{ height: 160, marginTop: 8, padding: 10, fontFamily: "inherit" }} placeholder="Enunciado completo"
              value={prop.enunciado} onChange={(e) => setProp({ ...prop, enunciado: e.target.value })} />
            {tipo === "peca" && <input className="in" style={{ marginTop: 8 }} placeholder="Peça cabível (ex.: Apelação, art. 593, I, do CPP)"
              value={prop.peca_esperada} onChange={(e) => setProp({ ...prop, peca_esperada: e.target.value })} />}
            <textarea className="in" style={{ height: 160, marginTop: 8, padding: 10, fontFamily: "inherit" }}
              placeholder={"Endereçamento à Vara Criminal | 0,10\nTese de nulidade (art. 564 do CPP) | 1,00"}
              value={prop.espelho} onChange={(e) => setProp({ ...prop, espelho: e.target.value })} />
            <button className="btn primary" style={{ marginTop: 8 }} disabled={ocupado}
              onClick={() => acao(async () => {
                const espelho = prop.espelho.split("\n").map((l) => l.split("|")).filter((p) => p.length === 2)
                  .map(([item, pts]) => ({ item: item.trim(), pontos: Number(pts.trim().replace(",", ".")) }));
                await apiPost("/api/oab/segunda-fase/propostas", { area, tipo, titulo: prop.titulo, enunciado: prop.enunciado,
                  peca_esperada: prop.peca_esperada || null, espelho, fonte: "fgv" });
                setProp({ titulo: "", enunciado: "", peca_esperada: "", espelho: "" });
              }, "Proposta cadastrada.")}>Cadastrar ({AREAS_2F.find((a) => a.id === area)?.nome} · {tipo === "peca" ? "peça" : "discursiva"})</button>
          </div>
        </div>
      )}
    </div>
  );
}
