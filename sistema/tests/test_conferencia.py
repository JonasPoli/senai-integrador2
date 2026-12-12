"""Conferência com as amostras independentes (valores de referência do Dicionario.md)."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from reposicao.config import carregar_config
from reposicao.dados import LER, processar_arquivo_vendas
from reposicao.demanda import media_desvio
from reposicao.estoque import estoque_necessario_normal, quantidade_pedido

PASTA = Path(carregar_config()["dados"]["pasta"])


def _num(s):
    return pd.to_numeric(s.astype(str).str.replace(",", "."), errors="coerce")


def test_amostra_demanda():
    d = pd.read_csv(PASTA / "amostra_conferencia_demanda.csv", **LER)
    v, s = _num(d["quantidade_vendida"]), _num(d["saldo_fim_dia"])
    m28, dp28 = media_desvio(v)
    m20, dp20 = media_desvio(v[s > 0])
    assert (round(m28, 2), round(dp28, 2)) == (16.39, 10.71)
    assert (round(m20, 2), round(dp20, 2)) == (19.05, 8.90)
    assert int((s > 0).sum()) == 20


def test_amostra_prazos():
    d = pd.read_csv(PASTA / "amostra_conferencia_prazos.csv", **LER)
    m, dp = media_desvio(_num(d["prazo_efetivo_dias"]))
    assert (round(m, 2), round(dp, 2)) == (9.47, 1.81)


def test_amostra_unidades():
    agg = processar_arquivo_vendas(str(PASTA / "amostra_conferencia_unidades.csv"), {"X1": 10, "X2": 6}, 3)
    r = {(a.data, a.item): a.unidades for a in agg.itertuples()}
    assert r == {("2025-08-04", "X1"): 25, ("2025-08-04", "X2"): 1, ("2025-08-05", "X1"): 30,
                 ("2025-08-05", "X2"): 4, ("2025-09-02", "X1"): 10, ("2025-09-02", "X2"): 12}
    assert int(agg["linhas_cx"].sum()) == 3


def test_amostra_reposicao():
    d = pd.read_csv(PASTA / "amostra_conferencia_reposicao.csv", **LER).dropna()
    v = dict(zip(d["parametro"], _num(d["valor"])))
    f = estoque_necessario_normal(v["demanda_media_dia"], v["demanda_desvio_dia"], v["prazo_medio_dias_uteis"],
                                  v["prazo_desvio_dias_uteis"], v["ciclo_revisao_dias_uteis"], v["nivel_servico"])
    assert f["dias_cobertura"] == v["dias_de_cobertura_prazo_mais_ciclo"]
    assert round(f["demanda_media_cobertura"], 1) == v["demanda_media_na_cobertura"]
    assert round(f["desvio_cobertura"], 2) == v["desvio_da_demanda_na_cobertura"]
    assert round(f["estoque_necessario"], 1) == v["estoque_necessario_normal_z_1_645"]
    nec = f["estoque_necessario"] - v["posicao_estoque"]
    assert round(nec, 1) == v["necessidade_liquida"]
    assert quantidade_pedido(nec, v["lote_minimo"], v["multiplo_embalagem"]) == v["quantidade_pedida_com_lote_e_multiplo"]


@pytest.mark.parametrize("nec,esperado", [(115, 130), (142, 145), (0, 0), (-10, 0)])
def test_exemplo_m02_secao4(nec, esperado):
    """Exemplo de aritmética do M02, seção 4, p. 3 (lote 130, múltiplo 5)."""
    assert quantidade_pedido(nec, 130, 5) == esperado
