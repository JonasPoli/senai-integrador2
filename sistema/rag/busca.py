"""Busca por similaridade do cosseno nos trechos dos manuais."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from .embeddings import provedor
from .indexar import extrair_todos


class BuscadorManuais:
    def __init__(self, cfg: dict, forcar_local: bool = False):
        self.cfg = cfg
        self.emb = provedor(cfg, forcar_local)
        self.trechos, self.matriz = self._indice()
        rc = cfg["rag"]
        self.limite = float(rc["limite_similaridade_gemini"] if self.emb.nome == "gemini" else rc["limite_similaridade_local"])
        self.top_k = int(rc["top_k"])

    def _indice(self):
        pasta = Path(self.cfg["dados"]["manuais"])
        assinatura = hashlib.sha256(b"".join(p.read_bytes() for p in sorted(pasta.glob("M0*.pdf")))).hexdigest()[:16]
        arq = Path(self.cfg["dados"]["cache"]) / f"indice_manuais_{self.emb.nome}.json"
        if arq.exists():
            d = json.loads(arq.read_text(encoding="utf-8"))
            if d.get("assinatura") == assinatura:
                self.emb.carregar(d["estado"])
                return d["trechos"], np.array(d["matriz"])
        trechos = extrair_todos(str(pasta), int(self.cfg["rag"]["tamanho_max_trecho"]))
        textos = [f"{t['codigo']} {t['titulo']} {t['nome_secao']}. {t['texto']}" for t in trechos]
        m = self.emb.ajustar(textos)
        arq.parent.mkdir(parents=True, exist_ok=True)
        arq.write_text(json.dumps({"assinatura": assinatura, "provedor": self.emb.nome, "estado": self.emb.estado(),
                                   "trechos": trechos, "matriz": m.tolist()}, ensure_ascii=False), encoding="utf-8")
        return trechos, m

    def buscar(self, pergunta: str, top_k: int | None = None) -> dict:
        q = self.emb.consultar(pergunta)
        sims = self.matriz @ q
        ordem = np.argsort(-sims)[: (top_k or self.top_k)]
        res = []
        for i in ordem:
            t = self.trechos[int(i)]
            res.append({"similaridade": round(float(sims[i]), 4), "codigo": t["codigo"], "edicao": t["edicao"],
                        "titulo": t["titulo"], "secao": t["secao"], "nome_secao": t["nome_secao"],
                        "pagina": t["pagina"], "texto": t["texto"],
                        "citacao": f"({t['codigo']}, ed. {t['edicao']}, seção {t['secao']}, p. {t['pagina']})"})
        encontrado = bool(res) and res[0]["similaridade"] >= self.limite
        return {"pergunta": pergunta, "provedor_embeddings": self.emb.nome, "limite": self.limite,
                "encontrado": encontrado,
                "mensagem": None if encontrado else
                "Não encontrei trecho nos manuais M01, M02 e M03 que trate desta pergunta. "
                "Não vou responder com uma regra que não está documentada.",
                "trechos": res if encontrado else [], "melhor_similaridade": res[0]["similaridade"] if res else None}
