"""Servidor MCP (stdio) que expõe as ferramentas de cálculo.

Cada ferramenta faz uma requisição GET à API local e devolve o JSON recebido.
O servidor não calcula nada: se a API estiver fora do ar, devolve um erro
explícito (`API_INDISPONIVEL`), e o agente deve dizer isso ao usuário.

Executar sozinho (para depuração):  python mcp_servidor/servidor.py
"""
from __future__ import annotations

import json
import os
import sys
import tomllib
from pathlib import Path

import logging

import httpx
from mcp.server import MCPServer

RAIZ = Path(__file__).resolve().parent.parent
with open(RAIZ / "config" / "parametros.toml", "rb") as f:
    _CFG = tomllib.load(f)
URL = os.environ.get("REPOSICAO_API_URL", f"http://{_CFG['api']['host']}:{_CFG['api']['porta']}")
TIMEOUT = float(_CFG["api"]["timeout_s"])

logging.getLogger("httpx").setLevel(logging.WARNING)

mcp = MCPServer(name="reposicao-planalto",
                instructions="Ferramentas de cálculo de reposição e de busca nos manuais da Distribuidora Planalto.")


def _get(caminho: str, params: dict) -> dict:
    params = {k: v for k, v in params.items() if v is not None}
    try:
        r = httpx.get(f"{URL}{caminho}", params=params, timeout=TIMEOUT)
    except httpx.HTTPError as e:
        return {"erro": "API_INDISPONIVEL", "status": None,
                "mensagem": f"A API de dados não respondeu em {URL} ({type(e).__name__}). Nenhum número pode ser calculado."}
    try:
        corpo = r.json()
    except json.JSONDecodeError:
        corpo = {"mensagem": r.text[:300]}
    if r.status_code >= 400:
        return {"erro": corpo.get("erro", "ERRO_API"), "status": r.status_code, "mensagem": corpo.get("mensagem"), **{
            k: v for k, v in corpo.items() if k not in ("erro", "mensagem")}}
    return corpo


@mcp.tool()
def calcular_reposicao(item: str, data_revisao: str, atraso_dias: int | None = None, nivel_servico: float | None = None,
                       janela_dias: int | None = None, metodo_previsao: str | None = None,
                       horizonte_dias: int | None = None, tratamento_ruptura: str | None = None) -> dict:
    """Calcula quanto repor de um item na data de revisão (AAAA-MM-DD), o risco de ruptura e o efeito de um atraso
    do fornecedor (dias corridos). Devolve quantidades, riscos, custos, posição de estoque, qualidade e limitações."""
    return _get("/reposicao", dict(item=item, data_revisao=data_revisao, atraso_dias=atraso_dias,
                                   nivel_servico=nivel_servico, janela_dias=janela_dias,
                                   metodo_previsao=metodo_previsao, horizonte_dias=horizonte_dias,
                                   tratamento_ruptura=tratamento_ruptura))


@mcp.tool()
def buscar_manuais(pergunta: str) -> dict:
    """Busca trechos dos manuais M01, M02 e M03 com código, edição, seção e página. Se nada relevante for
    encontrado, devolve encontrado=false."""
    return _get("/manuais/buscar", {"pergunta": pergunta})


@mcp.tool()
def comparar_previsoes(item: str, data_revisao: str) -> dict:
    """Compara métodos de previsão por origem móvel antes da data de revisão (MAE, RMSE, MAPE, cobertura)."""
    return _get("/previsao/comparar", {"item": item, "data_revisao": data_revisao})


@mcp.tool()
def analisar_sensibilidade(item: str, data_revisao: str) -> dict:
    """Mostra como quantidade, risco e custo mudam com o atraso, o nível de serviço, a janela, o horizonte e o método."""
    return _get("/sensibilidade", {"item": item, "data_revisao": data_revisao})


@mcp.tool()
def listar_itens() -> dict:
    """Lista os itens cadastrados (código, descrição, classe e fornecedor)."""
    return _get("/itens", {})


if __name__ == "__main__":
    mcp.run("stdio")
