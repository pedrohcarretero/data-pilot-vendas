"""Interface Streamlit do Data Pilot."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import metrics
from src.llm import perguntar
from src.preprocess import carregar_dados

load_dotenv(ROOT / ".env")


def brl(valor: float) -> str:
    texto = f"{valor:,.2f}"
    texto = texto.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


@st.cache_data
def dados() -> pd.DataFrame:
    return carregar_dados()


def painel(df: pd.DataFrame) -> None:
    st.title("📊 Data Pilot")
    st.caption(
        "Painel de vendas calculado em Python. Métricas financeiras usam "
        "somente pedidos concluídos."
    )

    categorias = sorted(df["categoria"].dropna().unique())
    selecionadas = st.multiselect(
        "Filtrar por categoria",
        categorias,
        placeholder="Todas as categorias",
    )
    filtrado = (
        df[df["categoria"].isin(selecionadas)] if selecionadas else df
    )

    resumo = metrics.resumo_vendas(filtrado)
    colunas = st.columns(3)
    colunas[0].metric("Receita total", brl(resumo["receita_total"]))
    colunas[1].metric("Pedidos concluídos", resumo["pedidos_concluidos"])
    colunas[2].metric("Ticket médio", brl(resumo["ticket_medio"]))

    colunas = st.columns(3)
    colunas[0].metric("Clientes únicos", resumo["clientes_unicos"])
    colunas[1].metric(
        "Receita média por cliente",
        brl(resumo["receita_media_por_cliente"]),
    )
    colunas[2].metric(
        "Taxa de cancelamento",
        f"{resumo['taxa_cancelamento_percentual']:.2f}%".replace(".", ","),
    )

    mensal = metrics.receita_por_mes(filtrado)
    st.subheader("Receita por mês")
    figura_mes = px.line(
        mensal,
        x="mes",
        y="receita",
        markers=True,
        labels={"mes": "Mês", "receita": "Receita (R$)"},
    )
    figura_mes.update_layout(hovermode="x unified")
    st.plotly_chart(figura_mes, width="stretch")

    esquerda, direita = st.columns(2)
    with esquerda:
        st.subheader("Top 5 cidades")
        cidades = metrics.top_cidades(filtrado, limite=5)
        figura_cidades = px.bar(
            cidades.sort_values("receita"),
            x="receita",
            y="cidade",
            orientation="h",
            labels={"receita": "Receita (R$)", "cidade": "Cidade"},
        )
        st.plotly_chart(figura_cidades, width="stretch")

    with direita:
        st.subheader("Receita por categoria")
        por_categoria = metrics.receita_por_categoria(filtrado)
        st.dataframe(
            por_categoria.style.format(
                {"receita": brl, "ticket_medio": brl}
            ),
            width="stretch",
            hide_index=True,
        )


def conversa(df: pd.DataFrame) -> None:
    st.title("💬 Converse com os dados")
    st.caption(
        "O modelo escolhe a ferramenta; o Python calcula e devolve o número."
    )

    if not os.getenv("OPENROUTER_API_KEY"):
        st.warning(
            "O chat ainda não está configurado. Copie `.env.example` para "
            "`.env`, informe sua chave do OpenRouter e reinicie o app."
        )

    with st.expander("Ferramentas disponíveis para o modelo"):
        st.markdown(
            """
            - `resumo_vendas`
            - `receita_mensal`
            - `receita_por_categoria`
            - `top_cidades`
            - `receita_no_periodo`
            - `taxa_cancelamento`
            """
        )

    st.markdown(
        "**Exemplos:** Qual foi a receita total? · Qual categoria vendeu mais? · "
        "Quais são as cinco cidades com maior receita? · "
        "Quanto vendemos entre 2025-06-01 e 2025-08-31?"
    )

    historico = st.session_state.setdefault("mensagens", [])
    for mensagem in historico:
        with st.chat_message(mensagem["role"]):
            st.write(mensagem["content"])
            if mensagem.get("ferramentas"):
                with st.expander("Ferramenta executada pelo Python"):
                    st.json(mensagem["ferramentas"])

    pergunta = st.chat_input("Pergunte sobre as vendas")
    if pergunta:
        historico.append({"role": "user", "content": pergunta})
        with st.chat_message("user"):
            st.write(pergunta)
        with st.chat_message("assistant"):
            with st.spinner("Escolhendo a ferramenta e calculando..."):
                resposta = perguntar(pergunta, df)
            st.write(resposta.texto)
            if resposta.ferramentas:
                with st.expander("Ferramenta executada pelo Python"):
                    st.json(resposta.ferramentas)
        historico.append(
            {
                "role": "assistant",
                "content": resposta.texto,
                "ferramentas": resposta.ferramentas,
            }
        )


def main() -> None:
    st.set_page_config(
        page_title="Data Pilot",
        page_icon="📊",
        layout="wide",
    )
    df = dados()
    with st.sidebar:
        st.header("Data Pilot")
        pagina = st.radio(
            "Menu",
            ["Painel de vendas", "Converse com os dados"],
        )
        st.caption(f"{len(df)} pedidos carregados após a limpeza.")

    if pagina == "Painel de vendas":
        painel(df)
    else:
        conversa(df)


if __name__ == "__main__":
    main()
