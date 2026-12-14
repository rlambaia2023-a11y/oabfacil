"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { apiGet, apiPatch, apiPost } from "@/lib/tego-api";
import { Area2F, STATUS_2F, Simulado2F, nota2 } from "@/lib/oab";

type Prop = { id: string; tipo: string; titulo: string; fonte: string; exame: string | null; valor: number;
  exame_numero: number | null; numero_questao: number | null;
  minha_resposta: { id: string; status: string; nota: number | null } | null };

export default function SegundaFase() {
  const router = useRouter();
  const [areas, setAreas] = useState<Area2F[]>([]);
  const [area, setArea] = useState<number | null>(null);
  const [props, setProps] = useState<Prop[] | null>(null);
  const [sim, setSim] = useState<Simulado2F | null>(null);
  const [erro, setErro] = useState("");
  const [ocupado, setOcupado] = useState("");

  useEffect(() => {
    apiGet<{ areas: Area2F[] }>("/api/oab/segunda-fase/areas").then((r) => setAreas(r.areas)).catch((e) => setErro(e?.message || "Erro"));
    apiGet<{ preferencias: { area_2fase: number | null } }>("/api/historico/me")
      .then((h) => { if (h.preferencias.area_2fase) setArea(h.preferencias.area_2fase); }).catch(() => {});
    apiGet<{ simulado: Simulado2F | null }>("/api/oab/segunda-fase/simulados/atual").then((r) => setSim(r.simulado)).catch(() => {});
  }, []);

  const carregarProps = useCallback(() => {
    if (!area) return;
    setProps(null);
    apiGet<{ propostas: Prop[] }>(`/api/oab/segunda-fase/propostas?area=${area}`).then((r) => setProps(r.propostas))
      .catch((e) => setErro(e?.message || "Erro ao carregar as propostas."));
  }, [area]);
  useEffect(() => { carregarProps(); }, [carregarProps]);

  async function escolherArea(id: number) {
    setArea(id);
    try { await apiPatch("/api/historico/preferencias", { area_2fase: id }); } catch {}
  }

  async function abrir(pid: string) {
    setOcupado(pid);
    try {
      const r = await apiPost<{ id: string }>("/api/oab/segunda-fase/respostas", { proposta_id: pid });
      router.push(`/segunda-fase/resposta/${r.id}`);
    } catch (e) { setErro(e instanceof Error ? e.message : "Erro ao abrir."); setOcupado(""); }
  }

  async function nova(tipo: "peca" | "discursiva") {
    if (!area) return;
    setOcupado(tipo); setErro("");
    try {
      const r = await apiPost<{ id: string }>("/api/oab/segunda-fase/propostas/nova", { area, tipo });
      await abrir(r.id);
    } catch (e) { setErro(e instanceof Error ? e.message : "Erro."); setOcupado(""); }
  }

  async function simulado(exame?: { numero: number; nome: string }) {
    const qual = exame ? `a prova oficial do ${exame.nome}` : "o simulado da 2ª fase";
    if (!area || !confirm(`Começar ${qual}? São 5 horas de prova (1 peça + 4 questões), com o relógio correndo no servidor.`)) return;
    setOcupado(exame ? `sim${exame.numero}` : "sim"); setErro("");
    try {
      const r = await apiPost<Simulado2F>("/api/oab/segunda-fase/simulados", exame ? { area, exame_numero: exame.numero } : { area });
      router.push(`/segunda-fase/simulado/${r.id}`);
    } catch (e) { setErro(e instanceof Error ? e.message : "Erro ao criar o simulado."); setOcupado(""); }
  }

  const a = areas.find((x) => x.id === area);
  const oficiais = (props ?? []).filter((p) => p.fonte === "fgv" && p.exame_numero);
  const outras = (props ?? []).filter((p) => !(p.fonte === "fgv" && p.exame_numero));
  const pecas = outras.filter((p) => p.tipo === "peca");
  const discursivas = outras.filter((p) => p.tipo === "discursiva");
  const exames: { numero: number; nome: string; itens: Prop[] }[] = [];
  for (const p of oficiais) {
    const ult = exames[exames.length - 1];
    if (ult && ult.numero === p.exame_numero) ult.itens.push(p);
    else exames.push({ numero: p.exame_numero as number, nome: p.exame ?? `${p.exame_numero}º Exame`, itens: [p] });
  }

  const Linha = ({ p }: { p: Prop }) => (
    <div className="li">
      <div className="grow">
        <div className="t" style={{ whiteSpace: "normal" }}>{p.titulo}</div>
        <div className="tiny muted">
          vale {nota2(p.valor)} · {p.fonte === "fgv" ? `FGV${p.exame ? " " + p.exame : ""}` : p.fonte === "professor" ? "do professor" : "inédita"}
        </div>
      </div>
      {p.minha_resposta && (
        <span className={`pill ${STATUS_2F[p.minha_resposta.status]?.cor ?? "gray"}`}>
          {p.minha_resposta.nota !== null ? nota2(p.minha_resposta.nota) : STATUS_2F[p.minha_resposta.status]?.rotulo}
        </span>
      )}
      {p.minha_resposta && p.minha_resposta.status !== "rascunho"
        ? <Link className="btn sm" href={`/segunda-fase/resposta/${p.minha_resposta.id}`}>Ver correção</Link>
        : <button className="btn primary sm" disabled={!!ocupado} onClick={() => abrir(p.id)}>{p.minha_resposta ? "Continuar" : "Fazer"}</button>}
    </div>
  );

  return (
    <div style={{ maxWidth: 960, margin: "0 auto" }}>
      <div className="pagehead">
        <div>
          <h1 style={{ margin: 0, fontSize: "1.4rem" }}>2ª fase — prova prático-profissional</h1>
          <p className="small muted" style={{ margin: "2px 0 0" }}>
            Peça (5,0) + 4 questões discursivas (1,25 cada), 5 horas, aprovação com 6,0. A IA corrige pelo espelho e o mentor revisa a nota.
          </p>
        </div>
        <div className="row" style={{ gap: 8 }}>
          <Link href="/vade" className="btn">📘 Mapa do Vade</Link>
          <Link href="/segunda-fase/minhas" className="btn">Minhas respostas</Link>
        </div>
      </div>

      {erro && <div className="card" style={{ color: "var(--bad)", marginBottom: 12 }}>{erro}</div>}

      {sim && (
        <div className="card" style={{ background: "var(--brand-50)", borderColor: "var(--brand-100)", marginBottom: 14 }}>
          <div className="row between">
            <span><strong>Simulado da 2ª fase em andamento</strong> · {sim.area}</span>
            <Link href={`/segunda-fase/simulado/${sim.id}`} className="btn primary sm">Continuar</Link>
          </div>
        </div>
      )}

      <div className="small" style={{ fontWeight: 700, marginBottom: 6 }}>Escolha a sua área (a mesma da inscrição na prova):</div>
      <div className="row" style={{ marginBottom: 16 }}>
        {areas.map((x) => (
          <button key={x.id} className={`btn sm ${area === x.id ? "primary" : ""}`} onClick={() => escolherArea(x.id)}>{x.nome.replace(/^Direito (do |da )?/, "")}</button>
        ))}
      </div>

      {a && (
        <>
          <div className="grid g3 g-stack-m">
            <div className="card" style={{ marginTop: 0 }}>
              <div className="kpi-label">Peças feitas</div>
              <div className="kpi-value">{a.minhas_pecas}</div>
              <div className="tiny muted">{a.media_pecas !== null ? `média ${a.media_pecas}/10` : "nenhuma corrigida ainda"}</div>
            </div>
            <div className="card" style={{ marginTop: 0 }}>
              <div className="kpi-label">Discursivas feitas</div>
              <div className="kpi-value">{a.minhas_discursivas}</div>
              <div className="tiny muted">{a.media_discursivas !== null ? `média ${a.media_discursivas}/10` : "nenhuma corrigida ainda"}</div>
            </div>
            <div className="card stack" style={{ marginTop: 0 }}>
              <button className="btn primary block" disabled={!!ocupado} onClick={() => nova("peca")}>{ocupado === "peca" ? "Buscando…" : "Nova peça"}</button>
              <button className="btn block" disabled={!!ocupado} onClick={() => nova("discursiva")}>{ocupado === "discursiva" ? "Buscando…" : "Nova discursiva"}</button>
              <button className="btn accent block" disabled={!!ocupado || !!sim} onClick={() => simulado()}>{ocupado === "sim" ? "Preparando…" : "🏛️ Simulado completo (5 h)"}</button>
            </div>
          </div>

          {!props ? <div className="loading">Carregando propostas…</div> : (
            <>
              {exames.length > 0 && (
                <>
                  <h3 style={{ margin: "18px 0 4px" }}>Provas oficiais da FGV · {a.nome}</h3>
                  <p className="tiny muted" style={{ margin: "0 0 8px" }}>
                    {exames.length} exames, com enunciado, gabarito comentado e distribuição dos pontos copiados do padrão de respostas publicado pela FGV.
                    A IA corrige pela tabela oficial.
                  </p>
                  <div className="list">
                    {exames.map((ex) => (
                      <details key={ex.numero} className="li" style={{ display: "block" }}>
                        <summary className="row between" style={{ cursor: "pointer", listStyle: "none" }}>
                          <span><strong>{ex.nome}</strong> <span className="tiny muted">· {ex.itens.length === 5 ? "peça + 4 questões" : `${ex.itens.length} de 5 itens`}</span></span>
                          {ex.itens.length === 5 && (
                            <button className="btn sm" disabled={!!ocupado || !!sim}
                              onClick={(e) => { e.preventDefault(); simulado({ numero: ex.numero, nome: ex.nome }); }}>
                              {ocupado === `sim${ex.numero}` ? "Preparando…" : "Fazer como simulado (5 h)"}
                            </button>
                          )}
                        </summary>
                        <div className="list" style={{ marginTop: 8 }}>{ex.itens.map((p) => <Linha key={p.id} p={p} />)}</div>
                      </details>
                    ))}
                  </div>
                </>
              )}
              <h3 style={{ margin: "18px 0 8px" }}>Peças profissionais inéditas · {a.nome}</h3>
              <div className="list">{pecas.length ? pecas.map((p) => <Linha key={p.id} p={p} />) : <div className="li small muted">Nenhuma peça ainda. Toque em Nova peça.</div>}</div>
              <h3 style={{ margin: "18px 0 8px" }}>Questões discursivas inéditas</h3>
              <div className="list">{discursivas.length ? discursivas.map((p) => <Linha key={p.id} p={p} />) : <div className="li small muted">Nenhuma discursiva ainda.</div>}</div>
            </>
          )}
        </>
      )}
      {!a && areas.length > 0 && <div className="card empty">Escolha uma área acima para ver as peças e discursivas.</div>}
    </div>
  );
}
