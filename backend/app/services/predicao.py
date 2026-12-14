"""
Dicas para passar — modelo preditivo do OAB Fácil.

Como funciona (explicável, sem caixa-preta):

1. Base histórica: incidência de temas por disciplina nos Exames 35 a 45 (fonte pública, data/incidencia_1fase.json)
   e das peças da 2ª fase (data/incidencia_2fase.json).
2. Provas da FGV importadas no banco (fonte='fgv', com o nome do exame): cada questão é classificada num tema e
   entra na contagem com peso maior quanto mais recente o exame (meia-vida de 4 exames). Assim a previsão se
   atualiza sozinha a cada prova cadastrada.
3. Para cada tema: participação esperada na disciplina (p) e número de questões da disciplina na prova (n).
   - questões esperadas = p × n
   - chance de cair pelo menos uma = 1 − (1 − p)^n
   - tendência: compara a participação nos exames importados mais recentes com a base histórica.
   - "está devendo": tema frequente na base que não apareceu nos últimos exames importados ganha um pequeno
     reforço (a FGV costuma voltar a ele).
4. Questões que voltam: questões da FGV de exames diferentes com texto muito parecido (similaridade de cosseno
   sobre palavras) são agrupadas — é a "mesma questão com pequenas mudanças".
5. Prioridade para o aluno: questões esperadas × (1 − taxa de acerto do aluno no tema).

É uma estimativa estatística a partir do histórico, não uma garantia do que vai cair.
"""
import asyncio
import json
import logging
import math
import re
import unicodedata
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from app.services.oab import DISCIPLINAS, NOMES, NOMES_2F, POR_SLUG, QTD_PROVA, TOPICOS

logger = logging.getLogger(__name__)

DATA = Path(__file__).resolve().parent.parent / "data"
MEIA_VIDA = 4.0            # exames
PESO_BASE = 11.0           # a base histórica vale como 11 exames de dados
REFORCO_DEVENDO = 0.15     # até +15% na participação de tema frequente que sumiu
LIMIAR_SIMILAR = 0.55

STOP = set("""a o e é de da do das dos em no na nos nas um uma uns umas para por com sem que se ao aos à às ou
como mais menos sobre entre seu sua seus suas ele ela eles elas foi ser são não sim pela pelo pelas pelos tem
teve há já este esta isso esse essa qual quais quando onde assinale afirmativa correta incorreta caso
segundo conforme lei art arts acordo foi sendo após antes então também ainda""".split())

ROMANOS = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", (t or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def tokens(t: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", _norm(t)) if len(w) > 2 and w not in STOP]


def numero_exame(nome: Optional[str]) -> Optional[int]:
    """'XLII Exame' → 42; '42º Exame' → 42; 'Exame 45' → 45."""
    if not nome:
        return None
    m = re.search(r"(?<!\d)(\d{1,3})(?!\d)", nome)
    if m:
        return int(m.group(1))
    m = re.search(r"\b([IVXLC]{1,8})\b", nome.upper())
    if not m:
        return None
    s, total, ant = m.group(1), 0, 0
    for ch in reversed(s):
        v = ROMANOS[ch]
        total += -v if v < ant else v
        ant = max(ant, v)
    return total or None


@lru_cache(maxsize=1)
def base_1fase() -> dict:
    dados = json.loads((DATA / "incidencia_1fase.json").read_text(encoding="utf-8"))
    validos = {d: set(ts) for d, ts in TOPICOS.items()}
    for t in dados["temas"]:
        t["disciplina_id"] = POR_SLUG[t["disciplina"]]
        t["topicos"] = [x for x in t["topicos"] if x in validos.get(t["disciplina_id"], set())]
        t["_tokens"] = set(tokens(t["tema"] + " " + " ".join(t["topicos"])))
    return dados


@lru_cache(maxsize=1)
def base_2fase() -> dict:
    return json.loads((DATA / "incidencia_2fase.json").read_text(encoding="utf-8"))


def classificar(disc: int, topico: Optional[str], enunciado: str) -> Optional[str]:
    """Tema da base em que a questão se encaixa: pelo tópico cadastrado ou, sem ele, pelas palavras."""
    temas = [t for t in base_1fase()["temas"] if t["disciplina_id"] == disc]
    if topico:
        for t in temas:
            if topico in t["topicos"] or _norm(topico) == _norm(t["tema"]):
                return t["tema"]
    tk = set(tokens((topico or "") + " " + enunciado))
    melhor, nota = None, 0
    for t in temas:
        s = len(tk & t["_tokens"])
        if s > nota:
            melhor, nota = t["tema"], s
    return melhor if nota >= 1 else None


def _cosseno(a: Counter, b: Counter, idf: dict) -> float:
    comum = set(a) & set(b)
    if not comum:
        return 0.0
    num = sum(a[w] * idf[w] * b[w] * idf[w] for w in comum)
    na = math.sqrt(sum((v * idf[w]) ** 2 for w, v in a.items()))
    nb = math.sqrt(sum((v * idf[w]) ** 2 for w, v in b.items()))
    return num / (na * nb) if na and nb else 0.0


def agrupar_repetidas(questoes: list[dict]) -> list[dict]:
    """Questões de exames diferentes com enunciado + alternativas muito parecidos."""
    if len(questoes) < 2:
        return []
    docs = [Counter(tokens(q["texto"])) for q in questoes]
    df = Counter(w for d in docs for w in d)
    n = len(docs)
    idf = {w: math.log((n + 1) / (c + 1)) + 1 for w, c in df.items()}
    pai = list(range(n))

    def raiz(i):
        while pai[i] != i:
            pai[i] = pai[pai[i]]
            i = pai[i]
        return i

    por_disc = defaultdict(list)
    for i, q in enumerate(questoes):
        por_disc[q["disciplina_id"]].append(i)
    for idx in por_disc.values():
        for x in range(len(idx)):
            for y in range(x + 1, len(idx)):
                i, j = idx[x], idx[y]
                if questoes[i]["exame_n"] == questoes[j]["exame_n"]:
                    continue
                if _cosseno(docs[i], docs[j], idf) >= LIMIAR_SIMILAR:
                    pai[raiz(i)] = raiz(j)
    grupos = defaultdict(list)
    for i in range(n):
        grupos[raiz(i)].append(questoes[i])
    saida = []
    for g in grupos.values():
        exames = {q["exame_n"] for q in g}
        if len(exames) < 2:
            continue
        g.sort(key=lambda q: q["exame_n"] or 0)
        saida.append({
            "disciplina": NOMES[g[0]["disciplina_id"]], "tema": g[0].get("tema"),
            "vezes": len(exames), "exames": [q["exame"] for q in g],
            "itens": [{"id": q["id"], "exame": q["exame"], "trecho": q["enunciado"][:280]} for q in g],
        })
    saida.sort(key=lambda x: (-x["vezes"], x["disciplina"]))
    return saida


async def desempenho(pool, usuario_id) -> dict:
    """Acertos do aluno por (disciplina, tópico)."""
    if not usuario_id:
        return {}
    return {(r["disciplina_id"], r["topico"]): (r["t"], r["a"]) for r in await pool.fetch(
        """SELECT disciplina_id, topico, COUNT(*) AS t, COUNT(*) FILTER (WHERE correta) AS a
           FROM oab_respostas WHERE usuario_id = $1 AND topico IS NOT NULL GROUP BY 1, 2""", usuario_id)}


async def calcular(pool, usuario_id=None) -> dict[str, Any]:
    """Faz o cruzamento. Sem usuario_id sai a parte geral (a que fica salva em oab_cruzamentos)."""
    rows = [dict(r) for r in await pool.fetch(
        """SELECT id, disciplina_id, topico, exame, enunciado, alternativa_a, alternativa_b, alternativa_c,
                  alternativa_d, fundamento
           FROM oab_questoes WHERE fonte = 'fgv' AND ativo""")]
    meu = await desempenho(pool, usuario_id)
    # comparar milhares de enunciados é CPU pura: roda fora do loop para não travar a API
    return await asyncio.to_thread(_montar, rows, meu)


def personalizar(dados: dict, meu: dict) -> dict:
    """Aplica o desempenho do aluno sobre um cruzamento salvo (sem refazer a estatística)."""
    todos = []
    for disc in dados["disciplinas"]:
        for t in disc["temas"]:
            tt = sum(meu.get((disc["id"], x), (0, 0))[0] for x in t["topicos"])
            aa = sum(meu.get((disc["id"], x), (0, 0))[1] for x in t["topicos"])
            t["minhas_respondidas"] = tt
            t["minha_taxa"] = round(aa * 100 / tt, 1) if tt else None
            t["pontos_em_jogo"] = round(t["questoes_esperadas"] * (1 - (t["minha_taxa"] or 0) / 100), 2)
            todos.append({**t, "disciplina": disc["nome"], "disciplina_id": disc["id"], "slug": disc["slug"]})
    por = {(a["disciplina_id"], a["tema"]): a for a in todos}
    dados["apostas"] = [por.get((a["disciplina_id"], a["tema"]), a) for a in dados["apostas"]]
    dados["prioridades_para_voce"] = sorted(todos, key=lambda x: -x["pontos_em_jogo"])[:10]
    return dados


def _montar(rows: list[dict], meu: dict) -> dict[str, Any]:
    base = base_1fase()
    fgv = []
    for r in rows:
        n = numero_exame(r["exame"])
        tema = classificar(r["disciplina_id"], r["topico"], r["enunciado"])
        fgv.append({"id": str(r["id"]), "disciplina_id": r["disciplina_id"], "exame": r["exame"] or "?", "exame_n": n,
                    "tema": tema, "enunciado": r["enunciado"], "fundamento": r["fundamento"],
                    "texto": " ".join([r["enunciado"], r["alternativa_a"], r["alternativa_b"], r["alternativa_c"], r["alternativa_d"]])})
    exames = sorted({q["exame_n"] for q in fgv if q["exame_n"]})
    ultimo = exames[-1] if exames else None
    recentes = set(exames[-3:])

    # pesos por exame (mais recente pesa mais)
    def peso(n):
        return 0.5 ** ((ultimo - n) / MEIA_VIDA) if ultimo and n else 0.0

    contagem_fgv = defaultdict(lambda: defaultdict(float))     # disc → tema → peso
    total_fgv = defaultdict(float)
    recente_cnt = defaultdict(lambda: defaultdict(int))
    ultima_vez: dict[tuple, int] = {}
    for q in fgv:
        if not q["tema"] or not q["exame_n"]:
            continue
        w = peso(q["exame_n"])
        contagem_fgv[q["disciplina_id"]][q["tema"]] += w
        total_fgv[q["disciplina_id"]] += w
        if q["exame_n"] in recentes:
            recente_cnt[q["disciplina_id"]][q["tema"]] += 1
        k = (q["disciplina_id"], q["tema"])
        ultima_vez[k] = max(ultima_vez.get(k, 0), q["exame_n"])

    disciplinas = []
    apostas = []
    for did, slug, nome, n_prova in DISCIPLINAS:
        temas = [t for t in base["temas"] if t["disciplina_id"] == did]
        conhecidos = [t for t in temas if t["ocorrencias"] is not None]
        soma_base = sum(t["ocorrencias"] for t in conhecidos) or 1
        # temas sem contagem na fonte recebem a menor contagem conhecida da disciplina
        minimo = min((t["ocorrencias"] for t in conhecidos), default=1)
        soma_total = soma_base + minimo * (len(temas) - len(conhecidos))
        itens = []
        for t in temas:
            occ = t["ocorrencias"] if t["ocorrencias"] is not None else minimo
            p_base = occ / soma_total
            w_fgv = contagem_fgv[did].get(t["tema"], 0.0)
            tot = total_fgv.get(did, 0.0)
            if tot > 0:
                p = (p_base * PESO_BASE + (w_fgv / tot) * tot) / (PESO_BASE + tot)
            else:
                p = p_base
            # tema frequente que sumiu dos últimos exames importados
            devendo = False
            tem_recente = sum(recente_cnt[did].values()) >= 2   # só julga a disciplina com provas recentes cadastradas
            if tem_recente and p_base >= 1.0 / max(1, len(temas)) and recente_cnt[did].get(t["tema"], 0) == 0:
                p *= 1 + REFORCO_DEVENDO
                devendo = True
            tendencia = "estável"
            if tot > 0 and len(recentes) >= 2:
                p_rec = recente_cnt[did].get(t["tema"], 0) / max(1, sum(recente_cnt[did].values()))
                if p_rec > p_base * 1.3:
                    tendencia = "subindo"
                elif p_rec < p_base * 0.6:
                    tendencia = "caindo"
            # desempenho do aluno nos tópicos ligados ao tema
            tt = sum(meu.get((did, x), (0, 0))[0] for x in t["topicos"])
            aa = sum(meu.get((did, x), (0, 0))[1] for x in t["topicos"])
            itens.append({
                "tema": t["tema"], "ocorrencias_base": t["ocorrencias"], "_p": p, "tendencia": tendencia,
                "devendo": devendo, "ultima_vez": ultima_vez.get((did, t["tema"])),
                "topicos": t["topicos"], "minhas_respondidas": tt,
                "minha_taxa": round(aa * 100 / tt, 1) if tt else None,
            })
        soma_p = sum(i["_p"] for i in itens) or 1
        for i in itens:
            p = i.pop("_p") / soma_p
            i["participacao"] = round(p * 100, 1)
            i["questoes_esperadas"] = round(p * n_prova, 2)
            i["chance"] = round((1 - (1 - p) ** n_prova) * 100)
            dominio = (i["minha_taxa"] or 0) / 100
            i["pontos_em_jogo"] = round(i["questoes_esperadas"] * (1 - dominio), 2)
            apostas.append({**i, "disciplina": nome, "disciplina_id": did, "slug": slug})
        itens.sort(key=lambda x: -x["chance"])
        disciplinas.append({"id": did, "slug": slug, "nome": nome, "questoes_prova": n_prova, "temas": itens})

    apostas.sort(key=lambda x: (-x["questoes_esperadas"], -x["chance"]))
    prioridades = sorted(apostas, key=lambda x: -x["pontos_em_jogo"])[:10]

    # ── artigos que mais aparecem nas provas importadas ───────────────────
    arts = Counter()
    for q in fgv:
        for parte in re.split(r";|\n", q["fundamento"] or ""):
            parte = re.sub(r"\s+", " ", parte).strip(" .")
            if re.search(r"\b(art|arts|artigo|súmula|sumula|tema)\b", parte, re.I) and len(parte) <= 90:
                arts[parte[0].upper() + parte[1:]] += 1

    # ── 2ª fase ───────────────────────────────────────────────────────────
    b2 = base_2fase()
    seg = []
    for a in b2["areas"]:
        total = sum(p["ocorrencias"] for p in a["pecas"]) or 1
        pecas = [{"peca": p["peca"], "ocorrencias": p["ocorrencias"], "participacao": round(p["ocorrencias"] * 100 / total, 1),
                  "ultima": _norm(p["peca"]) == _norm(a["ultima_peca"])} for p in a["pecas"]]
        pecas.sort(key=lambda x: -x["ocorrencias"])
        area_id = next((i for i, n in NOMES_2F.items() if _norm(n).endswith(_norm(a["area"]))), None)
        seg.append({"area": NOMES_2F.get(area_id, a["area"]), "area_id": area_id, "ultima_peca": a["ultima_peca"],
                    "pecas": pecas[:6]})

    return {
        "aviso": "Previsão estatística feita a partir do histórico de provas. Ajuda a priorizar, mas não garante o que vai cair.",
        "base": {"fonte_1fase": base["fonte"], "fonte_2fase": b2["fonte"], "ultimo_exame_2fase": b2["ultimo_exame"],
                 "provas_importadas": len(exames), "exames_importados": exames,
                 "questoes_fgv": len(fgv), "questoes_fgv_classificadas": sum(1 for q in fgv if q["tema"])},
        "apostas": apostas[:15],
        "prioridades_para_voce": prioridades,
        "disciplinas": disciplinas,
        "repetidas": agrupar_repetidas([q for q in fgv if q["exame_n"]])[:40],
        "artigos_mais_cobrados": [{"artigo": a, "vezes": n} for a, n in arts.most_common(15)],
        "segunda_fase": seg,
    }
