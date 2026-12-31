import unittest

from src import metrics
from src.preprocess import carregar_dados


class TestMetrics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = carregar_dados()

    def test_base_limpa(self):
        self.assertEqual(len(self.df), 500)
        self.assertEqual(set(self.df["status"]), {"concluido", "cancelado"})

    def test_resumo_consistente(self):
        resumo = metrics.resumo_vendas(self.df)
        self.assertGreater(resumo["receita_total"], 0)
        self.assertEqual(
            resumo["pedidos_concluidos"],
            int((self.df["status"] == "concluido").sum()),
        )
        self.assertAlmostEqual(
            resumo["ticket_medio"],
            resumo["receita_total"] / resumo["pedidos_concluidos"],
            places=2,
        )

    def test_top_cidades_ordenado(self):
        cidades = metrics.top_cidades(self.df, limite=5)
        self.assertEqual(len(cidades), 5)
        self.assertTrue(cidades["receita"].is_monotonic_decreasing)


if __name__ == "__main__":
    unittest.main()
