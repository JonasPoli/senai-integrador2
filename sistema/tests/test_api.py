from fastapi.testclient import TestClient

from api.servidor import app

c = TestClient(app)


def test_saude():
    r = c.get("/saude")
    assert r.status_code == 200 and r.json()["ultima_data"] == "2026-10-31"


def test_reposicao_json():
    r = c.get("/reposicao", params={"item": "I01", "data_revisao": "2026-06-15", "atraso_dias": 3, "n_simulacoes": 500})
    assert r.status_code == 200
    j = r.json()
    for k in ("parametros", "qualidade", "demanda", "prazo", "posicao_estoque", "cenario_base", "cenario_atraso",
              "custos", "escalonamento", "ocorrencias", "limitacoes", "fontes"):
        assert k in j
    assert j["parametros"]["atraso_dias"] == 3 and j["informacao_usada_ate"] == "2026-06-14"


def test_item_inexistente():
    r = c.get("/reposicao", params={"item": "I99", "data_revisao": "2026-06-15"})
    assert r.status_code == 404 and "I01" in r.json()["itens_validos"]


def test_data_posterior_aos_dados():
    r = c.get("/reposicao", params={"item": "I01", "data_revisao": "2026-11-09"})
    assert r.status_code == 422 and r.json()["ultima_data"] == "2026-10-31"


def test_parametro_invalido():
    assert c.get("/reposicao", params={"item": "I01", "data_revisao": "2026-06-15", "nivel_servico": 1.5}).status_code == 422
    assert c.get("/reposicao", params={"item": "I01", "data_revisao": "15/06/2026x"}).status_code == 422


def test_historico_insuficiente():
    r = c.get("/reposicao", params={"item": "I01", "data_revisao": "2025-06-02", "n_simulacoes": 300})
    assert r.status_code == 200 and r.json()["historico_suficiente"] is False


def test_verificacao_marcada():
    r = c.get("/verificacao", params={"item": "I01", "data_revisao": "2026-06-15"})
    assert r.status_code == 200 and "POSTERIORES" in r.json()["aviso"]


def test_serie_respeita_corte():
    r = c.get("/serie", params={"item": "I12", "data_revisao": "2026-08-24"})
    assert r.status_code == 200
    j = r.json()
    assert all(d["data"] < "2026-08-24" for d in j["dias"])
    assert j["dias_ruptura"] == 14
