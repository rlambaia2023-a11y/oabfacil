"use client";
import React, { useEffect, useState } from "react";
import Link from "next/link";

interface Prova {
  exame: string;
  numero: number;
  ano: number;
  semestre: number;
  aplicada_em: string | null;
  questoes_importadas: number;
  total_questoes: number;
  taxa_aprovacao: number | null;
  importada: boolean;
}

interface Topico {
  disciplina_id: number;
  disciplina: string;
  topico: string;
  total_aparicoes: number;
  ultimo_exame: string;
}

export default function ProvasAntigasPage() {
  const [provas, setProvas] = useState<Prova[]>([]);
  const [topicos, setTopicos] = useState<Topico[]>([]);
  const [loading, setLoading] = useState(true);
  const [aba, setAba] = useState<"provas" | "topicos">("provas");

  useEffect(() => {
    Promise.all([
      fetch("/api/oab/provas-antigas").then((r) => r.json()),
      fetch("/api/oab/provas-antigas/estatisticas/topicos?limite=30").then((r) => r.json()),
    ]).then(([p, t]) => {
      setProvas(p.provas || []);
      setTopicos(t.topicos || []);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  if (loading) return (
    <div style={{ padding: "2rem", color: "var(--muted)" }}>Carregando provas antigas…</div>
  );

  return (
    <div style={{ maxWidth: 800, margin: "0 auto", padding: "1.5rem 1rem" }}>
      <h1 style={{ fontSize: "1.4rem", fontWeight: 700, marginBottom: 4 }}>📚 Provas Antigas OAB</h1>
      <p style={{ color: "var(--muted)", marginBottom: "1.5rem", fontSize: "0.9rem" }}>
        Questões das provas já aplicadas pela FGV — com macetes e dicas para nunca mais errar.
      </p>

      {/* Abas */}
      <div style={{ display: "flex", gap: 8, marginBottom: "1.5rem" }}>
        {(["provas", "topicos"] as const).map((a) => (
          <button
            key={a}
            onClick={() => setAba(a)}
            style={{
              padding: "0.5rem 1.2rem",
              borderRadius: 8,
              border: "1px solid var(--border)",
              background: aba === a ? "var(--primary)" : "var(--card)",
              color: aba === a ? "#fff" : "var(--text)",
              cursor: "pointer",
              fontWeight: aba === a ? 600 : 400,
              fontSize: "0.85rem",
            }}
          >
            {a === "provas" ? "📋 Exames" : "📊 Tópicos que mais caem"}
          </button>
        ))}
      </div>

      {aba === "provas" && (
        <>
          {provas.length === 0 ? (
            <div style={{
              padding: "2rem",
              borderRadius: 12,
              background: "var(--card)",
              border: "1px dashed var(--border)",
              textAlign: "center",
              color: "var(--muted)",
            }}>
              <div style={{ fontSize: "2rem", marginBottom: 8 }}>📭</div>
              <p style={{ fontWeight: 600, marginBottom: 4 }}>Nenhuma prova importada ainda</p>
              <p style={{ fontSize: "0.85rem" }}>
                Use o painel de administração para importar as provas FGV.
              </p>
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              {provas.map((p) => (
                <ProvaCard key={p.exame} prova={p} />
              ))}
            </div>
          )}

          {/* Info box sobre o banco */}
          <div style={{
            marginTop: "2rem",
            padding: "1rem 1.2rem",
            borderRadius: 10,
            background: "var(--card)",
            border: "1px solid var(--border)",
            fontSize: "0.85rem",
            color: "var(--muted)",
            lineHeight: 1.6,
          }}>
            <strong style={{ color: "var(--text)" }}>💡 Sobre o banco de questões</strong>
            <p style={{ marginTop: 6 }}>
              Todas as questões das provas FGV são armazenadas internamente com gabarito comentado,
              fundamento legal e <strong>macetes de eliminação</strong> gerados por IA para ajudar você
              a eliminar as alternativas erradas rapidamente.
            </p>
          </div>
        </>
      )}

      {aba === "topicos" && (
        <TopicosFrequencia topicos={topicos} />
      )}
    </div>
  );
}

function ProvaCard({ prova }: { prova: Prova }) {
  const slug = prova.exame.toLowerCase().replace(/\s+/g, "-");
  const pct = prova.total_questoes > 0
    ? Math.round((prova.questoes_importadas / prova.total_questoes) * 100)
    : 0;

  return (
    <div style={{
      padding: "1rem 1.2rem",
      borderRadius: 12,
      background: "var(--card)",
      border: "1px solid var(--border)",
      display: "flex",
      alignItems: "center",
      gap: "1rem",
      flexWrap: "wrap",
    }}>
      <div style={{ flex: 1, minWidth: 200 }}>
        <div style={{ fontWeight: 700, fontSize: "1rem" }}>{prova.exame}</div>
        <div style={{ color: "var(--muted)", fontSize: "0.82rem", marginTop: 2 }}>
          {prova.ano} — {prova.semestre}º semestre
          {prova.aplicada_em && ` · ${new Date(prova.aplicada_em).toLocaleDateString("pt-BR")}`}
        </div>
      </div>

      <div style={{ display: "flex", gap: "1.5rem", alignItems: "center", flexShrink: 0 }}>
        {prova.taxa_aprovacao != null && (
          <div style={{ textAlign: "center" }}>
            <div style={{ fontWeight: 700, fontSize: "1.1rem", color: "var(--primary)" }}>
              {prova.taxa_aprovacao}%
            </div>
            <div style={{ fontSize: "0.72rem", color: "var(--muted)" }}>aprovação</div>
          </div>
        )}
        <div style={{ textAlign: "center" }}>
          <div style={{ fontWeight: 700, fontSize: "1.1rem" }}>
            {prova.questoes_importadas}/{prova.total_questoes}
          </div>
          <div style={{ fontSize: "0.72rem", color: "var(--muted)" }}>questões</div>
        </div>

        {prova.questoes_importadas > 0 ? (
          <Link
            href={`/provas-antigas/${slug}`}
            style={{
              padding: "0.5rem 1rem",
              borderRadius: 8,
              background: "var(--primary)",
              color: "#fff",
              textDecoration: "none",
              fontSize: "0.85rem",
              fontWeight: 600,
            }}
          >
            Ver questões →
          </Link>
        ) : (
          <span style={{
            padding: "0.5rem 1rem",
            borderRadius: 8,
            background: "var(--border)",
            color: "var(--muted)",
            fontSize: "0.85rem",
          }}>
            Em breve
          </span>
        )}
      </div>
    </div>
  );
}

function TopicosFrequencia({ topicos }: { topicos: Topico[] }) {
  const [discFiltro, setDiscFiltro] = useState<string>("todos");
  const disciplinas = Array.from(new Set(topicos.map((t) => t.disciplina))).sort();
  const filtrados = discFiltro === "todos"
    ? topicos
    : topicos.filter((t) => t.disciplina === discFiltro);
  const maxAparicoes = Math.max(...filtrados.map((t) => t.total_aparicoes), 1);

  return (
    <div>
      <div style={{ marginBottom: "1rem" }}>
        <select
          value={discFiltro}
          onChange={(e) => setDiscFiltro(e.target.value)}
          style={{
            padding: "0.5rem 1rem",
            borderRadius: 8,
            border: "1px solid var(--border)",
            background: "var(--card)",
            color: "var(--text)",
            fontSize: "0.85rem",
          }}
        >
          <option value="todos">Todas as disciplinas</option>
          {disciplinas.map((d) => <option key={d} value={d}>{d}</option>)}
        </select>
      </div>

      {filtrados.length === 0 ? (
        <div style={{ color: "var(--muted)", padding: "1rem" }}>
          Nenhum dado ainda. Importe as provas para ver os tópicos mais cobrados.
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          {filtrados.map((t, i) => {
            const pct = Math.round((t.total_aparicoes / maxAparicoes) * 100);
            const cor = t.total_aparicoes >= 3 ? "#ef4444"
              : t.total_aparicoes === 2 ? "#f97316"
              : "#22c55e";
            return (
              <div key={i} style={{
                padding: "0.75rem 1rem",
                borderRadius: 10,
                background: "var(--card)",
                border: "1px solid var(--border)",
              }}>
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
                  <div>
                    <span style={{ fontWeight: 600, fontSize: "0.9rem" }}>{t.topico}</span>
                    <span style={{
                      marginLeft: 8, fontSize: "0.75rem", color: "var(--muted)",
                      background: "var(--border)", borderRadius: 4, padding: "2px 6px",
                    }}>
                      {t.disciplina}
                    </span>
                  </div>
                  <span style={{ fontWeight: 700, color: cor, fontSize: "0.9rem" }}>
                    {t.total_aparicoes}×
                  </span>
                </div>
                <div style={{ height: 6, background: "var(--border)", borderRadius: 3, overflow: "hidden" }}>
                  <div style={{ width: `${pct}%`, height: "100%", background: cor, borderRadius: 3 }} />
                </div>
                {t.ultimo_exame && (
                  <div style={{ fontSize: "0.72rem", color: "var(--muted)", marginTop: 4 }}>
                    Último: {t.ultimo_exame}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
