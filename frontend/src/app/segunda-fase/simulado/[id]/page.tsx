"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { apiGet, apiPost } from "@/lib/tego-api";
import { STATUS_2F, Simulado2F, fmtRelogio, nota2, restante } from "@/lib/oab";

export default function Simulado2FPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [s, setS] = useState<Simulado2F | null>(null);
  const [desloc, setDesloc] = useState(0);
  const [erro, setErro] = useState("");
  const [, setTick] = useState(0);

  const carregar = useCallback(async () => {
    try {
      const x = await apiGet<Simulado2F>(`/api/oab/segunda-fase/simulados/${id}`);
      setS(x); setDesloc(new Date(x.agora).getTime() - Date.now());
    } catch (e) { setErro(e instanceof Error ? e.message : "Erro ao carregar."); }
  }, [id]);
  useEffect(() => { carregar(); }, [carregar]);

  useEffect(() => {
    if (!s) return;
    if (s.status === "em_andamento") {
      const t = setInterval(() => setTick((v) => v + 1), 1000);
      return () => clearInterval(t);
    }
    if (s.status === "entregue") {
      const t = setInterval(carregar, 4000);
      return () => clearInterval(t);
    }
  }, [s?.status, carregar]); // eslint-disable-line react-hooks/exhaustive-deps

  const falta = s?.status === "em_andamento" ? restante(s.prazo, desloc) : 0;
  useEffect(() => { if (s?.status === "em_andamento" && falta === 0) { const t = setTimeout(carregar, 35000); return () => clearTimeout(t); } },
    [falta === 0, s?.status, carregar]); // eslint-disable-line react-hooks/exhaustive-deps

  async function entregar() {
    if (!confirm("Entregar a prova? As 5 respostas vão para correção e não poderão mais ser alteradas.")) return;
    try { setS(await apiPost<Simulado2F>(`/api/oab/segunda-fase/simulados/${id}/entregar`, {})); }
    catch (e) { setErro(e instanceof Error ? e.message : "Erro ao entregar."); }
  }
  async function abandonar() {
    if (!confirm("Desistir do simulado? As respostas dele serão apagadas.")) return;
    await apiPost(`/api/oab/segunda-fase/simulados/${id}/abandonar`, {});
    router.push("/segunda-fase");
  }

  if (!s) return <div className="loading">{erro || "Carregando…"}</div>;
  const soma = s.partes.reduce((t, p) => t + (p.nota ?? 0), 0);

  return (
    <div style={{ maxWidth: 820, margin: "0 auto" }}>
      <Link href="/segunda-fase" className="small" style={{ color: "var(--brand)" }}>← 2ª fase</Link>
      <div className="card" style={{ marginTop: 8 }}>
        <div className="row between">
          <div>
            <h2 style={{ margin: 0, fontSize: "1.2rem" }}>Simulado da 2ª fase · {s.area}</h2>
            <div className="small muted">1 peça (5,0) + 4 questões (1,25 cada) · aprovação com {nota2(s.nota_minima)}</div>
          </div>
          {s.status === "em_andamento" && (
            <strong style={{ fontSize: "1.3rem", color: falta < 30 * 60000 ? "var(--bad)" : "var(--ink)", fontVariantNumeric: "tabular-nums" }}>⏱ {fmtRelogio(falta)}</strong>
          )}
        </div>
        {s.status === "corrigido" && (
          <div style={{ marginTop: 12, textAlign: "center" }}>
            <div style={{ fontSize: "2.2rem", fontWeight: 800, color: s.aprovado ? "var(--ok)" : "var(--bad)" }}>{nota2(s.nota_final)}</div>
            <span className={`pill ${s.aprovado ? "ok" : "bad"}`}>{s.aprovado ? "Você passaria na 2ª fase" : "Abaixo de 6,0"}</span>
            <p className="tiny muted">A nota muda se o mentor revisar alguma parte.</p>
          </div>
        )}
        {s.status === "entregue" && <p className="small" style={{ marginTop: 10 }}>⏳ Prova entregue. A IA está corrigindo cada parte; a nota aparece aqui. Parcial: {nota2(soma)}.</p>}
      </div>

      <div className="list">
        {s.partes.map((p) => (
          <Link key={p.resposta_id} href={`/segunda-fase/resposta/${p.resposta_id}`} className="li" style={{ color: "inherit", textDecoration: "none" }}>
            <span className="pill">{p.ordem === 0 ? "Peça" : `Questão ${p.ordem}`}</span>
            <div className="grow">
              <div className="t" style={{ whiteSpace: "normal" }}>{p.titulo}</div>
              <div className="tiny muted">vale {nota2(p.valor)} · {p.caracteres ? `${p.caracteres} caracteres escritos` : "em branco"}</div>
            </div>
            {s.status === "em_andamento"
              ? <span className="btn sm">{p.caracteres ? "Continuar" : "Escrever"}</span>
              : <span className={`pill ${STATUS_2F[p.status]?.cor ?? "gray"}`}>{p.nota !== null ? nota2(p.nota) : STATUS_2F[p.status]?.rotulo}</span>}
          </Link>
        ))}
      </div>

      {s.status === "em_andamento" && (
        <div className="row" style={{ marginTop: 14 }}>
          <button className="btn primary" onClick={entregar}>Entregar prova</button>
          <button className="btn ghost" onClick={abandonar}>Desistir</button>
          <span className="tiny muted">Quando o tempo acabar, a prova é entregue sozinha com o que estiver salvo.</span>
        </div>
      )}
      {erro && <p className="small" style={{ color: "var(--bad)" }}>{erro}</p>}
    </div>
  );
}
