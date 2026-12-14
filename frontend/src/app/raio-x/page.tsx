"use client";
import React, { useEffect, useState } from "react";
import { apiGet } from "@/lib/tego-api";
import Link from "next/link";

interface Topico { topico: string; total: number; corretas: number; taxa: number; }
interface Disciplina {
  id: number; slug: string; nome: string;
  total: number; corretas: number; taxa: number; topicos: Topico[];
}
interface Semana { semana: string; total: number; corretas: number; taxa: number; }
interface RaioX {
  total_questoes: number; corretas: number; taxa_global: number; minutos_estudo: number;
  por_disciplina: Disciplina[];
  pontos_fortes: Disciplina[]; pontos_fracos: Disciplina[];
  evolucao: Semana[];
}

function Bar({ taxa }: { taxa: number }) {
  const cor = taxa >= 70 ? "#16a34a" : taxa >= 50 ? "#ca8a04" : "#dc2626";
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
      <div style={{ flex: 1, background: "var(--border,#e5e7eb)", borderRadius: 4, height: 8 }}>
        <div style={{ width: `${taxa}%`, background: cor, height: 8, borderRadius: 4, transition: "width .5s" }} />
      </div>
      <span style={{ minWidth: 38, textAlign: "right", fontSize: ".8rem", fontWeight: 700, color: cor }}>
        {taxa}%
      </span>
    </div>
  );
}

export default function RaioXPage() {
  const [dados, setDados] = useState<RaioX | null>(null);
  const [err, setErr] = useState("");
  const [abaDisc, setAbaDisc] = useState<number | null>(null);

  useEffect(() => {
    apiGet<RaioX>("/api/oab/raio-x")
      .then(setDados)
      .catch((e) => setErr(e.message || "Erro ao carregar"));
  }, []);

  if (err) return <div style={{ padding: "2rem", color: "#dc2626" }}>Erro: {err}</div>;
  if (!dados) return <div style={{ padding: "2rem", color: "var(--muted)" }}>Carregando…</div>;

  const horas = Math.floor(dados.minutos_estudo / 60);
  const mins = dados.minutos_estudo % 60;

  return (
    <div style={{ maxWidth: 820, margin: "0 auto", padding: "1.5rem 1rem" }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: "1.5rem", flexWrap: "wrap", gap: 8 }}>
        <h1 style={{ fontSize: "1.3rem", fontWeight: 800, margin: 0 }}>⚡ Raio-X de Desempenho</h1>
        <Link href="/flashcards" style={{ background: "#1e3a8a", color: "#fff", borderRadius: 8, padding: "6px 14px", fontWeight: 700, fontSize: ".82rem", textDecoration: "none" }}>
          🃏 Flashcards
        </Link>
      </div>

      {/* KPIs */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(140px,1fr))", gap: 12, marginBottom: "1.5rem" }}>
        {[
          { label: "Questões respondidas", valor: dados.total_questoes },
          { label: "Taxa global", valor: `${dados.taxa_global}%` },
          { label: "Acertos", valor: dados.corretas },
          { label: "Horas de estudo", valor: horas > 0 ? `${horas}h${mins > 0 ? ` ${mins}min` : ""}` : `${dados.minutos_estudo}min` },
        ].map((k) => (
          <div key={k.label} style={{ background: "var(--card,#f8fafc)", border: "1px solid var(--border,#e5e7eb)", borderRadius: 10, padding: "14px 16px" }}>
            <div style={{ fontSize: ".7rem", color: "var(--muted,#888)", fontWeight: 600, textTransform: "uppercase", letterSpacing: ".4px" }}>{k.label}</div>
            <div style={{ fontSize: "1.5rem", fontWeight: 800, marginTop: 4 }}>{k.valor || 0}</div>
          </div>
        ))}
      </div>

      {/* Pontos fortes e fracos */}
      {(dados.pontos_fortes.length > 0 || dados.pontos_fracos.length > 0) && (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginBottom: "1.5rem" }}>
          <div style={{ background: "#f0fdf4", border: "1px solid #bbf7d0", borderRadius: 10, padding: "12px 14px" }}>
            <div style={{ fontWeight: 700, fontSize: ".82rem", color: "#15803d", marginBottom: 8 }}>💪 Pontos Fortes</div>
            {dados.pontos_fortes.map((d) => (
              <div key={d.id} style={{ fontSize: ".8rem", marginBottom: 4 }}>
                <span style={{ fontWeight: 600 }}>{d.taxa}%</span> — {d.nome.split("(")[0].trim()}
              </div>
            ))}
          </div>
          <div style={{ background: "#fef2f2", border: "1px solid #fecaca", borderRadius: 10, padding: "12px 14px" }}>
            <div style={{ fontWeight: 700, fontSize: ".82rem", color: "#dc2626", marginBottom: 8 }}>⚠️ Pontos a Melhorar</div>
            {dados.pontos_fracos.map((d) => (
              <div key={d.id} style={{ fontSize: ".8rem", marginBottom: 4 }}>
                <span style={{ fontWeight: 600 }}>{d.taxa}%</span> — {d.nome.split("(")[0].trim()}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Evolução semanal */}
      {dados.evolucao.length > 0 && (
        <div style={{ background: "var(--card,#f8fafc)", border: "1px solid var(--border,#e5e7eb)", borderRadius: 10, padding: "14px 16px", marginBottom: "1.5rem" }}>
          <div style={{ fontWeight: 700, fontSize: ".9rem", marginBottom: 12 }}>📈 Evolução semanal</div>
          <div style={{ display: "flex", alignItems: "flex-end", gap: 6, height: 80 }}>
            {dados.evolucao.map((s) => {
              const h = Math.max(4, Math.round(s.taxa * 0.8));
              const cor = s.taxa >= 70 ? "#16a34a" : s.taxa >= 50 ? "#ca8a04" : "#dc2626";
              return (
                <div key={s.semana} style={{ flex: 1, display: "flex", flexDirection: "column", alignItems: "center", gap: 2 }}>
                  <div style={{ fontSize: ".6rem", color: "var(--muted)" }}>{s.taxa}%</div>
                  <div style={{ width: "100%", background: cor, borderRadius: "3px 3px 0 0", height: h }} title={`${s.semana}: ${s.corretas}/${s.total}`} />
                  <div style={{ fontSize: ".6rem", color: "var(--muted)" }}>{s.semana}</div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Por disciplina */}
      <div style={{ background: "var(--card,#f8fafc)", border: "1px solid var(--border,#e5e7eb)", borderRadius: 10, padding: "14px 16px" }}>
        <div style={{ fontWeight: 700, fontSize: ".9rem", marginBottom: 12 }}>📚 Desempenho por Matéria</div>
        {dados.total_questoes === 0 ? (
          <p style={{ color: "var(--muted)", fontSize: ".85rem" }}>Você ainda não respondeu nenhuma questão. Comece pelo <Link href="/primeira-fase" style={{ color: "#1e3a8a", fontWeight: 700 }}>treino por matéria</Link>!</p>
        ) : (
          dados.por_disciplina.map((d) => (
            <div key={d.id} style={{ marginBottom: 10 }}>
              <div
                style={{ display: "flex", justifyContent: "space-between", alignItems: "center", cursor: d.topicos.length > 0 ? "pointer" : "default", marginBottom: 4 }}
                onClick={() => setAbaDisc(abaDisc === d.id ? null : d.id)}
              >
                <span style={{ fontSize: ".83rem", fontWeight: 600 }}>
                  {d.topicos.length > 0 && <span style={{ marginRight: 4, opacity: .6 }}>{abaDisc === d.id ? "▾" : "▸"}</span>}
                  {d.nome.split("(")[0].trim()}
                </span>
                <span style={{ fontSize: ".73rem", color: "var(--muted)" }}>{d.corretas}/{d.total}</span>
              </div>
              <Bar taxa={d.taxa} />
              {d.total >= 3 && (
                <Link href={`/flashcards?disciplina=${d.slug}`} style={{ fontSize: ".7rem", color: "#1e3a8a", textDecoration: "none" }}>
                  🃏 flashcards desta matéria
                </Link>
              )}
              {abaDisc === d.id && d.topicos.length > 0 && (
                <div style={{ marginTop: 8, paddingLeft: 8, borderLeft: "2px solid var(--border,#e5e7eb)" }}>
                  {d.topicos.map((t) => (
                    <div key={t.topico} style={{ marginBottom: 6 }}>
                      <div style={{ fontSize: ".75rem", color: "var(--muted)", marginBottom: 2 }}>{t.topico}</div>
                      <Bar taxa={t.taxa} />
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}
