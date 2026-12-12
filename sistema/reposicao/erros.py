"""Erros de domínio, convertidos em respostas HTTP claras pela API."""


class ErroReposicao(Exception):
    status = 400

    def __init__(self, mensagem: str, **detalhes):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.detalhes = detalhes


class ItemInexistente(ErroReposicao):
    status = 404


class DataForaDosDados(ErroReposicao):
    status = 422


class ParametroInvalido(ErroReposicao):
    status = 422
