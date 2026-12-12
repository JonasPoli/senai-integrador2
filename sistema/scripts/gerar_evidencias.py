"""Gera as evidências do capítulo em saidas/ (JSON e figuras).

Uso (com a API no ar para a parte do agente):
    python scripts/gerar_evidencias.py
As decisões de demonstração ficam em config/demonstracoes.toml (escolha da equipe).
"""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import sys
import tomllib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from reposicao.analise import analisar, montar_parametros, preparar  # noqa: E402
from reposicao.dados import Base  # noqa: E402
from reposicao.estudos import comparar_previsoes, sensibilidade, validar_simulacao, verificacao_retrospectiva  # noqa: E402
from reposicao.prazo import prazos_efetivos  # noqa: E402
from reposicao.simulacao import SimuladorCiclo  # noqa: E402

SAIDA = RAIZ / "saidas"
FIG = SAIDA / "figuras"
FIG.mkdir(parents=True, exist_ok=True)
with open(RAIZ / "config" / "demonstracoes.toml", "rb") as f:
    DEMO = tomllib.load(f)["decisao"]
plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": 0.3, "figure.dpi": 150})
CORES = ["#2a6f97", "#c8553d", "#588157", "#8d6a9f"]


def salvar(nome, obj):
    (SAIDA / f"{nome}.json").write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def semanal(base, item, ate):
    v = base.vendas[(base.vendas["item"] == item) & (base.vendas["data"] < ate)].copy()
    v["semana"] = pd.to_datetime(v["data"]).dt.to_period("W-SUN").dt.start_time
    return v.groupby("semana")["unidades"].sum()


def main():
    base = Base()
    resumo = {}
    for d in DEMO:
        item, T = d["item"], d["data_revisao"]
        print("decisão", item, T)
        r = analisar(base, item, T)
        salvar(f"decisao_{item}_{T}", r)
        resumo[item] = {"cenario": d["cenario"], "T": T, "decisao": r}
        salvar(f"previsao_{item}_{T}", comparar_previsoes(base, item, T))
        salvar(f"sensibilidade_{item}_{T}", sensibilidade(base, item, T))
        salvar(f"validacao_simulacao_{item}_{T}", validar_simulacao(base, item, T))
        salvar(f"retrospectiva_{item}_{T}", verificacao_retrospectiva(base, item, T))
    # comparação dos três tratamentos de ruptura no item com zeros por ruptura
    d4 = next(d for d in DEMO if d["cenario"].startswith("Período com zeros"))
    salvar("tratamentos_ruptura", {t: analisar(base, d4["item"], d4["data_revisao"], tratamento_ruptura=t)["cenario_base"]
                                   for t in ("incluir", "descartar", "imputar")})
    figuras(base)
    agente()
    print("ok")


# ---------------------------------------------------------------------- figuras
def figuras(base):
    # Figura: vendas semanais dos quatro itens até a data de cada decisão
    fig, axs = plt.subplots(2, 2, figsize=(9, 5.4))
    for ax, d, c in zip(axs.ravel(), DEMO, CORES):
        T = dt.date.fromisoformat(d["data_revisao"])
        s = semanal(base, d["item"], T)
        ax.plot(s.index, s.values, color=c, lw=1.2)
        ax.axvline(pd.Timestamp(T), color="k", ls="--", lw=0.8)
        ax.set_title(f"{d['item']}: {d['cenario']} (T = {T.strftime('%d/%m/%Y')})", fontsize=8)
        ax.set_ylabel("vendas registradas (un/semana)")
        ax.tick_params(axis="x", labelrotation=30, labelsize=7)
    fig.tight_layout(); fig.savefig(FIG / "fig_vendas_semanais.png"); plt.close(fig)

    # Figura: I07, ano anterior x ano da decisão (sazonalidade)
    d = next(x for x in DEMO if x["cenario"].startswith("Item sazonal"))
    T = dt.date.fromisoformat(d["data_revisao"])
    s = semanal(base, d["item"], T)
    fig, ax = plt.subplots(figsize=(8, 3.2))
    for ano, c in ((2025, CORES[0]), (2026, CORES[1])):
        x = s[(s.index.year == ano) & (s.index.month >= 7) & (s.index.month <= 11)]
        ax.plot(x.index.dayofyear, x.values, marker="o", ms=3, color=c, label=str(ano))
    ax.axvline(T.timetuple().tm_yday, color="k", ls="--", lw=0.8, label="T")
    ax.set_xlabel("dia do ano"); ax.set_ylabel("vendas registradas (un/semana)"); ax.legend()
    fig.tight_layout(); fig.savefig(FIG / "fig_sazonalidade_I07.png"); plt.close(fig)

    # Figura: I12, vendas diárias e saldo com dias de ruptura
    d = next(x for x in DEMO if x["cenario"].startswith("Período com zeros"))
    T = dt.date.fromisoformat(d["data_revisao"])
    p = montar_parametros(base, d["item"], T)
    ctx = preparar(base, p)
    bruta = ctx["bruta"][ctx["bruta"]["data"] >= T - dt.timedelta(days=120)]
    from reposicao.demanda import tratar_ruptura
    imp = tratar_ruptura(ctx["bruta"], "imputar")
    imp = imp[imp["data"] >= T - dt.timedelta(days=120)]
    fig, ax = plt.subplots(figsize=(8, 3.4))
    ax.bar(pd.to_datetime(bruta["data"]), bruta["vendas"], color=CORES[0], width=0.8, label="vendas registradas")
    r = imp[imp["imputado"]]
    ax.scatter(pd.to_datetime(r["data"]), r["demanda"], color=CORES[1], s=14, zorder=3, label="demanda imputada (ruptura)")
    ax.set_ylabel("un/dia útil")
    ax2 = ax.twinx(); ax2.plot(pd.to_datetime(bruta["data"]), bruta["saldo"], color="k", lw=0.9, label="saldo fim do dia")
    ax2.set_ylabel("saldo (un)"); ax2.grid(False)
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=7, loc="upper left")
    ax.tick_params(axis="x", labelrotation=30, labelsize=7)
    fig.tight_layout(); fig.savefig(FIG / "fig_ruptura_I12.png"); plt.close(fig)

    # Figura: prazos efetivos por fornecedor (pedidos concluídos antes da última decisão)
    Tmax = max(dt.date.fromisoformat(x["data_revisao"]) for x in DEMO)
    fig, ax = plt.subplots(figsize=(6, 3))
    dados = [prazos_efetivos(base, Tmax, f, 365)["corridos"] for f in ("F1", "F2", "F3")]
    ax.boxplot(dados, tick_labels=["F1 (prometido 5)", "F2 (prometido 8)", "F3 (prometido 12)"])
    ax.set_ylabel("prazo efetivo (dias corridos)")
    fig.tight_layout(); fig.savefig(FIG / "fig_prazos.png"); plt.close(fig)

    # Figura: sensibilidade ao atraso (risco com Q base) dos quatro itens
    fig, axs = plt.subplots(1, 2, figsize=(9, 3.2))
    for d, c in zip(DEMO, CORES):
        s = json.loads((SAIDA / f"sensibilidade_{d['item']}_{d['data_revisao']}.json").read_text(encoding="utf-8"))
        v = s["variacoes"]["atraso_dias"]
        x = [l["valor"] for l in v]
        axs[0].plot(x, [100 * l["risco_atraso_q_base"] for l in v], marker="o", color=c, label=d["item"])
        axs[1].plot(x, [l["manutencao_mensal_adicional_rs"] for l in v], marker="o", color=c, label=d["item"])
    axs[0].set_xlabel("atraso simulado (dias corridos)"); axs[0].set_ylabel("risco de ruptura com Q base (%)")
    axs[1].set_xlabel("atraso simulado (dias corridos)"); axs[1].set_ylabel("manutenção adicional (R$/mês)")
    axs[0].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(FIG / "fig_sensibilidade_atraso.png"); plt.close(fig)

    # Figura: curva risco x quantidade (I12) com Q da fórmula e da simulação
    r = json.loads((SAIDA / f"decisao_{d['item']}_{d['data_revisao']}.json").read_text(encoding="utf-8")) if False else None
    d = next(x for x in DEMO if x["cenario"].startswith("Período com zeros"))
    res = analisar(base, d["item"], d["data_revisao"])
    p = montar_parametros(base, d["item"], d["data_revisao"]); ctx = preparar(base, p)
    from reposicao import demanda as dem
    jan = ctx["jan"]
    spec = {"familia": res["demanda"]["distribuicao"]["familia"], "media": res["demanda"]["previsao_media_diaria"],
            "desvio": res["demanda"]["desvio_diario_usado"], "fatores_dia_semana": res["demanda"]["fatores_dia_semana"],
            "valores": jan["demanda"].to_numpy(), "n_bn": res["demanda"]["distribuicao"].get("n_bn")}
    spec["fatores_dia_semana"] = {int(k): v for k, v in spec["fatores_dia_semana"].items()}
    abertos = res["posicao_estoque"]["pedidos_em_aberto"]
    fig, ax = plt.subplots(figsize=(6.5, 3.2))
    for atraso, c, nome in ((0, CORES[0], "base"), (p["atraso_dias"], CORES[1], f"atraso de {p['atraso_dias']} dias")):
        sim = SimuladorCiclo(T=ctx["T"], calendario=base.calendario, saldo=res["posicao_estoque"]["saldo_fisico"]["saldo"],
                             abertos=abertos, prazos_corridos=ctx["pz"]["corridos"], atraso=atraso,
                             horizonte=p["horizonte_dias"], demanda=spec, n=p["n_simulacoes"], semente=p["semente"])
        qs = np.arange(0, 801, 25)
        ax.plot(qs, [100 * sim.avaliar(q)["risco_ruptura"] for q in qs], color=c, label=nome)
    ax.axhline(100 * (1 - p["nivel_servico"]), color="k", ls=":", lw=0.9, label="risco máximo da classe")
    ax.axvline(res["cenario_base"]["quantidade_formula"], color=CORES[2], ls="--", lw=0.9, label="Q fórmula normal (base)")
    ax.axvline(res["cenario_base"]["quantidade_simulacao"], color=CORES[3], ls="--", lw=0.9, label="Q simulação (base)")
    ax.set_xlabel("quantidade pedida em T (un)"); ax.set_ylabel("risco de ruptura no ciclo (%)"); ax.legend(fontsize=7)
    fig.tight_layout(); fig.savefig(FIG / "fig_risco_quantidade_I12.png"); plt.close(fig)

    # Figura: MAE por método e item (origem móvel)
    fig, ax = plt.subplots(figsize=(8, 3.2))
    metodos = ["media", "media_movel", "ses", "dia_semana", "ingenuo_semanal", "sazonal"]
    w = 0.2
    for i, (d, c) in enumerate(zip(DEMO, CORES)):
        pv = json.loads((SAIDA / f"previsao_{d['item']}_{d['data_revisao']}.json").read_text(encoding="utf-8"))["metricas"]
        ref = pv.get("media", {}).get("MAE") or 1
        ax.bar(np.arange(len(metodos)) + i * w, [pv.get(m, {}).get("MAE", np.nan) / ref for m in metodos], w, color=c, label=d["item"])
    ax.set_xticks(np.arange(len(metodos)) + 1.5 * w, metodos)
    ax.set_ylabel("MAE relativo à média da janela"); ax.legend(fontsize=7)
    fig.tight_layout(); fig.savefig(FIG / "fig_mae_metodos.png"); plt.close(fig)

    # Figura: fluxo da aplicação
    fluxo(FIG / "fig_fluxo.png")


def fluxo(caminho):
    fig, ax = plt.subplots(figsize=(9, 4.2)); ax.axis("off"); ax.grid(False)
    caixas = [
        (0.02, 0.78, "Usuário\n(tela Streamlit,\npergunta ou GET)"), (0.22, 0.78, "Agente\n(skill + Gemini\nFunction Calling)"),
        (0.44, 0.78, "Cliente MCP"), (0.62, 0.78, "Servidor MCP\n(ferramentas)"), (0.82, 0.78, "API local\nFastAPI (GET/JSON)"),
        (0.82, 0.45, "Validação de\nparâmetros e corte em T"), (0.62, 0.45, "Qualidade dos dados\n(M03) e leitura\nprogressiva"),
        (0.42, 0.45, "Demanda diária,\nruptura, distribuição"), (0.22, 0.45, "Previsão +\norigem móvel"),
        (0.02, 0.45, "Prazo efetivo\ndo fornecedor"), (0.02, 0.10, "Estoque necessário\n(fórmula)"),
        (0.22, 0.10, "Monte Carlo:\nrisco e quantidade"), (0.42, 0.10, "Sensibilidade\nao atraso e custo"),
        (0.62, 0.10, "RAG nos manuais\n(embeddings)"), (0.82, 0.10, "JSON com números,\nlimitações e fontes"),
    ]
    for x, y, t in caixas:
        ax.add_patch(plt.Rectangle((x, y), 0.16, 0.16, fc="#e8f0f6", ec="#2a6f97"))
        ax.text(x + 0.08, y + 0.08, t, ha="center", va="center", fontsize=7)
    seta = dict(arrowstyle="->", color="#444")
    for (x1, y1), (x2, y2) in [((0.18, .86), (0.22, .86)), ((0.38, .86), (0.44, .86)), ((0.60, .86), (0.62, .86)),
                               ((0.78, .86), (0.82, .86)), ((0.90, .78), (0.90, .61)), ((0.82, .53), (0.78, .53)),
                               ((0.62, .53), (0.58, .53)), ((0.42, .53), (0.38, .53)), ((0.22, .53), (0.18, .53)),
                               ((0.10, .45), (0.10, .26)), ((0.18, .18), (0.22, .18)), ((0.38, .18), (0.42, .18)),
                               ((0.58, .18), (0.62, .18)), ((0.78, .18), (0.82, .18))]:
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=seta)
    ax.set_xlim(0, 1); ax.set_ylim(0.05, 1)
    fig.tight_layout(); fig.savefig(caminho); plt.close(fig)


# ---------------------------------------------------------------------- agente
def agente():
    import httpx
    try:
        httpx.get("http://127.0.0.1:8000/saude", timeout=3)
    except httpx.HTTPError:
        print("API fora do ar: transcrições do agente não geradas (exceto falha de API)")
    from agente.agente import Agente
    perguntas = [
        "Quanto comprar do I01 em 15/06/2026 se o fornecedor atrasar 7 dias?",
        "Quanto comprar do I33 em 14/09/2026 se o fornecedor atrasar 7 dias?",
        "Quando um pedido é considerado cancelado?",
        "Qual a previsão do tempo para amanhã?",
        "Quanto comprar do I99 em 2026-06-15?",
        "Quanto comprar do I01 em 2026-12-07?",
    ]
    out = []
    for q in perguntas:
        out.append(asyncio.run(Agente().responder(q)))
    out.append(asyncio.run(Agente(env_mcp={"REPOSICAO_API_URL": "http://127.0.0.1:8999"})
                           .responder("Quanto comprar do I01 em 15/06/2026?")))
    for o in out:  # resultados completos ficam nos arquivos de decisão; aqui só um resumo das chamadas
        for c in o["chamadas"]:
            c["resultado"] = {k: c["resultado"].get(k) for k in ("erro", "mensagem", "encontrado") if k in c["resultado"]} \
                or {"chaves": list(c["resultado"])[:8]}
    salvar("agente_transcricoes", out)


if __name__ == "__main__":
    main()
