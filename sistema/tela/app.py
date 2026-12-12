"""Tela de demonstração da reposição (Streamlit).

Não faz cálculos: todos os números vêm da API local (GET/JSON).
Executar (com a API no ar):
    python -m streamlit run tela/app.py
Abrir já calculado:  http://localhost:8501/?item=I12&data_revisao=2026-08-24&atraso_dias=7
"""
from __future__ import annotations

import asyncio
import datetime as dt
import os
import sys
import time
from pathlib import Path

import altair as alt
import httpx
import pandas as pd
import streamlit as st

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
API = os.environ.get("REPOSICAO_API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="Reposição Planalto", page_icon="📦", layout="wide")


# ------------------------------------------------------------------ acesso à API
class FalhaAPI(Exception):
    def __init__(self, mensagem: str, status: int | None = None):
        super().__init__(mensagem)
        self.mensagem, self.status = mensagem, status


@st.cache_data(ttl=600, show_spinner=False)
def get(caminho: str, **params) -> dict:
    params = {k: v for k, v in params.items() if v is not None}
    try:
        r = httpx.get(f"{API}{caminho}", params=params, timeout=180)
    except httpx.HTTPError:
        raise FalhaAPI(f"A API de dados não respondeu em {API}. Nenhum número pode ser mostrado. "
                       "Inicie-a com:  python -m uvicorn api.servidor:app --port 8000")
    if r.status_code >= 400:
        corpo = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
        raise FalhaAPI(corpo.get("mensagem") or r.text[:300], r.status_code)
    return r.json()


# ------------------------------------------------------------------ formatação pt-BR
def br(x, casas=0):
    if x is None:
        return "n/d"
    s = f"{x:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def pct(x, casas=1):
    return "n/d" if x is None else br(100 * x, casas) + " %"


def data_br(iso: str) -> str:
    return dt.date.fromisoformat(iso[:10]).strftime("%d/%m/%Y")


# ------------------------------------------------------------------ parâmetros (barra lateral + URL)
qp = st.query_params


def qv(nome, padrao, tipo=str):
    try:
        return tipo(qp[nome]) if nome in qp else padrao
    except (TypeError, ValueError):
        return padrao


st.sidebar.title("📦 Reposição Planalto")
st.sidebar.caption("Protótipo didático · dados e manuais fictícios")
def api_no_ar() -> dict:
    """Verificação SEM cache: se a API cair, nenhum número guardado é exibido."""
    try:
        r = httpx.get(f"{API}/saude", timeout=10)
        r.raise_for_status()
        return r.json()
    except httpx.HTTPError:
        raise FalhaAPI(f"A API de dados não respondeu em {API}. Nenhum número pode ser mostrado. "
                       "Inicie-a com:  python -m uvicorn api.servidor:app --port 8000")


try:
    saude = api_no_ar()
    itens = get("/itens")["itens"]
except FalhaAPI as e:
    st.error(f"**Dados indisponíveis.** {e.mensagem}")
    st.stop()

opcoes = {f"{i['item']} · {i['descricao']} (classe {i['classe']}, {i['fornecedor']})": i["item"] for i in itens}
codigos = list(opcoes.values())
item_qp = qv("item", "I12")
idx = codigos.index(item_qp) if item_qp in codigos else 0
rotulo = st.sidebar.selectbox("Item", list(opcoes), index=idx)
item = opcoes[rotulo] if item_qp in codigos or "item" not in qp else item_qp
ultima = dt.date.fromisoformat(saude["ultima_data"])
data_revisao = st.sidebar.date_input("Data de revisão (T)", value=dt.date.fromisoformat(qv("data_revisao", "2026-08-24")),
                                     format="DD/MM/YYYY")
st.sidebar.caption(f"Dados disponíveis de {data_br(saude['primeira_data'])} a {data_br(saude['ultima_data'])}. "
                   "A decisão usa só informação anterior a T.")
atraso = st.sidebar.slider("Atraso a simular (dias corridos)", 0, 30, qv("atraso_dias", 7, int))
with st.sidebar.expander("Parâmetros de decisão", expanded=False):
    ns_padrao = st.checkbox("Nível de serviço da classe (M02, seção 2)", value="nivel_servico" not in qp)
    nivel = None if ns_padrao else st.select_slider("Nível de serviço", [0.90, 0.95, 0.98, 0.99],
                                                     value=qv("nivel_servico", 0.95, float))
    janela = st.select_slider("Janela de histórico (dias corridos)", [91, 182, 364], value=qv("janela_dias", 182, int))
    metodo = st.selectbox("Método de previsão", ["auto", "media", "media_movel", "ses", "dia_semana", "ingenuo_semanal", "sazonal"],
                          index=["auto", "media", "media_movel", "ses", "dia_semana", "ingenuo_semanal", "sazonal"]
                          .index(qv("metodo_previsao", "auto")))
    horizonte = st.select_slider("Horizonte de cobertura (dias corridos)", [7, 14], value=qv("horizonte_dias", 7, int))
    tratamento = st.selectbox("Dias de ruptura", ["imputar", "descartar", "incluir"],
                              index=["imputar", "descartar", "incluir"].index(qv("tratamento_ruptura", "imputar")))

params = dict(item=item, data_revisao=data_revisao.isoformat(), atraso_dias=atraso, nivel_servico=nivel,
              janela_dias=janela, metodo_previsao=metodo, horizonte_dias=horizonte, tratamento_ruptura=tratamento)

# ------------------------------------------------------------------ decisão
st.title("Quanto comprar e o que muda se o fornecedor atrasar?")
try:
    with st.spinner("Calculando (qualidade dos dados, previsão e 5.000 simulações)..."):
        r = get("/reposicao", **params)
except FalhaAPI as e:
    if e.status == 404:
        st.error(f"**Item inexistente.** {e.mensagem}")
    elif e.status == 422:
        st.error(f"**Consulta recusada.** {e.mensagem}")
    else:
        st.error(f"**Dados indisponíveis.** {e.mensagem}")
    st.stop()

it, b, a, c = r["item"], r["cenario_base"], r["cenario_atraso"], r["custos"]
st.markdown(f"**{it['codigo']} · {it['descricao']}** — classe {it['classe']}, fornecedor {it['fornecedor']} · "
            f"revisão de **{data_br(r['parametros']['data_revisao'])}** com informação até "
            f"{data_br(r['informacao_usada_ate'])} · lote mínimo {br(it['lote_minimo'])} un, múltiplo {br(it['multiplo_embalagem'])} un")
if not r["historico_suficiente"]:
    st.warning("Não há dados suficientes para afirmar a demanda: a sugestão é indicativa.")

meta = 1 - r["parametros"]["nivel_servico"]
k = st.columns(4)
k[0].metric("Quantidade sugerida · base", f"{br(b['quantidade_sugerida'])} un")
k[1].metric(f"Quantidade sugerida · atraso de {a['atraso_dias']} d", f"{br(a['quantidade_sugerida'])} un",
            delta=f"{br(a['quantidade_sugerida'] - b['quantidade_sugerida'])} un", delta_color="off")
k[2].metric("Risco de ruptura · base", pct(b["risco_com_quantidade_sugerida"]["risco_ruptura"]),
            help=f"Meta da classe: no máximo {pct(meta)} (M02, seção 2, p. 2)")
k[3].metric("Risco no atraso com Q base", pct(a["risco_com_quantidade_base"]["risco_ruptura"]),
            delta=f"com Q ajustada: {pct(a['risco_com_quantidade_sugerida']['risco_ruptura'])}", delta_color="off")
k2 = st.columns(4)
k2[0].metric("Posição de estoque", f"{br(r['posicao_estoque']['posicao'])} un",
             help="Saldo físico + pedidos em aberto (M02, seção 3)")
k2[1].metric("Demanda prevista (por dia útil)", f"{br(r['demanda']['previsao_media_diaria'], 2)} un",
             help=f"Método: {r['demanda']['metodo_previsao']} — {r['demanda']['motivo_metodo']}")
k2[2].metric("Prazo efetivo do fornecedor", f"{br(r['prazo']['media_corridos'], 1)} ± {br(r['prazo']['desvio_corridos'], 1)} d",
             help=f"{r['prazo']['n_observados']} pedidos; prometido {br(r['prazo']['prazo_prometido_dias'])} dias corridos")
k2[3].metric("Custo extra por mês (atraso)", f"R$ {br(c['manutencao_mensal_adicional_rs'], 2)}")

if r["escalonamento"]["gerencia"]:
    st.error(f"⚠️ **Item vai para a lista de decisão da gerência** (M02, seção 6, p. 3): {r['escalonamento']['regra']}.")
if not b["meta_atingivel"]:
    st.warning(f"O risco no ciclo não cai abaixo de {pct(b['piso_risco'])} com nenhuma quantidade: a ruptura tende a "
               "ocorrer antes da chegada do pedido. A quantidade foi dimensionada para o período após a chegada.")
if r["alerta_pedido_minimo"]["alerta"]:
    st.info(f"O valor do item (R$ {br(r['alerta_pedido_minimo']['valor_item_rs'], 2)}) não atinge o pedido mínimo do "
            f"fornecedor (R$ {br(r['alerta_pedido_minimo']['pedido_minimo_fornecedor_rs'], 2)}). "
            "A composição com outros itens cabe ao comprador (M02, seção 4, p. 3).")

abas = st.tabs(["📈 Demanda", "⏱️ Sensibilidade ao atraso", "🔮 Previsões", "🧾 Posição, qualidade e fontes", "🤖 Perguntar ao agente"])

# ------------------------------------------------------------------ demanda
with abas[0]:
    s = get("/serie", item=item, data_revisao=params["data_revisao"], janela_dias=janela, tratamento_ruptura=tratamento)
    df = pd.DataFrame(s["dias"])
    df["data"] = pd.to_datetime(df["data"])
    df["tipo"] = df["ruptura"].map({True: "ruptura: demanda estimada", False: "venda registrada"})
    barras = alt.Chart(df).mark_bar().encode(
        x=alt.X("data:T", title="data", axis=alt.Axis(format="%d/%m/%Y", labelAngle=-30)),
        y=alt.Y("demanda:Q", title="demanda (un/dia útil)"),
        color=alt.Color("tipo:N", title=None, scale=alt.Scale(range=["#c8553d", "#2a6f97"]),
                        legend=alt.Legend(orient="top", labelLimit=300)),
        tooltip=[alt.Tooltip("data:T", format="%d/%m/%Y"), "vendas:Q", "demanda:Q", "saldo:Q"])
    saldo = alt.Chart(df).mark_line(color="#333", strokeWidth=1).encode(
        x="data:T", y=alt.Y("saldo:Q", title="saldo no fim do dia (un)"))
    st.altair_chart(alt.layer(barras, saldo).resolve_scale(y="independent").properties(height=320), use_container_width=True)
    d = r["demanda"]
    tr = d["comparacao_tratamentos"]
    st.caption(f"Janela de {data_br(s['janela_inicio'])} a {data_br(r['informacao_usada_ate'])}: {s['dias_ruptura']} dias de "
               f"ruptura. Média com os dias de ruptura incluídos: {br(tr['incluir']['media'], 2)} un/dia; descartados: "
               f"{br(tr['descartar']['media'], 2)}; imputados: {br(tr['imputar']['media'], 2)}. "
               f"Distribuição: {d['distribuicao']['familia']} ({d['distribuicao'].get('motivo', '')}).")

# ------------------------------------------------------------------ sensibilidade
with abas[1]:
    calcular = st.toggle("Calcular a sensibilidade (cerca de 20 análises; leva alguns segundos)",
                         value=qv("sens", "0") == "1")
    if calcular:
        with st.spinner("Rodando as variações..."):
            sens = get("/sensibilidade", item=item, data_revisao=params["data_revisao"])
        v = pd.DataFrame(sens["variacoes"]["atraso_dias"])
        v["risco com Q base (%)"] = 100 * v["risco_atraso_q_base"]
        v["risco com Q ajustada (%)"] = 100 * v["risco_atraso_q_ajustada"]
        longo = v.melt("valor", ["risco com Q base (%)", "risco com Q ajustada (%)"], "cenário", "risco")
        graf = alt.Chart(longo).mark_line(point=True).encode(
            x=alt.X("valor:Q", title="atraso simulado (dias corridos)"),
            y=alt.Y("risco:Q", title="risco de ruptura no ciclo (%)"), color=alt.Color("cenário:N", title=None))
        regra = alt.Chart(pd.DataFrame({"y": [100 * 2 * meta]})).mark_rule(strokeDash=[4, 4], color="#c8553d").encode(y="y:Q")
        st.altair_chart((graf + regra).properties(height=300), use_container_width=True)
        st.caption(f"Linha tracejada: limite de escalonamento, 2 × {pct(meta)} = {pct(2 * meta)} (M02, seção 6, p. 3).")
        tab = pd.DataFrame([{
            "Parâmetro": nome, "Valor": l["valor"], "Q base (un)": l.get("q_base"), "Q atraso (un)": l.get("q_atraso"),
            "Risco base": pct(l.get("risco_base")), "Risco atraso com Q base": pct(l.get("risco_atraso_q_base")),
            "Manutenção adicional (R$/mês)": br(l.get("manutencao_mensal_adicional_rs"), 2)}
            for nome, linhas in sens["variacoes"].items() for l in linhas])
        st.dataframe(tab, hide_index=True, use_container_width=True)
    else:
        st.info("Ative a opção acima para ver como quantidade, risco e custo mudam com o atraso e os demais parâmetros.")

# ------------------------------------------------------------------ previsões
with abas[2]:
    pv = get("/previsao/comparar", item=item, data_revisao=params["data_revisao"], janela_dias=janela)
    if pv["metricas"]:
        m = pd.DataFrame(pv["metricas"]).T.reset_index(names="método")
        st.altair_chart(alt.Chart(m).mark_bar(color="#2a6f97").encode(
            x=alt.X("MAE:Q", title="erro absoluto médio, MAE (un/dia útil)"), y=alt.Y("método:N", sort="x", title=None))
            .properties(height=220), use_container_width=True)
        m["cobertura_80"] = m["cobertura_80"].map(lambda x: pct(x, 0))
        st.dataframe(m, hide_index=True, use_container_width=True)
        st.caption(f"Validação por origem móvel: até 12 origens semanais antes de T, {pv['dias_previstos_por_origem']} dias "
                   f"úteis previstos por origem, mesma janela para todos. Método usado na decisão: "
                   f"**{r['demanda']['metodo_previsao']}** ({r['demanda']['motivo_metodo']}).")
    else:
        st.info("Histórico insuficiente para validar os métodos antes desta data.")

# ------------------------------------------------------------------ posição, qualidade, fontes
with abas[3]:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Posição de estoque")
        sf = r["posicao_estoque"]["saldo_fisico"]
        st.markdown(f"- Saldo físico em {data_br(sf['data'])}: **{br(sf['saldo'])} un**"
                    + (" (reconstituído: o saldo registrado era negativo)" if sf.get("reconstituido") else ""))
        ab = r["posicao_estoque"]["pedidos_em_aberto"]
        if ab:
            st.dataframe(pd.DataFrame([{"Pedido": x["pedido"], "Emitido": data_br(x["data_pedido"]),
                                        "Prometido": data_br(x["data_prometida"]), "A receber (un)": x["a_receber"],
                                        "Atraso (dias)": max(x["dias_vencido"], 0),
                                        "Entrega anunciada": data_br(x["entrega_anunciada"]) if x["entrega_anunciada"] else "—"}
                                       for x in ab]), hide_index=True, use_container_width=True)
        else:
            st.markdown("- Nenhum pedido em aberto.")
        canc = r["posicao_estoque"]["pedidos_cancelados_desconsiderados"]
        st.markdown(f"- Pedidos cancelados (sem recebimento, vencidos há mais de 45 dias): {', '.join(canc) or 'nenhum'}")
        st.subheader("Ocorrências conhecidas em T")
        for o in r["ocorrencias"] or []:
            st.markdown(f"- **{o['tipo']}** ({data_br(o['horario'])}): {o['descricao']}")
    with c2:
        st.subheader("Qualidade dos dados (M03, seção 9)")
        q = r["qualidade"]
        st.dataframe(pd.DataFrame([
            ("Linhas de vendas lidas (base, antes de T)", br(q["linhas_lidas"])),
            ("Duplicadas removidas (item)", br(q["item"]["duplicadas_removidas"])),
            ("Devoluções fora da demanda (item)", br(q["item"]["devolucoes"])),
            ("Linhas em caixa convertidas (item)", br(q["item"]["linhas_cx_convertidas"])),
            ("Saldos negativos (item)", br(q["item"]["saldos_negativos"])),
            ("Recebimentos com data inválida (item)", br(q["item"]["recebimentos_data_invalida"])),
            ("Dias de ruptura na janela", br(q["item"]["dias_ruptura_janela"])),
        ], columns=["Verificação", "Quantidade"]), hide_index=True, use_container_width=True)
        st.subheader("Limitações")
        for l in r["limitacoes"]:
            st.markdown(f"- {l}")
    st.subheader("Fontes das regras")
    st.markdown(" · ".join(f"{k.replace('_', ' ')}: {v}" for k, v in r["fontes"].items()))

# ------------------------------------------------------------------ agente
with abas[4]:
    st.caption("O agente usa a skill da equipe e chama as ferramentas pelo servidor MCP. Sem GEMINI_API_KEY, "
               "opera em modo determinístico (mesmas ferramentas, sem modelo de linguagem).")
    sugestao = f"Quanto comprar do {item} em {data_revisao.strftime('%d/%m/%Y')} se o fornecedor atrasar {atraso} dias?"
    pergunta = st.text_input("Pergunta", value=qv("pergunta", sugestao))
    if st.button("Perguntar", type="primary") or "pergunta" in qp:
        from agente.agente import Agente
        t0 = time.time()
        with st.spinner("O agente está consultando as ferramentas..."):
            res = asyncio.run(Agente(env_mcp={"REPOSICAO_API_URL": API}).responder(pergunta))
        st.markdown(res["resposta"].replace("\n", "  \n"))
        vn = res["verificacao_numeros"]
        st.caption(f"Modo: **{res['modo']}** · ferramentas chamadas: {', '.join(x['ferramenta'] for x in res['chamadas'])} · "
                   f"números na resposta: {vn['numeros_na_resposta']}, não rastreados: {len(vn['nao_rastreados'])} "
                   f"({'ok' if vn['ok'] else 'ATENÇÃO'}) · {br(time.time() - t0, 1)} s")
        if res.get("aviso"):
            st.info(res["aviso"])

st.divider()
st.caption("Números calculados pela API local (pacote `reposicao`); regras dos manuais M01, M02 e M03, ed. Didática 2.0. "
           "Empresa, dados e manuais fictícios.")
