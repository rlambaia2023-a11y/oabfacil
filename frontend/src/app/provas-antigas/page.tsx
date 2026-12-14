"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { apiGet } from "@/lib/tego-api";

interface Prova {
  exame: string;
  numero: number;
  ano: number;
  aplicada_em: string | null;
  questoes_importadas: number;
  total_questoes: number;
  observacoes: string | null;
}

interface Topico {
  disciplina_id: number;
  disciplina: string;
  topico: string;
  total_aparicoes: number;
  ultimo_exame: string;
}

const slugExame = (exame: string) => exame.toLowerCase().replace(/\s+/g, "-");

const dataBR = (iso: string | null) =>
  iso ? new Date(`${iso.slice(0, 10)}T12:00:00`).toLocaleDateString("pt-BR") : "";

export default function ProvasAntigasPage() {
  const [provas, setProvas] = useState<Prova[]>([]);
  const [topicos, setTopicos] = useState<Topico[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState("");
  const [aba, setAba] = useState<"provas" | "topicos">("provas");

  useEffect(() => {
    Promise.all([
      apiGet<{ provas: Prova[] }>("/api/oab/provas-antigas"),
      apiGet<{ topicos: Topico[] }>("/api/oab/provas-antigas/estatisticas/topicos?limite=40"),
    ])
      .then(([p, t]) => { setProvas(p.provas || []); setTopicos(t.topicos || []); })
      .catch((e) => setErro(e instanceof Error ? e.message : "Não foi possível carregar as provas."))
      .finally(() => setCarregando(false));
  }, []);

  if (carregando) return <div className="loading">Carregando provas anteriores…</div>;

  const totalQuestoes = provas.reduce((s, p) => s + p.questoes_importadas, 0);
  const tab = (id: "provas" | "topicos", rotulo: string) => (
    <button type="button" onClick={() => setAba(id)}
      style={{ background: "none", border: 0, borderBottom: `2px solid ${aba === id ? "var(--brand)" : "transparent"}`,
               padding: "8px 4px", marginRight: 16, fontWeight: 700, cursor: "pointer",
               color: aba === id ? "var(--brand)" : "var(--ink-2)", font: "inherit" }}>
      {rotulo}
    </button>
  );

  return (
    <div className="stack">
      <div className="pagehead">
        <div>
          <h1>Provas anteriores da OAB</h1>
          <p className="muted">
            Questões oficiais da 1ª fase, copiadas dos cadernos e gabaritos publicados pela FGV e pela OAB
            {provas.length > 0 && <> — {provas.length} exames, {totalQuestoes.toLocaleString("pt-BR")} questões</>}.
          </p>
        </div>
      </div>

      {erro && <div className="card" style={{ color: "var(--bad)" }}>{erro}</div>}

      <div>{tab("provas", "Exames")}{tab("topicos", "Tópicos que mais caem")}</div>

      {aba === "provas" && (
        provas.length === 0 ? (
          <div className="card empty">Nenhuma prova importada ainda.</div>
        ) : (
          <div className="stack">
            {provas.map((p) => <ProvaCard key={p.exame} prova={p} />)}
            <p className="tiny muted">
              Enunciados, alternativas e gabaritos são os oficiais da FGV (caderno Tipo 1, ou outro tipo quando o Tipo 1
              não está mais publicado). Questões anuladas ficam fora.
              Disciplina, tópico, comentário e macetes são gerados pela IA para apoiar o estudo.
            </p>
          </div>
        )
      )}

      {aba === "topicos" && <TopicosFrequencia topicos={topicos} />}
    </div>
  );
}

function ProvaCard({ prova }: { prova: Prova }) {
  const preliminar = prova.observacoes?.includes("gabarito preliminar");
  return (
    <div className="card row between" style={{ flexWrap: "wrap", gap: 12 }}>
      <div style={{ minWidth: 200 }}>
        <div style={{ fontWeight: 700 }}>{prova.exame} de Ordem Unificado</div>
        <div className="small muted">
          {prova.aplicada_em ? `Aplicado em ${dataBR(prova.aplicada_em)}` : prova.ano}
          {" · "}{prova.questoes_importadas} questões
          {preliminar && <span title="A FGV publicou só o gabarito preliminar deste exame"> · gabarito preliminar</span>}
        </div>
      </div>
      {prova.questoes_importadas > 0 ? (
        <Link href={`/provas-antigas/${slugExame(prova.exame)}`} className="btn primary">Resolver →</Link>
      ) : (
        <span className="pill gray">Em breve</span>
      )}
    </div>
  );
}

function TopicosFrequencia({ topicos }: { topicos: Topico[] }) {
  const [discFiltro, setDiscFiltro] = useState<string>("todos");
  const disciplinas = Array.from(new Set(topicos.map((t) => t.disciplina))).sort();
  const filtrados = discFiltro === "todos" ? topicos : topicos.filter((t) => t.disciplina === discFiltro);
  const max = Math.max(...filtrados.map((t) => t.total_aparicoes), 1);

  return (
    <div className="stack">
      <select value={discFiltro} onChange={(e) => setDiscFiltro(e.target.value)} style={{ maxWidth: 320 }}>
        <option value="todos">Todas as disciplinas</option>
        {disciplinas.map((d) => <option key={d} value={d}>{d}</option>)}
      </select>
      {filtrados.length === 0 ? (
        <div className="card empty">Nenhum dado ainda.</div>
      ) : (
        filtrados.map((t, i) => (
          <div key={i} className="card">
            <div className="row between" style={{ marginBottom: 6 }}>
              <span>
                <strong>{t.topico}</strong> <span className="pill gray">{t.disciplina}</span>
              </span>
              <strong style={{ color: "var(--brand)" }}>{t.total_aparicoes}×</strong>
            </div>
            <div style={{ height: 6, background: "var(--line)", borderRadius: 3, overflow: "hidden" }}>
              <div style={{ width: `${Math.round((t.total_aparicoes / max) * 100)}%`, height: "100%", background: "var(--brand)" }} />
            </div>
            {t.ultimo_exame && <div className="tiny muted" style={{ marginTop: 4 }}>Último: {t.ultimo_exame}</div>}
          </div>
        ))
      )}
    </div>
  );
}
