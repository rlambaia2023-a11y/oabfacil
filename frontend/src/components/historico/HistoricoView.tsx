"use client";

import React from "react";
import { Historico, fmtData, fmtTempo } from "@/lib/historico-types";

const META = 50;

function corTaxa(t: number | null) {
  if (t === null) return "var(--ink-3)";
  return t >= 70 ? "var(--ok)" : t >= META ? "var(--warn)" : "var(--bad)";
}

function Barra({ taxa }: { taxa: number | null }) {
  return (
    <div style={{ flex: 1, background: "var(--line)", borderRadius: 99, height: 8, position: "relative" }}>
      {taxa !== null && (
        <div style={{ width: `${Math.min(100, taxa)}%`, height: 8, borderRadius: 99, background: corTaxa(taxa) }} />
      )}
      {/* linha da nota mínima da prova */}
      <div title="Mínimo de 50%" style={{ position: "absolute", left: `${META}%`, top: -3, width: 2, height: 14, background: "var(--ink-2)", opacity: 0.35 }} />
    </div>
  );
}

function Kpi({ label, valor, sub, tipo }: { label: string; valor: React.ReactNode; sub?: string; tipo?: "ok" | "warn" | "accent" }) {
  return (
    <div className={`kpi-card kpi ${tipo ?? ""}`}>
      <div className="l">{label}</div>
      <div className="v">{valor}</div>
      {sub && <div style={{ fontSize: ".75rem", color: "var(--ink-3)" }}>{sub}</div>}
    </div>
  );
}

const ICONE_TIPO: Record<string, string> = {
  questao: "📝", resumo: "📚", segunda_fase: "⚖️", simulado_2fase: "🏛️", correcao_mentor: "✍️",
  aula: "🎥", sala_criada: "🎥", anotacao_mentor: "🗒️", simulado: "🏁", cruzamento: "🎯",
};
const ROTULO_TIPO: Record<string, string> = {
  questao: "Questão", resumo: "Resumo", segunda_fase: "2ª fase", simulado_2fase: "Simulado 2ª fase",
  correcao_mentor: "Correção", aula: "Mentoria", anotacao_mentor: "Anotação", simulado: "Simulado",
  cruzamento: "Cruzamento",
};

export function HistoricoView({ h, mostrarDocencia = true, onApagarSimulado }: {
  h: Historico; mostrarDocencia?: boolean;
  /** só master, professores e mentores recebem: mostra a lixeira em cada simulado */
  onApagarSimulado?: (id: string) => void;
}) {
  const k = h.kpis;
  const pj = h.projecao;
  const sf = h.segunda_fase;
  const vazio = k.questoes === 0 && h.timeline.length === 0;
  const areasOrdenadas = [...h.por_area].sort((a, b) => (a.taxa ?? 101) - (b.taxa ?? 101));
  const fracas = h.por_area.filter((a) => a.total >= 3 && a.taxa !== null && a.taxa < META);
  const nuncaEstudadas = h.por_area.filter((a) => a.total === 0);
  const maxSemana = Math.max(1, ...h.evolucao_semanal.map((s) => s.total));

  return (
    <div className="stack">
      {vazio && (
        <div className="card" style={{ background: "var(--brand-50)", borderColor: "var(--brand-100)" }}>
          Ainda não há atividade registrada. Cada questão respondida, simulado, resumo lido, peça ou
          discursiva enviada e entrada em sala de mentoria passa a aparecer aqui.
        </div>
      )}

      {/* KPIs */}
      <div className="grid g4">
        <Kpi label="Questões" valor={k.questoes} sub={`${k.acertos} acertos`} />
        <Kpi label="Acerto geral" valor={<span style={{ color: corTaxa(k.taxa) }}>{k.taxa !== null ? `${k.taxa}%` : "—"}</span>}
             sub="mínimo da prova: 50% (40 de 80)" tipo={k.taxa !== null && k.taxa >= META ? "ok" : "warn"} />
        <Kpi label="Tempo por questão" valor={fmtTempo(k.tempo_medio_segundos)} sub="média" tipo="accent" />
        <Kpi label="Sequência" valor={`${k.sequencia_dias} ${k.sequencia_dias === 1 ? "dia" : "dias"}`} sub={`${k.dias_ativos_30d} dias ativos em 30`} />
      </div>

      <div className="grid g4">
        <Kpi label="Peças (2ª fase)" valor={k.pecas} sub={sf.media_pecas !== null ? `média ${sf.media_pecas}/10` : "nenhuma corrigida"} tipo="accent" />
        <Kpi label="Discursivas" valor={k.discursivas} sub={sf.media_discursivas !== null ? `média ${sf.media_discursivas}/10` : "nenhuma corrigida"} />
        <Kpi label="Aulas de mentoria" valor={k.aulas_assistidas} tipo="ok" />
        <Kpi label="Prova" valor={h.preferencias.dias_ate_prova !== null ? `${h.preferencias.dias_ate_prova} dias` : "—"}
             sub={h.preferencias.data_prova ? fmtData(h.preferencias.data_prova + "T12:00:00", false) : "data não definida"} tipo="warn" />
      </div>

      {/* Projeção para a 1ª fase */}
      <div className="card">
        <h3 style={{ margin: "0 0 4px" }}>Projeção na 1ª fase</h3>
        <p style={{ margin: "0 0 12px", fontSize: ".8rem", color: "var(--ink-3)" }}>
          Sua taxa de acerto em cada matéria aplicada ao número de questões dela na prova (80 no total). Para passar, são 40 acertos.
        </p>
        <div className="row" style={{ flexWrap: "nowrap" }}>
          <strong style={{ width: 110, flexShrink: 0 }}>{pj.projecao_acertos} de 80</strong>
          <Barra taxa={Math.round((pj.projecao_acertos / 80) * 1000) / 10} />
          <span style={{ minWidth: 92, textAlign: "right", fontSize: ".85rem", fontWeight: 700, color: pj.atingiu_meta ? "var(--ok)" : "var(--bad)" }}>
            {pj.atingiu_meta ? "Passaria" : `faltam ${Math.max(0, Math.ceil(40 - pj.projecao_acertos))}`}
          </span>
        </div>
      </div>

      {/* 2ª fase */}
      {(sf.pecas + sf.discursivas > 0 || sf.simulados.length > 0) && (
        <div className="card">
          <h3 style={{ margin: "0 0 8px" }}>2ª fase {h.preferencias.area_2fase_nome ? `— ${h.preferencias.area_2fase_nome}` : ""}</h3>
          <p style={{ margin: "0 0 10px", fontSize: ".85rem", color: "var(--ink-2)" }}>
            {sf.pecas} peça(s) e {sf.discursivas} discursiva(s) corrigidas
            {sf.aguardando_mentor ? ` · ${sf.aguardando_mentor} aguardando revisão do mentor` : ""}.
            {" "}Na prova, a peça vale 5,0, as quatro questões valem 1,25 cada e a aprovação é com 6,0.
          </p>
          {sf.simulados.length > 0 && (
            <div style={{ overflowX: "auto" }}>
              <table style={{ width: "100%", fontSize: ".85rem", borderCollapse: "collapse" }}>
                <thead><tr style={{ textAlign: "left", color: "var(--ink-3)" }}><th>Data</th><th>Área</th><th>Nota</th><th>Resultado</th></tr></thead>
                <tbody>
                  {sf.simulados.map((s2) => (
                    <tr key={s2.id} style={{ borderTop: "1px solid var(--line)" }}>
                      <td style={{ padding: "6px 0" }}>{fmtData(s2.data)}</td><td>{s2.area}</td>
                      <td style={{ fontWeight: 700 }}>{s2.nota !== null ? s2.nota.toFixed(2) : "corrigindo…"}</td>
                      <td style={{ color: s2.aprovado ? "var(--ok)" : "var(--bad)", fontWeight: 600 }}>
                        {s2.nota === null ? "—" : s2.aprovado ? "Passaria" : "Abaixo de 6,0"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Comparação e evolução */}
      <div className="grid g2 g-stack-m">
        <div className="card" style={{ marginTop: 0 }}>
          <h3 style={{ margin: "0 0 8px" }}>Comparação com a turma</h3>
          {h.comparacao_turma.media_turma === null ? (
            <p style={{ color: "var(--ink-3)", margin: 0 }}>A comparação aparece quando houver alunos com pelo menos 10 questões.</p>
          ) : (
            <div className="stack">
              <div>Média da turma: <strong>{h.comparacao_turma.media_turma}%</strong> ({h.comparacao_turma.alunos_na_comparacao} alunos)</div>
              <div>
                {h.comparacao_turma.percentil !== null
                  ? <>Você está acima de <strong>{h.comparacao_turma.percentil}%</strong> da turma.</>
                  : "Responda pelo menos 10 questões para entrar na comparação."}
              </div>
            </div>
          )}
        </div>
        <div className="card" style={{ marginTop: 0 }}>
          <h3 style={{ margin: "0 0 8px" }}>Evolução semanal</h3>
          {h.evolucao_semanal.length === 0 ? (
            <p style={{ color: "var(--ink-3)", margin: 0 }}>Sem questões nas últimas 8 semanas.</p>
          ) : (
            <div style={{ display: "flex", alignItems: "flex-end", gap: 8, height: 110 }}>
              {h.evolucao_semanal.map((s) => (
                <div key={s.semana} style={{ flex: 1, textAlign: "center", fontSize: ".7rem", color: "var(--ink-3)" }}
                     title={`${s.total} questões, ${s.taxa}% de acerto`}>
                  <div style={{ fontWeight: 700, color: corTaxa(s.taxa) }}>{s.taxa}%</div>
                  <div style={{ height: Math.max(6, (s.total / maxSemana) * 70), background: corTaxa(s.taxa), borderRadius: 4, opacity: 0.8 }} />
                  <div>{fmtData(s.semana + "T12:00:00", false).slice(0, 5)}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Simulados completos e cronograma */}
      {(h.simulados.length > 0 || h.cronograma_semana) && (
        <div className="card">
          <h3 style={{ margin: "0 0 10px" }}>Simulados e plano da semana</h3>
          {h.cronograma_semana && (
            <div style={{ marginBottom: 10, fontSize: ".88rem" }}>
              🗓️ Cronograma desta semana: <strong>{h.cronograma_semana.concluidas} de {h.cronograma_semana.tarefas}</strong> tarefas concluídas
              <div style={{ background: "var(--line)", borderRadius: 99, height: 6, marginTop: 4 }}>
                <div style={{ width: `${h.cronograma_semana.tarefas ? (h.cronograma_semana.concluidas * 100) / h.cronograma_semana.tarefas : 0}%`,
                              height: 6, borderRadius: 99, background: "var(--ok)" }} />
              </div>
            </div>
          )}
          {h.simulados.length === 0 ? (
            <p style={{ color: "var(--ink-3)", margin: 0, fontSize: ".88rem" }}>Nenhum simulado da 1ª fase ainda.</p>
          ) : (
            <div style={{ overflowX: "auto" }}>
              <table style={{ width: "100%", fontSize: ".85rem", borderCollapse: "collapse" }}>
                <thead><tr style={{ textAlign: "left", color: "var(--ink-3)" }}><th>Data</th><th>Tipo</th><th>Acertos</th><th>Nota</th><th>Resultado</th>{onApagarSimulado && <th />}</tr></thead>
                <tbody>
                  {h.simulados.map((sm) => {
                    const n = sm.nota_percentual !== null ? Number(sm.nota_percentual) : null;
                    return (
                      <tr key={sm.id} style={{ borderTop: "1px solid var(--line)" }}>
                        <td style={{ padding: "6px 0" }}>{fmtData(sm.created_at)}</td>
                        <td>{sm.modo === "completo" ? "Completo" : sm.modo === "materia" ? (sm.disciplina ?? "Matéria") : "Misto"}</td>
                        <td>{sm.total_acertos}/{sm.total_questoes}</td>
                        <td style={{ color: corTaxa(n), fontWeight: 700 }}>{n !== null ? `${n}%` : "—"}</td>
                        <td style={{ color: sm.aprovado ? "var(--ok)" : "var(--bad)", fontWeight: 600 }}>{sm.aprovado ? "Passaria" : "Abaixo de 50%"}</td>
                        {onApagarSimulado && (
                          <td style={{ textAlign: "right" }}>
                            <button type="button" onClick={() => onApagarSimulado(sm.id)} title="Apagar simulado" aria-label="Apagar simulado"
                              style={{ background: "none", border: "1px solid var(--line)", borderRadius: 8, padding: "2px 8px", cursor: "pointer", color: "var(--bad)" }}>
                              🗑️
                            </button>
                          </td>
                        )}
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Por área */}
      <div className="card">
        <h3 style={{ margin: "0 0 12px" }}>Desempenho por matéria (1ª fase)</h3>
        {areasOrdenadas.map((a) => (
          <div key={a.area_id} className="row" style={{ marginBottom: 8, flexWrap: "nowrap" }}>
            <span style={{ width: "min(170px, 42%)", flexShrink: 0, fontSize: ".85rem", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{a.nome}</span>
            <Barra taxa={a.taxa} />
            <span style={{ minWidth: 70, flexShrink: 0, textAlign: "right", fontSize: ".8rem" }}>
              <strong style={{ color: corTaxa(a.taxa) }}>{a.taxa !== null ? `${a.taxa}%` : "—"}</strong>
              <span style={{ color: "var(--ink-3)" }}> · {a.total}</span>
            </span>
          </div>
        ))}
        {(fracas.length > 0 || nuncaEstudadas.length > 0) && (
          <div style={{ marginTop: 12, padding: 12, borderRadius: 10, background: "var(--warn-50)", fontSize: ".85rem" }}>
            <strong>Prioridades de estudo: </strong>
            {[...fracas.map((a) => `${a.nome} (${a.taxa}%)`), ...nuncaEstudadas.slice(0, 4).map((a) => `${a.nome} (não estudada)`)].join(" · ")}
          </div>
        )}
      </div>

      {/* Docência (professor/mentor) */}
      {mostrarDocencia && h.docencia && (
        <div className="card">
          <h3 style={{ margin: "0 0 12px" }}>Minhas mentorias{h.docencia.correcoes_feitas ? ` · ${h.docencia.correcoes_feitas} correções feitas` : ""}</h3>
          <div className="grid g4" style={{ marginBottom: 12 }}>
            <Kpi label="Salas criadas" valor={h.docencia.salas_criadas} />
            <Kpi label="Presenças" valor={h.docencia.presencas_recebidas} tipo="ok" />
            <Kpi label="Alunos atendidos" valor={h.docencia.alunos_atendidos} tipo="accent" />
            <Kpi label="Anotações" valor={h.docencia.anotacoes_feitas} tipo="warn" />
          </div>
          {h.docencia.salas.length === 0 ? (
            <p style={{ color: "var(--ink-3)", margin: 0 }}>Nenhuma sala criada ainda. Crie uma na página Mentoria.</p>
          ) : (
            <div style={{ overflowX: "auto" }}>
              <table style={{ width: "100%", fontSize: ".85rem", borderCollapse: "collapse" }}>
                <thead><tr style={{ textAlign: "left", color: "var(--ink-3)" }}><th>Sala</th><th>Criada em</th><th>Participantes</th><th>Presenças</th></tr></thead>
                <tbody>
                  {h.docencia.salas.map((s) => (
                    <tr key={s.id} style={{ borderTop: "1px solid var(--line)" }}>
                      <td style={{ padding: "6px 0" }}>{s.nome}</td><td>{fmtData(s.created_at)}</td><td>{s.participantes}</td><td>{s.presencas}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Aulas assistidas */}
      {h.aulas.length > 0 && (
        <div className="card">
          <h3 style={{ margin: "0 0 10px" }}>Aulas de mentoria</h3>
          {h.aulas.map((a) => (
            <div key={a.id} className="row between" style={{ borderTop: "1px solid var(--line)", padding: "8px 0", fontSize: ".88rem" }}>
              <span>🎥 {a.titulo}{a.professor_nome ? ` · ${a.professor_nome}` : ""}</span>
              <span style={{ color: "var(--ink-3)" }}>{fmtData(a.data_aula)}</span>
            </div>
          ))}
        </div>
      )}

      {/* Linha do tempo */}
      <div className="card">
        <h3 style={{ margin: "0 0 10px" }}>Linha do tempo</h3>
        {h.timeline.length === 0 ? (
          <p style={{ color: "var(--ink-3)", margin: 0 }}>Nada registrado ainda.</p>
        ) : (
          h.timeline.map((t, i) => {
            const correta = t.detalhe?.correta;
            return (
              <div key={i} style={{ borderTop: i ? "1px solid var(--line)" : "none", padding: "8px 0", fontSize: ".86rem", display: "flex", gap: 10 }}>
                <span>{ICONE_TIPO[t.tipo] ?? "•"}</span>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div className="row between" style={{ gap: 6 }}>
                    <strong>
                      {ROTULO_TIPO[t.tipo] ?? t.tipo}
                      {t.tipo === "questao" && (
                        <span style={{ marginLeft: 6, color: correta ? "var(--ok)" : "var(--bad)" }}>
                          {correta ? "✓ acertou" : `✗ marcou ${t.detalhe?.resposta ?? "?"}, certa ${t.detalhe?.gabarito ?? "?"}`}
                        </span>
                      )}
                    </strong>
                    <span style={{ color: "var(--ink-3)", fontSize: ".78rem" }}>{fmtData(t.data)}</span>
                  </div>
                  <div style={{ color: "var(--ink-2)", overflow: "hidden", textOverflow: "ellipsis" }}>
                    {[t.area, t.titulo].filter(Boolean).join(" · ")}
                  </div>
                  {t.tipo === "questao" && !correta && typeof t.detalhe?.fundamento === "string" && t.detalhe.fundamento && (
                    <div style={{ fontSize: ".78rem", color: "var(--accent)", marginTop: 2 }}>📖 Lei seca: {String(t.detalhe.fundamento)}</div>
                  )}
                  {t.tipo === "segunda_fase" && typeof t.detalhe?.resposta_id === "string" && (
                    <a href={`/segunda-fase/resposta/${t.detalhe.resposta_id}`} style={{ fontSize: ".78rem", color: "var(--brand)" }}>Ver correção →</a>
                  )}
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
