"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiGet } from "@/lib/tego-api";
import { nota2 } from "@/lib/oab";
import { fmtData } from "@/lib/historico-types";

type Item = { id: string; status: string; aluno: string; titulo: string; tipo: string; area: string; valor: number;
  nota_ia: number | null; nota_final: number | null; enviada_em: string | null };

const ABAS = [
  { id: "corrigida_ia", rotulo: "Para revisar" },
  { id: "erro_correcao", rotulo: "IA não corrigiu" },
  { id: "enviada", rotulo: "Corrigindo" },
  { id: "revisada", rotulo: "Já revisadas" },
];

export default function Correcoes() {
  const [aba, setAba] = useState("corrigida_ia");
  const [itens, setItens] = useState<Item[] | null>(null);
  const [erro, setErro] = useState("");

  useEffect(() => {
    setItens(null); setErro("");
    apiGet<{ respostas: Item[] }>(`/api/oab/segunda-fase/revisao?status=${aba}`).then((r) => setItens(r.respostas))
      .catch((e) => setErro(e?.message || "Erro ao carregar."));
  }, [aba]);

  return (
    <div style={{ maxWidth: 900, margin: "0 auto" }}>
      <h1 style={{ fontSize: "1.35rem", margin: "0 0 4px" }}>Correções da 2ª fase</h1>
      <p className="small muted" style={{ marginTop: 0 }}>
        Peças e discursivas dos alunos das suas turmas. A IA corrige pelo espelho; você confere, ajusta a nota e comenta.
      </p>
      <div className="row" style={{ marginBottom: 12 }}>
        {ABAS.map((a) => <button key={a.id} className={`btn sm ${aba === a.id ? "primary" : ""}`} onClick={() => setAba(a.id)}>{a.rotulo}</button>)}
      </div>
      {erro && <div className="card" style={{ color: "var(--bad)" }}>{erro}</div>}
      {!itens && !erro ? <div className="loading">Carregando…</div> : itens && itens.length === 0 ? (
        <div className="card empty">Nada aqui por enquanto.</div>
      ) : (
        <div className="list">
          {(itens ?? []).map((i) => (
            <Link key={i.id} href={`/segunda-fase/resposta/${i.id}`} className="li" style={{ color: "inherit", textDecoration: "none" }}>
              <div className="grow">
                <div className="t" style={{ whiteSpace: "normal" }}>{i.aluno} — {i.titulo}</div>
                <div className="tiny muted">{i.tipo === "peca" ? "Peça" : "Discursiva"} · {i.area} · enviada {fmtData(i.enviada_em)}</div>
              </div>
              <span className="pill accent">IA {nota2(i.nota_ia)}</span>
              {i.nota_final !== null && <span className="pill ok">Final {nota2(i.nota_final)}</span>}
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
