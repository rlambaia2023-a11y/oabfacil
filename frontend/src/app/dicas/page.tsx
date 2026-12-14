"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { apiGet, apiPost } from "@/lib/tego-api";
import CalendarioOAB from "@/components/CalendarioOAB";

type Tema = {
  tema: string; ocorrencias_base: number | null; tendencia: "subindo" | "caindo" | "estável"; devendo: boolean;
  ultima_vez: number | null; topicos: string[]; minhas_respondidas: number; minha_taxa: number | null;
  participacao: number; questoes_esperadas: number; chance: number; pontos_em_jogo: number;
};
type Aposta = Tema & { disciplina: string; disciplina_id: number; slug: string };
type Cruzamento = {
  id: string; criado_em: string; concluido_em: string | null; status: "processando" | "pronto" | "erro";
  resumo: { provas: number; questoes: number; apostas: { tema: string; disciplina: string; chance: number }[] } | null;
  erro: string | null;
};
type Dicas = {
  processando?: boolean; cruzamento: Cruzamento | null; em_andamento: string | null;
  aviso: string;
  base: { fonte_1fase: string; fonte_2fase: string; ultimo_exame_2fase: string; provas_importadas: number;
    exames_importados: number[]; questoes_fgv: number; questoes_fgv_classificadas: number };
  apostas: Aposta[]; prioridades_para_voce: Aposta[];
  disciplinas: { id: number; slug: string; nome: string; questoes_prova: number; temas: Tema[] }[];
  repetidas: { disciplina: string; tema: string | null; vezes: number; exames: string[]; itens: { id: string; exame: string; trecho: string }[] }[];
  artigos_mais_cobrados: { artigo: string; vezes: number }[];
  segunda_fase: { area: string; area_id: number | null; ultima_peca: string;
    pecas: { peca: string; ocorrencias: number; participacao: number; ultima: boolean }[] }[];
};

const ESTRATEGIA = [
  ["Comece por Ética", "São 8 questões, quase sempre sobre prerrogativas, sociedade de advogados, honorários e publicidade. É a matéria que mais devolve pontos por hora de estudo."],
  ["Garanta o bloco dos 6", "Constitucional, Civil, Processo Civil, Penal e Processo Penal somam 30 questões. Com 60% nelas você já tem 18 dos 40 acertos de que precisa."],
  ["Não abandone as de 2 questões", "Filosofia, Eleitoral, Direitos Humanos, Internacional, Financeiro, ECA, Consumidor, Ambiental e Previdenciário têm temas muito repetidos. Um resumo do tema mais cobrado de cada uma costuma valer 1 ponto."],
  ["Lei seca acima de doutrina", "A FGV troca uma palavra do artigo para montar a pegadinha (sempre/nunca, poderá/deverá, prazo). Releia os artigos que aparecem no fundamento das questões que você erra."],
  ["Faça a prova na ordem que te favorece", "São 5 horas para 80 questões: 3 min 45 s por questão. Resolva primeiro as matérias em que você é forte, marque as dúvidas e volte no final. Não deixe nada em branco: não há desconto por erro."],
  ["Simulado completo toda semana na reta final", "Treine o cansaço das 5 horas. Depois, revise só as erradas e o fundamento de cada uma: é ali que está a sua nota."],
  ["Na 2ª fase, acerte a peça", "Peça errada zera os 5 pontos da peça. Treine a identificação pelo enunciado (fase do processo, prazo, quem você representa) antes de escrever."],
];

function Tend({ t }: { t: Tema }) {
  return (
    <span className="row" style={{ gap: 4 }}>
      {t.tendencia === "subindo" && <span className="pill warn">↑ subindo</span>}
      {t.tendencia === "caindo" && <span className="pill gray">↓ caindo</span>}
      {t.devendo && <span className="pill accent">está devendo</span>}
    </span>
  );
}

function dataHora(iso: string) {
  return new Date(iso).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
}

function corChance(c: number) {
  return c >= 70 ? "var(--bad)" : c >= 45 ? "var(--warn)" : "var(--ink-2)";
}

export default function DicasPage() {
  const [d, setD] = useState<Dicas | null>(null);
  const [erro, setErro] = useState("");
  const [aberta, setAberta] = useState<number | null>(null);
  const [area2f, setArea2f] = useState<number | null>(null);
  const [verId, setVerId] = useState<string | null>(null);
  const [rodando, setRodando] = useState<string | null>(null);
  const [msg, setMsg] = useState("");

  const carregar = useCallback((id: string | null) => {
    apiGet<Dicas>(`/api/oab/dicas${id ? `?id=${encodeURIComponent(id)}` : ""}`)
      .then((x) => { setD(x); setRodando(x.em_andamento); })
      .catch((e) => setErro(e?.message || "Erro ao carregar as dicas."));
  }, []);

  useEffect(() => {
    const id = new URLSearchParams(window.location.search).get("id");
    setVerId(id);
    carregar(id);
    apiGet<{ preferencias: { area_2fase: number | null } }>("/api/historico/me").then((h) => setArea2f(h.preferencias.area_2fase)).catch(() => {});
  }, [carregar]);

  // enquanto um cruzamento roda, confere a cada 5 s; quando termina, mostra o novo
  useEffect(() => {
    if (!rodando) return;
    const t = setInterval(async () => {
      try {
        const c = await apiGet<Cruzamento>(`/api/oab/dicas/cruzamentos/${rodando}`);
        if (c.status === "processando") return;
        setRodando(null);
        if (c.status === "erro") { setMsg(`O cruzamento falhou: ${c.erro ?? "erro desconhecido"}`); return; }
        setMsg(`Novo cruzamento salvo em ${dataHora(c.criado_em)}.`);
        setVerId(null);
        window.history.replaceState(null, "", "/dicas");
        carregar(null);
      } catch { /* tenta de novo no próximo ciclo */ }
    }, 5000);
    return () => clearInterval(t);
  }, [rodando, carregar]);

  async function novoCruzamento() {
    setMsg("");
    try {
      const r = await apiPost<{ id: string }>("/api/oab/dicas/cruzamentos", {});
      setRodando(r.id);
    } catch (e) {
      setMsg(e instanceof Error ? e.message : "Não foi possível começar o cruzamento.");
    }
  }

  if (!d) return <div className="loading">{erro || "Carregando o último cruzamento salvo…"}</div>;
  if (d.processando || !d.cruzamento) return (
    <div className="loading">Fazendo o primeiro cruzamento das provas anteriores. Isso leva cerca de um minuto; a página atualiza sozinha.</div>
  );
  const treinar = (a: { slug: string; topicos: string[] }) =>
    `/primeira-fase/${a.slug}${a.topicos[0] ? `?topico=${encodeURIComponent(a.topicos[0])}` : ""}`;
  const seg = [...d.segunda_fase].sort((a, b) => (a.area_id === area2f ? -1 : b.area_id === area2f ? 1 : 0));

  return (
    <div style={{ maxWidth: 980, margin: "0 auto" }}>
      <div className="pagehead">
        <div>
          <h1 style={{ margin: 0, fontSize: "1.45rem" }}>🎯 Dicas para passar</h1>
          <p className="small muted" style={{ margin: "2px 0 0" }}>
            O que tem mais chance de cair na próxima prova, a partir do cruzamento das provas anteriores da OAB.
          </p>
        </div>
      </div>

      <div className="card row" style={{ marginBottom: 14, justifyContent: "space-between", alignItems: "center" }}>
        <div>
          <strong>📅 Cruzamento de {dataHora(d.cruzamento.criado_em)}</strong>
          <div className="tiny muted">
            {d.base.provas_importadas} provas da FGV · {d.base.questoes_fgv.toLocaleString("pt-BR")} questões cruzadas · fica salvo no{" "}
            <Link href="/historico#cruzamentos">Histórico</Link>
          </div>
          {verId && (
            <div className="tiny" style={{ marginTop: 4 }}>
              Você está vendo um cruzamento antigo. <Link href="/dicas" onClick={() => { setVerId(null); carregar(null); }}>Ver o mais recente</Link>
            </div>
          )}
          {msg && <div className="tiny" style={{ marginTop: 4 }}>{msg}</div>}
        </div>
        <button className="btn primary sm" onClick={novoCruzamento} disabled={!!rodando}>
          {rodando ? "Cruzando as provas…" : "🔄 Fazer novo cruzamento"}
        </button>
      </div>

      <div className="tip" style={{ marginBottom: 14, alignItems: "flex-start" }}>
        <span>📊</span>
        <span className="small">
          <strong>Como a previsão é feita:</strong> parte da incidência de cada tema nos Exames 35 a 45 e soma as provas da FGV
          cadastradas no banco ({d.base.provas_importadas ? `${d.base.provas_importadas} provas: ${d.base.exames_importados.join(", ")}` : "nenhuma ainda"}),
          com peso maior para as mais recentes. Tema muito cobrado que sumiu nas últimas provas aparece como “está devendo”.
          A chance é a probabilidade estimada de cair pelo menos uma questão do tema. {d.aviso}
        </span>
      </div>

      <CalendarioOAB />

      <div className="card">
        <h3 style={{ marginTop: 0 }}>🏆 As apostas para a próxima prova</h3>
        <p className="small muted" style={{ marginTop: 0 }}>Os 15 temas com mais questões esperadas nas 80 da 1ª fase.</p>
        <div className="tblwrap">
          <table className="tbl" style={{ width: "100%", fontSize: ".86rem" }}>
            <thead><tr><th>Tema</th><th>Chance</th><th>Questões esperadas</th><th /></tr></thead>
            <tbody>
              {d.apostas.map((a, i) => (
                <tr key={i}>
                  <td>
                    <strong>{a.tema}</strong>
                    <div className="tiny muted">{a.disciplina}{a.ocorrencias_base ? ` · caiu ${a.ocorrencias_base}× nos Exames 35–45` : ""}</div>
                    <Tend t={a} />
                  </td>
                  <td style={{ fontWeight: 800, color: corChance(a.chance) }}>{a.chance}%</td>
                  <td>{a.questoes_esperadas.toFixed(1).replace(".", ",")}</td>
                  <td><Link href={treinar(a)} className="btn primary sm">Treinar</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>🧭 Onde você ganha mais pontos</h3>
        <p className="small muted" style={{ marginTop: 0 }}>
          Questões esperadas no tema × o quanto você ainda erra nele. Estudando estes primeiro, você sobe mais rápido na projeção.
        </p>
        <div className="list">
          {d.prioridades_para_voce.map((a, i) => (
            <div key={i} className="li">
              <span className="pill">{i + 1}</span>
              <div className="grow">
                <div className="t" style={{ whiteSpace: "normal" }}>{a.tema}</div>
                <div className="tiny muted">
                  {a.disciplina} · {a.minha_taxa === null ? "você ainda não treinou este tema" : `seu acerto: ${a.minha_taxa}% em ${a.minhas_respondidas}`}
                  {" · "}{a.pontos_em_jogo.toFixed(1).replace(".", ",")} ponto(s) em jogo
                </div>
              </div>
              <Link href={treinar(a)} className="btn sm">Treinar</Link>
            </div>
          ))}
        </div>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>🔁 Questões que voltam com pequenas mudanças</h3>
        {d.repetidas.length === 0 ? (
          <p className="small muted" style={{ margin: 0 }}>
            Esta parte compara as questões das provas da FGV cadastradas no banco e junta as que se repetem trocando nomes,
            datas ou detalhes. {d.base.questoes_fgv ? `Há ${d.base.questoes_fgv} questões da FGV no banco e nenhuma repetição foi encontrada ainda.` :
              "Ainda não há provas da FGV cadastradas: o professor pode colar as provas anteriores em Banco de questões → Importar (com a linha EXAME:)."}
          </p>
        ) : d.repetidas.map((g, i) => (
          <details key={i} style={{ borderTop: i ? "1px solid var(--line)" : "none", padding: "10px 0" }}>
            <summary style={{ cursor: "pointer" }}>
              <strong>{g.disciplina}</strong>{g.tema ? ` · ${g.tema}` : ""} — caiu <strong>{g.vezes}×</strong> ({g.exames.join(", ")})
            </summary>
            {g.itens.map((q) => (
              <p key={q.id} className="small" style={{ margin: "8px 0 0", paddingLeft: 10, borderLeft: "3px solid var(--brand-100)" }}>
                <strong>{q.exame}:</strong> {q.trecho}{q.trecho.length >= 280 ? "…" : ""}
              </p>
            ))}
          </details>
        ))}
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>📚 Matéria por matéria</h3>
        {d.disciplinas.map((x) => (
          <div key={x.id} style={{ borderTop: "1px solid var(--line)" }}>
            <button type="button" onClick={() => setAberta(aberta === x.id ? null : x.id)}
              style={{ width: "100%", display: "flex", justifyContent: "space-between", gap: 8, padding: "10px 0", background: "none", border: 0, cursor: "pointer", font: "inherit", color: "inherit", textAlign: "left" }}>
              <span><strong>{x.nome}</strong> <span className="tiny muted">· {x.questoes_prova} questões</span></span>
              <span className="small muted">mais provável: {x.temas[0]?.tema} {aberta === x.id ? "▲" : "▼"}</span>
            </button>
            {aberta === x.id && (
              <div style={{ paddingBottom: 10 }}>
                {x.temas.map((t) => (
                  <div key={t.tema} className="row" style={{ marginBottom: 8, flexWrap: "nowrap", alignItems: "center" }}>
                    <div style={{ width: "44%", minWidth: 0 }}>
                      <div className="small" style={{ fontWeight: 600 }}>{t.tema}</div>
                      <Tend t={t} />
                    </div>
                    <div className="bar" style={{ flex: 1 }}><i style={{ width: `${t.chance}%`, background: corChance(t.chance) }} /></div>
                    <span className="small" style={{ minWidth: 92, textAlign: "right" }}>
                      <strong style={{ color: corChance(t.chance) }}>{t.chance}%</strong> · {t.questoes_esperadas.toFixed(1).replace(".", ",")} q.
                    </span>
                    <Link href={treinar({ slug: x.slug, topicos: t.topicos })} className="btn ghost sm">Treinar</Link>
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>⚖️ 2ª fase: as peças que a FGV mais pede</h3>
        <p className="small muted" style={{ marginTop: 0 }}>Peça marcada com ★ foi a cobrada no {d.base.ultimo_exame_2fase}. A FGV raramente repete a mesma peça em seguida, mas volta a ela.</p>
        <div className="grid g2 g-stack-m">
          {seg.map((a) => (
            <div key={a.area} className="card" style={{ marginTop: 0, borderColor: a.area_id === area2f ? "var(--brand)" : undefined }}>
              <strong>{a.area}</strong>{a.area_id === area2f && <span className="pill" style={{ marginLeft: 6 }}>sua área</span>}
              {a.pecas.map((p) => (
                <div key={p.peca} className="row" style={{ marginTop: 6, flexWrap: "nowrap" }}>
                  <span className="small" style={{ width: "55%" }}>{p.peca}{p.ultima ? " ★" : ""}</span>
                  <div className="bar" style={{ flex: 1 }}><i style={{ width: `${Math.min(100, p.participacao * 2.5)}%` }} /></div>
                  <span className="tiny muted" style={{ minWidth: 60, textAlign: "right" }}>{p.ocorrencias}× · {p.participacao}%</span>
                </div>
              ))}
              {a.area_id && <Link href="/segunda-fase" className="btn sm" style={{ marginTop: 10 }}>Treinar peças</Link>}
            </div>
          ))}
        </div>
      </div>

      {d.artigos_mais_cobrados.length > 0 && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>📖 Artigos que mais aparecem nas provas cadastradas</h3>
          <div className="list">
            {d.artigos_mais_cobrados.map((a) => (
              <div key={a.artigo} className="li"><div className="grow small">{a.artigo}</div><span className="pill">{a.vezes}×</span></div>
            ))}
          </div>
        </div>
      )}

      <div className="card">
        <h3 style={{ marginTop: 0 }}>✅ Estratégia de quem passa</h3>
        <div className="stack">
          {ESTRATEGIA.map(([t, txt]) => (
            <div key={t}><strong>{t}.</strong> <span className="small" style={{ lineHeight: 1.6 }}>{txt}</span></div>
          ))}
        </div>
      </div>

      <p className="tiny muted">Fontes: {d.base.fonte_1fase}. {d.base.fonte_2fase}.</p>
    </div>
  );
}
