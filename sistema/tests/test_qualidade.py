import datetime as dt

from reposicao.qualidade import saldo_reconstituido, situacao_pedidos, ocorrencias_validas
from reposicao.demanda import serie_diaria, tratar_ruptura


def test_contagens_globais(base):
    v = base.vendas
    assert int(v["linhas"].sum()) == 892979
    assert int(v["duplicadas"].sum()) == 2673
    assert int(v["devolucoes"].sum()) == 4587  # 4600 linhas DEV, 13 delas duplicadas
    assert v[v["linhas_cx"] > 0]["data"].max() <= dt.date(2025, 8, 31)  # M03, seção 3


def test_recebimento_antes_do_pedido_nao_conta(base):
    r = base.recebimentos
    inval = r[r["data_invalida"]]
    assert len(inval) == 8
    # PC001503 (I07): único recebimento tem data anterior ao pedido -> nada recebido
    p = situacao_pedidos(base, dt.date(2026, 4, 6), "I07")
    assert p.loc[p["pedido"] == "PC001503", "recebido"].iloc[0] == 0


def test_cancelamento_45_dias(base):
    # PC000240 (I12): sem recebimento, prometido 2025-07-01
    antes = situacao_pedidos(base, dt.date(2025, 8, 11), "I12")
    depois = situacao_pedidos(base, dt.date(2025, 8, 18), "I12")
    assert antes.set_index("pedido").loc["PC000240", "situacao"] == "aberto"     # 41 dias vencido
    assert depois.set_index("pedido").loc["PC000240", "situacao"] == "cancelado"  # 48 dias vencido


def test_saldo_negativo_reconstituido(base):
    e = base.estoque
    neg = e[e["saldo"] < 0].iloc[0]
    s = saldo_reconstituido(base, neg["data"] + dt.timedelta(days=1), neg["item"])
    assert s["reconstituido"] and s["saldo"] >= 0


def test_ocorrencia_apos_0800_nao_vale(base):
    # ATRASO_ANUNCIADO de I33 registrado em 10/09/2026 10:05
    assert ocorrencias_validas(base, dt.date(2026, 9, 10), "I33", "F3")["tipo"].eq("ATRASO_ANUNCIADO").sum() == 0
    assert ocorrencias_validas(base, dt.date(2026, 9, 11), "I33", "F3")["tipo"].eq("ATRASO_ANUNCIADO").sum() == 1


def test_imputacao_eleva_media_com_ruptura(base):
    df = serie_diaria(base, "I12", dt.date(2026, 2, 23), dt.date(2026, 8, 24))
    assert df["ruptura"].sum() == 14
    inc = tratar_ruptura(df, "incluir")["demanda"].mean()
    imp = tratar_ruptura(df, "imputar")["demanda"].mean()
    assert imp > inc


def test_nenhum_dado_posterior_a_T(base):
    T = dt.date(2026, 6, 15)
    df = serie_diaria(base, "I01", base.primeira_data, T)
    assert df["data"].max() < T
