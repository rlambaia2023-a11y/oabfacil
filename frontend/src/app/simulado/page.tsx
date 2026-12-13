"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { apiGet, apiPost } from "@/lib/tego-api";
import { EstadoSimulado, corTaxa } from "@/lib/oab";
import { fmtData } from "@/lib/historico-types";

type Meu = { id: string; modo: string; disciplina: string | null; total_questoes: number; acertos: number; nota: number | null; aprovado: boolean | null; data: string };

export default function Simulados() {
  const router = useRouter();
  const [atual, setAtual] = useState<EstadoSimulado | null | undefined>(undefined);
  const [meus, setMeus] = useState<Meu[]>([]);
  const [erro, setErro] = useState("");
  const [criando, setCriando] = useState("");

  useEffect(() => {
    apiGet<{ simulado: EstadoSimulado | null }>("/api/oab/simulados/atual").then((r) => setAtual(r.simulado)).catch(() => setAtual(null));
    apiGet<{ simulados: Meu[] }>("/api/oab/simulados/meus").then((r) => setMeus(r.simulados)).catch(() => {});
  }, []);

  async function criar(modo: string, quantidade?: number) {
    setCriando(`${modo}${quantidade ?? ""}`); setErro("");
    try {
      const r = await apiPost<{ id: string }>("/api/oab/simulados", { modo, quantidade });
      router.push(`/simulado/${r.id}`);
    } catch (e) {
      setErro(e instanceof Error ? e.message : "Não foi possível criar o simulado.");
      setCriando("");
    }
  }

  return (
    <div style={{ maxWidth: 900, margin: "0 auto" }}>
      <div className="pagehead">
        <div>
          <h1 style={{ margin: 0, fontSize: "1.4rem" }}>Simulados da 1ª fase</h1>
          <p className="small muted" style={{ margin: "2px 0 0" }}>Cronômetro controlado pelo servidor: se o tempo acabar, a prova é entregue sozinha.</p>
        </div>
      </div>

      {erro && <div className="card" style={{ color: "var(--bad)", marginBottom: 12 }}>{erro}</div>}

      {atual && (
        <div className="card" style={{ background: "var(--brand-50)", borderColor: "var(--brand-100)", marginBottom: 14 }}>
          <div className="row between">
            <span><strong>Simulado aberto:</strong>{" "}
              {atual.modo === "completo" ? "completo" : atual.modo === "materia" ? atual.disciplina : "misto"} · {atual.total_questoes} questões</span>
            <Link className="btn primary sm" href={`/simulado/${atual.id}`}>Continuar</Link>
          </div>
        </div>
      )}

      <div className="grid g2 g-stack-m">
        <div className="card" style={{ marginTop: 0 }}>
          <h3 style={{ marginTop: 0 }}>🏁 Simulado completo</h3>
          <p className="small muted">80 questões das 20 matérias, na ordem e na quantidade da prova da FGV, em 5 horas. Aprovação com 40 acertos.</p>
          <button className="btn primary block" disabled={!!criando || !!atual} onClick={() => criar("completo")}>
            {criando === "completo" ? "Preparando…" : "Começar simulado completo"}
          </button>
        </div>
        <div className="card" style={{ marginTop: 0 }}>
          <h3 style={{ marginTop: 0 }}>🔀 Simulado misto</h3>
          <p className="small muted">Todas as matérias, proporcionais ao peso na prova, no mesmo ritmo (3 min 45 s por questão).</p>
          <div className="row">
            {[20, 40].map((n) => (
              <button key={n} className="btn" disabled={!!criando || !!atual} onClick={() => criar("personalizado", n)}>
                {criando === `personalizado${n}` ? "Preparando…" : `${n} questões`}
              </button>
            ))}
          </div>
          <p className="tiny muted" style={{ marginBottom: 0 }}>Simulado de uma matéria só? Abra a matéria em <Link href="/primeira-fase" style={{ color: "var(--brand)" }}>1ª fase</Link>.</p>
        </div>
      </div>

      <div className="card" style={{ marginTop: 14 }}>
        <h3 style={{ marginTop: 0 }}>Meus simulados</h3>
        {meus.length === 0 ? <p className="small muted" style={{ margin: 0 }}>Nenhum simulado concluído ainda.</p> : (
          <div className="list">
            {meus.map((m) => (
              <Link key={m.id} href={`/simulado/${m.id}`} className="li" style={{ color: "inherit", textDecoration: "none" }}>
                <div className="grow">
                  <div className="t">{m.modo === "completo" ? "Completo" : m.modo === "materia" ? m.disciplina : "Misto"} · {m.total_questoes} questões</div>
                  <div className="tiny muted">{fmtData(m.data)}</div>
                </div>
                <strong style={{ color: corTaxa(m.nota) }}>{m.acertos}/{m.total_questoes}</strong>
                <span className={`pill ${m.aprovado ? "ok" : "bad"}`}>{m.aprovado ? "Passaria" : "Abaixo"}</span>
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
