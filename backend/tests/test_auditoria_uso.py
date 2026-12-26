"""Testes da auditoria de acesso e uso do OAB Fácil (26/12/2026).

Sem banco: pool falso simula produção (tabela ausente, DDL recusado,
segredo no detalhe). Com AUDITORIA_TEST_PG=postgresql://... roda também
contra Postgres real descartável: sem tabela e com tabela parcial antiga,
DDL + insert + resumo completo sem erro (inclui a regressão do apelido
"erros" tratado como coluna, que zerou o painel no piloto APROVATEGO).

Uso: python3 -m pytest backend/tests/test_auditoria_uso.py
"""
import asyncio
import os
import pathlib
import sys
import unittest
import uuid

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from app.services import auditoria as svc  # noqa: E402


class PoolFalso:
    """Simula o Postgres: guarda comandos e pode recusar DDL."""

    def __init__(self, recusar_ddl=False, tabela_existe=True):
        self.comandos = []
        self.recusar_ddl = recusar_ddl
        self.tabela_existe = tabela_existe
        self.inserts = []

    async def execute(self, sql, *args):
        self.comandos.append(sql)
        if self.recusar_ddl and ("CREATE TABLE" in sql or "ALTER TABLE" in sql
                                 or "CREATE INDEX" in sql):
            raise RuntimeError("permission denied")
        if "INSERT INTO eventos_auditoria" in sql:
            self.inserts.append(args)
            self.tabela_existe = True
        if "CREATE TABLE" in sql:
            self.tabela_existe = True
        return "OK"

    async def fetchval(self, sql, *args):
        if not self.tabela_existe:
            raise RuntimeError('relation "eventos_auditoria" does not exist')
        return 0

    async def fetchrow(self, sql, *args):
        return None

    async def fetch(self, sql, *args):
        return []


def rodar(coro):
    return asyncio.get_event_loop_policy().new_event_loop().run_until_complete(coro)


class TestAuditoriaUso(unittest.TestCase):
    def setUp(self):
        svc._tabela_ok = False
        svc._tabela_falha_em = 0.0

    def test_ddl_sem_fk_e_completo(self):
        ddl = "\n".join(svc._DDL)
        self.assertNotIn("REFERENCES", ddl)
        for coluna in ("criado_em", "usuario_id", "email", "papel", "tipo",
                       "detalhe", "ip_hash", "dispositivo", "sessao_id"):
            self.assertIn(f"ADD COLUMN IF NOT EXISTS {coluna}", ddl)

    def test_tabela_ausente_se_cria_e_grava_login(self):
        pool = PoolFalso(tabela_existe=False)
        ok = rodar(svc.registrar(
            pool, "login_sucesso",
            usuario={"id": str(uuid.uuid4()), "email": "Aluno@Exemplo.com", "role": "aluno"},
            detalhe={"via": "senha"}))
        self.assertTrue(ok)
        self.assertEqual(len(pool.inserts), 1)
        self.assertEqual(pool.inserts[0][1], "aluno@exemplo.com")

    def test_ddl_recusado_nao_levanta_nem_grava(self):
        pool = PoolFalso(recusar_ddl=True, tabela_existe=False)
        ok = rodar(svc.registrar(pool, "login_sucesso", email="a@b.com"))
        self.assertFalse(ok)
        self.assertEqual(pool.inserts, [])

    def test_segredo_no_detalhe_descartado(self):
        limpo = svc.limpar_detalhe({"senha": "123456", "token": "abc",
                                    "codigo": "000000", "termo": "penal",
                                    "resultados": 0, "aninhado": {"x": 1}})
        self.assertEqual(limpo, {"termo": "penal", "resultados": 0})

    def test_tipo_invalido_nao_grava(self):
        pool = PoolFalso()
        self.assertFalse(rodar(svc.registrar(pool, "tipo_que_nao_existe")))
        self.assertEqual(pool.inserts, [])

    def test_normalizar_termo(self):
        self.assertEqual(svc.normalizar_termo("  Direito   PENAL "), "direito penal")
        self.assertEqual(svc.normalizar_termo("Constituição"), "constituicao")

    def test_ip_so_hash_e_dispositivo_resumido(self):
        h = svc.ip_hash("203.0.113.9")
        self.assertNotIn("203.0.113.9", h)
        self.assertEqual(svc.dispositivo_resumido(
            "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0) AppleWebKit Safari/604.1"),
            "celular · Safari · iOS")

    def test_resumo_sem_apelido_como_coluna(self):
        fonte = pathlib.Path(svc.__file__).read_text(encoding="utf-8")
        self.assertNotIn("ORDER BY erros", fonte)
        self.assertIn("q.erros::float / q.total", fonte)


@unittest.skipUnless(os.getenv("AUDITORIA_TEST_PG"),
                     "AUDITORIA_TEST_PG não definido (Postgres real descartável)")
class TestAuditoriaPostgresReal(unittest.TestCase):
    """Prova em banco real: sem tabela e com tabela parcial antiga."""

    async def _pool(self):
        import asyncpg
        return await asyncpg.create_pool(os.environ["AUDITORIA_TEST_PG"],
                                         min_size=1, max_size=2)

    def _cenario(self, preparar_sql):
        async def cenario():
            pool = await self._pool()
            try:
                await pool.execute("DROP TABLE IF EXISTS eventos_auditoria")
                await pool.execute("DROP TABLE IF EXISTS usuarios")
                await pool.execute(
                    """CREATE TABLE usuarios (id UUID PRIMARY KEY, nome TEXT,
                       email TEXT, role TEXT, ativo BOOLEAN, cadastro_status TEXT,
                       created_at TIMESTAMPTZ DEFAULT NOW())""")
                aluno = uuid.uuid4()
                await pool.execute(
                    "INSERT INTO usuarios VALUES ($1,'Aluno Teste','aluno@exemplo.com',"
                    "'aluno',true,'aprovado',NOW())", aluno)
                await pool.execute(
                    "INSERT INTO usuarios VALUES ($1,'Nunca Entrou','nunca@exemplo.com',"
                    "'aluno',true,'aprovado',NOW())", uuid.uuid4())
                if preparar_sql:
                    await pool.execute(preparar_sql)
                svc._tabela_ok = False
                svc._tabela_falha_em = 0.0
                usuario = {"id": str(aluno), "email": "aluno@exemplo.com", "role": "aluno"}
                assert await svc.registrar(pool, "login_sucesso", usuario=usuario,
                                           detalhe={"via": "senha"})
                assert await svc.registrar(pool, "busca_banco", usuario=usuario,
                                           detalhe={"termo": "penal", "resultados": 3})
                assert await svc.registrar(pool, "busca_banco", usuario=usuario,
                                           detalhe={"termo": "termo-sem-resultado",
                                                    "resultados": 0})
                for acertou in (False, False, True):
                    assert await svc.registrar(pool, "questao_respondida", usuario=usuario,
                                               detalhe={"questao_id": "q1",
                                                        "materia": "Direito Penal",
                                                        "topico": "Crimes",
                                                        "acertou": acertou})
                # garantia repetida é idempotente
                svc._tabela_ok = False
                assert await svc.garantir_tabela(pool)
                for periodo in ("hoje", "7d", "30d"):
                    r = await svc.resumo(pool, periodo)
                    assert r["avisos"] == [], (periodo, r["avisos"])
                    assert r["totais"]["logins"] == 1, r["totais"]
                    assert r["totais"]["buscas_sem_resultado"] == 1
                    assert r["termos_mais_buscados"], r
                    assert r["questoes_mais_erradas"][0]["erros"] == 2
                    assert any(u["email"] == "nunca@exemplo.com"
                               for u in r["nunca_entraram"])
            finally:
                await pool.close()
        rodar(cenario())

    def test_sem_tabela(self):
        self._cenario(None)

    def test_tabela_parcial_antiga(self):
        self._cenario(
            "CREATE TABLE eventos_auditoria (id BIGSERIAL PRIMARY KEY, "
            "tipo TEXT, detalhe JSONB DEFAULT '{}'::jsonb)")


if __name__ == "__main__":
    unittest.main()
