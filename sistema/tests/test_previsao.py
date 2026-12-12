import datetime as dt

from reposicao.analise import analisar
from reposicao.estudos import comparar_previsoes


def test_origens_anteriores_a_T(base):
    r = comparar_previsoes(base, "I01", "2026-06-15")
    assert r["origens"]
    for o in r["origens"]:
        assert o["origem"] < "2026-06-15"
    assert set(r["metricas"]) >= {"media", "media_movel", "ses", "dia_semana", "ingenuo_semanal"}
    # em 06/2026 ainda não há um ano de histórico + período previsto antes de T: sazonal fica de fora
    assert "sazonal" not in r["metricas"]
    assert "sazonal" in comparar_previsoes(base, "I12", "2026-08-24")["metricas"]


def test_reprodutivel_com_semente(base):
    a = analisar(base, "I12", "2026-08-24", n_simulacoes=1000, semente=7)
    b = analisar(base, "I12", "2026-08-24", n_simulacoes=1000, semente=7)
    assert a == b


def test_risco_cai_com_quantidade(base):
    r = analisar(base, "I01", "2026-06-15", n_simulacoes=1000)
    assert r["cenario_atraso"]["risco_com_quantidade_base"]["risco_ruptura"] >= \
        r["cenario_base"]["risco_com_quantidade_sugerida"]["risco_ruptura"]
    assert r["cenario_atraso"]["quantidade_sugerida"] >= r["cenario_base"]["quantidade_sugerida"]


def test_baixo_giro_usa_contagem(base):
    r = analisar(base, "I33", "2026-09-14", n_simulacoes=1000)
    assert r["demanda"]["distribuicao"]["familia"] in ("poisson", "binomial_negativa")
    assert any(a["pedido"] == "PC002249" and a["atrasado"] for a in r["posicao_estoque"]["pedidos_em_aberto"])


def test_sazonal_com_campanha(base):
    r = analisar(base, "I07", "2026-09-21", n_simulacoes=1000)
    assert r["demanda"]["metodo_previsao"] == "sazonal"
    assert r["demanda"]["previsao_media_diaria"] > r["demanda"]["previsao_sem_sazonalidade"]


def test_quantidade_respeita_lote_e_multiplo(base):
    for item, T in [("I01", "2026-06-15"), ("I12", "2026-08-24"), ("I33", "2026-09-14")]:
        r = analisar(base, item, T, n_simulacoes=500)
        q, lote, mult = r["cenario_base"]["quantidade_sugerida"], r["item"]["lote_minimo"], r["item"]["multiplo_embalagem"]
        assert q == 0 or (q >= lote and q % mult == 0)
