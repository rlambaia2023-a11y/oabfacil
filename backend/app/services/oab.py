"""
OAB Fácil — dados do Exame de Ordem, banco de questões e geração pela IA.

1ª fase: 80 questões de 4 alternativas, 20 disciplinas, 5 horas, aprovação com 40 acertos.
2ª fase: 1 peça (5,0) + 4 questões discursivas (1,25 cada), 5 horas, aprovação com 6,0.
A distribuição por disciplina segue a das provas recentes da FGV (o edital não fixa números).
"""
import hashlib
import json
import logging
import random
import re
from pathlib import Path
from typing import Optional

from app.services.ia import gerar_resposta

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# id, slug, nome, questões na prova (ordem da prova)
DISCIPLINAS: list[tuple[int, str, str, int]] = [
    (1,  "etica",           "Ética Profissional (Estatuto, Regulamento e Código de Ética)", 8),
    (2,  "filosofia",       "Filosofia do Direito", 2),
    (3,  "constitucional",  "Direito Constitucional", 6),
    (4,  "eleitoral",       "Direito Eleitoral", 2),
    (5,  "direitos-humanos","Direitos Humanos", 2),
    (6,  "internacional",   "Direito Internacional", 2),
    (7,  "financeiro",      "Direito Financeiro", 2),
    (8,  "tributario",      "Direito Tributário", 5),
    (9,  "administrativo",  "Direito Administrativo", 5),
    (10, "ambiental",       "Direito Ambiental", 2),
    (11, "civil",           "Direito Civil", 6),
    (12, "eca",             "Estatuto da Criança e do Adolescente", 2),
    (13, "consumidor",      "Direito do Consumidor", 2),
    (14, "empresarial",     "Direito Empresarial", 4),
    (15, "processo-civil",  "Direito Processual Civil", 6),
    (16, "penal",           "Direito Penal", 6),
    (17, "processo-penal",  "Direito Processual Penal", 6),
    (18, "previdenciario",  "Direito Previdenciário", 2),
    (19, "trabalho",        "Direito do Trabalho", 5),
    (20, "processo-trabalho","Direito Processual do Trabalho", 5),
]
assert sum(d[3] for d in DISCIPLINAS) == 80

NOMES = {d[0]: d[2] for d in DISCIPLINAS}
POR_SLUG = {d[1]: d[0] for d in DISCIPLINAS}
QTD_PROVA = {d[0]: d[3] for d in DISCIPLINAS}

AREAS_2F: list[tuple[int, str, str]] = [
    (1, "administrativo", "Direito Administrativo"),
    (2, "civil",          "Direito Civil"),
    (3, "constitucional", "Direito Constitucional"),
    (4, "empresarial",    "Direito Empresarial"),
    (5, "penal",          "Direito Penal"),
    (6, "trabalho",       "Direito do Trabalho"),
    (7, "tributario",     "Direito Tributário"),
]
NOMES_2F = {a[0]: a[2] for a in AREAS_2F}

PRIMEIRA_FASE = {"questoes": 80, "minutos": 300, "minimo_acertos": 40}
SEGUNDA_FASE = {"minutos": 300, "valor_peca": 5.0, "valor_questao": 1.25, "nota_minima": 6.0}

# Temas mais cobrados — dão variedade às questões e roteiro aos resumos
TOPICOS: dict[int, list[str]] = {
    1: ["inscrição na OAB e requisitos", "incompatibilidades e impedimentos", "honorários advocatícios",
        "sociedade de advogados", "infrações e sanções disciplinares", "processo disciplinar",
        "direitos e prerrogativas do advogado", "publicidade na advocacia", "mandato e substabelecimento",
        "sigilo profissional", "advogado empregado", "órgãos da OAB e eleições"],
    2: ["positivismo jurídico (Kelsen, Hart)", "jusnaturalismo", "justiça em Aristóteles", "Rawls e a justiça como equidade",
        "Dworkin: princípios e regras", "realismo jurídico", "hermenêutica e interpretação", "Bobbio e a teoria do ordenamento"],
    3: ["direitos e garantias fundamentais", "remédios constitucionais", "controle de constitucionalidade",
        "organização do Estado e competências", "processo legislativo", "Poder Judiciário e CNJ",
        "nacionalidade", "direitos políticos", "intervenção federal", "estado de defesa e de sítio",
        "poder constituinte", "funções essenciais à Justiça"],
    4: ["condições de elegibilidade", "inelegibilidades (LC 64/90)", "propaganda eleitoral", "partidos políticos",
        "Justiça Eleitoral e competências", "crimes eleitorais", "ações eleitorais (AIJE, AIME, RCED)"],
    5: ["sistema interamericano de direitos humanos", "Convenção Americana (Pacto de San José)", "sistema global da ONU",
        "incorporação de tratados de direitos humanos", "Corte Interamericana", "direitos humanos e grupos vulneráveis"],
    6: ["fontes do direito internacional", "tratados internacionais (Convenção de Viena)", "imunidade de jurisdição",
        "nacionalidade e estrangeiros (Lei de Migração)", "LINDB e conflito de leis", "homologação de sentença estrangeira",
        "cooperação jurídica internacional"],
    7: ["orçamento público (PPA, LDO, LOA)", "receita pública", "despesa pública", "Lei de Responsabilidade Fiscal",
        "precatórios", "crédito público e operações de crédito", "fiscalização financeira e Tribunal de Contas"],
    8: ["limitações ao poder de tributar", "imunidades tributárias", "espécies tributárias", "obrigação tributária",
        "crédito tributário: constituição e lançamento", "suspensão, extinção e exclusão do crédito",
        "responsabilidade tributária", "impostos da União, Estados e Municípios", "execução fiscal",
        "reforma tributária (IBS, CBS e Imposto Seletivo)"],
    9: ["princípios da administração pública", "poderes administrativos", "atos administrativos",
        "licitações (Lei 14.133/2021)", "contratos administrativos", "servidores públicos",
        "responsabilidade civil do Estado", "improbidade administrativa", "intervenção do Estado na propriedade",
        "serviços públicos e concessões", "bens públicos", "processo administrativo (Lei 9.784/99)"],
    10: ["princípios do direito ambiental", "competência ambiental", "licenciamento ambiental",
         "responsabilidade ambiental (civil, penal e administrativa)", "Código Florestal (APP e reserva legal)",
         "SNUC e unidades de conservação", "ação civil pública ambiental"],
    11: ["parte geral: pessoas e capacidade", "negócio jurídico e defeitos", "prescrição e decadência",
         "obrigações", "contratos em espécie", "responsabilidade civil", "direitos reais e posse",
         "usucapião", "família: casamento, união estável e regimes de bens", "alimentos",
         "sucessões: herança, testamento e partilha", "bem de família"],
    12: ["medidas de proteção", "ato infracional e medidas socioeducativas", "adoção e família substituta",
         "guarda e tutela", "Conselho Tutelar", "direitos fundamentais da criança e do adolescente",
         "crimes e infrações administrativas do ECA"],
    13: ["relação de consumo e conceitos", "responsabilidade pelo fato do produto e do serviço",
         "vício do produto e do serviço", "práticas abusivas", "cláusulas abusivas", "direito de arrependimento",
         "publicidade enganosa e abusiva", "superendividamento", "inversão do ônus da prova"],
    14: ["empresário e EIRELI/SLU", "sociedades limitadas", "sociedades anônimas", "títulos de crédito",
         "recuperação judicial e extrajudicial", "falência", "propriedade industrial", "contratos empresariais",
         "estabelecimento empresarial"],
    15: ["normas fundamentais do CPC", "competência", "tutela provisória", "petição inicial e resposta do réu",
         "provas", "sentença e coisa julgada", "recursos (apelação, agravo, embargos)", "cumprimento de sentença",
         "execução de título extrajudicial", "procedimentos especiais", "precedentes e IRDR",
         "intervenção de terceiros", "prazos processuais"],
    16: ["aplicação da lei penal", "teoria do crime: tipicidade, ilicitude e culpabilidade", "tentativa e consumação",
         "concurso de pessoas", "concurso de crimes", "penas e dosimetria", "extinção da punibilidade e prescrição",
         "crimes contra a pessoa", "crimes contra o patrimônio", "crimes contra a administração pública",
         "Lei de Drogas", "excludentes de ilicitude"],
    17: ["inquérito policial", "ação penal", "competência", "prisões e medidas cautelares", "provas",
         "procedimento comum e júri", "recursos (apelação, RESE)", "habeas corpus e revisão criminal",
         "nulidades", "acordo de não persecução penal e juiz das garantias", "Juizados Especiais Criminais"],
    18: ["segurados e dependentes do RGPS", "carência", "aposentadorias após a EC 103/2019",
         "auxílio por incapacidade e pensão por morte", "salário-maternidade", "benefício de prestação continuada (BPC/LOAS)",
         "custeio da seguridade social"],
    19: ["relação de emprego e requisitos", "contrato de trabalho e suas modalidades", "jornada e horas extras",
         "férias", "remuneração e salário", "estabilidades provisórias", "rescisão do contrato e verbas",
         "terceirização", "teletrabalho", "FGTS", "trabalho da mulher e do menor", "reforma trabalhista"],
    20: ["competência da Justiça do Trabalho", "reclamação trabalhista e rito sumaríssimo", "audiência e revelia",
         "provas no processo do trabalho", "recursos trabalhistas e depósito recursal", "execução trabalhista",
         "honorários sucumbenciais e justiça gratuita", "dissídio coletivo", "prescrição trabalhista"],
}

# Peças mais cobradas por área da 2ª fase (para a IA variar as propostas)
PECAS_2F: dict[int, list[str]] = {
    1: ["mandado de segurança", "ação de improbidade (defesa)", "ação anulatória de ato administrativo",
        "ação de indenização contra o Estado", "recurso administrativo", "contestação em ação de desapropriação"],
    2: ["petição inicial (ação de obrigação de fazer/indenizatória)", "contestação", "apelação",
        "agravo de instrumento", "ação de alimentos", "embargos à execução", "ação de usucapião"],
    3: ["mandado de segurança", "habeas data", "mandado de injunção", "ação popular", "ADI / ADPF",
        "recurso extraordinário", "reclamação constitucional"],
    4: ["ação de dissolução parcial de sociedade", "pedido de falência", "habilitação de crédito",
        "ação monitória com base em título de crédito", "embargos à execução de título", "contestação empresarial"],
    5: ["resposta à acusação", "memoriais (alegações finais)", "apelação criminal", "recurso em sentido estrito",
        "relaxamento de prisão / liberdade provisória", "habeas corpus", "revisão criminal", "agravo em execução"],
    6: ["reclamação trabalhista", "contestação trabalhista", "recurso ordinário", "embargos à execução",
        "recurso de revista", "consignação em pagamento", "inquérito para apuração de falta grave"],
    7: ["mandado de segurança", "ação anulatória de débito fiscal", "embargos à execução fiscal",
        "exceção de pré-executividade", "ação de repetição de indébito", "ação declaratória de inexistência de relação jurídica"],
}


def comentarios_de(valor) -> Optional[dict]:
    """Comentários por alternativa vindos do banco (JSONB pode chegar como texto)."""
    if isinstance(valor, str):
        try:
            valor = json.loads(valor)
        except ValueError:
            return None
    return valor if isinstance(valor, dict) and valor else None


def hash_texto(texto: str) -> str:
    base = re.sub(r"\W+", " ", (texto or "").lower()).strip()[:600]
    return hashlib.sha256(base.encode()).hexdigest()


def extrair_json(texto: str):
    """Aceita JSON puro, com cercas de código ou com texto em volta."""
    texto = re.sub(r"^```(?:json)?|```$", "", (texto or "").strip(), flags=re.M).strip()
    try:
        return json.loads(texto)
    except json.JSONDecodeError:
        pass
    for padrao in (r"\[.*\]", r"\{.*\}"):
        m = re.search(padrao, texto, re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                continue
    return None


# ─────────────────────────── carga inicial ───────────────────────────

async def semear(pool) -> None:
    """Disciplinas, áreas e o banco inicial de questões e propostas (só insere o que falta)."""
    await pool.executemany(
        """INSERT INTO oab_disciplinas (id, slug, nome, questoes_prova, ordem) VALUES ($1,$2,$3,$4,$1)
           ON CONFLICT (id) DO UPDATE SET slug=EXCLUDED.slug, nome=EXCLUDED.nome, questoes_prova=EXCLUDED.questoes_prova""",
        DISCIPLINAS)
    await pool.executemany(
        """INSERT INTO oab_areas_2fase (id, slug, nome) VALUES ($1,$2,$3)
           ON CONFLICT (id) DO UPDATE SET slug=EXCLUDED.slug, nome=EXCLUDED.nome""", AREAS_2F)

    novas = 0
    for arq in sorted(DATA_DIR.glob("questoes_*.json")):
        for q in json.loads(arq.read_text(encoding="utf-8")):
            ok = await salvar_questao(pool, q, fonte=q.get("fonte", "inedita"), revisada=True)
            novas += 1 if ok else 0
            if not ok and q.get("comentarios"):
                # questão do banco inicial já gravada: atualiza explicação e comentários se mudaram no arquivo
                await pool.execute(
                    """UPDATE oab_questoes SET comentarios=$1::jsonb, explicacao=$2
                       WHERE hash_enunciado=$3 AND fonte<>'fgv'
                         AND (comentarios IS DISTINCT FROM $1::jsonb OR explicacao IS DISTINCT FROM $2)""",
                    json.dumps(q["comentarios"], ensure_ascii=False), q["explicacao"], hash_texto(q["enunciado"].strip()))
    props = 0
    for arq in sorted(DATA_DIR.glob("segunda_fase_*.json")):
        for p in json.loads(arq.read_text(encoding="utf-8")):
            ok = await salvar_proposta(pool, p, fonte=p.get("fonte", "inedita"))
            props += 1 if ok else 0
    if novas or props:
        logger.info("Banco inicial: %s questões e %s propostas novas", novas, props)


def validar_questao(q: dict) -> Optional[dict]:
    alts = q.get("alternativas") or {}
    if isinstance(alts, list) and len(alts) == 4:
        alts = dict(zip("ABCD", alts))
    if not isinstance(alts, dict):
        return None
    alts = {str(k).strip().upper()[:1]: str(v).strip() for k, v in alts.items()}
    gab = str(q.get("gabarito", "")).strip().upper()[:1]
    enun = str(q.get("enunciado", "")).strip()
    if not gab or gab not in "ABCD" or len(enun) < 40:
        return None
    if not all(alts.get(x) for x in "ABCD") or len(alts) != 4:
        return None
    if len({alts[x].lower() for x in "ABCD"}) < 4:
        return None
    disc = q.get("disciplina_id")
    if isinstance(q.get("disciplina"), str) and not disc:
        disc = POR_SLUG.get(q["disciplina"])
    if disc not in NOMES:
        return None
    dif = q.get("dificuldade") if q.get("dificuldade") in ("facil", "medio", "dificil") else "medio"
    com = q.get("comentarios")
    if isinstance(com, list) and len(com) == 4:
        com = dict(zip("ABCD", com))
    com = ({str(k).strip().upper()[:1]: str(v).strip() for k, v in com.items()} if isinstance(com, dict) else {})
    com = com if all(com.get(x) for x in "ABCD") else None    # só guarda se comentar as quatro
    return {
        "comentarios": com,
        "disciplina_id": int(disc), "topico": (str(q.get("topico") or "").strip() or None),
        "enunciado": enun, "alternativas": alts, "gabarito": gab, "dificuldade": dif,
        "explicacao": str(q.get("explicacao") or "").strip() or "-",
        "fundamento": str(q.get("fundamento") or "").strip() or None,
        "exame": (str(q.get("exame") or "").strip() or None),
    }


async def salvar_questao(pool, bruta: dict, fonte: str = "ia", revisada: bool = False, autor=None) -> Optional[str]:
    q = validar_questao(bruta)
    if not q:
        return None
    a = q["alternativas"]
    try:
        return await pool.fetchval(
            """INSERT INTO oab_questoes (disciplina_id, topico, fonte, exame, dificuldade, enunciado,
                   alternativa_a, alternativa_b, alternativa_c, alternativa_d, gabarito, explicacao, fundamento,
                   revisada, criada_por, hash_enunciado, comentarios)
               VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17::jsonb)
               ON CONFLICT (hash_enunciado) DO NOTHING RETURNING id::text""",
            q["disciplina_id"], q["topico"], fonte, q["exame"], q["dificuldade"], q["enunciado"],
            a["A"], a["B"], a["C"], a["D"], q["gabarito"], q["explicacao"], q["fundamento"],
            revisada, autor, hash_texto(q["enunciado"]),
            json.dumps(q["comentarios"], ensure_ascii=False) if q["comentarios"] else None)
    except Exception as exc:
        logger.warning("Questão não salva: %s", exc)
        return None


def validar_proposta(p: dict) -> Optional[dict]:
    area = p.get("area_id") or {a[1]: a[0] for a in AREAS_2F}.get(str(p.get("area") or ""))
    tipo = p.get("tipo")
    if area not in NOMES_2F or tipo not in ("peca", "discursiva"):
        return None
    enun = str(p.get("enunciado") or "").strip()
    titulo = str(p.get("titulo") or "").strip()
    espelho = p.get("espelho") or []
    if len(enun) < 80 or not titulo or not isinstance(espelho, list) or not espelho:
        return None
    itens = []
    for it in espelho:
        if not isinstance(it, dict) or not it.get("item"):
            continue
        try:
            pontos = round(float(it.get("pontos", 0)), 2)
        except (TypeError, ValueError):
            continue
        if pontos <= 0:
            continue
        itens.append({"item": str(it["item"]).strip(), "pontos": pontos,
                      "palavras_chave": [str(x) for x in (it.get("palavras_chave") or [])][:8]})
    valor = SEGUNDA_FASE["valor_peca"] if tipo == "peca" else SEGUNDA_FASE["valor_questao"]
    soma = round(sum(i["pontos"] for i in itens), 2)
    if not itens or abs(soma - valor) > 0.051:
        # reescala para fechar exatamente no valor oficial
        if soma <= 0:
            return None
        fator = valor / soma
        for i in itens:
            i["pontos"] = round(i["pontos"] * fator, 2)
        dif = round(valor - sum(i["pontos"] for i in itens), 2)
        itens[-1]["pontos"] = round(itens[-1]["pontos"] + dif, 2)
    return {"area_id": int(area), "tipo": tipo, "titulo": titulo[:200], "enunciado": enun,
            "peca_esperada": (str(p.get("peca_esperada") or "").strip() or None) if tipo == "peca" else None,
            "espelho": itens, "valor": valor, "exame": (str(p.get("exame") or "").strip() or None)}


async def salvar_proposta(pool, bruta: dict, fonte: str = "ia", autor=None) -> Optional[str]:
    p = validar_proposta(bruta)
    if not p:
        return None
    try:
        return await pool.fetchval(
            """INSERT INTO oab_2f_propostas (area_id, tipo, titulo, enunciado, peca_esperada, espelho, valor,
                   fonte, exame, criada_por, hash_titulo)
               VALUES ($1,$2,$3,$4,$5,$6::jsonb,$7,$8,$9,$10,$11)
               ON CONFLICT (hash_titulo) DO NOTHING RETURNING id::text""",
            p["area_id"], p["tipo"], p["titulo"], p["enunciado"], p["peca_esperada"],
            json.dumps(p["espelho"], ensure_ascii=False), p["valor"], fonte, p["exame"], autor,
            hash_texto(p["tipo"] + p["titulo"] + p["enunciado"][:200]))
    except Exception as exc:
        logger.warning("Proposta não salva: %s", exc)
        return None


# ─────────────────────────── geração pela IA ───────────────────────────

SYSTEM_QUESTOES = """Você é examinador experiente do Exame de Ordem Unificado (FGV) e elabora questões da 1ª fase.
Regras absolutas:
- Cada questão traz um caso concreto curto e EXATAMENTE 4 alternativas (A, B, C, D), com uma única correta.
- O gabarito tem de estar certo pela legislação e jurisprudência vigentes em 2026 (CF/88, códigos, súmulas do STF/STJ/TST).
  Considere as reformas recentes (ex.: Lei 14.133/2021, EC 103/2019, EC 132/2023, Lei 13.964/2019, Lei 14.181/2021).
- Distribua as letras corretas entre A, B, C e D.
- Distratores plausíveis, do mesmo tipo da resposta certa (pegadinhas típicas da FGV, sem ambiguidade).
- "explicacao": o conceito cobrado e por que a correta está certa, com o fundamento (artigo, súmula).
- "comentarios": uma ou duas frases para CADA alternativa (A, B, C e D): na correta, por que funciona; em cada errada,
  por que não funciona (qual regra ela contraria ou com o que confunde). Tom de colega explicando, sem frases feitas.
- Nunca invente artigo, súmula ou julgado. Se não tiver certeza do fundamento, troque o tema.
- Português do Brasil. Responda SOMENTE com JSON válido."""


def _prompt_questoes(disc: int, temas: list[str]) -> str:
    itens = "\n".join(f"{i + 1}. {t}" for i, t in enumerate(temas))
    return f"""Elabore {len(temas)} questões inéditas no padrão da 1ª fase da OAB.
Disciplina: {NOMES[disc]}
Uma questão para cada tema:
{itens}

Formato (lista JSON):
[{{"topico": "...", "dificuldade": "facil|medio|dificil", "enunciado": "...",
   "alternativas": {{"A": "...", "B": "...", "C": "...", "D": "..."}},
   "gabarito": "A|B|C|D", "explicacao": "...",
   "comentarios": {{"A": "...", "B": "...", "C": "...", "D": "..."}}, "fundamento": "art. X da Lei Y"}}]"""


async def gerar_questoes(pool, disc: int, n: int, topico: Optional[str] = None) -> int:
    """Pede n questões à IA, valida e grava. Devolve quantas entraram no banco."""
    temas_base = [topico] if topico else TOPICOS.get(disc, [NOMES[disc]])
    temas = random.sample(temas_base, k=min(n, len(temas_base))) + random.choices(temas_base, k=max(0, n - len(temas_base)))
    texto, fonte = await gerar_resposta(_prompt_questoes(disc, temas), SYSTEM_QUESTOES, max_tokens=8192, json_mode=True)
    if fonte == "unavailable":
        return 0
    dados = extrair_json(texto)
    if isinstance(dados, dict):
        dados = dados.get("questoes") or [dados]
    salvas = 0
    for bruta in (dados or [])[:n]:
        if not isinstance(bruta, dict):
            continue
        bruta["disciplina_id"] = disc
        if await salvar_questao(pool, bruta, fonte="ia"):
            salvas += 1
    return salvas


SYSTEM_2F = """Você é examinador da 2ª fase do Exame de Ordem (FGV), prova prático-profissional.
Elabore propostas realistas, no padrão FGV, com padrão de resposta (espelho) detalhado em itens pontuados.
- Peça profissional vale 5,00 pontos: o espelho inclui endereçamento, qualificação, cabimento/tempestividade,
  fundamentos jurídicos (cada tese com seu artigo), pedidos e fechamento, como no espelho oficial.
- Questão discursiva vale 1,25: dois itens (A e B) com a resposta e o fundamento legal.
- Use só legislação e jurisprudência vigentes em 2026. Nunca invente artigo, súmula ou julgado.
- Português do Brasil. Responda SOMENTE com JSON válido."""


async def gerar_propostas(pool, area: int, tipo: str, n: int = 1) -> int:
    if tipo == "peca":
        temas = random.sample(PECAS_2F[area], k=min(n, len(PECAS_2F[area])))
        pedido = "\n".join(f"- caso cuja peça cabível seja: {t}" for t in temas)
        forma = ('[{"tipo":"peca","titulo":"...","enunciado":"caso concreto completo, com datas e fatos",'
                 '"peca_esperada":"nome da peça e fundamento","espelho":[{"item":"...","pontos":0.5,"palavras_chave":["..."]}]}]')
    else:
        pedido = f"- {n} questões discursivas sobre temas variados e frequentes de {NOMES_2F[area]}"
        forma = ('[{"tipo":"discursiva","titulo":"...","enunciado":"caso + itens A) e B)",'
                 '"espelho":[{"item":"A) resposta + fundamento","pontos":0.65,"palavras_chave":["..."]},'
                 '{"item":"B) ...","pontos":0.60,"palavras_chave":["..."]}]}]')
    prompt = f"""Área: {NOMES_2F[area]}
Elabore {n} proposta(s) inédita(s) da 2ª fase:
{pedido}
Formato (lista JSON): {forma}
A soma dos pontos do espelho deve ser {'5.00' if tipo == 'peca' else '1.25'}."""
    texto, fonte = await gerar_resposta(prompt, SYSTEM_2F, max_tokens=8192, json_mode=True)
    if fonte == "unavailable":
        return 0
    dados = extrair_json(texto)
    if isinstance(dados, dict):
        dados = dados.get("propostas") or [dados]
    salvas = 0
    for p in (dados or [])[:n]:
        if isinstance(p, dict):
            p["area_id"] = area
            p["tipo"] = tipo
            if await salvar_proposta(pool, p, fonte="ia"):
                salvas += 1
    return salvas


SYSTEM_CORRECAO = """Você corrige respostas da 2ª fase do Exame de Ordem como um examinador da FGV.
Regras:
- Corrija SOMENTE pelo padrão de resposta (espelho) recebido. Cada item tem pontuação máxima.
- Dê a pontuação do item de forma proporcional: 0, parcial ou integral, como na correção oficial.
  Mera transcrição de artigo sem desenvolvimento não pontua; fundamento legal errado reduz a nota.
- Na peça: se a peça escolhida for inadequada (não é a cabível nem fungível), a nota da peça é ZERO
  (regra do edital) — marque peca_adequada=false.
- Comentários curtos, em tom de professor falando com o aluno: o que faltou e como escrever melhor.
- Responda SOMENTE com JSON válido."""


async def corrigir_resposta(proposta: dict, texto: str) -> Optional[dict]:
    """Correção pela IA segundo o espelho. Devolve {itens, nota, peca_adequada, comentario_geral}."""
    espelho = proposta["espelho"]
    if isinstance(espelho, str):
        espelho = json.loads(espelho)
    itens = "\n".join(f"{i + 1}. ({it['pontos']:.2f}) {it['item']}" for i, it in enumerate(espelho))
    peca = f"\nPeça cabível: {proposta.get('peca_esperada')}" if proposta["tipo"] == "peca" else ""
    oficial = ""
    if proposta.get("gabarito_comentado"):
        # prova oficial: o gabarito comentado e a tabela publicados pela FGV orientam a correção
        oficial = (f"\nGabarito comentado oficial (FGV):\n{proposta['gabarito_comentado'][:8000]}\n"
                   f"\nDistribuição oficial dos pontos (FGV), com as pontuações parciais admitidas:\n"
                   f"{(proposta.get('distribuicao_pontos') or '')[:8000]}\n")
    prompt = f"""Tipo: {'PEÇA PROFISSIONAL (5,00)' if proposta['tipo'] == 'peca' else 'QUESTÃO DISCURSIVA (1,25)'}
Enunciado:
{proposta['enunciado']}
{peca}{oficial}
Padrão de resposta (itens e pontuação máxima):
{itens}

Resposta do aluno:
\"\"\"
{texto[:30000]}
\"\"\"

Formato:
{{"peca_adequada": true, "itens": [{{"n": 1, "pontos": 0.0, "comentario": "..."}}],
  "comentario_geral": "...", "pontos_fortes": ["..."], "melhorar": ["..."]}}"""
    resposta, fonte = await gerar_resposta(prompt, SYSTEM_CORRECAO, max_tokens=4096, json_mode=True)
    if fonte == "unavailable":
        return None
    dados = extrair_json(resposta)
    if not isinstance(dados, dict):
        return None
    por_n = {}
    for it in dados.get("itens") or []:
        try:
            por_n[int(it.get("n"))] = it
        except (TypeError, ValueError):
            continue
    saida, total = [], 0.0
    for i, it in enumerate(espelho, start=1):
        dado = por_n.get(i, {})
        try:
            pts = float(dado.get("pontos", 0))
        except (TypeError, ValueError):
            pts = 0.0
        pts = round(max(0.0, min(pts, float(it["pontos"]))), 2)
        total += pts
        saida.append({"item": it["item"], "pontos_max": it["pontos"], "pontos": pts,
                      "comentario": str(dado.get("comentario") or "").strip()})
    adequada = bool(dados.get("peca_adequada", True)) if proposta["tipo"] == "peca" else True
    if not adequada:
        total = 0.0
    return {
        "itens": saida, "nota": round(total, 2), "peca_adequada": adequada, "fonte": fonte,
        "comentario_geral": str(dados.get("comentario_geral") or "").strip(),
        "pontos_fortes": [str(x) for x in (dados.get("pontos_fortes") or [])][:5],
        "melhorar": [str(x) for x in (dados.get("melhorar") or [])][:5],
    }


SYSTEM_RESUMO = """Você é professor de cursinho preparatório para a OAB.
Escreva resumos objetivos, focados no que a FGV cobra, com os artigos de lei e súmulas que mais caem.
Use Markdown simples (títulos ##, listas, **negrito**). Nunca invente artigo ou súmula. Português do Brasil."""


async def gerar_resumo(disc: int, topico: str) -> Optional[str]:
    prompt = f"""Disciplina: {NOMES[disc]}
Tópico: {topico}
Escreva um resumo para a 1ª fase da OAB com: (1) conceitos essenciais, (2) o que mais cai e as pegadinhas
da FGV, (3) artigos e súmulas para memorizar, (4) um quadro-síntese final. Máximo de 700 palavras."""
    texto, fonte = await gerar_resposta(prompt, SYSTEM_RESUMO, max_tokens=3000)
    return None if fonte == "unavailable" else texto
