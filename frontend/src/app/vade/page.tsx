"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiGet } from "@/lib/tego-api";
import { AreaResumo, corVade } from "@/lib/vade";

type Resp = { atualizado: string; aviso: string; fonte_aprovacao: string; areas: AreaResumo[] };

export default function VadePage() {
  const [d, setD] = useState<Resp | null>(null);
  const [erro, setErro] = useState("");
  useEffect(() => { apiGet<Resp>("/api/oab/vade/areas").then(setD).catch((e) => setErro(e?.message || "Erro ao carregar.")); }, []);
  if (!d) return <div className="loading">{erro || "Abrindo o Mapa do Vade…"}</div>;

  return (
    <div style={{ maxWidth: 960, margin: "0 auto" }}>
      <h1 style={{ fontSize: "1.4rem", margin: "0 0 4px" }}>📘 Mapa do Vade</h1>
      <p className="small muted" style={{ marginTop: 0, lineHeight: 1.6 }}>
        Na 2ª fase você pode consultar legislação, súmulas, OJs e precedentes normativos sem anotação.
        Aqui está, peça por peça, onde fica cada parte na lei: cabimento, competência, prazo, requisitos e pedidos.
        Depois, treine achar esses artigos no seu Vade contra o relógio.
      </p>

      <h2 style={{ fontSize: "1.05rem", margin: "18px 0 6px" }}>Qual área dá para montar mais pelo Vade?</h2>
      <div className="grid g2 g-stack-m">
        {d.areas.map((a) => (
          <Link key={a.slug} href={`/vade/${a.slug}`} className="card" style={{ marginTop: 0, display: "block", color: "inherit", textDecoration: "none" }}>
            <div className="row" style={{ justifyContent: "space-between", gap: 8, alignItems: "flex-start" }}>
              <strong>{a.nome}</strong>
              <span className={`pill ${corVade(a.vade)}`}>Vade: {a.vade}</span>
            </div>
            <p className="small" style={{ lineHeight: 1.55, margin: "6px 0" }}>{a.resumo}</p>
            <div className="small muted">Peças que mais caem: {a.pecas_dominantes}</div>
            <div className="small muted">Aprovação histórica na 2ª fase: <strong>{a.aprovacao_historica}</strong></div>
            <div className="small" style={{ marginTop: 6, color: "var(--brand)", fontWeight: 600 }}>
              {a.pecas} peças · {a.itens} pontos para achar na lei →
            </div>
          </Link>
        ))}
      </div>
      <p className="small muted" style={{ marginTop: 12, lineHeight: 1.6 }}>
        Aprovação: {d.fonte_aprovacao}. São dados antigos e servem como referência, não como garantia.
        Nenhuma área se faz só com o Vade: identificar a peça e argumentar continuam dependendo de estudo. {d.aviso}
      </p>
    </div>
  );
}
