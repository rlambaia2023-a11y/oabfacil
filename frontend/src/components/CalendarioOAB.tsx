"use client";

import { useEffect, useState } from "react";
import { apiGet, apiPatch } from "@/lib/tego-api";

type Evento = { exame: number; titulo: string; inicio: string; fim: string | null; tipo: string; dias: number; em_andamento: boolean };
type Cal = { fonte: string; hoje: string; eventos: Evento[]; proxima_prova: Evento | null };

const ICONE: Record<string, string> = { prova1: "📝", prova2: "⚖️", edital: "📣", inscricao: "🗂️" };
const fmt = (iso: string) =>
  new Date(iso + "T12:00:00").toLocaleDateString("pt-BR", { weekday: "short", day: "2-digit", month: "short", year: "numeric" });

/** Arquivo .ics com todas as datas e alertas 7 dias e 1 dia antes — abre no Google Agenda, iPhone, Outlook. */
function baixarIcs(eventos: Evento[]) {
  const d = (iso: string) => iso.replace(/-/g, "");
  const mais1 = (iso: string) => { const x = new Date(iso + "T12:00:00"); x.setDate(x.getDate() + 1); return x.toISOString().slice(0, 10); };
  const agora = new Date().toISOString().replace(/[-:]/g, "").slice(0, 15) + "Z";
  const linhas = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//OAB Facil//Calendario OAB//PT", "CALSCALE:GREGORIAN", "X-WR-CALNAME:Provas da OAB"];
  for (const e of eventos) {
    linhas.push("BEGIN:VEVENT", `UID:oabfacil-${e.exame}-${e.tipo}-${e.inicio}@oabfacil`, `DTSTAMP:${agora}`,
      `DTSTART;VALUE=DATE:${d(e.inicio)}`, `DTEND;VALUE=DATE:${d(mais1(e.fim ?? e.inicio))}`,
      `SUMMARY:${e.exame}º Exame de Ordem — ${e.titulo}`,
      "DESCRIPTION:Calendário oficial do CFOAB/FGV (sujeito a alteração). Lembrete criado pelo OAB Fácil.");
    for (const antes of ["-P7D", "-P1D"]) {
      linhas.push("BEGIN:VALARM", "ACTION:DISPLAY", `TRIGGER:${antes}`, `DESCRIPTION:${e.titulo} (${e.exame}º Exame)`, "END:VALARM");
    }
    linhas.push("END:VEVENT");
  }
  linhas.push("END:VCALENDAR");
  const url = URL.createObjectURL(new Blob([linhas.join("\r\n")], { type: "text/calendar;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = url; a.download = "provas-oab.ics"; a.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

export default function CalendarioOAB({ compacto = false }: { compacto?: boolean }) {
  const [c, setC] = useState<Cal | null>(null);
  const [msg, setMsg] = useState("");

  useEffect(() => { apiGet<Cal>("/api/oab/calendario").then(setC).catch(() => {}); }, []);
  if (!c) return null;

  async function usar(e: Evento) {
    try { await apiPatch("/api/historico/preferencias", { data_prova: e.inicio }); setMsg(`Pronto: o sistema vai contar os dias até ${fmt(e.inicio)}.`); }
    catch { setMsg("Não foi possível salvar agora."); }
  }

  const p = c.proxima_prova;
  const lista = compacto ? c.eventos.filter((e) => e.tipo.startsWith("prova")).slice(0, 4) : c.eventos;

  return (
    <div className="card">
      <div className="section-title" style={{ marginBottom: 6 }}>📅 Calendário das provas da OAB</div>
      {p && (
        <div className="row between" style={{ background: "var(--brand-50)", borderRadius: 10, padding: "10px 12px", marginBottom: 10 }}>
          <span>
            Próxima 1ª fase: <strong>{p.exame}º Exame</strong>, {fmt(p.inicio)}
            <div className="tiny muted">faltam <strong style={{ color: "var(--brand)", fontSize: ".95rem" }}>{p.dias} dias</strong></div>
          </span>
          <button className="btn primary sm" onClick={() => usar(p)}>É a minha prova</button>
        </div>
      )}
      <div className="list">
        {lista.map((e) => (
          <div key={`${e.exame}-${e.titulo}`} className="li">
            <span style={{ fontSize: "1.1rem" }}>{ICONE[e.tipo] ?? "•"}</span>
            <div className="grow">
              <div className="t" style={{ whiteSpace: "normal" }}>{e.exame}º Exame · {e.titulo}</div>
              <div className="tiny muted">
                {fmt(e.inicio)}{e.fim ? ` a ${fmt(e.fim)}` : ""} · {e.em_andamento ? "acontecendo agora" : e.dias === 0 ? "é hoje" : `em ${e.dias} dias`}
              </div>
            </div>
            {e.tipo === "prova1" && !compacto && <button className="btn ghost sm" onClick={() => usar(e)}>Minha prova</button>}
          </div>
        ))}
      </div>
      <div className="row" style={{ marginTop: 10 }}>
        <button className="btn sm" onClick={() => baixarIcs(c.eventos)}>🔔 Adicionar todas ao meu calendário</button>
        <span className="tiny muted">Lembretes 7 dias e 1 dia antes de cada data.</span>
      </div>
      {msg && <p className="small" style={{ color: "var(--ok)", marginBottom: 0 }}>{msg}</p>}
      <p className="tiny muted" style={{ marginBottom: 0 }}>Fonte: {c.fonte}</p>
    </div>
  );
}
