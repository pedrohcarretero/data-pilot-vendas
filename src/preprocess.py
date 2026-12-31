"""ETL dos dados de vendas.

Lê ``data/sales.csv``, padroniza os campos e grava
``data_processed/sales_clean.csv`` usando ``;`` como separador e vírgula
como separador decimal.
"""

from pathlib import Path
import unicodedata

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "sales.csv"
CLEAN_PATH = ROOT / "data_processed" / "sales_clean.csv"
TEXT_COLUMNS = [
    "pedido_id", "produto", "categoria", "cliente_id", "cidade", "canal", "status"
]


def _sem_acento(valor: str) -> str:
    normalizado = unicodedata.normalize("NFKD", valor)
    return "".join(c for c in normalizado if not unicodedata.combining(c))


def limpar_dados(df: pd.DataFrame) -> pd.DataFrame:
    """Retorna uma cópia limpa e tipada da base de vendas."""
    dados = df.drop_duplicates().copy()

    for coluna in TEXT_COLUMNS:
        dados[coluna] = dados[coluna].astype("string").str.strip()
        dados[coluna] = dados[coluna].replace("", pd.NA)

    dados["data"] = pd.to_datetime(dados["data"], errors="coerce")
    dados["quantidade"] = pd.to_numeric(dados["quantidade"], errors="coerce")
    dados["preco_unitario"] = pd.to_numeric(
        dados["preco_unitario"], errors="coerce"
    )

    dados = dados.dropna(
        subset=["pedido_id", "data", "quantidade", "preco_unitario"]
    )
    dados = dados[
        (dados["quantidade"] > 0) & (dados["preco_unitario"] > 0)
    ].copy()

    descritivas = ["produto", "categoria", "cliente_id", "cidade", "canal", "status"]
    dados[descritivas] = dados[descritivas].fillna("Não informado")

    dados["status"] = (
        dados["status"]
        .str.casefold()
        .map(lambda valor: _sem_acento(str(valor)))
        .replace({"concluido": "concluido", "cancelado": "cancelado"})
    )
    dados["quantidade"] = dados["quantidade"].astype(int)
    dados["receita"] = dados["quantidade"] * dados["preco_unitario"]
    dados["mes"] = dados["data"].dt.to_period("M").astype("string")

    return dados.sort_values(["data", "pedido_id"]).reset_index(drop=True)


def preparar_dados(
    origem: Path = RAW_PATH, destino: Path = CLEAN_PATH
) -> pd.DataFrame:
    """Executa o ETL completo e grava o CSV tratado."""
    bruto = pd.read_csv(origem)
    limpo = limpar_dados(bruto)
    destino.parent.mkdir(parents=True, exist_ok=True)
    limpo.to_csv(
        destino,
        index=False,
        sep=";",
        decimal=",",
        date_format="%Y-%m-%d",
    )
    return limpo


def carregar_dados() -> pd.DataFrame:
    """Carrega o CSV tratado, gerando-o primeiro se ele ainda não existir."""
    if not CLEAN_PATH.exists():
        preparar_dados()
    dados = pd.read_csv(CLEAN_PATH, sep=";", decimal=",", parse_dates=["data"])
    return dados


if __name__ == "__main__":
    resultado = preparar_dados()
    print(f"Arquivo tratado gerado: {CLEAN_PATH}")
    print(f"Registros: {len(resultado)} | Colunas: {len(resultado.columns)}")
