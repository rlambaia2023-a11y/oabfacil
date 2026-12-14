"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiGet } from "@/lib/tego-api";
import { Historico } from "@/lib/historico-types";
import { EstadoSimulado, corTaxa } from "@/lib/oab";
import Cronograma from "@/components/Cronograma";
import CalendarioOAB from "@/components/CalendarioOAB";

function KpiCard({ label, value, sub, color = "" }: { label: string; value: React.ReactNode; sub?: string; color?: string }) {
  return (
    <div className={`kpi-card${color ? " " + color : ""}`}>
      <div className="kpi-label">{label}</div>
      <div className="kpi-value">{value}</div>
      {sub && <div className="tiny muted" style={{ marginTop: 2 }}>{sub}</div>}
    </div>
  );
}

export default function InicioPainel() {
  const [h, setH] = useState<Historico | null>(null);
  const [sim, setSim] = useState<EstadoSimulado | null>(null);
  const [erro, setErro] = useState("");

  useEffect(() => {
    apiGet<Historico>("/api/historico/me").then(setH).catch((e) => setErro(e?.message || "Não foi possível carregar."));
    apiGet<{ simulado: EstadoSimulado | null }>("/api/oab/simulados/atual").then((r) => setSim(r.simulado)).catch(() => {});
  }, []);

  const k = h?.kpis;
  const fracas = (h?.por_area ?? [])
    .map((a) => ({ ...a, peso: a.questoes_prova * (a.total === 0 ? 1.5 : (100 - (a.taxa ?? 0)) / 100) }))
    .sort((a, b) => b.peso - a.peso)
    .slice(0, 4);

  return (
    <>
      {sim && (
        <div className="card" style={{ background: "var(--brand-50)", borderColor: "var(--brand-100)", marginBottom: 14 }}>
          <div className="row between">
            <span>
              <strong>Você tem um simulado aberto</strong>{" "}
              <span className="small muted">
                {sim.modo === "completo" ? "Simulado completo" : sim.modo === "materia" ? `Simulado de ${sim.disciplina}` : "Simulado misto"}
                {" · "}{sim.status === "em_andamento" ? "em andamento" : sim.status === "preparando" ? "sendo preparado" : sim.status === "erro" ? "com erro no preparo" : "pronto para começar"}
              </span>
            </span>
            <Link href={`/simulado/${sim.id}`} className="btn primary sm">Continuar</Link>
          </div>
        </div>
      )}

      {erro && <div className="card" style={{ color: "var(--bad)" }}>{erro}</div>}

      <div className="kpi-grid">
        <KpiCard label="Prova" value={h?.preferencias.dias_ate_prova != null ? `${h.preferencias.dias_ate_prova} dias` : "—"}
          sub={h?.preferencias.data_prova ? "até a sua prova" : "defina a data no Histórico"} color="warn" />
        <KpiCard label="Projeção 1ª fase" value={h ? `${h.projecao.projecao_acertos}/80` : "—"}
          sub={h ? (h.projecao.atingiu_meta ? "acima dos 40 acertos" : "meta: 40 acertos") : ""} color={h?.projecao.atingiu_meta ? "ok" : ""} />
        <KpiCard label="Questões resolvidas" value={k?.questoes ?? "—"}
          sub={k?.taxa != null ? `${k.taxa}% de acerto` : "comece pelas matérias"} />
        <KpiCard label="2ª fase" value={h ? `${h.segunda_fase.pecas} peças` : "—"}
          sub={h?.preferencias.area_2fase_nome ?? "escolha sua área no Histórico"} color="accent" />
      </div>

      <div className="dash-mid" style={{ marginTop: 14 }}>
        <div className="card">
          <div className="section-title">Onde focar agora<Link href="/primeira-fase">Todas as matérias</Link></div>
          {!h ? <p className="small muted">Carregando…</p> : fracas.map((a) => (
            <Link key={a.area_id} href={`/primeira-fase/${a.area_id}`} className="row between"
              style={{ padding: "8px 0", borderBottom: "1px solid var(--line)", color: "inherit", textDecoration: "none", flexWrap: "nowrap", display: "flex", width: "100%", gap: 8 }}>
              <span style={{ flex: "1 1 0", minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                {a.nome} <span className="tiny muted">· {a.questoes_prova} na prova</span>
              </span>
              <strong className="small" style={{ color: corTaxa(a.taxa), flexShrink: 0 }}>{a.total ? `${a.taxa}%` : "não estudada"}</strong>
            </Link>
          ))}
        </div>
        <div className="card" style={{ marginTop: 0 }}>
          <div className="section-title">Atalhos</div>
          <div className="stack">
            <Link href="/plano" className="btn primary block">🗓️ Meu plano da semana (OAB 49)</Link>
            <Link href="/caderno" className="btn block">📒 Revisar o caderno de erros</Link>
            <Link href="/dicas" className="btn block">🎯 Dicas para passar (o que mais cai)</Link>
            <Link href="/simulado" className="btn block">🏁 Fazer um simulado da 1ª fase</Link>
            <Link href="/segunda-fase" className="btn block">⚖️ Treinar peça ou discursiva</Link>
            <Link href="/pergunte-ia" className="btn block">💬 Tirar uma dúvida</Link>
            <Link href="/mentoria" className="btn block">🎥 Entrar na mentoria ao vivo</Link>
          </div>
        </div>
      </div>

      <div style={{ marginTop: 14 }}>
        <CalendarioOAB compacto />
      </div>

      <div style={{ marginTop: 14 }}>
        <Cronograma />
      </div>
    </>
  );
}
