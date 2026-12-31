"""Métricas de negócio do Data Pilot.

Regra central do projeto: toda métrica financeira é calculada em Python,
somente sobre pedidos concluídos. O modelo de linguagem apenas escolhe a
ferramenta e explica o resultado retornado por estas funções.
"""

from __future__ import annotations

import pandas as pd


def _filtrar(
    dados: pd.DataFrame,
    categoria: str | None = None,
    data_inicio: str | None = None,
    data_fim: str | None = None,
    somente_concluidos: bool = True,
) -> pd.DataFrame:
    resultado = dados.copy()
    if somente_concluidos:
        resultado = resultado[resultado["status"] == "concluido"]
    if categoria:
        resultado = resultado[resultado["categoria"] == categoria]
    if data_inicio:
        resultado = resultado[
            resultado["data"] >= pd.to_datetime(data_inicio)
        ]
    if data_fim:
        resultado = resultado[resultado["data"] <= pd.to_datetime(data_fim)]
    return resultado


def receita_total(dados: pd.DataFrame, **filtros) -> float:
    return float(_filtrar(dados, **filtros)["receita"].sum())


def total_pedidos(dados: pd.DataFrame, **filtros) -> int:
    return int(_filtrar(dados, **filtros)["pedido_id"].nunique())


def clientes_unicos(dados: pd.DataFrame, **filtros) -> int:
    return int(_filtrar(dados, **filtros)["cliente_id"].nunique())


def ticket_medio(dados: pd.DataFrame, **filtros) -> float:
    pedidos = total_pedidos(dados, **filtros)
    return receita_total(dados, **filtros) / pedidos if pedidos else 0.0


def receita_media_por_cliente(dados: pd.DataFrame, **filtros) -> float:
    """Melhoria escolhida: receita concluída dividida por clientes únicos."""
    clientes = clientes_unicos(dados, **filtros)
    return receita_total(dados, **filtros) / clientes if clientes else 0.0


def taxa_cancelamento(
    dados: pd.DataFrame,
    categoria: str | None = None,
    data_inicio: str | None = None,
    data_fim: str | None = None,
) -> float:
    filtrados = _filtrar(
        dados,
        categoria=categoria,
        data_inicio=data_inicio,
        data_fim=data_fim,
        somente_concluidos=False,
    )
    total = filtrados["pedido_id"].nunique()
    cancelados = filtrados.loc[
        filtrados["status"] == "cancelado", "pedido_id"
    ].nunique()
    return float(cancelados / total * 100) if total else 0.0


def resumo_vendas(
    dados: pd.DataFrame,
    categoria: str | None = None,
    data_inicio: str | None = None,
    data_fim: str | None = None,
) -> dict:
    filtros = {
        "categoria": categoria,
        "data_inicio": data_inicio,
        "data_fim": data_fim,
    }
    concluidos = _filtrar(dados, **filtros)
    return {
        "categoria": categoria or "Todas",
        "data_inicio": data_inicio,
        "data_fim": data_fim,
        "receita_total": round(receita_total(dados, **filtros), 2),
        "pedidos_concluidos": total_pedidos(dados, **filtros),
        "unidades_vendidas": int(concluidos["quantidade"].sum()),
        "clientes_unicos": clientes_unicos(dados, **filtros),
        "ticket_medio": round(ticket_medio(dados, **filtros), 2),
        "receita_media_por_cliente": round(
            receita_media_por_cliente(dados, **filtros), 2
        ),
        "taxa_cancelamento_percentual": round(
            taxa_cancelamento(dados, **filtros), 2
        ),
    }


def receita_por_mes(
    dados: pd.DataFrame, categoria: str | None = None
) -> pd.DataFrame:
    concluidos = _filtrar(dados, categoria=categoria)
    return (
        concluidos.groupby("mes", as_index=False)["receita"]
        .sum()
        .sort_values("mes")
        .reset_index(drop=True)
    )


def receita_por_categoria(dados: pd.DataFrame) -> pd.DataFrame:
    concluidos = _filtrar(dados)
    resultado = (
        concluidos.groupby("categoria", as_index=False)
        .agg(
            receita=("receita", "sum"),
            pedidos=("pedido_id", "nunique"),
            clientes=("cliente_id", "nunique"),
        )
        .sort_values("receita", ascending=False)
        .reset_index(drop=True)
    )
    resultado["ticket_medio"] = resultado["receita"] / resultado["pedidos"]
    return resultado


def top_cidades(
    dados: pd.DataFrame, limite: int = 5, categoria: str | None = None
) -> pd.DataFrame:
    """Melhoria escolhida: cidades com maior receita concluída."""
    concluidos = _filtrar(dados, categoria=categoria)
    return (
        concluidos.groupby("cidade", as_index=False)
        .agg(
            receita=("receita", "sum"),
            pedidos=("pedido_id", "nunique"),
            clientes=("cliente_id", "nunique"),
        )
        .sort_values("receita", ascending=False)
        .head(max(1, min(int(limite), 20)))
        .reset_index(drop=True)
    )


def receita_no_periodo(
    dados: pd.DataFrame,
    data_inicio: str,
    data_fim: str,
    categoria: str | None = None,
) -> dict:
    """Melhoria escolhida: resumo filtrado por um período de datas."""
    if pd.to_datetime(data_inicio) > pd.to_datetime(data_fim):
        raise ValueError("data_inicio deve ser anterior ou igual a data_fim")
    return resumo_vendas(
        dados,
        categoria=categoria,
        data_inicio=data_inicio,
        data_fim=data_fim,
    )
