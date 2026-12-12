"""Orquestra a análise de reposição de um item numa data de revisão T."""
from __future__ import annotations

import datetime as dt
import math
import re

import numpy as np
import pandas as pd

from . import demanda as dem
from .calendario import para_data
from .dados import Base
from .erros import DataForaDosDados, ItemInexistente, ParametroInvalido
from .estoque import estoque_necessario_normal, quantidade_pedido
from .prazo import prazos_efetivos, resumo_prazo
from .previsao import METODOS, prever, validar_origem_movel
from .qualidade import ocorrencias_validas, relatorio_qualidade, saldo_reconstituido, situacao_pedidos
from .simulacao import SimuladorCiclo

FONTES = {
    "nivel_servico": "M02, ed. 2.0, seção 2, p. 2",
    "momento_decisao": "M02, ed. 2.0, seção 1, p. 2",
    "posicao_estoque": "M02, ed. 2.0, seção 3, p. 2-3",
    "quantidade": "M02, ed. 2.0, seção 4, p. 3",
    "custos": "M02, ed. 2.0, seção 5, p. 3",
    "atraso": "M02, ed. 2.0, seção 6, p. 3",
    "sazonalidade": "M02, ed. 2.0, seção 7, p. 4",
    "prazo_efetivo": "M01, ed. 2.0, seção 2, p. 2-3",
    "qualidade": "M03, ed. 2.0, seções 2 a 6 e 9, p. 2-3",
    "calendario": "M03, ed. 2.0, seção 7, p. 3",
    "limite_data": "M03, ed. 2.0, seção 8, p. 3",
}


# ---------------------------------------------------------------------- parâmetros
def montar_parametros(base: Base, item: str, data_revisao, **kw) -> dict:
    if item not in base.itens.index:
        raise ItemInexistente(f"Item {item!r} não existe no cadastro.", itens_validos=list(base.itens.index))
    try:
        T = para_data(data_revisao)
    except Exception:
        raise ParametroInvalido(f"Data de revisão inválida: {data_revisao!r}. Use AAAA-MM-DD.")
    ultima = base.ultima_data
    if T - dt.timedelta(days=1) > ultima:
        raise DataForaDosDados(
            f"A data de revisão {T.isoformat()} exige dados até {(T - dt.timedelta(days=1)).isoformat()}, "
            f"mas o último dado disponível é de {ultima.isoformat()} (M03, seção 8, p. 3). "
            f"Escolha uma data até {(ultima + dt.timedelta(days=1)).isoformat()}.",
            ultima_data=ultima.isoformat())
    if T <= base.primeira_data:
        raise DataForaDosDados(f"Não há dados antes de {T.isoformat()}; a base começa em {base.primeira_data.isoformat()}.")
    d = dict(base.cfg["decisao"])
    d.update({k: v for k, v in kw.items() if v is not None})
    classe = base.itens.loc[item, "classe"]
    d["nivel_servico"] = float(d.get("nivel_servico") or base.nivel_servico_classe(classe))
    d["nivel_servico_politica"] = base.nivel_servico_classe(classe)
    d["atraso_dias"] = int(d["atraso_dias"])
    d["janela_dias"] = int(d["janela_dias"])
    d["horizonte_dias"] = int(d["horizonte_dias"])
    d["n_simulacoes"] = int(d["n_simulacoes"])
    d["semente"] = int(d["semente"])
    if not 0.5 <= d["nivel_servico"] < 1:
        raise ParametroInvalido("nivel_servico deve estar entre 0,5 e 0,999.")
    if d["atraso_dias"] < 0 or d["atraso_dias"] > 60:
        raise ParametroInvalido("atraso_dias deve estar entre 0 e 60 dias corridos.")
    if not 28 <= d["janela_dias"] <= 540:
        raise ParametroInvalido("janela_dias deve estar entre 28 e 540 dias corridos.")
    if not 1 <= d["horizonte_dias"] <= 56:
        raise ParametroInvalido("horizonte_dias deve estar entre 1 e 56 dias corridos.")
    if not 200 <= d["n_simulacoes"] <= 50000:
        raise ParametroInvalido("n_simulacoes deve estar entre 200 e 50000.")
    if d["metodo_previsao"] not in (*METODOS, "auto"):
        raise ParametroInvalido(f"metodo_previsao deve ser um de {(*METODOS, 'auto')}.")
    if d["tratamento_ruptura"] not in dem.TRATAMENTOS:
        raise ParametroInvalido(f"tratamento_ruptura deve ser um de {dem.TRATAMENTOS}.")
    if d["metodo_estoque"] not in ("normal", "simulacao", "auto"):
        raise ParametroInvalido("metodo_estoque deve ser normal, simulacao ou auto.")
    d["item"], d["data_revisao"] = item, T.isoformat()
    return d


# ---------------------------------------------------------------------- ocorrências
_RE_PEDIDO = re.compile(r"PC\d{6}")
_RE_DATA = re.compile(r"(\d{2})/(\d{2})/(\d{4})")


def interpretar_ocorrencias(oc: pd.DataFrame, T: dt.date, validade_campanha: int) -> dict:
    lista, atrasos, campanha = [], {}, False
    for _, o in oc.iterrows():
        lista.append({"horario": o["horario"].isoformat(), "tipo": o["tipo"], "fornecedor": o["fornecedor"],
                      "item": o["item"], "descricao": o["descricao"]})
        if o["tipo"] == "ATRASO_ANUNCIADO":
            pedido, data = _RE_PEDIDO.search(o["descricao"]), _RE_DATA.search(o["descricao"])
            if pedido and data:
                atrasos[pedido.group(0)] = dt.date(int(data.group(3)), int(data.group(2)), int(data.group(1)))
        if o["tipo"] == "CAMPANHA_CLIENTE" and (T - o["horario"].date()).days <= validade_campanha:
            campanha = True
    return {"lista": lista, "atrasos_anunciados": atrasos, "campanha_ativa": campanha}


# ---------------------------------------------------------------------- análise
def preparar(base: Base, p: dict) -> dict:
    """Etapas determinísticas comuns (sem simulação)."""
    cfg = base.cfg
    item, T = p["item"], para_data(p["data_revisao"])
    it = base.itens.loc[item]
    forn = it["fornecedor"]
    bruta = dem.serie_diaria(base, item, base.primeira_data, T)
    hist = dem.tratar_ruptura(bruta, p["tratamento_ruptura"])
    ini_jan = T - dt.timedelta(days=p["janela_dias"])
    jan_bruta = bruta[bruta["data"] >= ini_jan]
    jan = hist[hist["data"] >= ini_jan]
    pz = prazos_efetivos(base, T, forn, int(cfg["prazo"]["janela_dias"]))
    if pz["n_observados"] == 0:
        prom = pz["prazo_prometido_dias"]
        pz["corridos"] = np.array([prom]); pz["uteis"] = np.array([prom * 6 / 7])
        pz.update(media_corridos=prom, desvio_corridos=0.0, media_uteis=prom * 6 / 7, desvio_uteis=0.0)
    oc = interpretar_ocorrencias(ocorrencias_validas(base, T, item, forn), T,
                                 int(cfg["previsao"]["dias_campanha_validade"]))
    # período coberto pelo pedido: prazo médio + horizonte (dias corridos)
    dias_cob = int(round(pz["media_corridos"] + p["atraso_dias"] * 0)) + p["horizonte_dias"]
    alvo = base.calendario.uteis_no_periodo(T, T + dt.timedelta(days=dias_cob))
    return dict(T=T, item=item, it=it, forn=forn, bruta=bruta, hist=hist, jan=jan, jan_bruta=jan_bruta,
                ini_jan=ini_jan, pz=pz, oc=oc, alvo=alvo)


def escolher_metodo(base: Base, p: dict, ctx: dict) -> dict:
    cfg = base.cfg
    val = None
    if p["metodo_previsao"] == "auto" or p.get("validar", False):
        val = validar_origem_movel(ctx["hist"], ctx["T"], len(ctx["alvo"]), cfg, p["janela_dias"], base.calendario)
    escolhido, motivo = p["metodo_previsao"], "escolhido pelo usuário"
    if escolhido == "auto":
        saz = prever("sazonal", ctx["hist"], ctx["T"], ctx["alvo"], cfg, p["janela_dias"])
        if ctx["oc"]["campanha_ativa"] and saz["valido"]:
            escolhido, motivo = "sazonal", "ocorrência CAMPANHA_CLIENTE ativa e um ano de histórico (M02, seção 7, p. 4)"
        elif val and val["metricas"]:
            cands = {m: v for m, v in val["metricas"].items() if m != "sazonal" or saz["valido"]}
            escolhido = min(cands, key=lambda m: cands[m]["MAE"])
            motivo = "menor MAE na validação por origem móvel (" + f"{cands[escolhido]['MAE']:.3f}".replace(".", ",") + " un/dia)"
        else:
            escolhido, motivo = "media", "sem validação possível: média da janela"
    prev = prever(escolhido, ctx["hist"], ctx["T"], ctx["alvo"], cfg, p["janela_dias"])
    if not prev["valido"]:
        motivo += f"; {escolhido} inválido ({prev.get('motivo')}), usada a média da janela"
        escolhido = "media"
        prev = prever("media", ctx["hist"], ctx["T"], ctx["alvo"], cfg, p["janela_dias"])
    sem_saz = prever("media", ctx["hist"], ctx["T"], ctx["alvo"], cfg, p["janela_dias"])
    return {"metodo": escolhido, "motivo": motivo, "previsao": prev, "previsao_media_janela": sem_saz["valor"],
            "validacao": val}


def _prazos_com_atraso(base: Base, pz: dict, atraso: int) -> np.ndarray:
    return np.array([base.calendario.dias_uteis_entre(d, d + dt.timedelta(days=int(c) + atraso))
                     for d, c in zip(pz["datas_pedido"], pz["corridos"])], dtype=float) if pz["datas_pedido"] \
        else pz["uteis"] + atraso * 6 / 7


def analisar(base: Base, item: str, data_revisao, **kw) -> dict:
    p = montar_parametros(base, item, data_revisao, **kw)
    cfg = base.cfg
    ctx = preparar(base, p)
    T, it, forn, pz = ctx["T"], ctx["it"], ctx["forn"], ctx["pz"]
    limit = []

    # ---- demanda
    jan = ctx["jan"]
    n_rupt = int(ctx["jan_bruta"]["ruptura"].sum())
    hist_suficiente = len(jan) >= int(cfg["demanda"]["minimo_dias_uteis"])
    if not hist_suficiente:
        limit.append(f"Histórico insuficiente: {len(jan)} dias úteis na janela (mínimo {cfg['demanda']['minimo_dias_uteis']}). "
                     "Não há dados suficientes para afirmar a demanda; a sugestão é indicativa.")
    met = escolher_metodo(base, p, ctx)
    m_jan, s_jan = dem.media_desvio(jan["demanda"])
    d_med = float(met["previsao"]["valor"]) if not math.isnan(met["previsao"]["valor"]) else m_jan
    d_sd = s_jan * (d_med / m_jan) if m_jan > 0 else s_jan
    dist = dem.escolher_distribuicao(jan["demanda"].to_numpy(), float(cfg["demanda"]["limite_alto_giro"]),
                                     float(cfg["demanda"]["dispersao_binomial_negativa"]))
    fatores = dem.fatores_dia_semana(jan) if d_med >= float(cfg["demanda"]["limite_alto_giro"]) else {}
    spec_dem = {"familia": dist["familia"] if dist["familia"] != "indefinida" else "poisson",
                "media": d_med, "desvio": d_sd, "fatores_dia_semana": fatores,
                "valores": jan["demanda"].to_numpy(), "n_bn": dist.get("n_bn")}
    if spec_dem["familia"] == "binomial_negativa":
        # mantém o parâmetro de forma e ajusta a média prevista
        spec_dem["n_bn"] = dist["n_bn"]

    # ---- posição de estoque (M02, seção 3)
    sal = saldo_reconstituido(base, T, item)
    ped = situacao_pedidos(base, T, item)
    abertos = ped[ped["situacao"] == "aberto"]
    lista_abertos = []
    for _, a in abertos.iterrows():
        anunciado = ctx["oc"]["atrasos_anunciados"].get(a["pedido"])
        lista_abertos.append({
            "pedido": a["pedido"], "data_pedido": a["data_pedido"].isoformat(),
            "data_prometida": a["data_prometida"].isoformat(), "quantidade_pedida": float(a["quantidade_pedida"]),
            "recebido": float(a["recebido"]), "a_receber": float(a["a_receber"]),
            "dias_em_aberto": int(a["dias_em_aberto"]), "dias_vencido": int(a["dias_vencido"]),
            "atrasado": bool(a["dias_vencido"] > 0),
            "entrega_anunciada": anunciado.isoformat() if anunciado else None,
            "chegada_minima_offset": (anunciado - T).days if anunciado else None,
        })
    cancelados = ped[ped["situacao"] == "cancelado"]["pedido"].tolist()
    posicao = sal["saldo"] + float(abertos["a_receber"].sum())

    # ---- estoque necessário (fórmula) — base e atraso
    R_uteis = len(base.calendario.uteis_no_periodo(T, T + dt.timedelta(days=p["horizonte_dias"])))
    z_ns = p["nivel_servico"]
    lote, mult = float(it["lote_minimo"]), float(it["multiplo_embalagem"])
    cenarios = {}
    sims = {}
    for nome, atraso in (("base", 0), ("atraso", p["atraso_dias"])):
        Lu = _prazos_com_atraso(base, pz, atraso)
        lm, ls = float(Lu.mean()), float(Lu.std(ddof=1)) if len(Lu) > 1 else 0.0
        f = estoque_necessario_normal(d_med, d_sd, lm, ls, R_uteis, z_ns)
        nec = f["estoque_necessario"] - posicao
        Qn = quantidade_pedido(nec, lote, mult)
        sim = SimuladorCiclo(T=T, calendario=base.calendario, saldo=sal["saldo"], abertos=lista_abertos,
                             prazos_corridos=pz["corridos"], atraso=atraso, horizonte=p["horizonte_dias"],
                             demanda=spec_dem, n=p["n_simulacoes"], semente=p["semente"])  # mesma semente: números aleatórios comuns
        busca = sim.buscar_quantidade(1 - z_ns, lote, mult, d_med)
        # auto: a decisão usa a simulação (prazo empírico, pedidos em aberto,
        # distribuição escolhida); a fórmula normal fica como conferência
        usar_normal = p["metodo_estoque"] == "normal"
        Q = Qn if usar_normal else busca["Q"]
        cenarios[nome] = {
            "atraso_dias": atraso,
            "prazo_medio_uteis": round(lm, 3), "prazo_desvio_uteis": round(ls, 3),
            "ciclo_uteis": R_uteis,
            "formula_normal": {k: round(v, 3) for k, v in f.items()},
            "necessidade_liquida": round(nec, 3),
            "quantidade_formula": Qn,
            "quantidade_simulacao": busca["Q"],
            "meta_atingivel": busca["meta_atingivel"],
            "piso_risco": round(busca["piso_risco"], 4),
            "criterio_busca": busca["criterio"],
            "quantidade_sugerida": int(Q),
            "metodo_quantidade": "normal (fórmula)" if usar_normal else "simulação (menor Q com risco <= alvo)",
            "risco_com_quantidade_sugerida": _r(sim.avaliar(Q)),
        }
        sims[nome] = sim
    Qb = cenarios["base"]["quantidade_sugerida"]
    Qa = cenarios["atraso"]["quantidade_sugerida"]
    cenarios["atraso"]["risco_com_quantidade_base"] = _r(sims["atraso"].avaliar(Qb))
    cenarios["base"]["risco_sem_pedido"] = _r(sims["base"].avaliar(0))

    # ---- custos (M02, seção 5)
    custo, preco = float(it["custo_unitario"]), float(it["preco_venda"])
    taxa = float(base.politica["taxa_manutencao_estoque_ano"])
    margem = preco - custo
    fator_rupt = float(base.politica["fator_custo_ruptura"])
    def custo_cen(r):
        return {"manutencao_mensal_rs": round(r["estoque_medio"] * custo * taxa / 12, 2),
                "ruptura_esperada_rs": round(r["unidades_perdidas_media"] * fator_rupt * margem, 2)}
    rb = cenarios["base"]["risco_com_quantidade_sugerida"]
    ra_b = cenarios["atraso"]["risco_com_quantidade_base"]
    ra_a = cenarios["atraso"]["risco_com_quantidade_sugerida"]
    custos = {
        "custo_unitario_rs": custo, "preco_venda_rs": preco, "margem_unitaria_rs": round(margem, 2),
        "custo_pedido_rs": float(base.politica["custo_pedido_rs"]),
        "taxa_manutencao_ano": taxa,
        "valor_pedido_base_rs": round(Qb * custo, 2), "valor_pedido_atraso_rs": round(Qa * custo, 2),
        "base": custo_cen(rb), "atraso_com_q_base": custo_cen(ra_b), "atraso_com_q_ajustada": custo_cen(ra_a),
        "quantidade_adicional_atraso": int(Qa - Qb),
        "manutencao_mensal_adicional_rs": round((Qa - Qb) * custo * taxa / 12, 2),
        "fonte": FONTES["custos"],
    }
    pedmin = float(base.fornecedores.loc[forn, "pedido_minimo_rs"])
    alerta_min = Qb > 0 and Qb * custo < pedmin
    risco_max = 1 - p["nivel_servico_politica"]
    escal = ra_b["risco_ruptura"] > 2 * risco_max
    escalonamento = {
        "gerencia": bool(escal),
        "regra": (f"risco com Q base no atraso ({ra_b['risco_ruptura'] * 100:.1f} %) "
                  f"{'>' if escal else '≤'} 2 × {risco_max * 100:.0f} % = {2 * risco_max * 100:.0f} %").replace(".", ","),
        "comparacao": {
            "comprar_mais_agora": {"quantidade": Qa, "risco": ra_a["risco_ruptura"],
                                   "manutencao_mensal_adicional_rs": custos["manutencao_mensal_adicional_rs"]},
            "aceitar_risco": {"quantidade": Qb, "risco": ra_b["risco_ruptura"],
                              "ruptura_esperada_rs": custos["atraso_com_q_base"]["ruptura_esperada_rs"]},
        } if escal else None,
        "fonte": FONTES["atraso"],
    }

    # ---- limitações (M02, seção 8)
    if n_rupt:
        limit.append(f"{n_rupt} dias de ruptura na janela: a venda registrada subestima a demanda nesses dias "
                     f"(tratamento: {p['tratamento_ruptura']}).")
    if pz["n_observados"] < int(cfg["prazo"]["minimo_observacoes"]):
        limit.append(f"Só {pz['n_observados']} prazos observados para {forn}: incerteza do prazo mal estimada.")
    saz = prever("sazonal", ctx["hist"], T, ctx["alvo"], cfg, p["janela_dias"])
    if not saz["valido"]:
        limit.append("Sem um ano de histórico para o mesmo período: a sazonalidade não pode ser estimada (M02, seção 7, p. 4).")
    if ctx["oc"]["campanha_ativa"]:
        limit.append("Há campanha de clientes ativa: a demanda do período coberto pode diferir do histórico recente.")
    if any(a["atrasado"] for a in lista_abertos):
        limit.append("Há pedido em aberto com data prometida vencida: a chegada é incerta e foi simulada condicionada à idade do pedido.")
    if sal["reconstituido"]:
        limit.append("O último saldo era negativo (erro de registro) e foi reconstituído (M03, seção 4, p. 2).")
    if not cenarios["base"]["meta_atingivel"]:
        limit.append("Mesmo com quantidade muito grande o risco no ciclo não cai abaixo de " + f"{cenarios['base']['piso_risco'] * 100:.1f}".replace(".", ",") + "%: "
                     "a ruptura tende a ocorrer antes da chegada do pedido e não depende da quantidade. "
                     "A quantidade foi dimensionada para o período após a chegada; antecipar a entrega exige decisão da gerência.")
    if dist["familia"] in ("poisson", "binomial_negativa"):
        limit.append("Demanda de baixo giro: a aproximação normal não é adequada; quantidade definida por simulação.")
    limit.append("Entregas parciais futuras não são simuladas: cada pedido chega inteiro na data sorteada.")
    if T + dt.timedelta(days=60) > max(base.feriados):
        limit.append("O calendário de feriados termina em " + max(base.feriados).isoformat() + "; feriados posteriores não são conhecidos.")

    qual = relatorio_qualidade(base, T, item, n_rupt, ctx["ini_jan"])
    return _limpar({
        "tipo": "decisao",
        "parametros": {k: v for k, v in p.items()},
        "item": {"codigo": item, "descricao": it["descricao"], "classe": it["classe"], "fornecedor": forn,
                 "lote_minimo": lote, "multiplo_embalagem": mult, "custo_unitario_rs": custo},
        "informacao_usada_ate": (T - dt.timedelta(days=1)).isoformat(),
        "historico_suficiente": hist_suficiente,
        "qualidade": qual,
        "demanda": {
            "janela": {"inicio": ctx["ini_jan"].isoformat(), "fim": (T - dt.timedelta(days=1)).isoformat(),
                       "dias_uteis": int(len(ctx["jan_bruta"])), "dias_usados": int(len(jan))},
            "dias_ruptura_janela": n_rupt,
            "media_janela": m_jan, "desvio_janela": s_jan,
            "comparacao_tratamentos": dem.comparar_tratamentos(ctx["jan_bruta"]),
            "distribuicao": dist,
            "metodo_previsao": met["metodo"], "motivo_metodo": met["motivo"],
            "previsao_media_diaria": d_med, "desvio_diario_usado": d_sd,
            "previsao_sem_sazonalidade": met["previsao_media_janela"],
            "detalhe_previsao": met["previsao"],
            "fatores_dia_semana": fatores,
            "dias_uteis_previstos": len(ctx["alvo"]),
            "validacao_origem_movel": (met["validacao"] or {}).get("metricas"),
        },
        "prazo": resumo_prazo(pz),
        "posicao_estoque": {"saldo_fisico": sal, "pedidos_em_aberto": lista_abertos,
                            "pedidos_cancelados_desconsiderados": cancelados,
                            "posicao": posicao, "fonte": FONTES["posicao_estoque"]},
        "ocorrencias": ctx["oc"]["lista"],
        "cenario_base": cenarios["base"],
        "cenario_atraso": cenarios["atraso"],
        "custos": custos,
        "alerta_pedido_minimo": {"alerta": bool(alerta_min), "pedido_minimo_fornecedor_rs": pedmin,
                                 "valor_item_rs": round(Qb * custo, 2),
                                 "nota": "O mínimo vale para a soma dos itens do fornecedor no dia (M02, seção 4, p. 3)."},
        "escalonamento": escalonamento,
        "limitacoes": limit,
        "fontes": FONTES,
    })


def _r(d: dict) -> dict:
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in d.items()}


def _limpar(o):
    """Converte para tipos JSON e arredonda floats."""
    if isinstance(o, dict):
        return {str(k): _limpar(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_limpar(v) for v in o]
    if isinstance(o, np.ndarray):
        return [_limpar(v) for v in o.tolist()]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        v = float(o)
        return None if math.isnan(v) or math.isinf(v) else round(v, 4)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, (dt.date, pd.Timestamp)):
        return o.isoformat()
    return o
