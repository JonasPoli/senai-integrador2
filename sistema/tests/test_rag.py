from reposicao.config import carregar_config
from rag.busca import BuscadorManuais

b = BuscadorManuais(carregar_config(), forcar_local=True)


def _top(q, k=3):
    return [(t["codigo"], t["secao"]) for t in b.buscar(q, k)["trechos"]]


def test_origem_completa():
    t = b.buscar("qual o nível de serviço da classe B?")["trechos"][0]
    assert (t["codigo"], t["secao"], t["pagina"], t["edicao"]) == ("M02", "2", 2, "Didática 2.0")


def test_cancelamento():
    assert ("M02", "3") in _top("quando um pedido é considerado cancelado?")


def test_devolucoes_e_caixas():
    assert _top("como tratar devoluções nas vendas?")[0] == ("M03", "2.2")
    assert _top("como converter caixas em unidades?")[0] == ("M03", "3")


def test_atraso():
    assert _top("o que fazer quando o fornecedor atrasa?")[0] == ("M02", "6")


def test_sem_fonte():
    for q in ("qual a previsão do tempo para amanhã?", "receita de bolo de cenoura"):
        r = b.buscar(q)
        assert r["encontrado"] is False and r["trechos"] == []
