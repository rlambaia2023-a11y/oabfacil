"use client";
import React, { useEffect, useRef, useState } from "react";
import { apiPost } from "@/lib/tego-api";

function fmt(s: number) {
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const ss = s % 60;
  return h > 0
    ? `${h}:${String(m).padStart(2, "0")}:${String(ss).padStart(2, "0")}`
    : `${String(m).padStart(2, "0")}:${String(ss).padStart(2, "0")}`;
}

export default function TimerEstudo() {
  const [ativo, setAtivo] = useState(false);
  const [exibir, setExibir] = useState(false);
  const [segundos, setSegundos] = useState(0);
  const [salvando, setSalvando] = useState(false);
  const [msg, setMsg] = useState("");
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    if (ativo) {
      intervalRef.current = setInterval(() => setSegundos((s) => s + 1), 1000);
    } else {
      if (intervalRef.current) clearInterval(intervalRef.current);
    }
    return () => { if (intervalRef.current) clearInterval(intervalRef.current); };
  }, [ativo]);

  async function salvar() {
    if (segundos < 60) { setMsg("Mínimo 1 minuto para registrar"); return; }
    setSalvando(true);
    try {
      const minutos = Math.floor(segundos / 60);
      await apiPost("/api/historico/sessao-estudo", { minutos });
      setMsg(`✓ ${minutos} min registrados!`);
      setSegundos(0);
      setAtivo(false);
      setTimeout(() => { setMsg(""); setExibir(false); }, 3000);
    } catch {
      setMsg("Erro ao salvar");
    } finally {
      setSalvando(false);
    }
  }

  if (!exibir) {
    return (
      <button
        onClick={() => setExibir(true)}
        title="Iniciar timer de estudo"
        style={{
          position: "fixed", bottom: "1.5rem", right: "1rem", zIndex: 999,
          background: "#1e3a8a", color: "#fff", border: "none", borderRadius: "50%",
          width: 44, height: 44, cursor: "pointer", display: "flex", alignItems: "center", justifyContent: "center",
          boxShadow: "0 4px 14px rgba(0,0,0,.18)", fontSize: "1.1rem",
        }}
        aria-label="Timer de estudo"
      >
        ⏱
      </button>
    );
  }

  return (
    <div style={{
      position: "fixed", bottom: "1.5rem", right: "1rem", zIndex: 999,
      background: "#fff", border: "1px solid var(--border,#e5e7eb)", borderRadius: 14,
      padding: "14px 16px", boxShadow: "0 8px 24px rgba(0,0,0,.12)", minWidth: 180,
    }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 10 }}>
        <span style={{ fontWeight: 700, fontSize: ".82rem" }}>⏱ Timer de estudo</span>
        <button onClick={() => { setExibir(false); }} style={{ background: "none", border: "none", cursor: "pointer", color: "var(--muted,#888)", fontSize: "1rem" }}>✕</button>
      </div>

      <div style={{ fontSize: "2rem", fontWeight: 800, textAlign: "center", fontVariantNumeric: "tabular-nums", marginBottom: 10, color: ativo ? "#1e3a8a" : "var(--fg,#111)" }}>
        {fmt(segundos)}
      </div>

      <div style={{ display: "flex", gap: 8, marginBottom: msg ? 8 : 0 }}>
        <button
          onClick={() => setAtivo((v) => !v)}
          style={{
            flex: 1, background: ativo ? "#dc2626" : "#16a34a", color: "#fff",
            border: "none", borderRadius: 8, padding: "8px 0", fontWeight: 700, cursor: "pointer", fontSize: ".82rem",
          }}
        >
          {ativo ? "⏸ Pausar" : segundos > 0 ? "▶ Retomar" : "▶ Iniciar"}
        </button>
        {segundos >= 60 && (
          <button
            onClick={salvar}
            disabled={salvando}
            style={{
              flex: 1, background: "#1e3a8a", color: "#fff",
              border: "none", borderRadius: 8, padding: "8px 0", fontWeight: 700, cursor: "pointer", fontSize: ".82rem",
            }}
          >
            {salvando ? "…" : "💾 Salvar"}
          </button>
        )}
      </div>

      {msg && (
        <div style={{ fontSize: ".75rem", color: msg.startsWith("✓") ? "#16a34a" : "#dc2626", textAlign: "center", marginTop: 4 }}>
          {msg}
        </div>
      )}

      {segundos > 0 && !ativo && (
        <button
          onClick={() => { setSegundos(0); setAtivo(false); }}
          style={{ background: "none", border: "none", color: "var(--muted,#888)", fontSize: ".72rem", cursor: "pointer", width: "100%", marginTop: 6 }}
        >
          Zerar
        </button>
      )}
    </div>
  );
}
