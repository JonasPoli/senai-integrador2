"""MCP e agente. Requer a API no ar em 127.0.0.1:8000 para os testes marcados 'api'."""
import asyncio

import httpx
import pytest

from agente.agente import Agente, extrair_parametros, verificar_numeros
from agente.cliente_mcp import chamar, ferramentas, sessao_mcp


def _api_no_ar():
    try:
        return httpx.get("http://127.0.0.1:8000/saude", timeout=2).status_code == 200
    except httpx.HTTPError:
        return False


api = pytest.mark.skipif(not _api_no_ar(), reason="API local fora do ar")


def test_extrair_parametros():
    assert extrair_parametros("Quanto comprar do I33 em 14/09/2026 se o fornecedor atrasar 7 dias?") == \
        {"item": "I33", "data_revisao": "2026-09-14", "atraso_dias": 7}


def test_verificacao_detecta_numero_inventado():
    assert verificar_numeros("pedir 1440 un", [{"q": 1440}], "")["ok"]
    assert not verificar_numeros("pedir 1500 un", [{"q": 1440}], "")["ok"]


def test_mcp_lista_ferramentas():
    async def f():
        async with sessao_mcp() as s:
            return [t.name for t in await ferramentas(s)]
    assert "calcular_reposicao" in asyncio.run(f())


def test_api_indisponivel():
    r = asyncio.run(Agente(env_mcp={"REPOSICAO_API_URL": "http://127.0.0.1:8999"}, forcar_deterministico=True)
                    .responder("Quanto comprar do I01 em 2026-06-15?"))
    assert r["chamadas"][0]["resultado"]["erro"] == "API_INDISPONIVEL"
    assert "indisponíveis" in r["resposta"] and r["verificacao_numeros"]["ok"]


@api
def test_mcp_igual_api():
    async def f():
        async with sessao_mcp() as s:
            return await chamar(s, "calcular_reposicao", {"item": "I12", "data_revisao": "2026-08-24"})
    via_mcp = asyncio.run(f())
    via_api = httpx.get("http://127.0.0.1:8000/reposicao", params={"item": "I12", "data_revisao": "2026-08-24"}, timeout=120).json()
    assert via_mcp == via_api


@api
def test_agente_numeros_rastreados():
    r = asyncio.run(Agente(forcar_deterministico=True).responder("Quanto comprar do I01 em 15/06/2026 com atraso de 7 dias?"))
    assert r["verificacao_numeros"]["ok"] and r["chamadas"][0]["ferramenta"] == "calcular_reposicao"


@api
def test_agente_sem_fonte():
    r = asyncio.run(Agente(forcar_deterministico=True).responder("Qual a previsão do tempo para amanhã?"))
    assert "Não encontrei trecho" in r["resposta"]
