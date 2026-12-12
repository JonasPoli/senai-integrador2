"""Leitura dos arquivos da empresa.

As vendas (cerca de 890 mil linhas em 18 arquivos) são lidas de forma
progressiva: arquivo por arquivo, em blocos de `tamanho_bloco` linhas. Cada
bloco é validado (duplicatas, devoluções, caixas) e reduzido a um agregado por
dia e item. Só o agregado (cerca de 22 mil linhas) fica em memória e em cache.
Cada consulta filtra o agregado por data < T antes de qualquer cálculo.
"""
from __future__ import annotations

import datetime as dt
import glob
import json
import os
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

from .calendario import Calendario
from .config import carregar_config

LER = dict(sep=";", encoding="utf-8-sig", dtype=str)
VERSAO_CACHE = 3


def _num(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.str.replace(",", ".", regex=False), errors="coerce")


def processar_arquivo_vendas(caminho: str, unidades_por_caixa: dict[str, float], tamanho_bloco: int) -> pd.DataFrame:
    """Lê um arquivo mensal em blocos e devolve o agregado por (data, item).

    Colunas: linhas, duplicadas, devolucoes, devolucoes_un, linhas_cx, unidades.
    Duplicata (M03, seção 2.1): mesma data, nota, item, quantidade e unidade.
    A chave inclui a data, então duplicatas nunca cruzam arquivos mensais;
    o conjunto `vistos` é zerado a cada arquivo.
    """
    vistos: set[tuple] = set()
    partes = []
    for bloco in pd.read_csv(caminho, chunksize=tamanho_bloco, **LER):
        chave = list(zip(bloco["data"], bloco["nota"], bloco["item"], bloco["quantidade"], bloco["unidade"]))
        dup = np.zeros(len(bloco), dtype=bool)
        for i, k in enumerate(chave):
            if k in vistos:
                dup[i] = True
            else:
                vistos.add(k)
        q = _num(bloco["quantidade"])
        dev = bloco["nota"].str.startswith("DEV") | (q < 0)
        cx = bloco["unidade"].eq("CX")
        fator = np.where(cx, bloco["item"].map(unidades_por_caixa).astype(float), 1.0)
        un = q * fator
        valido = ~dup & ~dev
        df = pd.DataFrame({
            "data": bloco["data"], "item": bloco["item"],
            "linhas": 1, "duplicadas": dup.astype(int),
            "devolucoes": (dev & ~dup).astype(int),
            "devolucoes_un": np.where(dev & ~dup, -un, 0.0),
            "linhas_cx": (cx & valido).astype(int),
            "unidades": np.where(valido, un, 0.0),
        })
        partes.append(df.groupby(["data", "item"], as_index=False).sum())
    agg = pd.concat(partes).groupby(["data", "item"], as_index=False).sum()
    return agg


class Base:
    """Acesso a todos os arquivos, já tipados. Uma instância por processo."""

    def __init__(self, cfg: dict | None = None):
        self.cfg = cfg or carregar_config()
        self.pasta = Path(self.cfg["dados"]["pasta"])
        self._carregar_pequenos()
        self.vendas = self._vendas_agregadas()
        self.ultima_data = min(self.vendas["data"].max(), self.estoque["data"].max())
        self.primeira_data = self.vendas["data"].min()

    # ------------------------------------------------------------------ cadastros
    def _ler(self, nome: str) -> pd.DataFrame:
        return pd.read_csv(self.pasta / nome, **LER)

    def _carregar_pequenos(self) -> None:
        it = self._ler("itens.csv")
        for c in ("unidades_por_caixa", "custo_unitario", "preco_venda", "lote_minimo", "multiplo_embalagem"):
            it[c] = _num(it[c])
        self.itens = it.set_index("item")

        fo = self._ler("fornecedores.csv")
        fo["prazo_prometido_dias"] = _num(fo["prazo_prometido_dias"])
        fo["pedido_minimo_rs"] = _num(fo["pedido_minimo_rs"])
        self.fornecedores = fo.set_index("fornecedor")

        po = self._ler("politica.csv")
        self.politica = dict(zip(po["parametro"], _num(po["valor"])))

        fe = self._ler("feriados.csv")
        self.feriados = {dt.date.fromisoformat(d) for d in fe["data"]}
        self.calendario = Calendario(self.feriados)

        oc = self._ler("ocorrencias.csv")
        oc["horario"] = pd.to_datetime(oc["horario_disponibilidade"], format="%Y-%m-%dT%H:%M:%S%z")
        self.ocorrencias = oc

        pe = self._ler("pedidos_compra.csv")
        pe["quantidade_pedida"] = _num(pe["quantidade_pedida"])
        for c in ("data_pedido", "data_prometida"):
            pe[c] = pd.to_datetime(pe[c]).dt.date
        self.pedidos = pe

        re_ = self._ler("recebimentos.csv")
        re_["quantidade_recebida"] = _num(re_["quantidade_recebida"])
        re_["data_recebimento"] = pd.to_datetime(re_["data_recebimento"]).dt.date
        re_ = re_.merge(pe[["pedido", "data_pedido"]], on="pedido", how="left")
        re_["data_invalida"] = re_["data_recebimento"] < re_["data_pedido"]  # M03, seção 5
        self.recebimentos = re_

        es = self._ler("estoque_diario.csv")
        es["saldo"] = _num(es["saldo_fim_dia"])
        es["data"] = pd.to_datetime(es["data"]).dt.date
        self.estoque = es[["data", "item", "saldo"]]

    # ------------------------------------------------------------------ vendas
    def arquivos_vendas(self) -> list[str]:
        return sorted(glob.glob(str(self.pasta / "vendas_*.csv")))

    def _vendas_agregadas(self) -> pd.DataFrame:
        arquivos = self.arquivos_vendas()
        assinatura = {"versao": VERSAO_CACHE, "arquivos": {Path(a).name: os.path.getmtime(a) for a in arquivos}}
        cache = Path(self.cfg["dados"]["cache"])
        cache.mkdir(parents=True, exist_ok=True)
        arq_cache, arq_meta = cache / "vendas_diarias.pkl", cache / "vendas_diarias.json"
        if arq_cache.exists() and arq_meta.exists():
            if json.loads(arq_meta.read_text(encoding="utf-8")) == assinatura:
                with open(arq_cache, "rb") as f:
                    return pickle.load(f)
        upc = self.itens["unidades_por_caixa"].to_dict()
        bloco = int(self.cfg["dados"]["tamanho_bloco"])
        agg = pd.concat([processar_arquivo_vendas(a, upc, bloco) for a in arquivos], ignore_index=True)
        agg["data"] = pd.to_datetime(agg["data"]).dt.date
        with open(arq_cache, "wb") as f:
            pickle.dump(agg, f)
        arq_meta.write_text(json.dumps(assinatura), encoding="utf-8")
        return agg

    # ------------------------------------------------------------------ política
    def nivel_servico_classe(self, classe: str) -> float:
        return float(self.politica[f"nivel_servico_{classe}"])
