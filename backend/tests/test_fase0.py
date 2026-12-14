"""Testes da Fase 0: datas oficiais, distribuição da prova e banco inicial.

Rodam sem banco e sem rede: leem só os arquivos de dados versionados.
Uso: python3 -m unittest backend.tests.test_fase0  (a partir da raiz do repo)
ou:  python3 backend/tests/test_fase0.py
"""
import collections
import json
import pathlib
import unittest

DATA = pathlib.Path(__file__).resolve().parent.parent / "app" / "data"

# Distribuição usual das 80 questões da 1ª fase, por slug de disciplina.
DISTRIBUICAO = {
    "etica": 8, "filosofia": 2, "constitucional": 6, "eleitoral": 2,
    "direitos-humanos": 2, "internacional": 2, "financeiro": 2,
    "tributario": 5, "administrativo": 5, "ambiental": 2, "civil": 6,
    "eca": 2, "consumidor": 2, "empresarial": 4, "processo-civil": 6,
    "penal": 6, "processo-penal": 6, "previdenciario": 2, "trabalho": 5,
    "processo-trabalho": 5,
}


def ler(nome):
    return json.loads((DATA / nome).read_text(encoding="utf-8"))


class TestFase0(unittest.TestCase):
    def test_distribuicao_soma_80(self):
        self.assertEqual(sum(DISTRIBUICAO.values()), 80)
        self.assertEqual(len(DISTRIBUICAO), 20)

    def test_banco_inicial_segue_a_distribuicao(self):
        contagem = collections.Counter()
        for arquivo in sorted(DATA.glob("questoes_*.json")):
            for questao in ler(arquivo.name):
                contagem[questao["disciplina"]] += 1
        self.assertEqual(dict(contagem), DISTRIBUICAO)

    def test_datas_do_49_exame(self):
        calendario = ler("calendario_oab.json")
        eventos = {(e["exame"], e["tipo"]): e["inicio"] for e in calendario["eventos"]}
        self.assertEqual(eventos[(49, "prova1")], "2027-05-09")
        self.assertEqual(eventos[(49, "prova2")], "2027-07-04")

        plano = ler("planos/oab49.json")
        self.assertEqual(plano["data_prova"], "2027-05-09")
        self.assertEqual(plano["data_2fase"], "2027-07-04")
        self.assertEqual(len(plano["semanas"]), 21)
        self.assertEqual(plano["semanas"][0]["inicio"], "2026-12-14")
        self.assertEqual(plano["semanas"][-1]["fim"], "2027-05-09")


if __name__ == "__main__":
    unittest.main()
