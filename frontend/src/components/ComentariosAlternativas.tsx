// Gabarito comentado: o que há de certo ou errado em cada alternativa.
export default function ComentariosAlternativas({ comentarios, gabarito, marcou }: {
  comentarios?: Record<string, string> | null; gabarito: string; marcou?: string | null;
}) {
  if (!comentarios) return null;
  return (
    <div style={{ marginTop: 10 }}>
      <div className="small" style={{ fontWeight: 700, marginBottom: 4 }}>Alternativa por alternativa</div>
      {(["A", "B", "C", "D"] as const).filter((l) => comentarios[l]).map((l) => {
        const certa = l === gabarito;
        return (
          <div key={l} className="small" style={{
            display: "flex", gap: 8, padding: "6px 8px", borderRadius: 6, marginBottom: 3, lineHeight: 1.55,
            background: certa ? "var(--ok-50)" : l === marcou ? "var(--bad-50)" : "transparent",
          }}>
            <strong style={{ flexShrink: 0, color: certa ? "var(--ok)" : "var(--bad)" }}>{l} {certa ? "✓" : "✗"}</strong>
            <span>{comentarios[l]}{l === marcou && !certa ? " (sua resposta)" : ""}</span>
          </div>
        );
      })}
    </div>
  );
}
