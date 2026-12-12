"""Agente de reposição: Gemini + Function Calling sobre ferramentas MCP + skill.

Fluxo:
  pergunta → (skill como instrução de sistema) → Gemini decide chamar funções
  → o cliente MCP executa a ferramenta no servidor MCP → servidor chama a API
  → JSON volta ao Gemini → resposta em texto → verificação dos números.

Sem GEMINI_API_KEY (ou se a API do Gemini falhar), o agente usa um roteador
determinístico que chama as mesmas ferramentas e preenche o formato da skill.

Uso:  python -m agente.agente "Quanto comprar do I01 em 2026-06-15 com atraso de 7 dias?"
"""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import os
import re
import sys
import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from agente.cliente_mcp import chamar, ferramentas, sessao_mcp  # noqa: E402

SKILL = (RAIZ / "skills" / "analise-reposicao" / "SKILL.md").read_text(encoding="utf-8")
with open(RAIZ / "config" / "parametros.toml", "rb") as f:
    CFG = tomllib.load(f)


# ------------------------------------------------------------------ verificação dos números
_NUM = re.compile(r"(?<![\w/])-?\d{1,3}(?:\.\d{3})+(?:,\d+)?|(?<![\w/])-?\d+(?:[,.]\d+)?")


def _numeros_texto(t: str) -> list[float]:
    out = []
    for m in _NUM.findall(t):
        s = m.replace(".", "").replace(",", ".") if re.search(r"\.\d{3}", m) else m.replace(",", ".")
        try:
            out.append(float(s))
        except ValueError:
            pass
    return out


def _numeros_json(o, acc: set):
    if isinstance(o, bool):
        return acc
    if isinstance(o, (int, float)):
        acc.add(round(float(o), 6))
    elif isinstance(o, str):
        for x in _numeros_texto(o):
            acc.add(round(x, 6))
        for d in re.findall(r"\d{4}-\d{2}-\d{2}", o):
            for x in d.split("-"):
                acc.add(float(int(x)))
    elif isinstance(o, dict):
        for v in o.values():
            _numeros_json(v, acc)
    elif isinstance(o, list):
        for v in o:
            _numeros_json(v, acc)
    return acc


def verificar_numeros(resposta: str, resultados: list, pergunta: str) -> dict:
    """Todo número da resposta deve existir nos resultados das ferramentas
    (aceitando arredondamento a 0, 1 ou 2 casas e percentuais) ou na pergunta."""
    fonte = _numeros_json(resultados, set()) | {round(x, 6) for x in _numeros_texto(pergunta)}
    fonte |= {float(x) for x in range(0, 13)}  # números de seção, página e enumeração
    aceitos = set()
    for v in fonte:
        for c in (0, 1, 2):
            aceitos.add(round(v, c))
            aceitos.add(round(v * 100, c))
    nao = [x for x in _numeros_texto(resposta) if round(x, 6) not in aceitos and round(x, 2) not in aceitos
           and round(x, 1) not in aceitos and round(x, 0) not in aceitos]
    return {"numeros_na_resposta": len(_numeros_texto(resposta)), "nao_rastreados": nao, "ok": not nao}


# ------------------------------------------------------------------ extração de parâmetros
def extrair_parametros(pergunta: str) -> dict:
    p = {}
    m = re.search(r"\bI\s?(\d{2})\b", pergunta, re.I)
    if m:
        p["item"] = f"I{m.group(1)}"
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", pergunta) or None
    if m:
        p["data_revisao"] = m.group(0)
    else:
        m = re.search(r"(\d{2})/(\d{2})/(\d{4})", pergunta)
        if m:
            p["data_revisao"] = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    m = re.search(r"atras\w*\D{0,20}?(\d{1,2})\s*dias?", pergunta, re.I) or re.search(r"(\d{1,2})\s*dias? de atraso", pergunta, re.I)
    if m:
        p["atraso_dias"] = int(m.group(1))
    return p


def _br(x, casas=0):
    if x is None:
        return "n/d"
    s = f"{x:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def _pct(x):
    return "n/d" if x is None else _br(100 * x, 1) + "%"


def redigir_deterministico(pergunta: str, r: dict | None, trechos: list[dict]) -> str:
    """Preenche o formato da skill com os números do JSON (sem modelo de linguagem)."""
    if r is None:
        if not trechos:
            return ("Não encontrei trecho nos manuais M01, M02 e M03 que trate desta pergunta. "
                    "Não vou responder com uma regra que não está documentada.")
        partes = [f"Trechos recuperados dos manuais (do mais ao menos similar):"]
        for t in trechos[:2]:
            partes.append(f"- {t['citacao']}: \"{t['texto'][:500]}\"")
        return "\n".join(partes)
    if r.get("erro"):
        if r["erro"] == "API_INDISPONIVEL":
            return ("Os dados estão indisponíveis: a API local não respondeu. Nenhuma quantidade pode ser sugerida agora. "
                    "Tente novamente quando a API estiver no ar.")
        extra = ""
        if r["erro"] == "ItemInexistente":
            extra = " Itens válidos: I01 a I40 (ferramenta listar_itens)."
        return f"Não foi possível calcular: {r.get('mensagem')}{extra}"
    b, a, c, pz, pos = r["cenario_base"], r["cenario_atraso"], r["custos"], r["prazo"], r["posicao_estoque"]
    d = r["demanda"]
    it = r["item"]
    linhas = []
    if not r.get("historico_suficiente", True):
        linhas.append("**Atenção:** não há dados suficientes para afirmar a demanda; a sugestão é indicativa.")
    linhas += [
        f"**Item {it['codigo']}** ({it['descricao']}, classe {it['classe']}, fornecedor {it['fornecedor']}), "
        f"revisão de {r['parametros']['data_revisao']}, com informação até {r['informacao_usada_ate']}.",
        f"**Sugestão:** pedir {_br(b['quantidade_sugerida'])} un no cenário base e {_br(a['quantidade_sugerida'])} un "
        f"com atraso de {a['atraso_dias']} dias corridos (lote mínimo {_br(it['lote_minimo'])} un, múltiplo {_br(it['multiplo_embalagem'])} un).",
        f"**Risco de ruptura no ciclo:** base {_pct(b['risco_com_quantidade_sugerida']['risco_ruptura'])} "
        f"(meta {_pct(1 - r['parametros']['nivel_servico'])}); com atraso e quantidade base "
        f"{_pct(a['risco_com_quantidade_base']['risco_ruptura'])}; com atraso e quantidade ajustada "
        f"{_pct(a['risco_com_quantidade_sugerida']['risco_ruptura'])}.",
        f"**Custo:** manutenção mensal adicional de R$ {_br(c['manutencao_mensal_adicional_rs'], 2)} para cobrir o atraso. "
        + ("O item vai para a lista de decisão da gerência (M02, seção 6)." if r["escalonamento"]["gerencia"]
           else "Não há escalonamento para a gerência."),
        f"**Base da decisão:** posição de estoque {_br(pos['posicao'])} un (saldo {_br(pos['saldo_fisico']['saldo'])} un "
        f"+ {len(pos['pedidos_em_aberto'])} pedido(s) em aberto); demanda prevista {_br(d['previsao_media_diaria'], 2)} un/dia útil "
        f"pelo método {d['metodo_previsao']} ({d['motivo_metodo']}); prazo efetivo de {it['fornecedor']} "
        f"{_br(pz['media_corridos'], 1)} ± {_br(pz['desvio_corridos'], 1)} dias corridos ({pz['n_observados']} pedidos).",
    ]
    if r["ocorrencias"]:
        linhas.append("**Ocorrências conhecidas em T:** " + "; ".join(f"{o['tipo']} ({o['horario'][:10]})" for o in r["ocorrencias"]))
    linhas.append("**Limitações:** " + " ".join(r["limitacoes"]))
    q = r["qualidade"]["item"]
    linhas.append(f"**Qualidade dos dados do item:** {q['duplicadas_removidas']} duplicadas removidas, {q['devolucoes']} devoluções "
                  f"fora da demanda, {q['linhas_cx_convertidas']} linhas em caixa convertidas, {q['saldos_negativos']} saldos negativos, "
                  f"{q['dias_ruptura_janela']} dias de ruptura na janela.")
    fontes = ["função calcular_reposicao (API /reposicao)"] + [t["citacao"] for t in trechos]
    linhas.append("**Fontes:** " + "; ".join(fontes))
    return "\n".join(linhas)


# ------------------------------------------------------------------ Gemini
def _schema_gemini(s: dict) -> dict:
    """Converte o JSON Schema do MCP (anyOf com null) para o formato aceito pelo Gemini."""
    if not isinstance(s, dict):
        return s
    s = {k: v for k, v in s.items() if k not in ("title", "default", "additionalProperties")}
    if "anyOf" in s:
        tipos = [x for x in s.pop("anyOf") if x.get("type") != "null"]
        if tipos:
            s.update(_schema_gemini(tipos[0]))
            s["nullable"] = True
    if "properties" in s:
        s["properties"] = {k: _schema_gemini(v) for k, v in s["properties"].items()}
    return s


def _mensagem_segura(e: Exception, limite: int = 400) -> str:
    """Mensagem do erro sem a chave (mascara o valor e qualquer trecho parecido com chave do Google)."""
    msg = str(e).replace("\n", " ")
    chave = os.environ.get("GEMINI_API_KEY")
    if chave:
        msg = msg.replace(chave, "***")
    msg = re.sub(r"AIza[0-9A-Za-z_\-]{10,}", "***", msg)
    return msg[:limite]


class Agente:
    def __init__(self, env_mcp: dict | None = None, forcar_deterministico: bool = False):
        self.env_mcp = env_mcp or {}
        self.usar_gemini = bool(os.environ.get("GEMINI_API_KEY")) and not forcar_deterministico

    async def responder(self, pergunta: str) -> dict:
        registro = {"pergunta": pergunta, "inicio": dt.datetime.now().isoformat(timespec="seconds"), "chamadas": []}
        async with sessao_mcp(self.env_mcp) as s:
            if self.usar_gemini:
                try:
                    texto = await self._gemini(s, pergunta, registro)
                    registro["modo"] = "gemini"
                except Exception as e:  # falha do LLM: cai para o modo determinístico, com aviso
                    registro["aviso"] = (f"Gemini indisponível ({type(e).__name__}: {_mensagem_segura(e)}); "
                                         "resposta em modo determinístico.")
                    texto = await self._deterministico(s, pergunta, registro)
                    registro["modo"] = "deterministico"
            else:
                registro["aviso"] = "GEMINI_API_KEY não definida: modo determinístico (mesmas ferramentas, sem LLM)."
                texto = await self._deterministico(s, pergunta, registro)
                registro["modo"] = "deterministico"
        registro["resposta"] = texto
        registro["verificacao_numeros"] = verificar_numeros(texto, [c["resultado"] for c in registro["chamadas"]], pergunta)
        return registro

    async def _ferramenta(self, s, nome, args, registro) -> dict:
        res = await chamar(s, nome, args)
        registro["chamadas"].append({"ferramenta": nome, "argumentos": args, "resultado": res})
        return res

    async def _deterministico(self, s, pergunta: str, registro: dict) -> str:
        p = extrair_parametros(pergunta)
        registro["parametros_extraidos"] = p
        if "item" in p and "data_revisao" in p:
            r = await self._ferramenta(s, "calcular_reposicao", p, registro)
            trechos = []
            if not r.get("erro"):
                for q in ("nível de serviço por classe risco máximo de ruptura",
                          "quantidade a pedir lote mínimo múltiplo de embalagem",
                          "conduta quando o fornecedor atrasa escalonamento"):
                    b = await self._ferramenta(s, "buscar_manuais", {"pergunta": q}, registro)
                    if b.get("erro") == "API_INDISPONIVEL":
                        break
                    trechos += b.get("trechos", [])[:1]
            return redigir_deterministico(pergunta, r, trechos)
        if "item" in p or re.search(r"quanto (comprar|pedir|repor)", pergunta, re.I):
            return "Para calcular a reposição preciso do item (I01 a I40) e da data de revisão (AAAA-MM-DD)."
        b = await self._ferramenta(s, "buscar_manuais", {"pergunta": pergunta}, registro)
        if b.get("erro"):
            return redigir_deterministico(pergunta, b, [])
        return redigir_deterministico(pergunta, None, b.get("trechos", []))

    async def _gemini(self, s, pergunta: str, registro: dict) -> str:
        from google import genai
        from google.genai import types
        cliente = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        decl = [types.FunctionDeclaration(name=t.name, description=t.description,
                                          parameters=_schema_gemini(t.input_schema))
                for t in await ferramentas(s)]
        config = types.GenerateContentConfig(
            system_instruction=SKILL + f"\n\nHoje o usuário pergunta sobre dados de 01/05/2025 a 31/10/2026.",
            tools=[types.Tool(function_declarations=decl)], temperature=0.0,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True))
        historico = [types.Content(role="user", parts=[types.Part.from_text(text=pergunta)])]
        for _ in range(int(CFG["agente"]["max_passos"])):
            resp = cliente.models.generate_content(model=CFG["agente"]["modelo"], contents=historico, config=config)
            cand = resp.candidates[0].content
            historico.append(cand)
            chamadas = [p.function_call for p in cand.parts if getattr(p, "function_call", None)]
            if not chamadas:
                return resp.text or ""
            partes = []
            for fc in chamadas:
                res = await self._ferramenta(s, fc.name, dict(fc.args or {}), registro)
                partes.append(types.Part.from_function_response(name=fc.name, response={"resultado": res}))
            historico.append(types.Content(role="user", parts=partes))
        return "Não consegui concluir a resposta dentro do limite de passos; veja as chamadas registradas."


def main():
    pergunta = " ".join(sys.argv[1:]) or "Quanto comprar do I01 em 2026-06-15 se o fornecedor atrasar 7 dias?"
    r = asyncio.run(Agente().responder(pergunta))
    print(r["resposta"])
    print("\n[modo]", r["modo"], "| chamadas:", [c["ferramenta"] for c in r["chamadas"]],
          "| números verificados:", r["verificacao_numeros"])


if __name__ == "__main__":
    main()
