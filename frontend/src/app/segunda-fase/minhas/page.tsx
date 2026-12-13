"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiGet } from "@/lib/tego-api";
import { STATUS_2F, nota2 } from "@/lib/oab";
import { fmtData } from "@/lib/historico-types";

type Item = { id: string; status: string; titulo: string; tipo: string; area: string; valor: number; nota: number | null; no_simulado: boolean; data: string };

export default function Minhas() {
  const [itens, setItens] = useState<Item[] | null>(null);
  const [erro, setErro] = useState("");
  useEffect(() => {
    apiGet<{ respostas: Item[] }>("/api/oab/segunda-fase/respostas/minhas").then((r) => setItens(r.respostas)).catch((e) => setErro(e?.message || "Erro"));
  }, []);
  return (
    <div style={{ maxWidth: 860, margin: "0 auto" }}>
      <Link href="/segunda-fase" className="small" style={{ color: "var(--brand)" }}>← 2ª fase</Link>
      <h1 style={{ fontSize: "1.35rem" }}>Minhas respostas da 2ª fase</h1>
      {erro && <p style={{ color: "var(--bad)" }}>{erro}</p>}
      {!itens ? <div className="loading">Carregando…</div> : itens.length === 0 ? <div className="card empty">Você ainda não escreveu nenhuma peça ou discursiva.</div> : (
        <div className="list">
          {itens.map((i) => (
            <Link key={i.id} href={`/segunda-fase/resposta/${i.id}`} className="li" style={{ color: "inherit", textDecoration: "none" }}>
              <div className="grow">
                <div className="t" style={{ whiteSpace: "normal" }}>{i.tipo === "peca" ? "⚖️" : "✏️"} {i.titulo}</div>
                <div className="tiny muted">{i.area} · {fmtData(i.data)}{i.no_simulado ? " · simulado" : ""}</div>
              </div>
              <span className={`pill ${STATUS_2F[i.status]?.cor ?? "gray"}`}>{i.nota !== null ? `${nota2(i.nota)} / ${nota2(i.valor)}` : STATUS_2F[i.status]?.rotulo}</span>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
