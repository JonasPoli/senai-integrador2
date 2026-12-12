"""Evidências do cenário de aceitação 'Dados defeituosos' (saidas/defeitos.json)."""
import datetime as dt
import json
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from reposicao.dados import LER, Base  # noqa: E402
from reposicao.qualidade import saldo_reconstituido, situacao_pedidos  # noqa: E402

b = Base()
out = {}
# 1) caixas: I05 (12 un/caixa), média diária de ago/2025 e set/2025 com e sem conversão
linhas = []
for mes in ("202508", "202509"):
    for bloco in pd.read_csv(Path(b.cfg["dados"]["pasta"]) / f"vendas_{mes}.csv", chunksize=20000, **LER):
        linhas.append(bloco[bloco["item"] == "I05"])
v = pd.concat(linhas).drop_duplicates(["data", "nota", "item", "quantidade", "unidade"])
v = v[~v["nota"].str.startswith("DEV")]
v["q"] = v["quantidade"].str.replace(",", ".").astype(float)
v["un"] = v["q"].where(v["unidade"] == "UN", v["q"] * 12)
v["mes"] = v["data"].str[:7]
dias = v.groupby("mes")["data"].nunique()
out["caixas_I05"] = {m: {"dias_com_venda": int(dias[m]), "media_sem_conversao": round(float(v[v.mes == m]["q"].sum() / dias[m]), 1),
                         "media_com_conversao": round(float(v[v.mes == m]["un"].sum() / dias[m]), 1),
                         "linhas_cx": int((v[v.mes == m]["unidade"] == "CX").sum())} for m in dias.index}
# 2) saldo negativo: primeiro caso de I07
e = b.estoque[(b.estoque["item"] == "I07") & (b.estoque["saldo"] < 0)].iloc[0]
out["saldo_negativo_I07"] = {"data": e["data"].isoformat(), "saldo_registrado": float(e["saldo"]),
                             **saldo_reconstituido(b, e["data"] + dt.timedelta(days=1), "I07")}
# 3) recebimento antes do pedido: PC001503 (I07)
r = b.recebimentos[b.recebimentos["pedido"] == "PC001503"].iloc[0]
s = situacao_pedidos(b, dt.date(2026, 5, 25), "I07").set_index("pedido").loc["PC001503"]
out["recebimento_invalido_PC001503"] = {"data_pedido": r["data_pedido"].isoformat(), "data_recebimento": r["data_recebimento"].isoformat(),
                                        "quantidade": float(r["quantidade_recebida"]), "situacao_em_2026_05_25": s["situacao"],
                                        "recebido_considerado": float(s["recebido"])}
# 4) totais da base
vv = b.vendas
out["totais_base"] = {"linhas": int(vv["linhas"].sum()), "duplicadas": int(vv["duplicadas"].sum()),
                      "devolucoes_distintas": int(vv["devolucoes"].sum()), "linhas_cx_convertidas": int(vv["linhas_cx"].sum()),
                      "saldos_negativos": int((b.estoque["saldo"] < 0).sum()),
                      "recebimentos_data_invalida": int(b.recebimentos["data_invalida"].sum()),
                      "pedidos_sem_recebimento_em_31_10_2026": int((situacao_pedidos(b, dt.date(2026, 11, 1))["recebido"] == 0).sum()),
                      "pedidos_cancelados_em_01_11_2026": int((situacao_pedidos(b, dt.date(2026, 11, 1))["situacao"] == "cancelado").sum())}
(RAIZ / "saidas" / "defeitos.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=1))
