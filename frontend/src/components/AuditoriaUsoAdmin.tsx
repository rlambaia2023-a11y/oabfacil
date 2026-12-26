'use client';
import React, { useCallback, useEffect, useState } from 'react';

/* Auditoria e Uso (26/12/2026) — só o administrador master vê esta aba.
   Quem acessou, o que buscou/respondeu, buscas sem resultado e aprovados
   que nunca entraram, para direcionar o OAB Fácil. */

type Periodo = 'hoje' | '7d' | '30d';

interface Resumo {
  disponivel?: boolean;
  mensagem?: string;
  periodo?: string;
  avisos?: { bloco: string; erro: string }[];
  totais?: Record<string, number>;
  ativos_janelas?: { hoje?: number; dias7?: number; dias30?: number };
  logins_recentes?: { criado_em: string; email: string; papel: string; dispositivo?: string }[];
  falhas_recentes?: { criado_em: string; email: string; motivo?: string; dispositivo?: string }[];
  falhas_por_email?: { email: string; falhas: number; ultima: string }[];
  termos_mais_buscados?: { termo: string; tipo: string; buscas: number; sem_resultado: number }[];
  buscas_sem_resultado?: { termo: string; tipo: string; buscas: number; ultima: string }[];
  mais_ativos?: { email: string; papel: string; eventos: number; logins: number; questoes: number; buscas: number; ultimo: string }[];
  por_tipo?: { tipo: string; total: number }[];
  questoes_mais_erradas?: { questao_id: string; materia?: string; topico?: string; total: number; erros: number }[];
  materias_mais_erradas?: { materia: string; total: number; erros: number }[];
  cadastros_recentes?: { criado_em: string; tipo: string; email?: string; cadastro_email?: string }[];
  nunca_entraram?: { nome: string; email: string; papel: string; criado_em: string }[];
}

const TIPO_LABEL: Record<string, string> = {
  login_sucesso: 'Login', login_falha: 'Falha de login', logout: 'Saída',
  cadastro_criado: 'Cadastro criado', cadastro_aprovado: 'Cadastro aprovado',
  cadastro_recusado: 'Cadastro recusado', busca_banco: 'Busca no banco',
  busca_vade: 'Busca no Vade', pergunta_ia: 'Pergunta à IA',
  questao_respondida: 'Questão respondida', simulado_iniciado: 'Simulado iniciado',
  simulado_concluido: 'Simulado concluído',
};

function quando(iso?: string): string {
  if (!iso) return '—';
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? '—'
    : d.toLocaleString('pt-BR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
}

const card: React.CSSProperties = {
  background: '#fff', border: '1px solid #e8e8f0', borderRadius: '1rem', padding: '1rem 1.1rem',
};
const titulo: React.CSSProperties = { margin: '0 0 .7rem', fontSize: '.95rem', fontWeight: 700, color: '#1a1a2e' };
const linha: React.CSSProperties = {
  display: 'flex', justifyContent: 'space-between', gap: '1rem', padding: '.32rem 0',
  borderBottom: '1px solid #f1f1f6', fontSize: '.85rem', color: '#333',
};
const vazio: React.CSSProperties = { fontSize: '.85rem', color: '#888', margin: 0 };

export default function AuditoriaUsoAdmin() {
  const [periodo, setPeriodo] = useState<Periodo>('7d');
  const [dados, setDados] = useState<Resumo | null>(null);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState('');

  const carregar = useCallback(async (p: Periodo) => {
    setCarregando(true); setErro('');
    try {
      const token = localStorage.getItem('mt_token');
      const res = await fetch(`/api/auditoria/resumo?periodo=${p}`, {
        headers: { Authorization: `Bearer ${token}` }, cache: 'no-store',
      });
      const json = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(json?.detail || `Erro ${res.status}`);
      setDados(json);
    } catch (e) {
      setErro(e instanceof Error ? e.message : 'Erro ao carregar a auditoria.');
    } finally {
      setCarregando(false);
    }
  }, []);

  useEffect(() => { carregar(periodo); }, [periodo, carregar]);

  const t = dados?.totais || {};
  const aj = dados?.ativos_janelas || {};
  const cartoes: [string, number][] = [
    ['Ativos hoje', aj.hoje ?? 0], ['Ativos (7 dias)', aj.dias7 ?? 0], ['Ativos (30 dias)', aj.dias30 ?? 0],
    ['Logins no período', t.logins ?? 0], ['Falhas de login', t.falhas ?? 0],
    ['Buscas', t.buscas ?? 0], ['Buscas sem resultado', t.buscas_sem_resultado ?? 0],
    ['Questões respondidas', t.questoes ?? 0],
    ['Simulados iniciados', t.simulados_iniciados ?? 0],
    ['Simulados concluídos', t.simulados_concluidos ?? 0],
    ['Cadastros novos', t.cadastros ?? 0],
  ];

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '.75rem', marginBottom: '1rem' }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 800, color: '#1a1a2e' }}>📊 Auditoria e Uso</h2>
          <p style={{ margin: '.2rem 0 0', fontSize: '.82rem', color: '#888' }}>
            Quem usa, quando usa, o que procura e onde o conteúdo falha. 👑 Somente master.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '.4rem' }}>
          {([['hoje', 'Hoje'], ['7d', '7 dias'], ['30d', '30 dias']] as [Periodo, string][]).map(([p, r]) => (
            <button key={p} onClick={() => setPeriodo(p)} style={{
              padding: '.45rem .9rem', borderRadius: '.5rem', fontWeight: 600, fontSize: '.85rem', cursor: 'pointer',
              background: periodo === p ? '#1e3a8a' : '#f3f4f6', color: periodo === p ? '#fff' : '#444', border: 'none',
            }}>{r}</button>
          ))}
          <button onClick={() => carregar(periodo)} style={{
            padding: '.45rem .9rem', borderRadius: '.5rem', fontWeight: 600, fontSize: '.85rem', cursor: 'pointer',
            background: '#f3f4f6', color: '#444', border: 'none',
          }}>Atualizar</button>
        </div>
      </div>

      {carregando && <p style={vazio}>Carregando…</p>}
      {erro && <div style={{ ...card, color: '#c0392b', marginBottom: '1rem' }}>{erro}</div>}
      {dados?.disponivel === false && (
        <div style={{ ...card, color: '#b45309', marginBottom: '1rem' }}>
          ⏳ {dados.mensagem || 'A auditoria ainda não está registrando neste banco.'}
        </div>
      )}
      {(dados?.avisos || []).length > 0 && (
        <div style={{ ...card, color: '#b45309', marginBottom: '1rem', fontSize: '.85rem' }}>
          Alguns blocos falharam: {dados!.avisos!.map(a => `${a.bloco} (${a.erro})`).join('; ')}
        </div>
      )}

      {dados && dados.disponivel !== false && (
        <>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: '.7rem', marginBottom: '1rem' }}>
            {cartoes.map(([r, v]) => (
              <div key={r} style={card}>
                <div style={{ fontSize: '1.5rem', fontWeight: 800, color: '#1e3a8a' }}>{v}</div>
                <div style={{ fontSize: '.78rem', color: '#888' }}>{r}</div>
              </div>
            ))}
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '1rem' }}>
            <div style={card}>
              <h3 style={titulo}>🔎 Buscas sem resultado</h3>
              {(dados.buscas_sem_resultado || []).length === 0
                ? <p style={vazio}>Nenhuma busca sem resultado no período. 🎉</p>
                : dados.buscas_sem_resultado!.map((b, i) => (
                  <div key={i} style={linha}><span>{b.termo} <small style={{ color: '#999' }}>({TIPO_LABEL[b.tipo] || b.tipo})</small></span><b>{b.buscas}x</b></div>
                ))}
            </div>

            <div style={card}>
              <h3 style={titulo}>Termos mais buscados</h3>
              {(dados.termos_mais_buscados || []).length === 0
                ? <p style={vazio}>Nenhuma busca registrada no período.</p>
                : dados.termos_mais_buscados!.map((b, i) => (
                  <div key={i} style={linha}><span>{b.termo} <small style={{ color: '#999' }}>({TIPO_LABEL[b.tipo] || b.tipo})</small></span><b>{b.buscas}x</b></div>
                ))}
            </div>

            <div style={card}>
              <h3 style={titulo}>Usuários mais ativos</h3>
              {(dados.mais_ativos || []).length === 0
                ? <p style={vazio}>Nenhum evento no período.</p>
                : dados.mais_ativos!.map((u, i) => (
                  <div key={i} style={linha}>
                    <span>{u.email}<br /><small style={{ color: '#999' }}>{u.papel} · último {quando(u.ultimo)}</small></span>
                    <span style={{ textAlign: 'right' }}><b>{u.eventos}</b><br /><small style={{ color: '#999' }}>{u.logins} login(s) · {u.questoes} questão(ões) · {u.buscas} busca(s)</small></span>
                  </div>
                ))}
            </div>

            <div style={card}>
              <h3 style={titulo}>Logins recentes</h3>
              {(dados.logins_recentes || []).length === 0
                ? <p style={vazio}>Nenhum login registrado no período.</p>
                : dados.logins_recentes!.map((l, i) => (
                  <div key={i} style={linha}><span>{l.email}<br /><small style={{ color: '#999' }}>{l.papel}{l.dispositivo ? ` · ${l.dispositivo}` : ''}</small></span><span>{quando(l.criado_em)}</span></div>
                ))}
            </div>

            <div style={card}>
              <h3 style={titulo}>Falhas de login</h3>
              {(dados.falhas_por_email || []).length === 0
                ? <p style={vazio}>Nenhuma falha no período. 🎉</p>
                : dados.falhas_por_email!.map((f, i) => (
                  <div key={i} style={linha}><span>{f.email}<br /><small style={{ color: '#999' }}>última {quando(f.ultima)}</small></span><b>{f.falhas}x</b></div>
                ))}
            </div>

            <div style={card}>
              <h3 style={titulo}>Matérias com maior erro</h3>
              {(dados.materias_mais_erradas || []).length === 0
                ? <p style={vazio}>Nenhuma questão respondida no período.</p>
                : dados.materias_mais_erradas!.map((m, i) => (
                  <div key={i} style={linha}><span>{m.materia}</span><span><b>{m.total ? Math.round((m.erros / m.total) * 100) : 0}%</b> <small style={{ color: '#999' }}>({m.erros}/{m.total})</small></span></div>
                ))}
            </div>

            <div style={card}>
              <h3 style={titulo}>Questões mais erradas (mín. 3 respostas)</h3>
              {(dados.questoes_mais_erradas || []).length === 0
                ? <p style={vazio}>Ainda não há dados suficientes.</p>
                : dados.questoes_mais_erradas!.map((q, i) => (
                  <div key={i} style={linha}>
                    <span>{q.materia || '—'}{q.topico ? ` · ${q.topico}` : ''}<br /><small style={{ color: '#999' }}>{q.questao_id.slice(0, 8)}…</small></span>
                    <span><b>{q.total ? Math.round((q.erros / q.total) * 100) : 0}%</b> <small style={{ color: '#999' }}>({q.erros}/{q.total})</small></span>
                  </div>
                ))}
            </div>

            <div style={card}>
              <h3 style={titulo}>Cadastros recentes</h3>
              {(dados.cadastros_recentes || []).length === 0
                ? <p style={vazio}>Nenhum cadastro no período.</p>
                : dados.cadastros_recentes!.map((c, i) => (
                  <div key={i} style={linha}>
                    <span>{TIPO_LABEL[c.tipo] || c.tipo}: {c.cadastro_email || c.email || '—'}</span>
                    <span>{quando(c.criado_em)}</span>
                  </div>
                ))}
            </div>

            <div style={card}>
              <h3 style={titulo}>Aprovados que nunca entraram</h3>
              {(dados.nunca_entraram || []).length === 0
                ? <p style={vazio}>Todo mundo já entrou pelo menos uma vez. 🎉</p>
                : dados.nunca_entraram!.map((u, i) => (
                  <div key={i} style={linha}>
                    <span>{u.nome}<br /><small style={{ color: '#999' }}>{u.email} · {u.papel}</small></span>
                    <span>{quando(u.criado_em)}</span>
                  </div>
                ))}
            </div>

            <div style={card}>
              <h3 style={titulo}>Eventos por tipo</h3>
              {(dados.por_tipo || []).length === 0
                ? <p style={vazio}>Nenhum evento no período.</p>
                : dados.por_tipo!.map((p, i) => (
                  <div key={i} style={linha}><span>{TIPO_LABEL[p.tipo] || p.tipo}</span><b>{p.total}</b></div>
                ))}
              <p style={{ ...vazio, marginTop: '.7rem' }}>
                🔐 Só metadados (quem, o quê, quando) — nunca senha nem conteúdo.
                Retenção sugerida: 180 dias.
              </p>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
