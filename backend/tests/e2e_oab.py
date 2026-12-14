"""
Teste ponta a ponta do OAB Fácil (roda contra um Postgres local, IA simulada).

    DATABASE_URL=postgresql://... MASTER_EMAIL=... MASTER_SENHA=... python tests/e2e_oab.py
"""
import asyncio
import json
import os
import sys
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import httpx  # noqa: E402

from app import main  # noqa: E402
from app.services import oab as svc_oab  # noqa: E402

OK, FALHAS = 0, []


def check(cond, nome):
    global OK
    if cond:
        OK += 1
    else:
        FALHAS.append(nome)
        print("  FALHOU:", nome)


IA_LIGADA = {"v": False}


async def ia_falsa(prompt, system, max_tokens=2048, json_mode=False):
    if not IA_LIGADA["v"]:
        return "indisponível", "unavailable"
    if "corrige respostas da 2ª fase" in system:
        n = prompt.count("\n") and len([l for l in prompt.split("Padrão de resposta")[1].split("Resposta do aluno")[0].splitlines()
                                        if l.strip()[:1].isdigit()])
        itens = [{"n": i + 1, "pontos": 0.3, "comentario": "ok"} for i in range(n)]
        return json.dumps({"peca_adequada": True, "itens": itens, "comentario_geral": "Bom",
                           "pontos_fortes": ["a"], "melhorar": ["b"]}), "fake"
    if "elabora questões da 1ª fase" in system:
        qtd = int(prompt.split("Elabore ")[1].split(" ")[0])
        return json.dumps([{"topico": "t", "enunciado": f"Questão gerada {uuid.uuid4()} com enunciado longo o bastante para valer.",
                            "alternativas": {"A": "a1", "B": "b1", "C": "c1", "D": "d1"}, "gabarito": "C",
                            "explicacao": "x", "fundamento": "art. 1º"} for _ in range(qtd)]), "fake"
    if "2ª fase do Exame de Ordem (FGV), prova prático" in system:
        tipo = "peca" if '"tipo":"peca"' in prompt else "discursiva"
        return json.dumps([{"tipo": tipo, "titulo": f"Gerada {uuid.uuid4()}", "enunciado": "Caso " * 30,
                            "peca_esperada": "Peça X", "espelho": [{"item": "a", "pontos": 2}, {"item": "b", "pontos": 3}]}]), "fake"
    return "## Resumo\nConteúdo do resumo gerado.", "fake"


async def main_test():
    svc_oab.gerar_resposta = ia_falsa
    async with main.app.router.lifespan_context(main.app):
        tr = httpx.ASGITransport(app=main.app)
        async with httpx.AsyncClient(transport=tr, base_url="http://t", timeout=60) as c:
            from app.services.db import get_pool
            pool = await get_pool()
            from passlib.context import CryptContext
            h = CryptContext(schemes=["bcrypt"]).hash("Senha123")
            sufixo = uuid.uuid4().hex[:6]

            async def criar(role, extra=""):
                email = f"{role}{extra}{sufixo}@t.com"
                await pool.execute("INSERT INTO usuarios (nome,email,senha_hash,role) VALUES ($1,$2,$3,$4)",
                                   f"{role.title()} Teste", email, h, role)
                r = await c.post("/api/auth/login", json={"email": email, "senha": "Senha123"})
                return {"Authorization": f"Bearer {r.json()['access_token']}"}

            aluno, mentor, outro = await criar("aluno"), await criar("mentor"), await criar("aluno", "2")
            adm = await c.post("/api/auth/login", json={"email": os.environ["MASTER_EMAIL"], "senha": os.environ["MASTER_SENHA"]})
            admin = {"Authorization": f"Bearer {adm.json()['access_token']}"}

            print("1ª fase — matérias")
            r = await c.get("/api/oab/disciplinas", headers=aluno)
            ds = r.json()["disciplinas"]
            check(r.status_code == 200 and len(ds) == 20, "20 disciplinas")
            check(sum(d["questoes_prova"] for d in ds) == 80, "soma 80 na prova")
            check(all(d["banco"] >= d["questoes_prova"] for d in ds), "banco inicial cobre a prova")
            r = await c.get("/api/oab/disciplinas/penal", headers=aluno)
            check(r.status_code == 200 and r.json()["topicos"], "detalhe por slug")

            print("Resumo sem IA → 503; com IA → gera e guarda")
            r = await c.get("/api/oab/disciplinas/penal/resumo", params={"topico": "concurso de crimes"}, headers=aluno)
            check(r.status_code == 503, "resumo sem IA dá 503")
            IA_LIGADA["v"] = True
            r = await c.get("/api/oab/disciplinas/penal/resumo", params={"topico": "concurso de crimes"}, headers=aluno)
            check(r.status_code == 200 and "Resumo" in r.json()["conteudo"], "resumo gerado")
            IA_LIGADA["v"] = False
            r = await c.get("/api/oab/disciplinas/penal/resumo", params={"topico": "concurso de crimes"}, headers=aluno)
            check(r.status_code == 200, "resumo vem do banco sem IA")

            print("Treino")
            r = await c.get("/api/oab/treino/proxima", params={"disciplina": "filosofia"}, headers=aluno)
            q = r.json()["questao"]
            check("gabarito" not in q and len(q["alternativas"]) == 4, "questão sem gabarito")
            gab = await pool.fetchval("SELECT gabarito FROM oab_questoes WHERE id=$1::uuid", q["id"])
            r = await c.post(f"/api/oab/treino/{q['id']}/responder", json={"resposta": gab}, headers=aluno)
            check(r.json()["correta"] is True and r.json()["fundamento"], "acerto + fundamento")
            cm = r.json().get("comentarios") or {}
            check(sorted(cm) == ["A", "B", "C", "D"] and all(len(v) > 20 for v in cm.values()), "comentário de cada alternativa")
            for _ in range(3):   # filosofia tem 2 no banco: a 3ª já é repetida (sem IA)
                r = await c.get("/api/oab/treino/proxima", params={"disciplina": "filosofia"}, headers=aluno)
                qq = r.json()["questao"]
                await c.post(f"/api/oab/treino/{qq['id']}/responder", json={"resposta": "A"}, headers=aluno)
            check(r.json()["repetida"] is True, "sem inéditas e sem IA → repete")
            IA_LIGADA["v"] = True
            r = await c.get("/api/oab/treino/proxima", params={"disciplina": "filosofia"}, headers=aluno)
            check(r.json().get("gerada_agora") is True, "IA gera quando acabam as inéditas")
            IA_LIGADA["v"] = False

            print("Simulado por matéria (sem IA, banco curto)")
            r = await c.post("/api/oab/simulados", json={"modo": "materia", "disciplina": "etica", "quantidade": 10}, headers=aluno)
            sid = r.json()["id"]
            for _ in range(30):
                r = await c.get(f"/api/oab/simulados/{sid}", headers=aluno)
                if r.json()["status"] != "preparando":
                    break
                await asyncio.sleep(0.3)
            st = r.json()
            check(st["status"] == "pronto" and st["total_questoes"] == 8 and "aviso" in st["preparo"], "matéria ajusta para 8 com aviso")
            r = await c.post("/api/oab/simulados", json={"modo": "completo"}, headers=aluno)
            check(r.status_code == 409, "não abre 2 simulados")
            r = await c.post(f"/api/oab/simulados/{sid}/comecar", headers=aluno)
            itens = r.json()["itens"]
            check(len(itens) == 8 and r.json()["prazo"], "começou com cronômetro")
            check(all(x.get("fonte") for x in itens), "cada questão do simulado diz a origem (FGV ou inédita)")
            gabs = {x["ordem"]: x["gabarito"] for x in await pool.fetch(
                "SELECT i.ordem, q.gabarito FROM oab_simulado_itens i JOIN oab_questoes q ON q.id=i.questao_id WHERE simulado_id=$1::uuid", sid)}
            for o in range(1, 9):
                await c.post(f"/api/oab/simulados/{sid}/responder", json={"ordem": o, "resposta": gabs[o] if o <= 6 else None}, headers=aluno)
            await c.post(f"/api/oab/simulados/{sid}/responder", json={"ordem": 7, "marcada": True}, headers=aluno)
            r = await c.get(f"/api/oab/simulados/{sid}/resultado", headers=aluno)
            check(r.status_code == 409, "resultado só depois de entregar")
            r = await c.post(f"/api/oab/simulados/{sid}/entregar", headers=aluno)
            r = await c.get(f"/api/oab/simulados/{sid}/resultado", headers=aluno)
            res = r.json()
            check(res["acertos"] == 6 and res["total"] == 8 and res["nota"] == 75.0, "nota correta 6/8")
            check(res["itens"][0]["explicacao"] and res["itens"][0]["gabarito"], "gabarito comentado")
            r = await c.get(f"/api/oab/simulados/{sid}", headers=outro)
            check(r.status_code == 404, "outro aluno não vê simulado alheio")

            print("Simulado completo (80 questões, ordem da prova)")
            r = await c.post("/api/oab/simulados", json={"modo": "completo"}, headers=aluno)
            sid2 = r.json()["id"]
            for _ in range(40):
                r = await c.get(f"/api/oab/simulados/{sid2}", headers=aluno)
                if r.json()["status"] != "preparando":
                    break
                await asyncio.sleep(0.3)
            check(r.json()["status"] == "pronto" and r.json()["total_questoes"] == 80 and r.json()["minutos"] == 300, "80 q / 300 min")
            r = await c.post(f"/api/oab/simulados/{sid2}/comecar", headers=aluno)
            ordem = [x["disciplina"] for x in r.json()["itens"]]
            check(ordem[0].startswith("Ética") and ordem[-1] == "Direito Processual do Trabalho", "ordem da prova")
            # expira o tempo no servidor
            await pool.execute("UPDATE oab_simulados SET iniciado_em = NOW() - INTERVAL '6 hours' WHERE id=$1::uuid", sid2)
            r = await c.post(f"/api/oab/simulados/{sid2}/responder", json={"ordem": 1, "resposta": "A"}, headers=aluno)
            check(r.status_code == 409, "tempo esgotado bloqueia resposta")
            r = await c.get(f"/api/oab/simulados/{sid2}/resultado", headers=aluno)
            check(r.status_code == 200 and r.json()["aprovado"] is False, "entregue sozinho no fim do tempo")

            print("Banco de questões (professor)")
            r = await c.get("/api/oab/questoes", headers=aluno)
            check(r.status_code == 403, "aluno não acessa banco")
            texto = """DISCIPLINA: penal
EXAME: XL Exame
1. Enunciado de teste importado com tamanho suficiente para ser aceito pelo sistema de questões.
A) Primeira
B) Segunda
C) Terceira
D) Quarta
GABARITO: C
COMENTÁRIO: Porque sim.
2. Outra questão importada com enunciado comprido o bastante para passar na validação do sistema.
(A) um
(B) dois
(C) três
(D) quatro
Gabarito: a
"""
            r = await c.post("/api/oab/questoes/importar", json={"texto": texto, "fonte": "fgv"}, headers=mentor)
            check(r.json() == {"lidas": 2, "salvas": 2, "ignoradas": 0}, f"importação texto {r.json()}")
            r = await c.post("/api/oab/questoes/importar", json={"texto": texto, "fonte": "fgv"}, headers=mentor)
            check(r.json()["salvas"] == 0, "não duplica")
            r = await c.get("/api/oab/questoes", params={"busca": "importada"}, headers=mentor)
            qid = r.json()["questoes"][0]["id"]
            r = await c.patch(f"/api/oab/questoes/{qid}", json={"gabarito": "B", "ativo": False}, headers=mentor)
            check(r.status_code == 200, "edita questão")

            print("2ª fase")
            r = await c.get("/api/oab/segunda-fase/areas", headers=aluno)
            ar = r.json()["areas"]
            check(len(ar) == 7 and all(a["pecas"] >= 1 and a["discursivas"] >= 4 for a in ar), "7 áreas com 1 peça + 4")
            r = await c.get("/api/oab/segunda-fase/propostas", params={"area": "penal"}, headers=aluno)
            props = r.json()["propostas"]
            peca = next(p for p in props if p["tipo"] == "peca")
            r = await c.get(f"/api/oab/segunda-fase/propostas/{peca['id']}", headers=aluno)
            check("espelho" not in r.json(), "espelho escondido antes de enviar")
            r = await c.post("/api/oab/segunda-fase/respostas", json={"proposta_id": peca["id"]}, headers=aluno)
            rid = r.json()["id"]
            r2 = await c.post("/api/oab/segunda-fase/respostas", json={"proposta_id": peca["id"]}, headers=aluno)
            check(r2.json()["id"] == rid, "retoma o rascunho")
            r = await c.patch(f"/api/oab/segunda-fase/respostas/{rid}", json={"texto": "EXCELENTÍSSIMO ... resposta à acusação, art. 396-A, insignificância..."}, headers=aluno)
            check(r.status_code == 200, "salva rascunho")
            r = await c.patch(f"/api/oab/segunda-fase/respostas/{rid}", json={"texto": "x"}, headers=outro)
            check(r.status_code == 404, "outro aluno não edita")
            # sem IA → erro_correcao; depois recorrige com IA
            r = await c.post(f"/api/oab/segunda-fase/respostas/{rid}/enviar", headers=aluno)
            await asyncio.sleep(0.5)
            r = await c.get(f"/api/oab/segunda-fase/respostas/{rid}", headers=aluno)
            check(r.json()["status"] == "erro_correcao" and "espelho" in r.json()["proposta"], "sem IA: erro_correcao e espelho liberado")
            IA_LIGADA["v"] = True
            await c.post(f"/api/oab/segunda-fase/respostas/{rid}/recorrigir", headers=aluno)
            await asyncio.sleep(0.5)
            r = await c.get(f"/api/oab/segunda-fase/respostas/{rid}", headers=aluno)
            j = r.json()
            esperado = round(sum(min(0.3, it["pontos"]) for it in j["proposta"]["espelho"]), 2)
            check(j["status"] == "corrigida_ia" and abs(j["nota_ia"] - esperado) < 0.02, f"correção IA {j['nota_ia']} (pontos limitados ao máximo do item)")
            r = await c.patch(f"/api/oab/segunda-fase/respostas/{rid}", json={"texto": "mudar"}, headers=aluno)
            check(r.status_code == 409, "não edita depois de enviar")

            print("Mentor e turmas")
            r = await c.get(f"/api/oab/segunda-fase/respostas/{rid}", headers=mentor)
            check(r.status_code == 404, "mentor fora da turma não vê")
            r = await c.post("/api/turmas/", json={"nome": "Turma OAB 47"}, headers=mentor)
            cod = r.json().get("codigo")
            r = await c.post("/api/turmas/entrar", json={"codigo": cod}, headers=aluno)
            check(r.status_code == 200, f"aluno entra na turma {r.text[:80]}")
            r = await c.get("/api/oab/segunda-fase/revisao", headers=mentor)
            check(any(x["id"] == rid for x in r.json()["respostas"]), "fila do mentor")
            r = await c.post(f"/api/oab/segunda-fase/respostas/{rid}/revisar", json={"nota_final": 6}, headers=mentor)
            check(r.status_code == 422, "nota acima de 5 recusada")
            r = await c.post(f"/api/oab/segunda-fase/respostas/{rid}/revisar", json={"nota_final": 3.75, "comentario": "Faltou a tese subsidiária."}, headers=mentor)
            check(r.json()["status"] == "revisada" and r.json()["nota_final"] == 3.75, "mentor revisa")
            r = await c.get("/api/oab/segunda-fase/revisao", headers=outro)
            check(r.status_code == 403, "aluno não vê fila")

            print("Simulado 2ª fase")
            r = await c.post("/api/oab/segunda-fase/simulados", json={"area": 6}, headers=aluno)
            s2 = r.json()
            check(len(s2["partes"]) == 5 and s2["partes"][0]["tipo"] == "peca", "1 peça + 4 questões")
            for p in s2["partes"]:
                await c.patch(f"/api/oab/segunda-fase/respostas/{p['resposta_id']}", json={"texto": "Resposta completa do aluno com fundamento legal."}, headers=aluno)
            r = await c.post(f"/api/oab/segunda-fase/respostas/{s2['partes'][1]['resposta_id']}/enviar", headers=aluno)
            check(r.status_code == 400, "parte do simulado não é enviada sozinha")
            r = await c.post(f"/api/oab/segunda-fase/simulados/{s2['id']}/entregar", headers=aluno)
            await asyncio.sleep(1.5)
            r = await c.get(f"/api/oab/segunda-fase/simulados/{s2['id']}", headers=aluno)
            j = r.json()
            check(j["status"] == "corrigido" and j["nota_final"] is not None, f"simulado corrigido {j['status']}")
            IA_LIGADA["v"] = False

            print("Histórico, cronograma e admin")
            await c.patch("/api/historico/preferencias", json={"area_2fase": 5, "data_prova": "2027-03-07"}, headers=aluno)
            r = await c.get("/api/historico/me", headers=aluno)
            h = r.json()
            check(r.status_code == 200 and h["kpis"]["questoes"] > 80 and h["segunda_fase"]["pecas"] >= 1, "histórico com 1ª e 2ª fase")
            check(h["preferencias"]["area_2fase"] == 5 and "projecao" in h, "preferências e projeção")
            r = await c.post("/api/cronograma/gerar", json={"horas": {"seg": 2, "ter": 2, "qua": 2, "qui": 2, "sex": 2, "sab": 6, "dom": 0}}, headers=aluno)
            tipos = {t["tipo"] for t in r.json()["tarefas"]}
            check(r.status_code == 200 and "peca" in tipos and "estudo" in tipos, f"cronograma {tipos}")
            r = await c.get("/api/historico/alunos", headers=mentor)
            check(r.status_code == 200 and any(a["email"].startswith("aluno") for a in r.json()["alunos"]), "mentor vê alunos da turma")
            uid = await pool.fetchval("SELECT id FROM usuarios WHERE email=$1", f"aluno{sufixo}@t.com")
            r = await c.get(f"/api/admin/usuarios/{uid}/historico", headers=admin)
            check(r.status_code == 200 and r.json()["totais"]["respostas_2fase"] >= 6, "admin vê histórico")
            r = await c.delete(f"/api/historico/simulados/{sid}", headers=mentor)
            check(r.status_code == 200, "mentor apaga simulado do aluno da turma")
            r = await c.delete(f"/api/admin/usuarios/{uid}/historico", headers=admin)
            check(r.status_code == 200, "admin zera histórico")
            print("Dicas para passar (preditivo)")
            provas = ""
            for ex in ("XL Exame", "XLII Exame", "44º Exame"):
                provas += f"""DISCIPLINA: constitucional
EXAME: {ex}
1. O Governador do Estado Alfa sancionou lei estadual que cria novo crime de trânsito com pena de detenção ({ex}). Sobre a constitucionalidade da lei estadual, assinale a afirmativa correta.
A) A lei é constitucional por tratar de segurança viária.
B) A lei é inconstitucional porque compete privativamente à União legislar sobre direito penal.
C) A lei é constitucional se aprovada por maioria absoluta.
D) A lei é constitucional por ser matéria de interesse local.
GABARITO: B
FUNDAMENTO: art. 22, I, da CF
"""
            r = await c.post("/api/oab/questoes/importar", json={"texto": provas, "fonte": "fgv"}, headers=mentor)
            check(r.json()["salvas"] == 3, f"importa 3 provas {r.json()}")
            r = await c.get("/api/oab/dicas", headers=aluno)
            d = r.json()
            check(r.status_code == 200 and len(d["disciplinas"]) == 20 and d["apostas"], "dicas responde")
            check(d["base"]["provas_importadas"] == 3 and d["base"]["exames_importados"] == [40, 42, 44], f"exames {d['base']}")
            check(any(g["vezes"] == 3 for g in d["repetidas"]), "detecta questão repetida em 3 exames")
            check(all(abs(sum(t["participacao"] for t in x["temas"]) - 100) < 1 for x in d["disciplinas"]), "participações somam 100%")
            check(len(d["segunda_fase"]) == 7 and all(a["area_id"] for a in d["segunda_fase"]), "peças da 2ª fase por área")
            check(d["artigos_mais_cobrados"] and d["artigos_mais_cobrados"][0]["vezes"] == 3, f"artigos {d['artigos_mais_cobrados'][:2]}")
            print("Plano de estudos e caderno de erros")
            r = await c.get("/api/oab/plano", headers=outro)
            pl = r.json()
            check(r.status_code == 200 and len(pl["semanas"]) == 21 and pl["data_prova"] == "2027-05-09", "plano 21 semanas")
            check(pl["semanas"][0]["inicio"] == "2026-12-14" and pl["semanas"][-1]["fim"] == "2027-05-09", "datas do plano")
            await c.post("/api/oab/plano/ativar", headers=outro)
            t1 = pl["semanas"][0]["tarefas"][0]["id"]
            r = await c.post("/api/oab/plano/tarefa", json={"tarefa_id": t1, "concluida": True}, headers=outro)
            r = await c.get("/api/oab/plano", headers=outro)
            check(r.json()["ativo"] and r.json()["progresso"]["concluidas"] == 1, "tarefa concluída e plano ativo")
            r = await c.get("/api/historico/me", headers=outro)
            check(r.json()["preferencias"]["data_prova"] == "2027-05-09", "plano define a data da prova")
            r = await c.post("/api/oab/plano/tarefa", json={"tarefa_id": "x99", "concluida": True}, headers=outro)
            check(r.status_code == 404, "tarefa inexistente")
            r = await c.get("/api/oab/plano/turma", headers=outro)
            check(r.status_code == 403, "aluno não vê plano da turma")
            r = await c.get("/api/oab/plano/turma", headers=admin)
            check(r.status_code == 200 and any(a["concluidas"] == 1 for a in r.json()["alunos"]), "admin vê progresso")
            # caderno: 'outro' errou questões de filosofia? usa o aluno principal, que errou no treino e no simulado
            r = await c.get("/api/oab/treino/proxima", params={"disciplina": "civil"}, headers=aluno)
            qe = r.json()["questao"]
            gab = await pool.fetchval("SELECT gabarito FROM oab_questoes WHERE id=$1::uuid", qe["id"])
            await c.post(f"/api/oab/treino/{qe['id']}/responder", json={"resposta": "A" if gab != "A" else "B"}, headers=aluno)
            await pool.execute("UPDATE oab_respostas SET created_at = NOW() - INTERVAL '2 days' WHERE usuario_id = (SELECT id FROM usuarios WHERE email=$1)", f"aluno{sufixo}@t.com")
            r = await c.get("/api/oab/caderno", headers=aluno)
            cd = r.json()
            check(r.status_code == 200 and cd["hoje"], f"caderno tem revisão para hoje ({len(cd['hoje'])})")
            q0 = cd["hoje"][0]["questao_id"]
            r = await c.post(f"/api/oab/caderno/{q0}", json={"revisei": True, "anotacao": "Prazo é de 5 anos da constatação."}, headers=aluno)
            r = await c.get("/api/oab/caderno", headers=aluno)
            item = next(x for x in r.json()["hoje"] + r.json()["proximas"] if x["questao_id"] == q0)
            check(item["revisoes"] == 1 and item["anotacao"], "revisão registrada e anotação salva")
            r = await c.get("/api/pergunte-ia/historico", headers=aluno)
            check(r.status_code == 200, "tira-dúvidas aberto ao aluno")

            print("Mapa do Vade")
            r = await c.get("/api/oab/vade/areas", headers=aluno)
            ar = r.json()["areas"]
            check(r.status_code == 200 and len(ar) == 7 and ar[0]["slug"] == "trabalho", "7 áreas, Trabalho primeiro")
            r = await c.get("/api/oab/vade/trabalho", headers=aluno)
            check(r.status_code == 200 and any(p["id"] == "ro" for p in r.json()["pecas"]), "mapa de Trabalho tem Recurso Ordinário")
            r = await c.get("/api/oab/vade/inexistente", headers=aluno)
            check(r.status_code == 404, "área inexistente dá 404")
            r = await c.get("/api/oab/vade/constitucional/desafio?n=5", headers=aluno)
            ds = r.json()["itens"]
            check(r.status_code == 200 and len(ds) == 5 and len({d["id"] for d in ds}) == 5, "desafio sorteia 5 itens sem repetir")
            r = await c.get("/api/oab/vade/constitucional/desafio?n=40&peca=ms", headers=aluno)
            check(all(d["id"].startswith("constitucional.ms.") for d in r.json()["itens"]), "desafio filtrado por peça")
            r = await c.post("/api/oab/vade/constitucional/treino", json={"itens": [
                {"item_id": ds[0]["id"], "segundos": 42, "acertou": False},
                {"item_id": ds[1]["id"], "segundos": 12, "acertou": True},
                {"item_id": "falso.x.1", "segundos": 5, "acertou": True}]}, headers=aluno)
            check(r.status_code == 200 and r.json()["registrados"] == 2, "treino ignora item inválido")
            r = await c.get("/api/oab/vade/constitucional/estatisticas", headers=aluno)
            st = r.json()
            check(st["buscas"] == 2 and st["acerto"] == 50 and st["travam"][0]["id"] == ds[0]["id"], "estatísticas mostram o item que travou")
            r = await c.post("/api/oab/vade/constitucional/treino", json={"itens": [{"item_id": ds[0]["id"], "segundos": 9999, "acertou": True}]}, headers=aluno)
            check(r.status_code == 422, "tempo absurdo é recusado")

    print(f"\n{OK} verificações OK, {len(FALHAS)} falhas")
    if FALHAS:
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main_test())
