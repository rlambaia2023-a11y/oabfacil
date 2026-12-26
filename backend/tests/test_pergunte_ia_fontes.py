"""Testes do Tira-dúvidas: resposta só é "conferida na web" com fontes de verdade.

Rodam sem banco, sem rede e sem as dependências do backend (fastapi/pydantic
são substituídos por dublês mínimos antes de importar o módulo).
Uso: python3 backend/tests/test_pergunte_ia_fontes.py
"""
import asyncio
import importlib.util
import pathlib
import sys
import types as pytypes
import unittest


def _instalar_dubles():
    fastapi = pytypes.ModuleType("fastapi")

    class APIRouter:
        def _decorador(self, *_a, **_k):
            return lambda func: func
        post = get = delete = _decorador

    class HTTPException(Exception):
        def __init__(self, status_code, detail=""):
            super().__init__(detail)
            self.status_code = status_code
            self.detail = detail

    fastapi.APIRouter = APIRouter
    fastapi.Depends = lambda dep=None: dep
    fastapi.HTTPException = HTTPException
    sys.modules["fastapi"] = fastapi

    pydantic = pytypes.ModuleType("pydantic")

    class BaseModel:
        def __init__(self, **kwargs):
            for nome, valor in kwargs.items():
                setattr(self, nome, valor)
            for nome in ("pergunta", "resposta", "historico"):
                if not hasattr(self, nome):
                    setattr(self, nome, [] if nome == "historico" else "")

    def Field(default=None, default_factory=None, **_k):
        return default_factory() if default_factory else default

    pydantic.BaseModel = BaseModel
    pydantic.Field = Field
    sys.modules["pydantic"] = pydantic

    for nome in ("app", "app.api", "app.services"):
        sys.modules.setdefault(nome, pytypes.ModuleType(nome))
    auth = pytypes.ModuleType("app.api.auth")
    auth.get_usuario_atual = lambda: None
    sys.modules["app.api.auth"] = auth
    db = pytypes.ModuleType("app.services.db")
    db.get_pool = lambda: None
    sys.modules["app.services.db"] = db
    historico = pytypes.ModuleType("app.services.historico")
    historico.ROLES_DOCENTES = []
    sys.modules["app.services.historico"] = historico
    ia = pytypes.ModuleType("app.services.ia")

    async def gerar_resposta(_prompt, _system, max_tokens=2048, json_mode=False):
        return "texto do fallback sem busca", "gemini"

    ia.gerar_resposta = gerar_resposta
    sys.modules["app.services.ia"] = ia
    auditoria = pytypes.ModuleType("app.services.auditoria")

    async def _registrar(*_a, **_k):
        return True

    auditoria.registrar = _registrar
    auditoria.normalizar_termo = lambda t: (t or "").strip().lower()
    sys.modules["app.services.auditoria"] = auditoria
    sys.modules["app.services"].auditoria = auditoria


def _carregar_modulo():
    _instalar_dubles()
    caminho = pathlib.Path(__file__).resolve().parent.parent / "app" / "api" / "pergunte_ia.py"
    spec = importlib.util.spec_from_file_location("pergunte_ia", caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


mod = _carregar_modulo()
FONTE = {"titulo": "Planalto", "url": "https://www.planalto.gov.br"}


class TestFontesDoTiraDuvidas(unittest.TestCase):
    def _responder_com(self, resultados):
        chamadas = []

        async def fake_busca(_prompt, exigir_busca=False):
            chamadas.append(exigir_busca)
            resultado = resultados[len(chamadas) - 1]
            if isinstance(resultado, Exception):
                raise resultado
            return resultado

        original = mod._gemini_com_busca
        mod._gemini_com_busca = fake_busca
        try:
            req = mod.PerguntaReq(pergunta="Qual o prazo de prescrição?")
            return asyncio.run(mod.responder(req)), chamadas
        finally:
            mod._gemini_com_busca = original

    def test_com_fontes_e_conferida(self):
        r, chamadas = self._responder_com([("resposta", [FONTE], 1)])
        self.assertTrue(r["conferida_na_web"])
        self.assertEqual(r["origem"], "gemini+busca")
        self.assertEqual(r["fontes"], [FONTE])
        self.assertEqual(chamadas, [False])

    def test_sem_fontes_tenta_de_novo_exigindo_busca(self):
        r, chamadas = self._responder_com([("resposta", [], 0), ("resposta 2", [FONTE], 2)])
        self.assertTrue(r["conferida_na_web"])
        self.assertEqual(r["resposta"], "resposta 2")
        self.assertEqual(chamadas, [False, True])

    def test_sem_fontes_nas_duas_nao_e_conferida(self):
        r, chamadas = self._responder_com([("resposta", [], 0), ("resposta 2", [], 0)])
        self.assertFalse(r["conferida_na_web"])
        self.assertEqual(r["origem"], "gemini")
        self.assertEqual(r["fontes"], [])
        self.assertEqual(chamadas, [False, True])

    def test_busca_quebrada_cai_no_fallback_sem_conferencia(self):
        r, chamadas = self._responder_com(
            [RuntimeError("modelo indisponível"), RuntimeError("modelo indisponível")]
        )
        self.assertFalse(r["conferida_na_web"])
        self.assertEqual(r["resposta"], "texto do fallback sem busca")
        self.assertEqual(chamadas, [False, True])

    def test_falha_passageira_da_busca_tenta_de_novo(self):
        # Reproduz o teste ao vivo de 14/12/2026 às 18:11: a chamada com
        # busca falhou uma vez e a resposta caiu no fallback sem fontes.
        r, chamadas = self._responder_com(
            [RuntimeError(""), ("resposta", [FONTE], 1)]
        )
        self.assertTrue(r["conferida_na_web"])
        self.assertEqual(r["fontes"], [FONTE])
        self.assertEqual(chamadas, [False, True])

    def test_erro_de_cota_nao_repete_a_busca(self):
        r, chamadas = self._responder_com([RuntimeError("429 RESOURCE_EXHAUSTED")])
        self.assertFalse(r["conferida_na_web"])
        self.assertEqual(chamadas, [False])


class TestPriorizacaoDeFontes(unittest.TestCase):
    @staticmethod
    def _fonte(url):
        return {"titulo": url, "url": url}

    def test_oficiais_primeiro_reputadas_depois_e_fracas_fora(self):
        fontes = [
            self._fonte("https://www.migalhas.com.br/noticia"),
            self._fonte("https://brainly.com.br/tarefa/123"),
            self._fonte("https://exemplo.com/artigo"),
            self._fonte("https://www.oabrs.org.br/noticia"),
            self._fonte("https://www.planalto.gov.br/ccivil_03/leis/l10406.htm"),
            self._fonte("https://www.conjur.com.br/noticia"),
            self._fonte("https://www.stj.jus.br/sites/portalp/Inicio"),
            self._fonte("https://www.passeidireto.com/arquivo/123"),
        ]

        resultado = mod._priorizar_fontes(fontes)

        self.assertEqual(
            [f["url"] for f in resultado],
            [
                "https://www.oabrs.org.br/noticia",
                "https://www.planalto.gov.br/ccivil_03/leis/l10406.htm",
                "https://www.stj.jus.br/sites/portalp/Inicio",
                "https://www.migalhas.com.br/noticia",
                "https://www.conjur.com.br/noticia",
                "https://exemplo.com/artigo",
            ],
        )
        self.assertEqual(
            [f["oficial"] for f in resultado],
            [True, True, True, False, False, False],
        )

    def test_fontes_do_grounding_usam_o_dominio_do_titulo(self):
        # Formato real do grounding do Gemini: URL de redirecionamento do
        # Google e domínio verdadeiro no título. Reproduz o teste ao vivo de
        # 14/12/2026, em que o Brainly apareceu e o Planalto ficou em 4º.
        def grounding(titulo, token):
            return {
                "titulo": titulo,
                "url": "https://vertexaisearch.cloud.google.com/grounding-api-redirect/" + token,
            }

        fontes = [
            grounding("juridico.ai", "aaa"),
            grounding("brainly.com.br", "bbb"),
            grounding("mmcz.adv.br", "ccc"),
            grounding("planalto.gov.br", "ddd"),
            grounding("legalcloud.com.br", "eee"),
        ]

        resultado = mod._priorizar_fontes(fontes)

        self.assertEqual(
            [f["titulo"] for f in resultado],
            ["planalto.gov.br", "juridico.ai", "mmcz.adv.br", "legalcloud.com.br"],
        )
        self.assertEqual([f["oficial"] for f in resultado], [True, False, False, False])

    def test_so_fontes_fracas_resulta_lista_vazia(self):
        fontes = [
            self._fonte("https://brainly.com/question/123"),
            self._fonte("https://pt.studocu.com/documento/123"),
            self._fonte("https://www.chegg.com/homework-help/123"),
        ]

        self.assertEqual(mod._priorizar_fontes(fontes), [])

    def test_variantes_oficiais_e_dominios_parecidos(self):
        oficiais = [
            "https://www.oab.org.br/noticia",
            "https://www.cfoab.org.br/noticia",
            "https://conhecimento.fgv.br/exame",
            "https://www2.senado.leg.br/materia",
            "https://portal.stf.jus.br/processo",
        ]
        nao_oficiais = [
            "https://www.jota.info/noticia",
            "https://planalto.gov.br.exemplo.com/lei",
            "https://minhaoabrs.org.br/noticia",
            "https://oabrs.org.br.exemplo.com/noticia",
        ]

        resultado = mod._priorizar_fontes(
            [self._fonte(url) for url in nao_oficiais + oficiais]
        )

        self.assertEqual([f["url"] for f in resultado[:len(oficiais)]], oficiais)
        self.assertTrue(all(f["oficial"] for f in resultado[:len(oficiais)]))
        self.assertTrue(all(not f["oficial"] for f in resultado[len(oficiais):]))


if __name__ == "__main__":
    unittest.main()
