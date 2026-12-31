"""Ferramentas que o modelo de linguagem pode chamar.

O modelo recebe apenas nome, descrição e parâmetros de cada função. Quando
ele escolhe uma ferramenta, o Python valida os argumentos, executa a métrica
correspondente e devolve o resultado em JSON para o modelo explicar.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from src import metrics

CATEGORIAS = [
    "Acessórios",
    "Casa Inteligente",
    "Eletrônicos",
    "Móveis",
    "Utilidades",
]

_CATEGORIA = {
    "type": ["string", "null"],
    "enum": [*CATEGORIAS, None],
    "description": "Categoria opcional. Use null para considerar todas.",
}
_DATA = {
    "type": "string",
    "description": "Data no formato AAAA-MM-DD.",
}


def _tool(nome: str, descricao: str, propriedades: dict, obrigatorios=None):
    return {
        "type": "function",
        "function": {
            "name": nome,
            "description": descricao,
            "parameters": {
                "type": "object",
                "properties": propriedades,
                "required": obrigatorios or [],
                "additionalProperties": False,
            },
        },
    }


TOOLS = [
    _tool(
        "resumo_vendas",
        "Retorna receita total, pedidos concluídos, unidades, clientes únicos, "
        "ticket médio, receita média por cliente e taxa de cancelamento. "
        "Use para perguntas gerais de desempenho ou sobre uma categoria.",
        {"categoria": _CATEGORIA},
    ),
    _tool(
        "receita_mensal",
        "Retorna a receita de pedidos concluídos agrupada por mês. Use para "
        "evolução temporal, melhor mês, pior mês ou comparação entre meses.",
        {"categoria": _CATEGORIA},
    ),
    _tool(
        "receita_por_categoria",
        "Compara receita, pedidos, clientes e ticket médio entre categorias. "
        "Use para descobrir qual categoria vende mais.",
        {},
    ),
    _tool(
        "top_cidades",
        "Retorna as cidades com maior receita de pedidos concluídos. Use "
        "para perguntas sobre cidades, regiões ou ranking geográfico.",
        {
            "limite": {
                "type": "integer",
                "minimum": 1,
                "maximum": 20,
                "description": "Quantidade de cidades no ranking.",
            },
            "categoria": _CATEGORIA,
        },
    ),
    _tool(
        "receita_no_periodo",
        "Calcula o resumo de vendas em um período específico de datas. Use "
        "quando a pergunta mencionar datas, meses ou intervalos de tempo.",
        {
            "data_inicio": _DATA,
            "data_fim": _DATA,
            "categoria": _CATEGORIA,
        },
        ["data_inicio", "data_fim"],
    ),
    _tool(
        "taxa_cancelamento",
        "Retorna a taxa percentual de pedidos cancelados, opcionalmente "
        "filtrada por categoria.",
        {"categoria": _CATEGORIA},
    ),
]


def _validar_categoria(dados: pd.DataFrame, categoria: Any) -> str | None:
    if categoria in (None, "", "Todas", "todas"):
        return None
    if categoria not in set(dados["categoria"].dropna().unique()):
        raise ValueError(f"Categoria desconhecida: {categoria}")
    return str(categoria)


def executar_ferramenta(
    nome: str, argumentos: dict[str, Any], dados: pd.DataFrame
) -> dict[str, Any]:
    """Executa uma ferramenta pelo nome e retorna dados serializáveis."""
    argumentos = argumentos or {}
    categoria = _validar_categoria(dados, argumentos.get("categoria"))

    if nome == "resumo_vendas":
        return metrics.resumo_vendas(dados, categoria=categoria)
    if nome == "receita_mensal":
        tabela = metrics.receita_por_mes(dados, categoria=categoria)
        return {
            "categoria": categoria or "Todas",
            "receita_mensal": tabela.round(2).to_dict(orient="records"),
        }
    if nome == "receita_por_categoria":
        tabela = metrics.receita_por_categoria(dados)
        return {"categorias": tabela.round(2).to_dict(orient="records")}
    if nome == "top_cidades":
        tabela = metrics.top_cidades(
            dados,
            limite=int(argumentos.get("limite", 5)),
            categoria=categoria,
        )
        return {
            "categoria": categoria or "Todas",
            "cidades": tabela.round(2).to_dict(orient="records"),
        }
    if nome == "receita_no_periodo":
        return metrics.receita_no_periodo(
            dados,
            data_inicio=str(argumentos["data_inicio"]),
            data_fim=str(argumentos["data_fim"]),
            categoria=categoria,
        )
    if nome == "taxa_cancelamento":
        return {
            "categoria": categoria or "Todas",
            "taxa_cancelamento_percentual": round(
                metrics.taxa_cancelamento(dados, categoria=categoria), 2
            ),
        }
    raise ValueError(f"Ferramenta desconhecida: {nome}")
