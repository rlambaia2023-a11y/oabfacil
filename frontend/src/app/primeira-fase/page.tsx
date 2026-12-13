"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiGet } from "@/lib/tego-api";
import { Disciplina, corTaxa } from "@/lib/oab";

export default function PrimeiraFase() {
  const [ds, setDs] = useState<Disciplina[] | null>(null);
  const [erro, setErro] = useState("");

  useEffect(() => {
    apiGet<{ disciplinas: Disciplina[] }>("/api/oab/disciplinas").then((r) => setDs(r.disciplinas))
      .catch((e) => setErro(e?.message || "Erro ao carregar as matérias."));
  }, []);

  const total = (ds ?? []).reduce((s, d) => s + d.respondidas, 0);

  return (
    <div>
      <div className="pagehead">
        <div>
          <h1 style={{ margin: 0, fontSize: "1.4rem" }}>1ª fase — as 20 matérias</h1>
          <p className="small muted" style={{ margin: "2px 0 0" }}>
            80 questões, 5 horas, aprovação com 40 acertos. Em cada matéria: resumos, treino com correção na hora e simulado.
          </p>
        </div>
        <Link href="/simulado" className="btn primary">🏁 Simulado completo</Link>
      </div>

      {erro && <div className="card" style={{ color: "var(--bad)" }}>{erro}</div>}
      {!ds && !erro && <div className="loading">Carregando matérias…</div>}

      {ds && (
        <>
          <div className="tip" style={{ marginBottom: 14 }}>
            <span>💡</span>
            <span>
              As matérias estão na ordem da prova. O número ao lado é quantas questões ela costuma ter nas 80.
              {total === 0 ? " Comece por Ética: são 8 questões e é a matéria com o melhor retorno por hora de estudo." : ""}
            </span>
          </div>
          <div className="grid g2 g-stack-m">
            {ds.map((d) => (
              <Link key={d.id} href={`/primeira-fase/${d.slug}`} className="card"
                style={{ marginTop: 0, color: "inherit", textDecoration: "none", display: "block" }}>
                <div className="row between" style={{ flexWrap: "nowrap" }}>
                  <strong style={{ fontSize: ".95rem" }}>{d.nome}</strong>
                  <span className="pill" title="Questões na prova">{d.questoes_prova} q.</span>
                </div>
                <div className="row" style={{ marginTop: 10, flexWrap: "nowrap" }}>
                  <div className="bar" style={{ flex: 1 }}>
                    <i style={{ width: `${d.taxa ?? 0}%`, background: corTaxa(d.taxa) }} />
                  </div>
                  <span className="small" style={{ minWidth: 70, textAlign: "right", fontWeight: 700, color: corTaxa(d.taxa) }}>
                    {d.taxa !== null ? `${d.taxa}%` : "—"}
                  </span>
                </div>
                <div className="tiny muted" style={{ marginTop: 6 }}>
                  {d.respondidas ? `${d.acertos} de ${d.respondidas} certas` : "Ainda não estudada"} · {d.topicos} tópicos · {d.banco} questões no banco
                </div>
              </Link>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
