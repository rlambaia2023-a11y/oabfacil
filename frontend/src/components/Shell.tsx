'use client';
import React, { useEffect, useState } from 'react';
import { usePathname, useRouter } from 'next/navigation';
import Link from 'next/link';
import TimerEstudo from './TimerEstudo';

const NAV_BASE = [
  { href: '/', label: 'Início', icon: 'home', exact: true },
  { href: '/plano', label: 'Plano OAB 49', icon: 'cal' },
  { href: '/dicas', label: 'Dicas para passar', icon: 'target' },
  { href: '/primeira-fase', label: '1ª fase — Matérias', icon: 'book' },
  { href: '/simulado', label: 'Simulados', icon: 'clock' },
  { href: '/provas-antigas', label: 'Provas anteriores', icon: 'file' },
  { href: '/segunda-fase', label: '2ª fase — Peças', icon: 'file' },
  { href: '/raio-x', label: 'Raio-X de desempenho', icon: 'chart' },
  { href: '/flashcards', label: 'Flashcards', icon: 'card' },
  { href: '/vade', label: 'Mapa do Vade', icon: 'book' },
  { href: '/mentoria', label: 'Mentoria ao vivo', icon: 'video' },
  { href: '/caderno', label: 'Caderno de erros', icon: 'file' },
  { href: '/historico', label: 'Histórico', icon: 'chart' },
  { href: '/pergunte-ia', label: 'Tira-dúvidas', icon: 'chat' },
];

function Icon({ name }: { name: string }) {
  const icons: Record<string, React.JSX.Element> = {
    home:  <><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></>,
    file:  <><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></>,
    heart: <><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></>,
    book:  <><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></>,
    video: <><polygon points="23 7 16 12 23 17 23 7"/><rect x="1" y="5" width="15" height="14" rx="2" ry="2"/></>,
    cal:   <><rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></>,
    phone: <><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07A19.5 19.5 0 0 1 4.69 11.9a19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 3.6 1h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L7.91 8.6a16 16 0 0 0 6 6l.94-1.06a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/></>,
    target: <><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></>,
    clock: <><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></>,
    scale: <><path d="M12 3v18"/><path d="M5 21h14"/><path d="M3 7h18"/><path d="M6 7l-3 7a3 3 0 0 0 6 0z"/><path d="M18 7l-3 7a3 3 0 0 0 6 0z"/></>,
    db:    <><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 1.7 4 3 9 3s9-1.3 9-3V5"/><path d="M3 12c0 1.7 4 3 9 3s9-1.3 9-3"/></>,
    chart: <><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></>,
    menu:  <><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/></>,
    chat:  <><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/><line x1="8" y1="9" x2="16" y2="9"/><line x1="8" y1="13" x2="13" y2="13"/></>,
    admin: <><circle cx="12" cy="8" r="4"/><path d="M20 21a8 8 0 1 0-16 0"/><path d="M18 11l2 2 4-4"/></>,
    logout:<><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></>,
    card:  <><rect x="2" y="5" width="20" height="14" rx="3"/><line x1="2" y1="10" x2="22" y2="10"/></>,
  };
  return <svg viewBox="0 0 24 24" className="icon" aria-hidden="true">{icons[name]}</svg>;
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type BeforeInstallPromptEvent = Event & { prompt: () => void; userChoice: Promise<{ outcome: string }> };

export default function Shell({ children }: { children: React.ReactNode }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const [user, setUser] = useState<{ nome: string; role: string } | null>(null);
  const [installPrompt, setInstallPrompt] = useState<BeforeInstallPromptEvent | null>(null);
  const [jaInstalado, setJaInstalado] = useState(false);
  const [offline, setOffline] = useState(false);
  const [sincMsg, setSincMsg] = useState('');
  const pathname = usePathname();
  const router = useRouter();

  // Fecha menu ao navegar (back/forward inclusive)
  useEffect(() => { setMenuOpen(false); }, [pathname]);

  // Captura o evento de instalação PWA
  useEffect(() => {
    if (typeof window === 'undefined') return;
    if (window.matchMedia('(display-mode: standalone)').matches) {
      setJaInstalado(true);
      return;
    }
    const handler = (e: Event) => { e.preventDefault(); setInstallPrompt(e as BeforeInstallPromptEvent); };
    window.addEventListener('beforeinstallprompt', handler);
    return () => window.removeEventListener('beforeinstallprompt', handler);
  }, []);

  // Detecta offline / online e sincroniza ao reconectar
  useEffect(() => {
    if (typeof window === 'undefined') return;
    setOffline(!navigator.onLine);

    const aoFicarOffline = () => setOffline(true);
    const aoFicarOnline = () => {
      setOffline(false);
      // Pede ao service worker para reenviar fila pendente
      if ('serviceWorker' in navigator && navigator.serviceWorker.controller) {
        navigator.serviceWorker.controller.postMessage({ type: 'SYNC_NOW' });
      }
      // Verifica se há nova versão do app e aplica automaticamente
      if ('serviceWorker' in navigator) {
        navigator.serviceWorker.ready.then((reg) => reg.update()).catch(() => {});
      }
    };

    // Ouve mensagem do SW avisando que sincronizou
    const aoReceberMensagem = (e: MessageEvent) => {
      if (e.data?.type === 'SYNC_DONE') {
        const n = e.data.count ?? 0;
        setSincMsg(n > 0 ? `✓ ${n} ação${n > 1 ? 'ões' : ''} sincronizada${n > 1 ? 's' : ''}!` : '✓ Sincronizado!');
        setTimeout(() => setSincMsg(''), 4000);
      }
    };

    window.addEventListener('offline', aoFicarOffline);
    window.addEventListener('online', aoFicarOnline);
    navigator.serviceWorker?.addEventListener('message', aoReceberMensagem);
    return () => {
      window.removeEventListener('offline', aoFicarOffline);
      window.removeEventListener('online', aoFicarOnline);
      navigator.serviceWorker?.removeEventListener('message', aoReceberMensagem);
    };
  }, []);

  async function instalar() {
    if (!installPrompt) return;
    installPrompt.prompt();
    const { outcome } = await installPrompt.userChoice;
    if (outcome === 'accepted') { setInstallPrompt(null); setJaInstalado(true); }
  }

  // Fecha com Esc e ao voltar para largura de desktop, para o menu nunca ficar
  // aberto cobrindo a página depois de uma navegação ou rotação do aparelho.
  useEffect(() => {
    if (!menuOpen) return;
    const aoTeclar = (e: KeyboardEvent) => { if (e.key === 'Escape') setMenuOpen(false); };
    const aoRedimensionar = () => { if (window.innerWidth > 900) setMenuOpen(false); };
    window.addEventListener('keydown', aoTeclar);
    window.addEventListener('resize', aoRedimensionar);
    return () => {
      window.removeEventListener('keydown', aoTeclar);
      window.removeEventListener('resize', aoRedimensionar);
    };
  }, [menuOpen]);

  useEffect(() => {
    // Quem entrou antes desta versão tem o login só no aparelho: cria o cookie de sessão que os módulos usam
    try {
      const tok = localStorage.getItem('mt_token');
      if (tok && !document.cookie.split('; ').some(c => c.startsWith('mt_tok='))) {
        document.cookie = `mt_tok=${encodeURIComponent(tok)}; path=/; SameSite=Strict${location.protocol === 'https:' ? '; Secure' : ''}`;
      }
    } catch { /* sem armazenamento */ }
  }, []);

  useEffect(() => {
    try {
      const raw = localStorage.getItem('mt_user');
      if (raw) setUser(JSON.parse(raw));
      else setUser(null);
    } catch { setUser(null); }
  }, [pathname]);

  function isActive(href: string, exact?: boolean) {
    if (exact) return pathname === href;
    return pathname === href || pathname.startsWith(href + '/');
  }

  function logout() {
    // Auditoria: registra a saída sem travar (fire-and-forget, antes de limpar o token)
    try {
      const tok = localStorage.getItem('mt_token');
      if (tok) fetch('/api/auditoria/evento', {
        method: 'POST', keepalive: true,
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${tok}` },
        body: JSON.stringify({ tipo: 'logout' }),
      }).catch(() => {});
    } catch { /* auditoria nunca trava a saída */ }
    localStorage.removeItem('mt_token');
    localStorage.removeItem('mt_user');
    document.cookie = 'mt_auth2=; path=/; max-age=0; SameSite=Strict';
    document.cookie = 'mt_auth=; path=/; max-age=0; SameSite=Strict'; // limpa cookie antigo
    document.cookie = 'mt_tok=; path=/; max-age=0; SameSite=Strict';
    setUser(null);
    router.push('/login');
  }

  // Oculta shell na tela de login (layout limpo)
  // Sala da teleconsulta: a paciente não tem conta, então não vê o menu interno
  if (pathname === '/login' || pathname === '/register') return <>{children}</>;

  const nav = [
    ...NAV_BASE,
    ...(user && ['admin', 'professor', 'mentor'].includes(user.role)
      ? [{ href: '/correcoes', label: 'Correções (mentor)', icon: 'scale', exact: false },
         { href: '/banco', label: 'Banco de questões', icon: 'db', exact: false }] : []),
    ...(user?.role === 'admin' ? [{ href: '/admin', label: 'Admin', icon: 'admin', exact: false }] : []),
  ];

  return (
    <div className={menuOpen ? 'menu-open' : ''}>
      {/* Banner offline */}
      {offline && (
        <div style={{
          position: 'fixed', top: 0, left: 0, right: 0, zIndex: 9999,
          background: '#374151', color: '#fff', textAlign: 'center',
          padding: '6px 12px', fontSize: '.78rem', fontWeight: 600, letterSpacing: '.3px',
        }}>
          📵 Você está sem internet — o conteúdo exibido é o que estava em cache
        </div>
      )}
      {/* Toast de sincronização */}
      {sincMsg && (
        <div style={{
          position: 'fixed', bottom: '1.5rem', left: '50%', transform: 'translateX(-50%)',
          zIndex: 9999, background: '#065f46', color: '#fff', borderRadius: '8px',
          padding: '8px 18px', fontSize: '.82rem', fontWeight: 600, boxShadow: '0 4px 16px rgba(0,0,0,.18)',
          pointerEvents: 'none',
        }}>
          {sincMsg}
        </div>
      )}
      <header className="topbar" style={offline ? { marginTop: '30px' } : {}}>
        <button className="iconbtn only-m" onClick={() => setMenuOpen(v => !v)} aria-label="Menu" aria-expanded={menuOpen} aria-controls="menu-lateral">
          <Icon name="menu" />
        </button>
        <Link href="/" className="logo" onClick={() => setMenuOpen(false)}>
          <span className="mark">⚖</span>
          OAB Fácil
        </Link>
        <span className="sp" />
        {user ? (
          <div style={{ display: 'flex', alignItems: 'center', gap: '.25rem' }}>
            <span className="small hide-m" style={{ opacity: .8, fontWeight: 600 }}>
              {user.nome.split(' ')[0]}
            </span>
            <button
              onClick={logout}
              title="Sair"
              className="iconbtn"
              aria-label="Sair"
            >
              <Icon name="logout" />
            </button>
          </div>
        ) : (
          <span className="small hide-m" style={{ opacity: .75, fontWeight: 500 }}>
            Mentoria para o Exame de Ordem
          </span>
        )}
      </header>

      <div className="shell">
        <nav className="side" id="menu-lateral">
          {/* Usuário logado */}
          {user && (
            <div style={{
              padding: '8px 12px 10px', borderBottom: '1px solid var(--border, #e8e8ee)', marginBottom: '4px',
            }}>
              <div style={{ fontSize: '.7rem', color: 'var(--muted, #888)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '.5px' }}>
                {user.role === 'admin' ? '👑 Admin' : user.role === 'professor' ? '🎓 Professor' : user.role === 'mentor' ? '🏅 Mentor' : '📚 Aluno'}
              </div>
              <div style={{ fontSize: '.8rem', fontWeight: 700, color: 'var(--fg, #1a1a2e)', marginTop: '.15rem', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                {user.nome}
              </div>
            </div>
          )}

          {nav.map(item => (
            <Link
              key={item.href}
              href={item.href}
              className={isActive(item.href, item.exact) ? 'active' : ''}
              onClick={() => setMenuOpen(false)}
            >
              <Icon name={item.icon} />
              <span>{item.label}</span>
            </Link>
          ))}

          {/* Login / Logout */}
          {!user ? (
            <Link href="/login" className={isActive('/login') ? 'active' : ''} onClick={() => setMenuOpen(false)}>
              <Icon name="logout" />
              <span>Entrar</span>
            </Link>
          ) : (
            <button
              onClick={() => { setMenuOpen(false); logout(); }}
              style={{
                display: 'flex', alignItems: 'center', gap: '.5rem',
                width: '100%', background: 'none', border: 'none', cursor: 'pointer',
                padding: '10px 12px', color: 'var(--muted, #888)', fontSize: '.85rem',
                textAlign: 'left', borderRadius: '8px',
              }}
            >
              <Icon name="logout" />
              <span>Sair</span>
            </button>
          )}

          {/* Botão instalar PWA */}
          {!jaInstalado && installPrompt && (
            <button
              onClick={() => { setMenuOpen(false); instalar(); }}
              style={{
                display: 'flex', alignItems: 'center', gap: '.5rem',
                width: '100%', background: '#1e3a8a', border: 'none', cursor: 'pointer',
                padding: '10px 12px', color: '#fff', fontSize: '.85rem', fontWeight: 600,
                textAlign: 'left', borderRadius: '8px', marginTop: '4px',
              }}
            >
              <svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor" aria-hidden="true">
                <path d="M5 20h14v-2H5v2zm7-18l-7 7h4v6h6v-6h4l-7-7z"/>
              </svg>
              <span>Baixar o app</span>
            </button>
          )}

          <div className="sep" />
          <div style={{ padding: '8px 12px 16px', fontSize: '.65rem', color: 'var(--muted, #888)', lineHeight: 1.7 }}>
            Ideia e Criação: HarrisonCosta@2026<br />
            Estamos em evolução: críticas e dúvidas:<br />
            <a href="mailto:mh.cuidarsaude@gmail.com" style={{ color: 'inherit', textDecoration: 'underline' }}>mh.cuidarsaude@gmail.com</a>
          </div>
        </nav>

        {menuOpen && (
          <button className="scrim" onClick={() => setMenuOpen(false)} aria-label="Fechar menu" />
        )}

        <main className="view">
          {children}
          {user && <TimerEstudo />}
          <footer style={{
            marginTop: '2rem', padding: '1rem 0 1.5rem',
            borderTop: '1px solid var(--border, #e8e8ee)',
            textAlign: 'center', fontSize: '.7rem', color: 'var(--muted, #999)', lineHeight: 1.8,
          }}>
            Ideia e Criação: HarrisonCosta@2026 ·{' '}
            Estamos em evolução: críticas e dúvidas:{' '}
            <a href="mailto:mh.cuidarsaude@gmail.com" style={{ color: 'inherit', textDecoration: 'underline' }}>
              mh.cuidarsaude@gmail.com
            </a>
            <br />versão {process.env.NEXT_PUBLIC_VERSAO}
          </footer>
        </main>
      </div>
    </div>
  );
}
