// Origem da questão: prova real da FGV (com o exame) ou inédita. Nunca apresentar inédita como prova real.
export default function FonteTag({ fonte, exame }: { fonte?: string | null; exame?: string | null }) {
  if (!fonte) return null;
  if (fonte === "fgv") return <span className="pill accent">FGV{exame ? ` · ${exame}` : ""}</span>;
  return <span className="pill gray" title="Questão criada para treino, não caiu em prova da OAB">Inédita</span>;
}
