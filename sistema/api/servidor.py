"""API local: consultas por HTTP GET com resposta em JSON.

Executar:  python -m uvicorn api.servidor:app --port 8000
Documentação interativa: http://127.0.0.1:8000/docs
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reposicao.analise import analisar  # noqa: E402
from reposicao.dados import Base  # noqa: E402
from reposicao.erros import ErroReposicao  # noqa: E402
from reposicao.estudos import (comparar_previsoes, sensibilidade, validar_simulacao,  # noqa: E402
                               verificacao_retrospectiva)

app = FastAPI(title="Reposição Planalto", version="1.0.0",
              description="Protótipo de apoio à decisão de reposição (dados e manuais fictícios).")
_estado: dict = {}


def base() -> Base:
    if "base" not in _estado:
        _estado["base"] = Base()
    return _estado["base"]


def buscador():
    if "rag" not in _estado:
        from rag.busca import BuscadorManuais
        _estado["rag"] = BuscadorManuais(base().cfg)
    return _estado["rag"]


@app.exception_handler(ErroReposicao)
async def _erro_dominio(_: Request, e: ErroReposicao):
    return JSONResponse(status_code=e.status, content={"erro": type(e).__name__, "mensagem": e.mensagem, **e.detalhes})


@app.exception_handler(ValueError)
async def _erro_valor(_: Request, e: ValueError):
    return JSONResponse(status_code=422, content={"erro": "ParametroInvalido", "mensagem": str(e)})


# parâmetros de decisão comuns
def _p(atraso_dias, nivel_servico, janela_dias, metodo_previsao, horizonte_dias, tratamento_ruptura,
       metodo_estoque, n_simulacoes, semente):
    return dict(atraso_dias=atraso_dias, nivel_servico=nivel_servico, janela_dias=janela_dias,
                metodo_previsao=metodo_previsao, horizonte_dias=horizonte_dias,
                tratamento_ruptura=tratamento_ruptura, metodo_estoque=metodo_estoque,
                n_simulacoes=n_simulacoes, semente=semente)


Q = dict(
    atraso_dias=Query(None, description="Dias corridos de atraso a simular"),
    nivel_servico=Query(None, description="Padrão: nível da classe (M02, seção 2)"),
    janela_dias=Query(None, description="Dias corridos de histórico de demanda"),
    metodo_previsao=Query(None, description="media|media_movel|ses|dia_semana|ingenuo_semanal|sazonal|auto"),
    horizonte_dias=Query(None, description="Dias corridos cobertos além do prazo (ciclo)"),
    tratamento_ruptura=Query(None, description="descartar|incluir|imputar"),
    metodo_estoque=Query(None, description="normal|simulacao|auto"),
    n_simulacoes=Query(None), semente=Query(None),
)


@app.get("/", include_in_schema=False)
def raiz():
    """A raiz leva à documentação interativa da API."""
    from fastapi.responses import RedirectResponse
    return RedirectResponse("/docs")


@app.get("/saude")
def saude():
    b = base()
    return {"status": "ok", "primeira_data": b.primeira_data.isoformat(), "ultima_data": b.ultima_data.isoformat(),
            "itens": len(b.itens), "linhas_vendas": int(b.vendas["linhas"].sum())}


@app.get("/itens")
def itens():
    b = base()
    return {"itens": b.itens.reset_index()[["item", "descricao", "classe", "fornecedor"]].to_dict("records")}


@app.get("/reposicao")
def reposicao(item: str, data_revisao: str,
              atraso_dias: Optional[int] = Q["atraso_dias"], nivel_servico: Optional[float] = Q["nivel_servico"],
              janela_dias: Optional[int] = Q["janela_dias"], metodo_previsao: Optional[str] = Q["metodo_previsao"],
              horizonte_dias: Optional[int] = Q["horizonte_dias"],
              tratamento_ruptura: Optional[str] = Q["tratamento_ruptura"],
              metodo_estoque: Optional[str] = Q["metodo_estoque"],
              n_simulacoes: Optional[int] = Q["n_simulacoes"], semente: Optional[int] = Q["semente"]):
    return analisar(base(), item, data_revisao, **_p(atraso_dias, nivel_servico, janela_dias, metodo_previsao,
                                                    horizonte_dias, tratamento_ruptura, metodo_estoque,
                                                    n_simulacoes, semente))


@app.get("/qualidade")
def qualidade(item: str, data_revisao: str):
    r = analisar(base(), item, data_revisao, n_simulacoes=200, metodo_previsao="media")
    return {"item": item, "data_revisao": r["parametros"]["data_revisao"], "qualidade": r["qualidade"],
            "posicao_estoque": r["posicao_estoque"]}


@app.get("/previsao/comparar")
def previsao_comparar(item: str, data_revisao: str, janela_dias: Optional[int] = None,
                      tratamento_ruptura: Optional[str] = None):
    return comparar_previsoes(base(), item, data_revisao, janela_dias=janela_dias,
                              tratamento_ruptura=tratamento_ruptura)


@app.get("/sensibilidade")
def sensib(item: str, data_revisao: str, n_simulacoes: Optional[int] = None, atraso_dias: Optional[int] = None):
    return sensibilidade(base(), item, data_revisao, n_simulacoes=n_simulacoes, atraso_dias=atraso_dias)


@app.get("/simulacao/validar")
def sim_validar(item: str, data_revisao: str, n_revisoes: int = 26):
    return validar_simulacao(base(), item, data_revisao, n_revisoes=n_revisoes)


@app.get("/verificacao")
def verificacao(item: str, data_revisao: str, atraso_dias: Optional[int] = None):
    """Verificação RETROSPECTIVA: usa dados posteriores a T e é marcada como tal."""
    return verificacao_retrospectiva(base(), item, data_revisao, atraso_dias=atraso_dias)


@app.get("/serie")
def serie(item: str, data_revisao: str, janela_dias: Optional[int] = None,
          tratamento_ruptura: Optional[str] = None):
    """Série diária da janela anterior a T (vendas, demanda tratada, saldo, ruptura), para gráficos."""
    import datetime as dt
    from reposicao import demanda as dem
    from reposicao.analise import _limpar, montar_parametros
    b = base()
    p = montar_parametros(b, item, data_revisao, janela_dias=janela_dias, tratamento_ruptura=tratamento_ruptura)
    T = dt.date.fromisoformat(p["data_revisao"])
    bruta = dem.serie_diaria(b, item, b.primeira_data, T)
    trat = dem.tratar_ruptura(bruta, "imputar" if p["tratamento_ruptura"] == "descartar" else p["tratamento_ruptura"])
    ini = T - dt.timedelta(days=p["janela_dias"])
    trat = trat[trat["data"] >= ini]
    linhas = [{"data": r.data.isoformat(), "vendas": r.vendas, "demanda": r.demanda,
               "saldo": None if pd_isna(r.saldo) else r.saldo, "ruptura": bool(r.ruptura)} for r in trat.itertuples()]
    return _limpar({"item": item, "data_revisao": p["data_revisao"], "janela_inicio": ini.isoformat(),
                    "tratamento_ruptura": p["tratamento_ruptura"], "dias": linhas,
                    "dias_ruptura": sum(l["ruptura"] for l in linhas)})


def pd_isna(v) -> bool:
    try:
        return v != v  # NaN
    except Exception:
        return False


@app.get("/manuais/buscar")
def manuais_buscar(pergunta: str, top_k: Optional[int] = None):
    return buscador().buscar(pergunta, top_k)
