"""Cliente MCP: inicia o servidor MCP por stdio, lista e chama ferramentas."""
from __future__ import annotations

import json
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

RAIZ = Path(__file__).resolve().parent.parent
SERVIDOR = RAIZ / "mcp_servidor" / "servidor.py"


@asynccontextmanager
async def sessao_mcp(env: dict | None = None):
    import os
    ambiente = dict(os.environ)
    ambiente.update(env or {})
    params = StdioServerParameters(command=sys.executable, args=[str(SERVIDOR)], env=ambiente)
    async with stdio_client(params) as (leitura, escrita):
        async with ClientSession(leitura, escrita) as s:
            await s.initialize()
            yield s


def conteudo(resultado) -> dict:
    """Extrai o JSON do resultado de uma ferramenta MCP."""
    sc = getattr(resultado, "structured_content", None) or getattr(resultado, "structuredContent", None)
    if isinstance(sc, dict):
        return sc.get("result", sc) if set(sc) == {"result"} else sc
    for c in getattr(resultado, "content", []) or []:
        txt = getattr(c, "text", None)
        if txt:
            try:
                return json.loads(txt)
            except json.JSONDecodeError:
                return {"texto": txt}
    return {}


async def ferramentas(s: ClientSession) -> list:
    return (await s.list_tools()).tools


async def chamar(s: ClientSession, nome: str, argumentos: dict) -> dict:
    return conteudo(await s.call_tool(nome, argumentos))
