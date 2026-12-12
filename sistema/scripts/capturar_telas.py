"""Capturas de tela reproduzíveis da tela de demonstração (saidas/telas/*.png).

Requer a API (porta 8000) e a tela (porta 8501) no ar:
    python -m uvicorn api.servidor:app --port 8000
    python -m streamlit run tela/app.py --server.headless true
    python scripts/capturar_telas.py
Usa o Google Chrome instalado (Playwright, channel="chrome").
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "saidas" / "telas"
SAIDA.mkdir(parents=True, exist_ok=True)
TELA = "http://localhost:8501"
ESPERA_MS = 240_000

CAPTURAS = [  # (arquivo, parâmetros da URL, aba a abrir ou None)
    ("tela_I12_decisao", "item=I12&data_revisao=2026-08-24&atraso_dias=7", None),
    ("tela_I12_sensibilidade", "item=I12&data_revisao=2026-08-24&atraso_dias=7&sens=1", "Sensibilidade"),
    ("tela_I07_decisao", "item=I07&data_revisao=2026-09-21&atraso_dias=7", None),
    ("tela_I33_posicao", "item=I33&data_revisao=2026-09-14&atraso_dias=7", "Posição"),
    ("tela_I01_previsoes", "item=I01&data_revisao=2026-06-15&atraso_dias=7", "Previsões"),
    ("tela_I01_agente", "item=I01&data_revisao=2026-06-15&atraso_dias=7"
                        "&pergunta=Quanto%20comprar%20do%20I01%20em%2015/06/2026%20se%20o%20fornecedor%20atrasar%207%20dias%3F",
     "agente"),
    ("tela_falha_data", "item=I01&data_revisao=2026-12-07", None),
    ("tela_falha_item", "item=I99&data_revisao=2026-06-15", None),
]
# Com a API parada (rodar separadamente):  python scripts/capturar_telas.py tela_falha_api
CAPTURAS.append(("tela_falha_api", "item=I12&data_revisao=2026-08-24", None))


def esperar(page):
    page.wait_for_selector("text=Calculando", state="detached", timeout=ESPERA_MS)
    page.wait_for_function("() => !document.querySelector('[data-testid=\"stStatusWidget\"]')", timeout=ESPERA_MS)
    page.wait_for_timeout(1500)


def main(filtro=None):
    with sync_playwright() as p:
        nav = p.chromium.launch(channel="chrome", headless=True)
        page = nav.new_page(viewport={"width": 1440, "height": 1700}, device_scale_factor=1.5, locale="pt-BR")
        for nome, q, aba in CAPTURAS:
            if filtro and filtro not in nome:
                continue
            if nome == "tela_falha_api" and filtro != "tela_falha_api":
                continue  # só com a API parada, chamada explícita
            page.goto(f"{TELA}/?{q}", wait_until="networkidle")
            page.wait_for_timeout(2000)
            esperar(page)
            if aba:
                page.get_by_role("tab", name=aba, exact=False).click()
                page.wait_for_timeout(1500)
                esperar(page)
                if aba in ("Sensibilidade", "agente"):
                    page.wait_for_timeout(3000)
                    esperar(page)
            page.screenshot(path=str(SAIDA / f"{nome}.png"), full_page=True)
            print("capturada:", nome)
        nav.close()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
