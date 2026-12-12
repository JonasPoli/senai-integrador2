"""Prazo efetivo do fornecedor (M01, seção 2, p. 2-3; M03, seção 5, p. 2)."""
from __future__ import annotations

import datetime as dt

import numpy as np

from .dados import Base
from .qualidade import situacao_pedidos


def prazos_efetivos(base: Base, T: dt.date, fornecedor: str, janela_dias: int) -> dict:
    """Prazos dos pedidos do fornecedor concluídos antes de T.

    O prazo vai da data do pedido ao recebimento que completou 95%.
    Pedidos em aberto não têm prazo efetivo e não entram na média (isso a
    enviesaria para baixo); eles são devolvidos à parte, com a idade.
    """
    p = situacao_pedidos(base, T)
    p = p[p["fornecedor"] == fornecedor]
    inicio = T - dt.timedelta(days=janela_dias)
    comp = p[(p["situacao"] == "completo") & (p["data_pedido"] >= inicio)]
    corridos = np.array([(c - d).days for d, c in zip(comp["data_pedido"], comp["data_conclusao"])], dtype=float)
    uteis = np.array([base.calendario.dias_uteis_entre(d, c) for d, c in zip(comp["data_pedido"], comp["data_conclusao"])], dtype=float)
    prometido = float(base.fornecedores.loc[fornecedor, "prazo_prometido_dias"])
    abertos = p[p["situacao"] == "aberto"]
    return {
        "fornecedor": fornecedor,
        "prazo_prometido_dias": prometido,
        "n_observados": int(len(corridos)),
        "corridos": corridos,
        "uteis": uteis,
        "datas_pedido": list(comp["data_pedido"]),
        "media_corridos": float(corridos.mean()) if len(corridos) else float("nan"),
        "desvio_corridos": float(corridos.std(ddof=1)) if len(corridos) > 1 else float("nan"),
        "media_uteis": float(uteis.mean()) if len(uteis) else float("nan"),
        "desvio_uteis": float(uteis.std(ddof=1)) if len(uteis) > 1 else float("nan"),
        "p90_corridos": float(np.percentile(corridos, 90)) if len(corridos) else float("nan"),
        "maximo_corridos": float(corridos.max()) if len(corridos) else float("nan"),
        "pct_no_prazo": float((corridos <= prometido).mean()) if len(corridos) else float("nan"),
        "pedidos_parciais": int((comp["n_recebimentos"] > 1).sum()),
        "pedidos_em_aberto_fornecedor": int(len(abertos)),
    }


def resumo_prazo(pz: dict) -> dict:
    return {k: (round(v, 3) if isinstance(v, float) else v) for k, v in pz.items()
            if k not in ("corridos", "uteis", "datas_pedido")}
