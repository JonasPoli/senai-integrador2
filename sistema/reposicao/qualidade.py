"""Regras de qualidade de estoque, pedidos e recebimentos (M02 seção 3; M03 seções 4, 5 e 9).

Todas as funções recebem a data T e só olham registros anteriores a T.
"""
from __future__ import annotations

import datetime as dt

import pandas as pd

from .dados import Base


def recebimentos_ate(base: Base, T: dt.date, item: str | None = None) -> pd.DataFrame:
    r = base.recebimentos[base.recebimentos["data_recebimento"] < T]
    return r if item is None else r[r["item"] == item]


def situacao_pedidos(base: Base, T: dt.date, item: str | None = None) -> pd.DataFrame:
    """Classifica cada pedido emitido antes de T em completo, aberto ou cancelado.

    - completo: recebido (válido, antes de T) >= 95% do pedido (M01, seção 2, p. 3)
    - cancelado: nenhum recebimento e data prometida vencida há mais de 45 dias (M02, seção 3, p. 2)
    - aberto: os demais; a quantidade a receber entra na posição de estoque
    A data de conclusão é a do recebimento que levou o acumulado a 95%.
    """
    frac = float(base.cfg["regras"]["fracao_pedido_completo"])
    dias_cancel = float(base.politica["dias_para_considerar_pedido_cancelado"])
    p = base.pedidos[base.pedidos["data_pedido"] < T].copy()
    if item is not None:
        p = p[p["item"] == item]
    r = recebimentos_ate(base, T, item)
    r = r[~r["data_invalida"]].sort_values("data_recebimento")
    r = r.merge(p[["pedido", "quantidade_pedida"]], on="pedido")
    r["acumulado"] = r.groupby("pedido")["quantidade_recebida"].cumsum()
    conclusao = r[r["acumulado"] >= frac * r["quantidade_pedida"]].groupby("pedido")["data_recebimento"].min()
    recebido = r.groupby("pedido")["quantidade_recebida"].sum()
    n_receb = r.groupby("pedido").size()
    p["recebido"] = p["pedido"].map(recebido).fillna(0.0)
    p["n_recebimentos"] = p["pedido"].map(n_receb).fillna(0).astype(int)
    p["data_conclusao"] = p["pedido"].map(conclusao)
    vencido = p["data_prometida"].map(lambda d: (T - d).days)
    p["situacao"] = "aberto"
    p.loc[p["data_conclusao"].notna(), "situacao"] = "completo"
    p.loc[(p["situacao"] == "aberto") & (p["recebido"] == 0) & (vencido > dias_cancel), "situacao"] = "cancelado"
    p["a_receber"] = (p["quantidade_pedida"] - p["recebido"]).where(p["situacao"] == "aberto", 0.0)
    p["dias_em_aberto"] = p["data_pedido"].map(lambda d: (T - d).days)
    p["dias_vencido"] = vencido
    return p


def saldo_reconstituido(base: Base, T: dt.date, item: str) -> dict:
    """Saldo físico no último dia anterior a T (M02, seção 3; M03, seção 4).

    Se o saldo é negativo, usa o último saldo não negativo, soma os
    recebimentos válidos e subtrai as vendas válidas posteriores a ele.
    """
    e = base.estoque[(base.estoque["item"] == item) & (base.estoque["data"] < T)].sort_values("data")
    if e.empty:
        return {"saldo": 0.0, "data": None, "reconstituido": False}
    ult = e.iloc[-1]
    if ult["saldo"] >= 0:
        return {"saldo": float(ult["saldo"]), "data": ult["data"].isoformat(), "reconstituido": False}
    validos = e[e["saldo"] >= 0]
    if validos.empty:
        return {"saldo": 0.0, "data": ult["data"].isoformat(), "reconstituido": True, "saldo_registrado": float(ult["saldo"])}
    ref = validos.iloc[-1]
    r = recebimentos_ate(base, T, item)
    r = r[(~r["data_invalida"]) & (r["data_recebimento"] > ref["data"])]
    v = base.vendas[(base.vendas["item"] == item) & (base.vendas["data"] > ref["data"]) & (base.vendas["data"] < T)]
    saldo = float(ref["saldo"]) + float(r["quantidade_recebida"].sum()) - float(v["unidades"].sum())
    return {"saldo": max(saldo, 0.0), "data": ult["data"].isoformat(), "reconstituido": True,
            "saldo_registrado": float(ult["saldo"]), "base_reconstituicao": ref["data"].isoformat()}


def ocorrencias_validas(base: Base, T: dt.date, item: str, fornecedor: str) -> pd.DataFrame:
    """Ocorrências disponíveis antes das 08:00 de T (M02, seção 1, p. 2)."""
    hh, mm = map(int, base.cfg["regras"]["hora_corte_ocorrencias"].split(":"))
    tz = base.ocorrencias["horario"].iloc[0].tzinfo
    corte = pd.Timestamp(dt.datetime(T.year, T.month, T.day, hh, mm), tz=tz)
    o = base.ocorrencias
    o = o[(o["horario"] < corte)
          & (o["item"].isin([item, "TODOS"]))
          & (o["fornecedor"].isin([fornecedor, "TODOS"]))]
    return o


def relatorio_qualidade(base: Base, T: dt.date, item: str, dias_ruptura_janela: int, inicio_janela: dt.date) -> dict:
    """Relatório mínimo do M03, seção 9, p. 3 (até o dia anterior a T)."""
    v = base.vendas[base.vendas["data"] < T]
    vi = v[v["item"] == item]
    est = base.estoque[base.estoque["data"] < T]
    rec = recebimentos_ate(base, T)
    ped = situacao_pedidos(base, T)
    ped_i = ped[ped["item"] == item]
    return {
        "periodo": {"inicio": base.primeira_data.isoformat(), "fim": (T - dt.timedelta(days=1)).isoformat()},
        "linhas_lidas": int(v["linhas"].sum()),
        "arquivos_vendas": len(base.arquivos_vendas()),
        "geral": {
            "duplicadas_removidas": int(v["duplicadas"].sum()),
            "devolucoes": int(v["devolucoes"].sum()),
            "linhas_cx_convertidas": int(v["linhas_cx"].sum()),
            "saldos_negativos": int((est["saldo"] < 0).sum()),
            "recebimentos_data_invalida": int(rec["data_invalida"].sum()),
            "pedidos_cancelados": int((ped["situacao"] == "cancelado").sum()),
        },
        "item": {
            "linhas": int(vi["linhas"].sum()),
            "duplicadas_removidas": int(vi["duplicadas"].sum()),
            "devolucoes": int(vi["devolucoes"].sum()),
            "devolucoes_unidades": float(vi["devolucoes_un"].sum()),
            "linhas_cx_convertidas": int(vi["linhas_cx"].sum()),
            "saldos_negativos": int(((est["item"] == item) & (est["saldo"] < 0)).sum()),
            "recebimentos_data_invalida": int(rec[(rec["item"] == item)]["data_invalida"].sum()),
            "pedidos_cancelados": ped_i[ped_i["situacao"] == "cancelado"]["pedido"].tolist(),
            "dias_ruptura_janela": int(dias_ruptura_janela),
            "inicio_janela": inicio_janela.isoformat(),
        },
        "fonte": "M03, seção 9, p. 3",
    }
