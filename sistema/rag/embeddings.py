"""Embeddings: Gemini (com GEMINI_API_KEY) ou TF-IDF local (sem chave).

A chave é lida apenas da variável de ambiente e nunca é registrada.
"""
from __future__ import annotations

import math
import os
import re
import unicodedata
from collections import Counter

import numpy as np

STOP = set("""a o e é de da do das dos em no na nos nas um uma uns umas para por com sem que se ao aos à às
ou como mais menos ser são foi há tem ter seu sua seus suas este esta isso esse essa pelo pela pelos pelas
quando qual quais onde já não sim deve devem pode podem cada entre sobre até após""".split())


def normalizar(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def tokens(t: str) -> list[str]:
    ws = [w for w in re.findall(r"[a-z0-9]+", normalizar(t)) if len(w) > 1 and w not in STOP]
    ws = [w[:-1] if len(w) > 4 and w.endswith("s") else w for w in ws]  # plural simples
    return ws + [a + "_" + b for a, b in zip(ws, ws[1:])]


class TfidfLocal:
    nome = "tfidf-local"

    def ajustar(self, textos: list[str]) -> np.ndarray:
        docs = [Counter(tokens(t)) for t in textos]
        df = Counter(w for d in docs for w in d)
        n = len(docs)
        self.vocab = {w: i for i, w in enumerate(sorted(df))}
        self.idf = np.array([math.log((1 + n) / (1 + df[w])) + 1 for w in sorted(df)])
        return np.vstack([self._vetor(d) for d in docs])

    def _vetor(self, cont: Counter) -> np.ndarray:
        v = np.zeros(len(self.vocab))
        for w, c in cont.items():
            if w in self.vocab:
                v[self.vocab[w]] = (1 + math.log(c)) * self.idf[self.vocab[w]]
        nrm = np.linalg.norm(v)
        return v / nrm if nrm else v

    def consultar(self, texto: str) -> np.ndarray:
        return self._vetor(Counter(tokens(texto)))

    def estado(self) -> dict:
        return {"vocab": self.vocab, "idf": self.idf.tolist()}

    def carregar(self, e: dict) -> None:
        self.vocab, self.idf = e["vocab"], np.array(e["idf"])


class GeminiEmbeddings:
    nome = "gemini"

    def __init__(self, modelo: str):
        from google import genai
        self.cliente = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        self.modelo = modelo

    def _emb(self, textos: list[str], tarefa: str) -> np.ndarray:
        from google.genai import types
        out = []
        for i in range(0, len(textos), 50):
            r = self.cliente.models.embed_content(model=self.modelo, contents=textos[i:i + 50],
                                                  config=types.EmbedContentConfig(task_type=tarefa))
            out.extend(e.values for e in r.embeddings)
        m = np.array(out, dtype=float)
        return m / np.linalg.norm(m, axis=1, keepdims=True)

    def ajustar(self, textos: list[str]) -> np.ndarray:
        return self._emb(textos, "RETRIEVAL_DOCUMENT")

    def consultar(self, texto: str) -> np.ndarray:
        return self._emb([texto], "RETRIEVAL_QUERY")[0]

    def estado(self) -> dict:
        return {"modelo": self.modelo}

    def carregar(self, e: dict) -> None:
        pass


def provedor(cfg: dict, forcar_local: bool = False):
    if not forcar_local and os.environ.get("GEMINI_API_KEY"):
        try:
            return GeminiEmbeddings(cfg["agente"]["modelo_embedding"])
        except Exception:
            pass
    return TfidfLocal()
