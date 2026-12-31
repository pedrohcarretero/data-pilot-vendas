import unittest

from src.preprocess import carregar_dados
from src.tools import executar_ferramenta


class TestTools(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = carregar_dados()

    def test_resumo_por_categoria(self):
        resultado = executar_ferramenta(
            "resumo_vendas", {"categoria": "Eletrônicos"}, self.df
        )
        self.assertEqual(resultado["categoria"], "Eletrônicos")
        self.assertGreater(resultado["receita_total"], 0)

    def test_periodo(self):
        resultado = executar_ferramenta(
            "receita_no_periodo",
            {
                "data_inicio": "2025-06-01",
                "data_fim": "2025-08-31",
                "categoria": None,
            },
            self.df,
        )
        self.assertGreater(resultado["pedidos_concluidos"], 0)

    def test_categoria_invalida(self):
        with self.assertRaises(ValueError):
            executar_ferramenta(
                "resumo_vendas", {"categoria": "Inexistente"}, self.df
            )


if __name__ == "__main__":
    unittest.main()
