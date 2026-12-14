import Link from "next/link";
import Greeting from "@/components/Greeting";
import InicioPainel from "@/components/InicioPainel";

/* SVG icon helper */
function Ic({ children, size = 22, cls = "" }: {
  children: React.ReactNode; size?: number; cls?: string;
}) {
  return (
    <svg
      viewBox="0 0 24 24"
      width={size} height={size}
      fill="none" stroke="currentColor"
      strokeWidth={2} strokeLinecap="round" strokeLinejoin="round"
      className={cls}
      aria-hidden
    >
      {children}
    </svg>
  );
}

/* Quick-action button */
function ActionBtn({ href, label, children }: { href: string; label: string; children: React.ReactNode }) {
  return (
    <Link href={href} className="action-btn">
      {children}
      <span>{label}</span>
    </Link>
  );
}

export default function Home() {
  return (
    <>
      {/* ── Saudação ── */}
      <Greeting />

      {/* ── Ações rápidas ── */}
      <div className="dash-actions">
        <ActionBtn href="/primeira-fase" label="Matérias da 1ª fase">
          <Ic><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></Ic>
        </ActionBtn>
        <ActionBtn href="/simulado" label="Simulados">
          <Ic><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></Ic>
        </ActionBtn>
        <ActionBtn href="/segunda-fase" label="2ª fase: peças">
          <Ic><path d="M12 3v18"/><path d="M5 21h14"/><path d="M3 7h18"/><path d="M6 7l-3 7a3 3 0 0 0 6 0z"/><path d="M18 7l-3 7a3 3 0 0 0 6 0z"/></Ic>
        </ActionBtn>
        <ActionBtn href="/mentoria" label="Mentoria ao vivo">
          <Ic><polygon points="23 7 16 12 23 17 23 7"/><rect x="1" y="5" width="15" height="14" rx="2" ry="2"/></Ic>
        </ActionBtn>
        <ActionBtn href="/pergunte-ia" label="Tira-dúvidas">
          <Ic><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></Ic>
        </ActionBtn>
        <ActionBtn href="/historico" label="Meu desempenho">
          <Ic><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></Ic>
        </ActionBtn>
        <ActionBtn href="/raio-x" label="Raio-X de desempenho">
          <Ic><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></Ic>
        </ActionBtn>
        <ActionBtn href="/flashcards" label="Flashcards">
          <Ic><rect x="2" y="5" width="20" height="14" rx="3"/><line x1="2" y1="10" x2="22" y2="10"/></Ic>
        </ActionBtn>
      </div>

      <InicioPainel />
    </>
  );
}
