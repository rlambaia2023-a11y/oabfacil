"""
Histórico unificado do OAB Fácil — 1ª fase (questões e simulados), 2ª fase (peças e discursivas)
e mentoria de um usuário num único payload. Usado pelo Início, pela página Histórico e pelo cronograma.
"""
import json
import logging
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional

from app.services.oab import NOMES as AREAS_TEGO, NOMES_2F, QTD_PROVA

logger = logging.getLogger(__name__)

# 1ª fase: aprovação com 40 de 80 (50%). 2ª fase: nota 6,0 de 10.
META_APROVACAO = 50.0
META_2FASE = 6.0

ROLES_DOCENTES = ("admin", "professor", "mentor")


def _taxa(acertos: int, total: int) -> Optional[float]:
    return round(acertos * 100.0 / total, 1) if total else None


async def registrar_atividade(
    pool, usuario_id, tipo: str, *, area_id: Optional[int] = None,
    topico: Optional[str] = None, titulo: Optional[str] = None, detalhe: Optional[dict] = None,
) -> None:
    """Grava um evento no histórico. Nunca interrompe o fluxo principal."""
    if not pool:
        return
    try:
        await pool.execute(
            """INSERT INTO atividades_usuario (usuario_id, tipo, area_id, topico, titulo, detalhe)
               VALUES ($1, $2, $3, $4, $5, $6::jsonb)""",
            usuario_id, tipo, area_id, (topico or None), (titulo or None)[:300] if titulo else None,
            json.dumps(detalhe or {}, default=str),
        )
    except Exception as exc:
        logger.warning("Atividade não registrada (%s): %s", tipo, exc)


async def _preferencias(pool, uid) -> dict:
    row = await pool.fetchrow("SELECT preferencias FROM banco_aluno WHERE usuario_id = $1", uid)
    pref = row["preferencias"] if row and row["preferencias"] else {}
    if isinstance(pref, str):
        try:
            pref = json.loads(pref)
        except Exception:
            pref = {}
    data_prova = pref.get("data_prova")
    area_2fase = pref.get("area_2fase")
    try:
        area_2fase = int(area_2fase) if area_2fase else None
    except (TypeError, ValueError):
        area_2fase = None
    dias = None
    if data_prova:
        try:
            dias = (date.fromisoformat(data_prova) - date.today()).days
        except ValueError:
            data_prova = None
    return {"data_prova": data_prova, "dias_ate_prova": dias, "area_2fase": area_2fase,
            "area_2fase_nome": NOMES_2F.get(area_2fase) if area_2fase else None}


async def _sequencia_dias(pool, uid) -> int:
    """Dias seguidos (até hoje ou ontem) com alguma atividade de estudo."""
    rows = await pool.fetch(
        """
        SELECT DISTINCT d FROM (
          SELECT (created_at AT TIME ZONE 'America/Sao_Paulo')::date AS d FROM oab_respostas WHERE usuario_id = $1
          UNION
          SELECT (created_at AT TIME ZONE 'America/Sao_Paulo')::date FROM atividades_usuario WHERE usuario_id = $1
        ) x WHERE d >= CURRENT_DATE - 120 ORDER BY d DESC
        """,
        uid,
    )
    dias = [r["d"] for r in rows]
    if not dias:
        return 0
    hoje = datetime.now(timezone(timedelta(hours=-3))).date()
    if dias[0] < hoje - timedelta(days=1):
        return 0
    seq, esperado = 0, dias[0]
    for d in dias:
        if d == esperado:
            seq += 1
            esperado = d - timedelta(days=1)
        else:
            break
    return seq


async def resumo_usuario(pool, uid, role: str = "aluno", limite_timeline: int = 60) -> dict[str, Any]:
    """Payload completo do histórico de um usuário."""
    # ── Questões ──────────────────────────────────────────────────────────
    k = await pool.fetchrow(
        """
        SELECT COUNT(*) AS total,
               COUNT(*) FILTER (WHERE correta) AS acertos,
               ROUND(AVG(tempo_segundos) FILTER (WHERE tempo_segundos > 0 AND tempo_segundos < 3600))::int AS tempo_medio,
               COUNT(DISTINCT (created_at AT TIME ZONE 'America/Sao_Paulo')::date)
                 FILTER (WHERE created_at > NOW() - INTERVAL '30 days') AS dias_ativos_30d,
               MAX(created_at) AS ultima
        FROM oab_respostas WHERE usuario_id = $1
        """,
        uid,
    )
    total, acertos = k["total"] or 0, k["acertos"] or 0

    area_rows = await pool.fetch(
        """SELECT disciplina_id AS area_id, COUNT(*) AS total, COUNT(*) FILTER (WHERE correta) AS acertos
           FROM oab_respostas WHERE usuario_id = $1 AND disciplina_id IS NOT NULL GROUP BY disciplina_id""",
        uid,
    )
    por_area_map = {r["area_id"]: (r["total"], r["acertos"]) for r in area_rows}
    por_area = []
    for aid, nome in AREAS_TEGO.items():
        t, a = por_area_map.get(aid, (0, 0))
        por_area.append({"area_id": aid, "nome": nome, "total": t, "acertos": a, "taxa": _taxa(a, t),
                         "questoes_prova": QTD_PROVA[aid]})

    # Projeção de acertos na prova: taxa de cada disciplina × nº de questões dela (sem dados = 0)
    projecao = round(sum(QTD_PROVA[a["area_id"]] * (a["taxa"] or 0) / 100 for a in por_area), 1)
    grandes_areas = {"projecao_acertos": projecao, "meta_acertos": 40, "atingiu_meta": projecao >= 40}

    # Evolução semanal (últimas 8 semanas)
    evo = await pool.fetch(
        """SELECT date_trunc('week', created_at AT TIME ZONE 'America/Sao_Paulo')::date AS semana,
                  COUNT(*) AS total, COUNT(*) FILTER (WHERE correta) AS acertos
           FROM oab_respostas WHERE usuario_id = $1 AND created_at > NOW() - INTERVAL '56 days'
           GROUP BY 1 ORDER BY 1""",
        uid,
    )
    evolucao = [{"semana": r["semana"].isoformat(), "total": r["total"], "acertos": r["acertos"],
                 "taxa": _taxa(r["acertos"], r["total"])} for r in evo]

    # ── Comparação com a turma (anônima) ────────────────────────────────
    turma = await pool.fetch(
        """SELECT usuario_id, COUNT(*) FILTER (WHERE correta) * 100.0 / COUNT(*) AS taxa
           FROM oab_respostas GROUP BY usuario_id HAVING COUNT(*) >= 10"""
    )
    comparacao = {"alunos_na_comparacao": len(turma), "media_turma": None, "percentil": None}
    if turma:
        taxas = [float(r["taxa"]) for r in turma]
        comparacao["media_turma"] = round(sum(taxas) / len(taxas), 1)
        minha = next((float(r["taxa"]) for r in turma if str(r["usuario_id"]) == str(uid)), None)
        if minha is not None and len(taxas) > 1:
            abaixo = sum(1 for t in taxas if t < minha)
            comparacao["percentil"] = round(abaixo * 100.0 / (len(taxas) - 1))

    # ── 2ª fase ─────────────────────────────────────────────────────────
    f2 = await pool.fetch(
        """SELECT p.area_id, p.tipo, COUNT(*) AS n,
                  AVG(COALESCE(r.nota_final, r.nota_ia) / p.valor * 10) AS media10
           FROM oab_2f_respostas r JOIN oab_2f_propostas p ON p.id = r.proposta_id
           WHERE r.usuario_id = $1 AND r.status IN ('corrigida_ia', 'revisada')
           GROUP BY p.area_id, p.tipo""",
        uid,
    )
    pendentes_rev = await pool.fetchval(
        "SELECT COUNT(*) FROM oab_2f_respostas WHERE usuario_id = $1 AND status = 'corrigida_ia'", uid)
    seg = {"pecas": 0, "discursivas": 0, "media_pecas": None, "media_discursivas": None,
           "aguardando_mentor": pendentes_rev or 0, "por_area": []}
    por_area2: dict[int, dict] = {}
    soma = {"peca": [0.0, 0], "discursiva": [0.0, 0]}
    for r in f2:
        n, m = r["n"], float(r["media10"] or 0)
        soma[r["tipo"]][0] += m * n
        soma[r["tipo"]][1] += n
        d = por_area2.setdefault(r["area_id"], {"area_id": r["area_id"], "nome": NOMES_2F.get(r["area_id"]),
                                               "pecas": 0, "discursivas": 0})
        d["pecas" if r["tipo"] == "peca" else "discursivas"] += n
    seg["pecas"], seg["discursivas"] = soma["peca"][1], soma["discursiva"][1]
    if soma["peca"][1]:
        seg["media_pecas"] = round(soma["peca"][0] / soma["peca"][1], 1)
    if soma["discursiva"][1]:
        seg["media_discursivas"] = round(soma["discursiva"][0] / soma["discursiva"][1], 1)
    seg["por_area"] = list(por_area2.values())
    sims2 = await pool.fetch(
        """SELECT id, area_id, status, nota_final, aprovado, COALESCE(entregue_em, created_at) AS data
           FROM oab_2f_simulados WHERE usuario_id = $1 AND status IN ('entregue','corrigido')
           ORDER BY created_at DESC LIMIT 20""", uid)
    seg["simulados"] = [{"id": str(s2["id"]), "area": NOMES_2F.get(s2["area_id"]), "status": s2["status"],
                         "nota": float(s2["nota_final"]) if s2["nota_final"] is not None else None,
                         "aprovado": s2["aprovado"], "data": s2["data"].isoformat()} for s2 in sims2]

    # ── Mentoria (aulas assistidas) ─────────────────────────────────────
    aulas = await pool.fetch(
        """SELECT a.id, a.titulo, a.data_aula, a.status, a.duracao_min, u.nome AS professor_nome
           FROM aulas_mentoria a LEFT JOIN usuarios u ON u.id = a.professor_id
           WHERE a.usuario_id = $1 ORDER BY a.data_aula DESC LIMIT 20""",
        uid,
    )
    total_aulas = await pool.fetchval(
        "SELECT COUNT(*) FROM aulas_mentoria WHERE usuario_id = $1 AND status = 'assistida'", uid
    )

    # Contagem por tipo de atividade
    ativ = await pool.fetch(
        "SELECT tipo, COUNT(*) AS n FROM atividades_usuario WHERE usuario_id = $1 GROUP BY tipo", uid
    )
    contagem = {r["tipo"]: r["n"] for r in ativ}

    # ── Simulados da 1ª fase ─────────────────────────────────────────────
    sims_rows = await pool.fetch(
        """SELECT id, modo, disciplina_id, total_questoes, total_respondidas, total_acertos, nota_percentual, aprovado,
                  COALESCE(concluido_em, created_at) AS created_at
           FROM oab_simulados WHERE usuario_id = $1 AND status = 'concluido'
           ORDER BY created_at DESC LIMIT 20""",
        uid,
    )
    sims = [{**dict(r), "nota_percentual": float(r["nota_percentual"]) if r["nota_percentual"] is not None else None,
             "disciplina": AREAS_TEGO.get(r["disciplina_id"]) if r["disciplina_id"] else None} for r in sims_rows]

    # ── Linha do tempo ───────────────────────────────────────────────────
    timeline_rows = await pool.fetch(
        """
        SELECT * FROM (
          SELECT 'questao' AS tipo, r.created_at, r.disciplina_id AS area_id, r.topico,
                 COALESCE(q.enunciado, r.topico) AS titulo,
                 jsonb_build_object('resposta', r.resposta, 'gabarito', r.gabarito, 'questao_id', r.questao_id,
                                    'correta', r.correta, 'tempo_segundos', r.tempo_segundos,
                                    'fundamento', q.fundamento) AS detalhe
          FROM oab_respostas r LEFT JOIN oab_questoes q ON q.id = r.questao_id
          WHERE r.usuario_id = $1 AND r.simulado_id IS NULL
          UNION ALL
          SELECT tipo, created_at, area_id, topico, titulo, detalhe
          FROM atividades_usuario WHERE usuario_id = $1 AND tipo <> 'sala_entrada'
          UNION ALL
          SELECT 'aula' AS tipo, a.data_aula, NULL, a.assunto, a.titulo,
                 jsonb_build_object('status', a.status, 'professor', u.nome)
          FROM aulas_mentoria a LEFT JOIN usuarios u ON u.id = a.professor_id
          WHERE a.usuario_id = $1
        ) t ORDER BY created_at DESC LIMIT $2
        """,
        uid, limite_timeline,
    )
    timeline = []
    for r in timeline_rows:
        det = r["detalhe"]
        if isinstance(det, str):
            try:
                det = json.loads(det)
            except Exception:
                det = {}
        titulo = r["titulo"] or ""
        timeline.append({
            "tipo": r["tipo"], "data": r["created_at"].isoformat(),
            "area_id": r["area_id"], "area": AREAS_TEGO.get(r["area_id"]) if r["area_id"] else None,
            "topico": r["topico"], "titulo": titulo[:160] + ("…" if len(titulo) > 160 else ""),
            "detalhe": det or {},
        })

    crono = await pool.fetchrow(
        """SELECT semana_inicio, plano FROM cronogramas
           WHERE usuario_id = $1 AND semana_inicio = date_trunc('week', CURRENT_DATE)::date""", uid)
    cronograma = None
    if crono:
        plano = crono["plano"]
        if isinstance(plano, str):
            plano = json.loads(plano)
        tarefas = (plano or {}).get("tarefas", [])
        cronograma = {"semana_inicio": crono["semana_inicio"].isoformat(), "tarefas": len(tarefas),
                      "concluidas": sum(1 for t in tarefas if t.get("concluida"))}

    payload: dict[str, Any] = {
        "kpis": {
            "questoes": total, "acertos": acertos, "taxa": _taxa(acertos, total),
            "tempo_medio_segundos": k["tempo_medio"], "dias_ativos_30d": k["dias_ativos_30d"] or 0,
            "sequencia_dias": await _sequencia_dias(pool, uid),
            "ultima_atividade": k["ultima"].isoformat() if k["ultima"] else None,
            "resumos": contagem.get("resumo", 0), "pecas": seg["pecas"], "discursivas": seg["discursivas"],
            "aulas_assistidas": total_aulas or 0,
        },
        "por_area": por_area,
        "projecao": grandes_areas,
        "segunda_fase": seg,
        "evolucao_semanal": evolucao,
        "comparacao_turma": comparacao,
        "aulas": [{**dict(a), "id": str(a["id"]), "data_aula": a["data_aula"].isoformat()} for a in aulas],
        "simulados": [{**s1, "id": str(s1["id"]), "created_at": s1["created_at"].isoformat()} for s1 in sims],
        "cronograma_semana": cronograma,
        "timeline": timeline,
        "preferencias": await _preferencias(pool, uid),
    }

    if role in ROLES_DOCENTES:
        payload["docencia"] = await _resumo_docencia(pool, uid)
        payload["docencia"]["correcoes_feitas"] = await pool.fetchval(
            "SELECT COUNT(*) FROM oab_2f_respostas WHERE revisado_por = $1", uid) or 0
    return payload


async def _resumo_docencia(pool, uid) -> dict[str, Any]:
    """O que o professor/mentor conduziu: salas, presenças, alunos e anotações."""
    salas = await pool.fetch(
        """SELECT s.id, s.nome, s.jitsi_room_id, s.created_at,
                  COUNT(a.id) AS presencas, COUNT(DISTINCT a.usuario_id) AS participantes
           FROM salas_mentoria s LEFT JOIN aulas_mentoria a ON a.sala_id = s.id AND a.usuario_id <> s.criada_por
           WHERE s.criada_por = $1 GROUP BY s.id ORDER BY s.created_at DESC LIMIT 30""",
        uid,
    )
    tot = await pool.fetchrow(
        """SELECT COUNT(*) AS presencas, COUNT(DISTINCT usuario_id) AS alunos
           FROM aulas_mentoria WHERE professor_id = $1 AND usuario_id <> $1""",
        uid,
    )
    anot = await pool.fetchval("SELECT COUNT(*) FROM mentoria_anotacoes WHERE autor_id = $1", uid)
    return {
        "salas_criadas": len(salas),
        "presencas_recebidas": tot["presencas"] or 0,
        "alunos_atendidos": tot["alunos"] or 0,
        "anotacoes_feitas": anot or 0,
        "salas": [{"id": str(s["id"]), "nome": s["nome"], "jitsi_room_id": s["jitsi_room_id"],
                   "created_at": s["created_at"].isoformat(), "presencas": s["presencas"],
                   "participantes": s["participantes"]} for s in salas],
    }


async def pode_ver_aluno(pool, viewer: dict, aluno_id) -> bool:
    """Admin vê todos; professor/mentor só alunos que estão numa turma em que ele é docente."""
    if viewer["role"] == "admin":
        return True
    if viewer["role"] not in ROLES_DOCENTES:
        return False
    return bool(await pool.fetchval(
        """SELECT 1 FROM turma_membros a JOIN turma_membros d ON d.turma_id = a.turma_id
           WHERE a.usuario_id = $1 AND a.papel = 'aluno' AND d.usuario_id = $2 AND d.papel = 'docente' LIMIT 1""",
        aluno_id, viewer["id"]))


async def lista_alunos(pool, viewer: Optional[dict] = None, turma_id: Optional[str] = None) -> list[dict[str, Any]]:
    """Alunos ativos com indicadores-chave — admin vê todos; docente vê os das suas turmas."""
    filtros, args = [], []
    if viewer is not None and viewer["role"] != "admin":
        args.append(viewer["id"])
        filtros.append(f"""u.id IN (SELECT a.usuario_id FROM turma_membros a JOIN turma_membros d ON d.turma_id = a.turma_id
                                   WHERE a.papel = 'aluno' AND d.papel = 'docente' AND d.usuario_id = ${len(args)})""")
    if turma_id:
        args.append(turma_id)
        filtros.append(f"u.id IN (SELECT usuario_id FROM turma_membros WHERE turma_id = ${len(args)}::uuid AND papel = 'aluno')")
    extra = (" AND " + " AND ".join(filtros)) if filtros else ""
    turmas_rows = await pool.fetch(
        """SELECT m.usuario_id, array_agg(t.nome ORDER BY t.nome) AS nomes
           FROM turma_membros m JOIN turmas t ON t.id = m.turma_id WHERE m.papel = 'aluno' GROUP BY m.usuario_id""")
    turmas_por_aluno = {str(r["usuario_id"]): list(r["nomes"]) for r in turmas_rows}
    rows = await pool.fetch(
        f"""
        SELECT u.id, u.nome, u.email, u.role, u.created_at,
               COALESCE(r.total, 0) AS questoes, COALESCE(r.acertos, 0) AS acertos,
               r.ultima_resposta, a.ultima_atividade,
               COALESCE(au.aulas, 0) AS aulas,
               COALESCE(f.pendentes, 0) AS correcoes_pendentes
        FROM usuarios u
        LEFT JOIN (SELECT usuario_id, COUNT(*) AS total, COUNT(*) FILTER (WHERE correta) AS acertos,
                          MAX(created_at) AS ultima_resposta
                   FROM oab_respostas GROUP BY usuario_id) r ON r.usuario_id = u.id
        LEFT JOIN (SELECT usuario_id, MAX(created_at) AS ultima_atividade
                   FROM atividades_usuario GROUP BY usuario_id) a ON a.usuario_id = u.id
        LEFT JOIN (SELECT usuario_id, COUNT(*) AS aulas FROM aulas_mentoria
                   WHERE status = 'assistida' GROUP BY usuario_id) au ON au.usuario_id = u.id
        LEFT JOIN (SELECT usuario_id, COUNT(*) AS pendentes FROM oab_2f_respostas
                   WHERE status = 'corrigida_ia' GROUP BY usuario_id) f ON f.usuario_id = u.id
        WHERE u.role = 'aluno' AND u.ativo = true{extra}
        ORDER BY u.nome
        """, *args
    )
    agora = datetime.now(timezone.utc)
    alunos = []
    for r in rows:
        ultima = max([d for d in (r["ultima_resposta"], r["ultima_atividade"]) if d], default=None)
        dias_sem = (agora - ultima).days if ultima else None
        taxa = _taxa(r["acertos"], r["questoes"])
        alertas = []
        if ultima is None:
            alertas.append("Ainda não começou a estudar")
        elif dias_sem is not None and dias_sem >= 7:
            alertas.append(f"{dias_sem} dias sem estudar")
        if taxa is not None and r["questoes"] >= 10 and taxa < META_APROVACAO:
            alertas.append(f"Acerto abaixo de {int(META_APROVACAO)}%")
        alunos.append({
            "id": str(r["id"]), "nome": r["nome"], "email": r["email"],
            "questoes": r["questoes"], "acertos": r["acertos"], "taxa": taxa,
            "aulas": r["aulas"], "correcoes_pendentes": r["correcoes_pendentes"],
            "ultima_atividade": ultima.isoformat() if ultima else None,
            "dias_sem_estudar": dias_sem, "alertas": alertas,
            "turmas": turmas_por_aluno.get(str(r["id"]), []),
        })
    return alunos
