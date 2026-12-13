"""
Simulados da 1ª fase do OAB Fácil.

- completo: 80 questões na ordem da prova (Ética → Processo do Trabalho), 5 horas.
- materia: só uma disciplina, 5 a 40 questões, no ritmo da prova (3 min 45 s por questão).
- personalizado: 20 ou 40 questões de todas as disciplinas, proporcionais à prova.

Questões vêm do banco; o que faltar é gerado pela IA em lotes, em segundo plano.
Se a IA estiver fora do ar, o simulado usa questões que o aluno já viu antes de desistir.
"""
import asyncio
import json
import logging
import math
from typing import Any, Optional

from app.services.oab import DISCIPLINAS, QTD_PROVA, gerar_questoes

logger = logging.getLogger(__name__)

SEGUNDOS_POR_QUESTAO = 300 * 60 / 80          # 3 min 45 s, o ritmo da prova
QTD_MATERIA = (5, 10, 15, 20, 30, 40)
QTD_PERSONALIZADO = (20, 40, 80)
LOTE = 5
PARALELO = 3


def minutos_para(total: int) -> int:
    return max(5, math.ceil(total * SEGUNDOS_POR_QUESTAO / 60))


def distribuir(total: int) -> dict[int, int]:
    """Reparte 'total' questões entre as disciplinas, proporcional ao peso na prova (maior resto)."""
    if total == 80:
        return dict(QTD_PROVA)
    exato = {d: total * q / 80 for d, q in QTD_PROVA.items()}
    cota = {d: int(v) for d, v in exato.items()}
    for d in sorted(exato, key=lambda x: exato[x] - cota[x], reverse=True)[: total - sum(cota.values())]:
        cota[d] += 1
    return {d: n for d, n in cota.items() if n > 0}


async def _ineditas(pool, uid, disc: int) -> int:
    return await pool.fetchval(
        """SELECT COUNT(*) FROM oab_questoes q WHERE q.disciplina_id = $2 AND q.ativo
             AND NOT EXISTS (SELECT 1 FROM oab_respostas r WHERE r.usuario_id = $1 AND r.questao_id = q.id)""",
        uid, disc)


async def selecionar(pool, uid, disc: int, n: int, usadas: set) -> list:
    """Primeiro as inéditas para o aluno, depois as que ele errou, por fim as que acertou."""
    rows = await pool.fetch(
        """SELECT q.id,
                  COALESCE(MAX(CASE WHEN r.correta THEN 2 ELSE 1 END), 0) AS vista
           FROM oab_questoes q
           LEFT JOIN oab_respostas r ON r.questao_id = q.id AND r.usuario_id = $1
           WHERE q.disciplina_id = $2 AND q.ativo
           GROUP BY q.id ORDER BY vista, random() LIMIT $3""",
        uid, disc, n + len(usadas) + 5)
    out = []
    for r in rows:
        if r["id"] in usadas:
            continue
        out.append(r["id"])
        if len(out) >= n:
            break
    return out


_TAREFAS: dict[str, asyncio.Task] = {}


def preparo_em_andamento(sid: str) -> bool:
    t = _TAREFAS.get(str(sid))
    return bool(t and not t.done())


def cancelar_preparo(sid: str) -> None:
    t = _TAREFAS.pop(str(sid), None)
    if t and not t.done():
        t.cancel()


def disparar_preparo(pool, sid: str, uid) -> None:
    if not preparo_em_andamento(sid):
        _TAREFAS[str(sid)] = asyncio.create_task(preparar(pool, sid, uid))


async def _status(pool, sid, **campos):
    await pool.execute(
        "UPDATE oab_simulados SET preparo = preparo || $2::jsonb, atualizado_em = NOW() WHERE id = $1",
        sid, json.dumps(campos))


async def preparar(pool, sid, uid) -> None:
    try:
        s = await pool.fetchrow("SELECT * FROM oab_simulados WHERE id = $1", sid)
        if s["modo"] == "materia":
            plano = {s["disciplina_id"]: s["total_questoes"]}
        else:
            plano = distribuir(s["total_questoes"])

        # 1) gera pela IA o que faltar de questões inéditas
        faltas = {}
        for d, n in plano.items():
            ined = await _ineditas(pool, uid, d)
            if ined < n:
                faltas[d] = n - ined
        a_gerar = sum(faltas.values())
        await _status(pool, sid, etapa="gerando" if a_gerar else "montando", a_gerar=a_gerar, geradas=0)
        if a_gerar:
            sem = asyncio.Semaphore(PARALELO)
            geradas = 0
            trava = asyncio.Lock()

            async def lote(d, n):
                nonlocal geradas
                async with sem:
                    try:
                        ok = await asyncio.wait_for(gerar_questoes(pool, d, n), timeout=150)
                    except Exception as exc:
                        logger.warning("Lote da disciplina %s falhou: %s", d, exc)
                        ok = 0
                async with trava:
                    geradas += ok
                    await _status(pool, sid, geradas=geradas)

            tarefas = []
            for d, falta in faltas.items():
                pedir = falta + max(1, falta // 5)
                while pedir > 0:
                    tarefas.append(lote(d, min(LOTE, pedir)))
                    pedir -= LOTE
            await asyncio.gather(*tarefas)

        # 2) monta na ordem da prova (disciplinas em sequência, como no caderno da FGV)
        await _status(pool, sid, etapa="montando")
        usadas: set = set()
        itens = []
        faltando = 0
        ordem_disc = [d[0] for d in DISCIPLINAS if d[0] in plano]
        for d in ordem_disc:
            ids = await selecionar(pool, uid, d, plano[d], usadas)
            faltando += plano[d] - len(ids)
            for q in ids:
                usadas.add(q)
                itens.append((q, d))
        pedido = sum(plano.values())
        if len(itens) < min(5, pedido):
            await pool.execute(
                """UPDATE oab_simulados SET status='erro', atualizado_em=NOW(), preparo = preparo || $2::jsonb
                   WHERE id=$1""",
                sid, json.dumps({"etapa": "erro", "mensagem":
                    f"Faltaram {faltando} questões no banco e a IA não conseguiu gerar agora. Tente de novo em alguns minutos."}))
            return
        if faltando:
            await _status(pool, sid, aviso=f"O banco tinha {len(itens)} das {pedido} questões pedidas e a IA não "
                                           f"completou agora; o simulado ficou com {len(itens)} questões.")
        async with pool.acquire() as con:
            async with con.transaction():
                await con.execute("DELETE FROM oab_simulado_itens WHERE simulado_id = $1", sid)
                await con.executemany(
                    "INSERT INTO oab_simulado_itens (simulado_id, ordem, questao_id, disciplina_id) VALUES ($1,$2,$3,$4)",
                    [(sid, i + 1, q, d) for i, (q, d) in enumerate(itens)])
                await con.execute(
                    """UPDATE oab_simulados SET status='pronto', total_questoes=$2, minutos=$3, atualizado_em=NOW(),
                              preparo = preparo || '{"etapa":"pronto"}'::jsonb WHERE id=$1""",
                    sid, len(itens), minutos_para(len(itens)) if s["modo"] != "completo" else 300)
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        logger.exception("Falha ao preparar simulado %s", sid)
        try:
            await pool.execute(
                "UPDATE oab_simulados SET status='erro', preparo = preparo || $2::jsonb WHERE id=$1",
                sid, json.dumps({"etapa": "erro", "mensagem": f"Erro ao preparar: {exc}"[:300]}))
        except Exception:
            pass
    finally:
        _TAREFAS.pop(str(sid), None)
