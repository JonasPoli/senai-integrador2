"""Verifica a integração com o Gemini antes de gerar as evidências.

Uso (com a API no ar e GEMINI_API_KEY definida):
    python scripts/verificar_gemini.py

Etapas:
  1. a chave está definida? (o valor NUNCA é exibido)
  2. os modelos de config/parametros.toml existem na conta?
  3. calibração do limite "sem fonte" do RAG com embeddings do Gemini
  4. o agente responde em modo Gemini, com todos os números rastreáveis?
O resultado fica em saidas/verificacao_gemini.json (sem a chave).
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
with open(RAIZ / "config" / "parametros.toml", "rb") as f:
    CFG = tomllib.load(f)

API = os.environ.get("REPOSICAO_API_URL", "http://127.0.0.1:8000")
DENTRO = ["quando um pedido é considerado cancelado?", "qual o nível de serviço da classe B?",
          "como tratar devoluções nas vendas?", "o que fazer quando o fornecedor atrasa?",
          "qual o custo de emitir um pedido?", "como converter caixas em unidades?"]
FORA = ["qual a previsão do tempo para amanhã?", "quem ganhou a copa do mundo?",
        "receita de bolo de cenoura", "qual o salário do gerente?"]


def etapa(n, texto):
    print(f"\n[{n}] {texto}")


def main() -> int:
    rel = {}
    etapa(1, "Chave GEMINI_API_KEY")
    if not os.environ.get("GEMINI_API_KEY"):
        print("   NÃO definida. Veja docs/COMO_EXECUTAR.md, passo 2.")
        return 1
    print("   definida (o valor não é exibido)")

    etapa(2, "Modelos configurados")
    from google import genai
    cliente = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    try:
        nomes = {m.name.removeprefix("models/") for m in cliente.models.list()}
    except Exception as e:
        print(f"   Falha ao listar modelos ({type(e).__name__}): verifique se a chave é válida.")
        return 1
    ok = True
    for chave in ("modelo", "modelo_embedding"):
        nome = CFG["agente"][chave]
        existe = nome in nomes
        ok &= existe
        print(f"   {chave} = {nome}: {'disponível' if existe else 'NÃO encontrado'}")
        if not existe:
            sugest = sorted(n for n in nomes if ("embedding" in n) == (chave == "modelo_embedding") and "gemini" in n)[:8]
            print(f"      troque em config/parametros.toml por um destes: {', '.join(sugest)}")
    # estar na lista não garante acesso: faz uma chamada real e curta a cada modelo
    from agente.agente import _mensagem_segura
    try:
        cliente.models.generate_content(model=CFG["agente"]["modelo"], contents="Responda apenas: ok")
        print(f"   chamada de teste ao {CFG['agente']['modelo']}: OK")
    except Exception as e:
        print(f"   chamada de teste ao {CFG['agente']['modelo']} FALHOU: {_mensagem_segura(e)}")
        print("      troque [agente] modelo em config/parametros.toml pelo modelo indicado na mensagem")
        return 1
    try:
        cliente.models.embed_content(model=CFG["agente"]["modelo_embedding"], contents="teste")
        print(f"   chamada de teste ao {CFG['agente']['modelo_embedding']}: OK")
    except Exception as e:
        print(f"   chamada de teste ao {CFG['agente']['modelo_embedding']} FALHOU: {_mensagem_segura(e)}")
        return 1
    rel["modelos"] = {k: CFG["agente"][k] for k in ("modelo", "modelo_embedding")}
    if not ok:
        return 1

    etapa(3, "Calibração do RAG com embeddings do Gemini")
    from rag.busca import BuscadorManuais
    from reposicao.config import carregar_config
    b = BuscadorManuais(carregar_config())
    if b.emb.nome != "gemini":
        print("   O provedor de embeddings não é o Gemini; confira a chave e o modelo.")
        return 1
    dentro = {q: b.buscar(q)["melhor_similaridade"] for q in DENTRO}
    fora = {q: b.buscar(q)["melhor_similaridade"] for q in FORA}
    for q, v in {**dentro, **fora}.items():
        print(f"   {v:.3f}  {'(manual)' if q in dentro else '(fora)  '}  {q}")
    sugerido = round((min(dentro.values()) + max(fora.values())) / 2, 3)
    atual = CFG["rag"]["limite_similaridade_gemini"]
    separa = min(dentro.values()) > max(fora.values())
    print(f"   limite atual = {atual}; sugerido = {sugerido} "
          f"({'separa bem' if separa else 'ATENÇÃO: perguntas dentro e fora se misturam'})")
    if separa and not (max(fora.values()) < atual < min(dentro.values())):
        print(f"   -> ajuste [rag] limite_similaridade_gemini = {sugerido} em config/parametros.toml e reinicie a API")
    rel["rag"] = {"dentro": dentro, "fora": fora, "limite_atual": atual, "limite_sugerido": sugerido}

    etapa(4, "Agente em modo Gemini (precisa da API no ar)")
    import httpx
    try:
        httpx.get(f"{API}/saude", timeout=5).raise_for_status()
    except httpx.HTTPError:
        print(f"   A API não está no ar em {API}: rode  python -m uvicorn api.servidor:app --port 8000")
        return 1
    from agente.agente import Agente
    rel["agente"] = []
    for q in ("Quanto comprar do I12 em 24/08/2026 se o fornecedor atrasar 7 dias?",
              "Quando um pedido é considerado cancelado?", "Qual a previsão do tempo para amanhã?"):
        r = asyncio.run(Agente(env_mcp={"REPOSICAO_API_URL": API}).responder(q))
        vn = r["verificacao_numeros"]
        print(f"   modo={r['modo']}  ferramentas={[c['ferramenta'] for c in r['chamadas']]}  "
              f"números={vn['numeros_na_resposta']} não rastreados={vn['nao_rastreados']}")
        if r.get("aviso"):
            print(f"      motivo: {r['aviso']}")
        rel["agente"].append({"pergunta": q, "modo": r["modo"], "resposta": r["resposta"],
                              "ferramentas": [c["ferramenta"] for c in r["chamadas"]], "verificacao_numeros": vn,
                              "aviso": r.get("aviso")})
    (RAIZ / "saidas" / "verificacao_gemini.json").write_text(json.dumps(rel, ensure_ascii=False, indent=1), encoding="utf-8")
    tudo_ok = all(a["modo"] == "gemini" and a["verificacao_numeros"]["ok"] for a in rel["agente"])
    print(f"\nResultado: {'OK' if tudo_ok else 'REVISAR'} — detalhes em saidas/verificacao_gemini.json")
    return 0 if tudo_ok else 2


if __name__ == "__main__":
    sys.exit(main())
