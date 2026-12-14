"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiGet } from "@/lib/tego-api";

type Cruzamento = {
  id: string; criado_em: string; status: "processando" | "pronto" | "erro";
  resumo: { provas: number; questoes: number; apostas: { tema: string; disciplina: string; chance: number }[] } | null;
  erro: string | null;
};

const dataHora = (iso: string) => new Date(iso).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });

/** Cruzamentos das provas anteriores salvos ("O que tem mais chance de cair"), cada um com a data em que foi feito. */
export function CruzamentosHistorico() {
  const [lista, setLista] = useState<Cruzamento[] | null>(null);
  const [erro, setErro] = useState("");

  useEffect(() => {
    apiGet<{ cruzamentos: Cruzamento[] }>("/api/oab/dicas/cruzamentos")
      .then((r) => setLista(r.cruzamentos))
      .catch((e) => setErro(e instanceof Error ? e.message : "Erro ao carregar os cruzamentos."));
  }, []);

  return (
    <div className="card" id="cruzamentos" style={{ marginBottom: 14 }}>
      <div className="row" style={{ justifyContent: "space-between", alignItems: "center" }}>
        <h3 style={{ margin: 0 }}>🎯 O que tem mais chance de cair — cruzamentos salvos</h3>
        <Link href="/dicas" className="btn sm">Fazer novo cruzamento</Link>
      </div>
      <p className="small muted" style={{ margin: "4px 0 8px" }}>
        Cada cruzamento das provas anteriores da OAB fica guardado com a data em que foi feito.
      </p>
      {erro && <p className="small" style={{ color: "var(--bad)" }}>{erro}</p>}
      {!lista && !erro && <p className="small muted">Carregando…</p>}
      {lista && lista.length === 0 && <p className="small muted">Nenhum cruzamento salvo ainda. Abra Dicas para passar para gerar o primeiro.</p>}
      {lista?.map((c) => (
        <details key={c.id} style={{ borderTop: "1px solid var(--line)", padding: "8px 0" }}>
          <summary style={{ cursor: "pointer" }}>
            <strong>{dataHora(c.criado_em)}</strong>
            {c.status === "pronto" && c.resumo && (
              <span className="small muted"> · {c.resumo.provas} provas, {c.resumo.questoes.toLocaleString("pt-BR")} questões · mais provável: {c.resumo.apostas[0]?.tema}</span>
            )}
            {c.status === "processando" && <span className="pill" style={{ marginLeft: 6 }}>em andamento</span>}
            {c.status === "erro" && <span className="pill gray" style={{ marginLeft: 6 }}>falhou</span>}
          </summary>
          {c.status === "pronto" && c.resumo && (
            <div style={{ paddingTop: 6 }}>
              <ol className="small" style={{ margin: "0 0 8px", paddingLeft: "1.3em" }}>
                {c.resumo.apostas.map((a, i) => (
                  <li key={i}>{a.tema} <span className="muted">({a.disciplina})</span> — <strong>{a.chance}%</strong></li>
                ))}
              </ol>
              <Link href={`/dicas?id=${c.id}`} className="btn ghost sm">Abrir este cruzamento completo</Link>
            </div>
          )}
          {c.status === "erro" && <p className="tiny muted">{c.erro}</p>}
        </details>
      ))}
    </div>
  );
}
