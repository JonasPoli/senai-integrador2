"""Estudos sobre a decisão: sensibilidade, comparação de previsões, validação
da simulação contra o passado e verificação retrospectiva (posterior a T)."""
from __future__ import annotations

import datetime as dt

import numpy as np

from .analise import _limpar, analisar, escolher_metodo, montar_parametros, preparar
from .calendario import para_data
from .dados import Base
from .previsao import validar_origem_movel
from .qualidade import situacao_pedidos
from .simulacao import SimuladorCiclo


def _resumo(r: dict) -> dict:
    b, a = r["cenario_base"], r["cenario_atraso"]
    return {"q_base": b["quantidade_sugerida"], "q_atraso": a["quantidade_sugerida"],
            "risco_base": b["risco_com_quantidade_sugerida"]["risco_ruptura"],
            "risco_atraso_q_base": a["risco_com_quantidade_base"]["risco_ruptura"],
            "risco_atraso_q_ajustada": a["risco_com_quantidade_sugerida"]["risco_ruptura"],
            "manutencao_mensal_base_rs": r["custos"]["base"]["manutencao_mensal_rs"],
            "manutencao_mensal_adicional_rs": r["custos"]["manutencao_mensal_adicional_rs"],
            "previsao_media_diaria": r["demanda"]["previsao_media_diaria"],
            "metodo_previsao": r["demanda"]["metodo_previsao"],
            "escalonamento": r["escalonamento"]["gerencia"]}


def sensibilidade(base: Base, item: str, data_revisao, n_simulacoes: int | None = None, **fixos) -> dict:
    """Varia um parâmetro de cada vez, mantendo os demais no padrão."""
    p0 = montar_parametros(base, item, data_revisao, n_simulacoes=n_simulacoes, **fixos)
    n_simulacoes = p0["n_simulacoes"]  # mesmo número da decisão: comparações com os mesmos parâmetros
    comuns = {k: p0[k] for k in ("atraso_dias", "nivel_servico", "janela_dias", "metodo_previsao",
                                 "horizonte_dias", "tratamento_ruptura", "semente")}
    comuns["n_simulacoes"] = n_simulacoes
    ref = analisar(base, item, data_revisao, **comuns)
    comuns["metodo_previsao"] = ref["demanda"]["metodo_previsao"]  # fixa o método nas outras variações
    grades = {
        "atraso_dias": [0, 3, 7, 14],
        "nivel_servico": [0.90, 0.95, 0.98, 0.99],
        "janela_dias": [91, 182, 364],
        "horizonte_dias": [7, 14],
        "metodo_previsao": ["media", "media_movel", "ses", "dia_semana", "sazonal"],
        "tratamento_ruptura": ["incluir", "descartar", "imputar"],
    }
    out = {}
    for par, valores in grades.items():
        linhas = []
        for v in valores:
            kw = dict(comuns)
            kw[par] = v
            try:
                linhas.append({"valor": v, **_resumo(analisar(base, item, data_revisao, **kw))})
            except Exception as e:  # registra e segue
                linhas.append({"valor": v, "erro": str(e)})
        out[par] = linhas
    return _limpar({"tipo": "sensibilidade", "item": item, "data_revisao": p0["data_revisao"],
                    "referencia": {"parametros": comuns, **_resumo(ref)}, "variacoes": out})


def comparar_previsoes(base: Base, item: str, data_revisao, **kw) -> dict:
    p = montar_parametros(base, item, data_revisao, **kw)
    ctx = preparar(base, p)
    val = validar_origem_movel(ctx["hist"], ctx["T"], len(ctx["alvo"]), base.cfg, p["janela_dias"], base.calendario)
    return _limpar({"tipo": "comparacao_previsao", "item": item, "data_revisao": p["data_revisao"],
                    "janela_dias": p["janela_dias"], "tratamento_ruptura": p["tratamento_ruptura"], **val})


def validar_simulacao(base: Base, item: str, data_revisao, n_revisoes: int = 26, n_simulacoes: int = 2000, **kw) -> dict:
    """Calibração: nas revisões passadas (segundas anteriores a T cujo ciclo já
    terminou antes de T), simula o risco com a quantidade que a empresa de fato
    pediu e compara com a ruptura observada (saldo zero em dia útil) no ciclo.
    Usa apenas dados anteriores a T.
    """
    p = montar_parametros(base, item, data_revisao, n_simulacoes=n_simulacoes, **kw)
    T = para_data(p["data_revisao"])
    linhas = []
    k = 0
    while len(linhas) < n_revisoes and k < 80:
        k += 1
        Tk = T - dt.timedelta(days=7 * k)
        while not base.calendario.dia_util(Tk):
            Tk += dt.timedelta(days=1)
        if Tk <= base.primeira_data + dt.timedelta(days=60):
            break
        try:
            pk = montar_parametros(base, item, Tk, **{x: p[x] for x in ("janela_dias", "horizonte_dias",
                                   "tratamento_ruptura", "semente", "n_simulacoes")}, metodo_previsao="media")
        except Exception:
            continue
        ctx = preparar(base, pk)
        pz = ctx["pz"]
        fim_ciclo = Tk + dt.timedelta(days=int(round(pz["media_corridos"])) + 7 + pk["horizonte_dias"])
        if fim_ciclo >= T:
            continue  # o resultado do ciclo ainda não era conhecido em T
        from .qualidade import saldo_reconstituido
        from . import demanda as dem
        jan = ctx["jan"]
        m, s = dem.media_desvio(jan["demanda"])
        dist = dem.escolher_distribuicao(jan["demanda"].to_numpy(), float(base.cfg["demanda"]["limite_alto_giro"]),
                                         float(base.cfg["demanda"]["dispersao_binomial_negativa"]))
        fam = dist["familia"] if dist["familia"] != "indefinida" else "poisson"
        spec = {"familia": fam, "media": m, "desvio": s, "valores": jan["demanda"].to_numpy(), "n_bn": dist.get("n_bn"),
                "fatores_dia_semana": dem.fatores_dia_semana(jan) if m >= 5 else {}}
        ped = situacao_pedidos(base, Tk, item)
        ab = ped[ped["situacao"] == "aberto"]
        abertos = [{"a_receber": float(a.a_receber), "dias_em_aberto": int(a.dias_em_aberto)} for a in ab.itertuples()]
        q_real = float(base.pedidos[(base.pedidos["item"] == item) & (base.pedidos["data_pedido"] == Tk)]["quantidade_pedida"].sum())
        sim = SimuladorCiclo(T=Tk, calendario=base.calendario, saldo=saldo_reconstituido(base, Tk, item)["saldo"],
                             abertos=abertos, prazos_corridos=pz["corridos"], atraso=0,
                             horizonte=pk["horizonte_dias"], demanda=spec, n=pk["n_simulacoes"], semente=pk["semente"])
        risco = sim.avaliar(q_real)["risco_ruptura"]
        # ciclo observado: de Tk até a chegada do pedido da revisão seguinte (ou prazo médio, se não houver)
        prox = base.pedidos[(base.pedidos["item"] == item) & (base.pedidos["data_pedido"] > Tk)
                            & (base.pedidos["data_pedido"] <= Tk + dt.timedelta(days=7))]
        situ = situacao_pedidos(base, T, item)
        concl = situ[situ["pedido"].isin(prox["pedido"])]["data_conclusao"].dropna()
        fim_obs = concl.min() if len(concl) else Tk + dt.timedelta(days=7 + int(round(pz["media_corridos"])))
        e = base.estoque[(base.estoque["item"] == item) & (base.estoque["data"] >= Tk) & (base.estoque["data"] < fim_obs)]
        e = e[e["data"].map(base.calendario.dia_util)]
        linhas.append({"revisao": Tk.isoformat(), "q_empresa": q_real, "risco_simulado": round(risco, 4),
                       "ruptura_observada": bool((e["saldo"] == 0).any()), "fim_ciclo_observado": fim_obs.isoformat()})
    if not linhas:
        return {"tipo": "validacao_simulacao", "item": item, "data_revisao": p["data_revisao"], "revisoes": [],
                "mensagem": "Não há revisões passadas com ciclo concluído antes de T."}
    rs = np.array([l["risco_simulado"] for l in linhas])
    ob = np.array([l["ruptura_observada"] for l in linhas], dtype=float)
    return _limpar({"tipo": "validacao_simulacao", "item": item, "data_revisao": p["data_revisao"],
                    "n_revisoes": len(linhas), "risco_medio_simulado": float(rs.mean()),
                    "frequencia_observada": float(ob.mean()), "brier": float(((rs - ob) ** 2).mean()),
                    "revisoes": linhas,
                    "nota": "Usa a quantidade que a empresa pediu em cada revisão e só ciclos encerrados antes de T."})


def verificacao_retrospectiva(base: Base, item: str, data_revisao, **kw) -> dict:
    """SOMENTE APÓS a decisão: compara a sugestão com o que aconteceu depois de T."""
    r = analisar(base, item, data_revisao, **kw)
    T = para_data(r["parametros"]["data_revisao"])
    dias = int(round(r["prazo"]["media_corridos"])) + r["parametros"]["horizonte_dias"]
    fim = T + dt.timedelta(days=dias)
    v = base.vendas[(base.vendas["item"] == item) & (base.vendas["data"] >= T) & (base.vendas["data"] < fim)]
    e = base.estoque[(base.estoque["item"] == item) & (base.estoque["data"] >= T) & (base.estoque["data"] < fim)]
    e = e[e["data"].map(base.calendario.dia_util)]
    uteis = base.calendario.uteis_no_periodo(T, min(fim, base.ultima_data + dt.timedelta(days=1)))
    ped_T = base.pedidos[(base.pedidos["item"] == item) & (base.pedidos["data_pedido"] == T)]
    situ = situacao_pedidos(base, base.ultima_data + dt.timedelta(days=1), item)
    chegadas = situ[situ["pedido"].isin(ped_T["pedido"])][["pedido", "quantidade_pedida", "data_conclusao"]]
    vendas_tot = float(v["unidades"].sum())
    return _limpar({
        "tipo": "verificacao_retrospectiva",
        "aviso": "Usa dados POSTERIORES à data da decisão. Não faz parte da decisão tomada em T.",
        "item": item, "data_revisao": T.isoformat(), "periodo": [T.isoformat(), (fim - dt.timedelta(days=1)).isoformat()],
        "dias_uteis_observados": len(uteis),
        "vendas_registradas_periodo": vendas_tot,
        "venda_media_diaria_observada": vendas_tot / max(len(uteis), 1),
        "previsao_media_diaria": r["demanda"]["previsao_media_diaria"],
        "previsao_sem_sazonalidade": r["demanda"]["previsao_sem_sazonalidade"],
        "dias_ruptura_observados": int((e["saldo"] == 0).sum()),
        "datas_ruptura": [d.isoformat() for d in e[e["saldo"] == 0]["data"]],
        "quantidade_sugerida_base": r["cenario_base"]["quantidade_sugerida"],
        "risco_previsto_base": r["cenario_base"]["risco_com_quantidade_sugerida"]["risco_ruptura"],
        "pedido_real_empresa": [{"pedido": c.pedido, "quantidade": c.quantidade_pedida,
                                 "chegada": c.data_conclusao.isoformat() if c.data_conclusao else None}
                                for c in chegadas.itertuples()],
    })
