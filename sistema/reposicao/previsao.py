"""Métodos simples de previsão e comparação por origem móvel (sem olhar o futuro).

Todos os métodos recebem a série tratada ANTERIOR à origem e as datas úteis a
prever, e devolvem a demanda média prevista por dia útil nessas datas.
"""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
from scipy.stats import norm

METODOS = ("media", "media_movel", "ses", "dia_semana", "ingenuo_semanal", "sazonal")
DIAS_ANO = 364  # 52 semanas: alinha o dia da semana com o ano anterior


def _janela(hist: pd.DataFrame, origem: dt.date, janela_dias: int) -> pd.DataFrame:
    return hist[(hist["data"] < origem) & (hist["data"] >= origem - dt.timedelta(days=janela_dias))]


def prever(metodo: str, hist: pd.DataFrame, origem: dt.date, alvo: list[dt.date], cfg: dict,
           janela_dias: int) -> dict:
    """Previsão da demanda média por dia útil nas datas `alvo`.

    `hist` é a série tratada completa (todas as datas < origem são usáveis);
    métodos não sazonais usam só a janela [origem - janela_dias, origem).
    """
    pv = cfg["previsao"]
    h = hist[hist["data"] < origem]
    w = _janela(h, origem, janela_dias)
    if w.empty or not alvo:
        return {"valor": float("nan"), "valido": False, "motivo": "sem histórico"}
    y = w["demanda"].to_numpy(float)
    if metodo == "media":
        return {"valor": float(y.mean()), "valido": True}
    if metodo == "media_movel":
        k = int(pv["semanas_media_movel"])
        ult = w[w["data"] >= origem - dt.timedelta(days=7 * k)]
        return {"valor": float(ult["demanda"].mean()), "valido": len(ult) > 0}
    if metodo == "ses":
        a = float(pv["alfa_ses"])
        nivel = y[0]
        for v in y[1:]:
            nivel = a * v + (1 - a) * nivel
        return {"valor": float(nivel), "valido": True}
    if metodo == "dia_semana":
        mds = w.groupby("dia_semana")["demanda"].mean()
        vals = [mds.get(d.weekday(), y.mean()) for d in alvo]
        return {"valor": float(np.mean(vals)), "valido": True}
    if metodo == "ingenuo_semanal":
        # repete o valor do mesmo dia da semana anterior; se aquele dia foi
        # feriado (sem registro), a previsão do dia é zero: falha conhecida
        mapa = dict(zip(h["data"], h["demanda"]))
        vals = []
        for d in alvo:
            ref = d - dt.timedelta(days=7)
            while ref >= origem:
                ref -= dt.timedelta(days=7)
            vals.append(mapa.get(ref, 0.0))
        return {"valor": float(np.mean(vals)), "valido": True}
    if metodo == "sazonal":
        return _sazonal(h, origem, alvo, int(pv["semanas_nivel_sazonal"]))
    raise ValueError(f"método desconhecido: {metodo}")


def _sazonal(h: pd.DataFrame, origem: dt.date, alvo: list[dt.date], semanas_nivel: int) -> dict:
    """Nível recente × razão sazonal do ano anterior.

    razão = média(ano anterior, mesmas datas do alvo − 364 d) /
            média(ano anterior, semanas antes da origem − 364 d)
    Sem um ano de histórico para o mesmo período, o método é inválido (M02, seção 7, p. 4).
    """
    ini_nivel = origem - dt.timedelta(days=7 * semanas_nivel)
    nivel = h[(h["data"] >= ini_nivel) & (h["data"] < origem)]["demanda"]
    a0, a1 = alvo[0] - dt.timedelta(days=DIAS_ANO), alvo[-1] - dt.timedelta(days=DIAS_ANO)
    b0, b1 = ini_nivel - dt.timedelta(days=DIAS_ANO), origem - dt.timedelta(days=DIAS_ANO)
    if h.empty or h["data"].min() > b0:
        return {"valor": float("nan"), "valido": False,
                "motivo": "menos de um ano de histórico para o mesmo período (M02, seção 7, p. 4)"}
    ant_alvo = h[(h["data"] >= a0) & (h["data"] <= a1)]["demanda"]
    ant_base = h[(h["data"] >= b0) & (h["data"] < b1)]["demanda"]
    if ant_alvo.empty or ant_base.empty or ant_base.mean() <= 0 or nivel.empty:
        return {"valor": float("nan"), "valido": False, "motivo": "períodos do ano anterior sem dados"}
    fator = float(ant_alvo.mean() / ant_base.mean())
    return {"valor": float(nivel.mean() * fator), "valido": True, "fator_sazonal": round(fator, 4),
            "nivel_recente": round(float(nivel.mean()), 3),
            "periodo_ano_anterior": [a0.isoformat(), a1.isoformat()]}


def validar_origem_movel(hist: pd.DataFrame, T: dt.date, n_uteis: int, cfg: dict, janela_dias: int,
                         calendario, metodos=METODOS) -> dict:
    """Validação por origem móvel: origens T−7, T−14, ...; só alvos < T.

    Erro medido na demanda média por dia útil do período previsto (mesmos
    dias e mesma janela para todos os métodos). Intervalo de 80% para o total
    do período: previsão·h ± 1,2816·σd·√h, com σd da janela da origem.
    """
    pv = cfg["previsao"]
    linhas = []
    for k in range(1, 60):
        if len({l["origem"] for l in linhas}) >= int(pv["n_origens"]):
            break
        origem = T - dt.timedelta(days=int(pv["passo_origens_dias"]) * k)
        alvo = []
        d = origem
        while len(alvo) < n_uteis:
            if calendario.dia_util(d):
                alvo.append(d)
            d += dt.timedelta(days=1)
        if alvo[-1] >= T:
            continue  # o período previsto avançaria além de T: proibido
        real = hist[hist["data"].isin(alvo)]["demanda"]
        if real.empty:
            continue
        w = _janela(hist, origem, janela_dias)
        if len(w) < 20:
            continue
        sd = float(w["demanda"].std(ddof=1))
        for m in metodos:
            p = prever(m, hist, origem, alvo, cfg, janela_dias)
            if not p["valido"]:
                continue
            a, f = float(real.mean()), p["valor"]
            n = len(real)
            meia = norm.ppf(0.9) * sd * np.sqrt(n)
            linhas.append({"origem": origem.isoformat(), "metodo": m, "previsto": f, "real": a,
                           "erro": a - f, "dentro_80": bool(abs(a * n - f * n) <= meia)})
    df = pd.DataFrame(linhas)
    metricas = {}
    if not df.empty:
        for m, g in df.groupby("metodo"):
            e = g["erro"].to_numpy()
            pos = g[g["real"] > 0]
            metricas[m] = {
                "n_origens": int(len(g)),
                "MAE": round(float(np.abs(e).mean()), 4),
                "RMSE": round(float(np.sqrt((e ** 2).mean())), 4),
                "MAPE_pct": round(float((np.abs(pos["erro"]) / pos["real"]).mean() * 100), 2) if len(pos) else None,
                "vies": round(float(e.mean()), 4),
                "cobertura_80": round(float(g["dentro_80"].mean()), 3),
            }
    return {"metricas": metricas, "origens": linhas, "dias_previstos_por_origem": n_uteis,
            "ultima_origem": (df["origem"].max() if not df.empty else None)}
