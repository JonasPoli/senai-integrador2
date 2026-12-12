"""Demanda diária por dia útil, demanda censurada e escolha da distribuição."""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
from scipy import stats

from .dados import Base

TRATAMENTOS = ("descartar", "incluir", "imputar")


def serie_diaria(base: Base, item: str, inicio: dt.date, T: dt.date) -> pd.DataFrame:
    """Uma linha por dia útil em [inicio, T): vendas válidas (un), saldo final e ruptura.

    Ruptura: saldo final igual a zero em dia de funcionamento (M03, seção 4, p. 2).
    Nesses dias a venda registrada é um limite inferior da demanda (M03, seção 6, p. 3).
    """
    dias = base.calendario.uteis_no_periodo(inicio, T)
    df = pd.DataFrame({"data": dias})
    v = base.vendas[(base.vendas["item"] == item) & (base.vendas["data"] >= inicio) & (base.vendas["data"] < T)]
    df["vendas"] = df["data"].map(dict(zip(v["data"], v["unidades"]))).fillna(0.0)
    e = base.estoque[(base.estoque["item"] == item) & (base.estoque["data"] >= inicio) & (base.estoque["data"] < T)]
    df["saldo"] = df["data"].map(dict(zip(e["data"], e["saldo"])))
    df["ruptura"] = df["saldo"].eq(0)
    df["dia_semana"] = df["data"].map(lambda d: d.weekday())
    return df


def tratar_ruptura(df: pd.DataFrame, tratamento: str, semanas_locais: int = 8) -> pd.DataFrame:
    """Aplica o tratamento da demanda censurada e devolve a coluna `demanda`.

    - incluir: usa a venda registrada mesmo nos dias de ruptura (subestima)
    - descartar: remove os dias de ruptura
    - imputar: no dia de ruptura, demanda = max(venda registrada, média do mesmo
      dia da semana nos dias sem ruptura das `semanas_locais` semanas anteriores;
      se não houver, média dos dias sem ruptura da série); mantém o número de dias
    """
    if tratamento not in TRATAMENTOS:
        raise ValueError(tratamento)
    df = df.copy().reset_index(drop=True)
    df["demanda"] = df["vendas"]
    df["imputado"] = False
    if tratamento == "descartar":
        return df[~df["ruptura"]].copy()
    if tratamento == "imputar" and df["ruptura"].any():
        livres = df[~df["ruptura"]]
        media_geral = float(livres["vendas"].mean()) if len(livres) else 0.0
        for i in df.index[df["ruptura"]]:
            d, w = df.at[i, "data"], df.at[i, "dia_semana"]
            viz = livres[(livres["dia_semana"] == w) & (livres["data"] < d)
                         & (livres["data"] >= d - dt.timedelta(days=7 * semanas_locais))]
            if viz.empty:
                viz = livres[livres["dia_semana"] == w]
            est = float(viz["vendas"].mean()) if len(viz) else media_geral
            df.at[i, "demanda"] = max(float(df.at[i, "vendas"]), est)
            df.at[i, "imputado"] = True
    return df


def media_desvio(valores) -> tuple[float, float]:
    x = np.asarray(valores, dtype=float)
    if len(x) == 0:
        return float("nan"), float("nan")
    return float(x.mean()), float(x.std(ddof=1)) if len(x) > 1 else 0.0


def comparar_tratamentos(df: pd.DataFrame) -> dict:
    out = {}
    for t in TRATAMENTOS:
        d = tratar_ruptura(df, t)
        m, s = media_desvio(d["demanda"])
        out[t] = {"dias": int(len(d)), "media": round(m, 3), "desvio": round(s, 3)}
    return out


def fatores_dia_semana(df: pd.DataFrame) -> dict[int, float]:
    livres = df[~df["ruptura"]] if "ruptura" in df else df
    media = livres["demanda"].mean() if "demanda" in livres else livres["vendas"].mean()
    col = "demanda" if "demanda" in livres else "vendas"
    f = (livres.groupby("dia_semana")[col].mean() / media).to_dict() if media > 0 else {}
    return {int(k): float(v) for k, v in f.items()}


def escolher_distribuicao(demanda: np.ndarray, limite_alto_giro: float, limiar_bn: float) -> dict:
    """Escolhe e verifica a distribuição da demanda diária.

    Alto giro: normal, verificada por assimetria e Shapiro-Wilk.
    Baixo giro: índice de dispersão (variância/média) separa Poisson de
    binomial negativa; qui-quadrado nas frequências compara as duas.
    """
    x = np.asarray(demanda, dtype=float)
    m, s = media_desvio(x)
    res = {"media": m, "desvio": s, "n": int(len(x))}
    if len(x) < 8:
        res.update(familia="indefinida", motivo="menos de 8 dias úteis")
        return res
    if m >= limite_alto_giro:
        sh = stats.shapiro(x[:5000])
        assim = float(stats.skew(x))
        adequada = abs(assim) < 0.5
        res.update(familia="normal", assimetria=round(assim, 3), shapiro_p=float(sh.pvalue),
                   normal_adequada=bool(adequada),
                   motivo=("assimetria pequena: aproximação normal aceitável" if adequada
                           else "assimetria relevante: risco calculado por simulação com a distribuição empírica"))
        if not adequada:
            res["familia"] = "empirica"
        return res
    var = s ** 2
    disp = var / m if m > 0 else float("nan")
    res["indice_dispersao"] = round(disp, 3)
    res["proporcao_zeros"] = round(float((x == 0).mean()), 3)
    xi = np.round(x).astype(int)
    kmax = max(int(xi.max()), 1)
    obs = np.bincount(xi, minlength=kmax + 1).astype(float)
    pois = stats.poisson.pmf(np.arange(kmax + 1), m)
    pois[-1] += stats.poisson.sf(kmax, m)
    res["qui2_poisson"] = _qui2(obs, pois * len(x))
    if disp > limiar_bn and var > m:
        n_bn = m ** 2 / (var - m)
        p_bn = m / var
        bn = stats.nbinom.pmf(np.arange(kmax + 1), n_bn, p_bn)
        bn[-1] += stats.nbinom.sf(kmax, n_bn, p_bn)
        res["qui2_binomial_negativa"] = _qui2(obs, bn * len(x))
        res.update(familia="binomial_negativa", n_bn=float(n_bn), p_bn=float(p_bn),
                   motivo=f"variância/média = {disp:.2f} > {limiar_bn}: sobredispersão")
    else:
        res.update(familia="poisson", motivo=f"variância/média = {disp:.2f} próxima de 1")
    return res


def _qui2(obs: np.ndarray, esp: np.ndarray) -> dict:
    """Qui-quadrado agrupando classes com esperado < 5 (regra usual)."""
    o, e, acc_o, acc_e = [], [], 0.0, 0.0
    for oi, ei in zip(obs, esp):
        acc_o += oi
        acc_e += ei
        if acc_e >= 5:
            o.append(acc_o); e.append(acc_e); acc_o = acc_e = 0.0
    if acc_e > 0 and e:
        o[-1] += acc_o; e[-1] += acc_e
    if len(o) < 2:
        return {"estatistica": None, "p_valor": None, "classes": len(o)}
    o, e = np.array(o), np.array(e)
    e = e * o.sum() / e.sum()
    chi = float(((o - e) ** 2 / e).sum())
    gl = max(len(o) - 2, 1)
    return {"estatistica": round(chi, 3), "p_valor": round(float(stats.chi2.sf(chi, gl)), 4), "classes": int(len(o))}
