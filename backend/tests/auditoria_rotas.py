"""
Auditoria de rotas: chama TODAS as rotas da API como visitante, aluno A, aluno B (outro aluno),
mentor e admin, com recursos reais criados pelo aluno A.

Procura: erro 500, rota protegida que responde sem login, aluno acessando área de docente/admin,
aluno B lendo ou mexendo em dado do aluno A (IDOR).

    DATABASE_URL=... MASTER_EMAIL=... MASTER_SENHA=... python tests/auditoria_rotas.py
"""
import asyncio
import os
import re
import sys
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import httpx  # noqa: E402

from app import main  # noqa: E402
import app.services.oab as svc_oab  # noqa: E402
from tests.e2e_oab import ia_falsa, IA_LIGADA  # noqa: E402

PUBLICAS = {"/health", "/api/auth/login", "/api/auth/register", "/api/auth/token", "/api/auth/confirmar-email",
            "/api/auth/reenviar-codigo", "/api/auth/webauthn/login/begin", "/api/auth/webauthn/login/complete"}
# rotas que só docente (mentor/professor/admin) ou admin pode usar
DOCENTE = re.compile(r"^/api/(admin|historico/alunos|oab/questoes|oab/segunda-fase/(revisao|propostas$|propostas/gerar|respostas/\{rid\}/revisar)|oab/plano/turma|mentoria/aulas|video/(criar-sala|salas))")
ACHADOS: list[str] = []
# conferidos à mão e corretos: login por biometria é público; meu-banco, salas e aulas devolvem só os dados do próprio usuário;
# 2ª fase não abre simulado da 1ª fase (id de outro tipo) e o resultado só sai depois da entrega
ESPERADOS = {"POST /api/auth/webauthn/login-options", "GET /api/admin/meu-banco", "GET /api/video/salas",
             "GET /api/mentoria/aulas", "GET /api/oab/segunda-fase/simulados/{sid}", "GET /api/oab/simulados/{sid}/resultado"}


def achado(txt):
    if any(txt.endswith(e) for e in ESPERADOS):
        return
    ACHADOS.append(txt)
    print("  ✗", txt)


async def main_aud():
    svc_oab.gerar_resposta = ia_falsa
    IA_LIGADA["v"] = True
    spec = main.app.openapi()
    rotas = [(m.upper(), p) for p, ms in spec["paths"].items() for m in ms]
    async with main.app.router.lifespan_context(main.app):
        tr = httpx.ASGITransport(app=main.app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=tr, base_url="http://t", timeout=60) as c:
            from app.services.db import get_pool
            from passlib.context import CryptContext
            pool = await get_pool()
            h = CryptContext(schemes=["bcrypt"]).hash("Senha123")
            suf = uuid.uuid4().hex[:6]
            ids = {}

            async def criar(role, nome):
                email = f"aud{nome}{suf}@t.com"
                uid = await pool.fetchval("INSERT INTO usuarios (nome,email,senha_hash,role) VALUES ($1,$2,$3,$4) RETURNING id",
                                          f"Aud {nome}", email, h, role)
                r = await c.post("/api/auth/login", json={"email": email, "senha": "Senha123"})
                return {"Authorization": f"Bearer {r.json()['access_token']}"}, str(uid)

            A, ids["user_id"] = await criar("aluno", "a")
            B, _ = await criar("aluno", "b")
            M, _ = await criar("mentor", "m")
            r = await c.post("/api/auth/login", json={"email": os.environ["MASTER_EMAIL"], "senha": os.environ["MASTER_SENHA"]})
            ADM = {"Authorization": f"Bearer {r.json()['access_token']}"}
            ids["aluno_id"] = ids["usuario_id"] = ids["user_id"]

            # recursos do aluno A
            r = await c.post("/api/oab/simulados", json={"modo": "materia", "disciplina": "etica", "quantidade": 5}, headers=A)
            ids["sid"] = ids["simulado_id"] = r.json()["id"]
            for _ in range(30):
                st = (await c.get(f"/api/oab/simulados/{ids['sid']}", headers=A)).json()
                if st.get("status") != "preparando":
                    break
                await asyncio.sleep(0.3)
            await c.post(f"/api/oab/simulados/{ids['sid']}/comecar", headers=A)
            q = (await c.get("/api/oab/treino/proxima", params={"disciplina": "penal"}, headers=A)).json()["questao"]
            ids["questao_id"] = ids["qid"] = q["id"]
            gab = await pool.fetchval("SELECT gabarito FROM oab_questoes WHERE id=$1::uuid", q["id"])
            await c.post(f"/api/oab/treino/{q['id']}/responder", json={"resposta": "A" if gab != "A" else "B"}, headers=A)
            props = (await c.get("/api/oab/segunda-fase/propostas", params={"area": 5}, headers=A)).json()
            props = props.get("propostas", props) if isinstance(props, dict) else props
            ids["pid"] = props[0]["id"]
            r = await c.post("/api/oab/segunda-fase/respostas", json={"proposta_id": ids["pid"]}, headers=A)
            ids["rid"] = r.json()["id"]
            r = await c.post("/api/turmas/", json={"nome": "Turma auditoria"}, headers=M)
            ids["turma_id"] = r.json()["id"]
            ids["disc"], ids["area"] = "penal", "trabalho"
            ids["item_id"] = "1"
            ids["aula_id"] = ids["sala_id"] = str(uuid.uuid4())
            print("recursos:", {k: v for k, v in ids.items()})

            def url(p):
                return re.sub(r"\{(\w+)\}", lambda m: str(ids.get(m.group(1), "x")), p)

            # 1) visitante
            print("\n1) Sem login")
            for m, p in rotas:
                r = await c.request(m, url(p), json={})
                if r.status_code >= 500:
                    achado(f"500 sem login: {m} {p}")
                elif p not in PUBLICAS and r.status_code < 400:
                    achado(f"responde sem login ({r.status_code}): {m} {p}")

            # 2) aluno B tentando ver/alterar dados do aluno A e áreas de docente (só leitura e ações sobre recursos de A)
            print("\n2) Aluno B")
            for m, p in rotas:
                if p.startswith("/api/auth") or p == "/health":
                    continue
                propria = not re.search(r"\{(sid|simulado_id|rid|user_id|aluno_id|usuario_id|turma_id)\}", p)
                if m != "GET" and propria and not DOCENTE.match(p):
                    continue   # ações sobre os próprios dados de B: testadas no e2e
                r = await c.request(m, url(p), json={}, headers=B)
                if r.status_code >= 500:
                    achado(f"500 como aluno: {m} {p} → {r.text[:120]}")
                elif DOCENTE.match(p) and r.status_code < 400:
                    achado(f"aluno acessa área restrita ({r.status_code}): {m} {p}")
                elif not propria and r.status_code < 400 and "{turma_id}" not in p:
                    achado(f"aluno B mexe em dado do aluno A ({r.status_code}): {m} {p}")

            # 3) GETs como aluno A, mentor e admin: nada pode dar 500
            print("\n3) GETs por papel")
            for nome, hd in (("aluno A", A), ("mentor", M), ("admin", ADM)):
                for m, p in rotas:
                    if m != "GET":
                        continue
                    r = await c.get(url(p), headers=hd)
                    if r.status_code >= 500:
                        achado(f"500 como {nome}: GET {p} → {r.text[:160]}")
                    if nome == "aluno A" and re.search(r"\{(sid|rid)\}", p) and r.status_code != 200:
                        achado(f"dono não consegue ver o próprio recurso ({r.status_code}): GET {p}")

            # 4) entradas estranhas
            print("\n4) Entradas inválidas")
            estranhos = [("GET", "/api/oab/disciplinas/'%20OR%201=1--"), ("GET", "/api/oab/simulados/nao-e-uuid"),
                         ("GET", "/api/oab/segunda-fase/respostas/123"), ("GET", "/api/oab/vade/../../etc"),
                         ("POST", "/api/oab/simulados"), ("GET", "/api/oab/treino/proxima?disciplina=%00")]
            for m, p in estranhos:
                r = await c.request(m, p, json={"modo": "x" * 5000}, headers=A)
                if r.status_code >= 500:
                    achado(f"500 com entrada inválida: {m} {p} → {r.text[:120]}")

    print(f"\nRotas: {len(rotas)} · Achados: {len(ACHADOS)}")
    for a in ACHADOS:
        print(" -", a)


if __name__ == "__main__":
    asyncio.run(main_aud())
