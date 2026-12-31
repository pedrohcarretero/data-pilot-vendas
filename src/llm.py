"""Integração com o OpenRouter usando chamada de ferramentas."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any

import pandas as pd
import requests
from dotenv import load_dotenv

from src.tools import TOOLS, executar_ferramenta

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODELO_PADRAO = "openrouter/free"
MAX_RODADAS = 4

SYSTEM_PROMPT = """
Você é o assistente do Data Pilot, um painel de vendas.
Responda em português do Brasil, de forma clara e objetiva.
O Python calcula; você apenas explica.
Use as ferramentas sempre que a pergunta envolver números, rankings, períodos,
categorias, cidades ou cancelamentos. Nunca invente valores.
Se a ferramenta retornar erro ou dados insuficientes, informe isso.
Formate valores monetários em reais quando for apresentar o resultado.
""".strip()


@dataclass
class RespostaAgente:
    texto: str
    ferramentas: list[dict[str, Any]] = field(default_factory=list)


def _chamar_openrouter(mensagens: list[dict[str, Any]], api_key: str) -> dict:
    resposta = requests.post(
        OPENROUTER_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "X-Title": "Data Pilot",
        },
        json={
            "model": os.getenv("OPENROUTER_MODEL", MODELO_PADRAO),
            "messages": mensagens,
            "tools": TOOLS,
            "tool_choice": "auto",
            "temperature": 0,
        },
        timeout=90,
    )
    resposta.raise_for_status()
    return resposta.json()


def perguntar(pergunta: str, dados: pd.DataFrame) -> RespostaAgente:
    """Envia a pergunta ao modelo e executa as ferramentas solicitadas."""
    load_dotenv()
    api_key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        return RespostaAgente(
            "Configure OPENROUTER_API_KEY no arquivo .env para ativar o chat."
        )

    mensagens: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": pergunta},
    ]
    trace: list[dict[str, Any]] = []

    try:
        for _ in range(MAX_RODADAS):
            payload = _chamar_openrouter(mensagens, api_key)
            mensagem = payload["choices"][0]["message"]
            chamadas = mensagem.get("tool_calls") or []

            if not chamadas:
                return RespostaAgente(
                    mensagem.get("content")
                    or "O modelo não retornou uma resposta válida.",
                    trace,
                )

            mensagens.append(mensagem)
            for chamada in chamadas:
                funcao = chamada["function"]
                nome = funcao["name"]
                try:
                    argumentos = json.loads(funcao.get("arguments") or "{}")
                    resultado = executar_ferramenta(nome, argumentos, dados)
                except Exception as exc:  # devolve o erro ao modelo corrigir
                    argumentos = {}
                    resultado = {"erro": str(exc)}

                trace.append(
                    {
                        "ferramenta": nome,
                        "argumentos": argumentos,
                        "resultado": resultado,
                    }
                )
                mensagens.append(
                    {
                        "role": "tool",
                        "tool_call_id": chamada["id"],
                        "content": json.dumps(resultado, ensure_ascii=False),
                    }
                )
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "?"
        return RespostaAgente(
            f"O OpenRouter retornou erro HTTP {status}. Confira a chave, "
            "o modelo configurado e o limite do modelo gratuito.",
            trace,
        )
    except requests.RequestException:
        return RespostaAgente(
            "Não foi possível conectar ao OpenRouter. Tente novamente.",
            trace,
        )

    return RespostaAgente(
        "Não consegui concluir a consulta no número permitido de ferramentas.",
        trace,
    )
