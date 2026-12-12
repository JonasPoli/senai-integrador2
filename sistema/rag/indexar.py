"""Divide os manuais em trechos por seção e página, com a origem de cada um."""
from __future__ import annotations

import re
from pathlib import Path

import pymupdf

_CAB = re.compile(r"^(Distribuidora Planalto S\.A\.|M0\d \| Edição|Página \d+$|CAP04)")
_SECAO = re.compile(r"^(\d{1,2}(?:\.\d{1,2})?)\.?\s+([A-ZÁÉÍÓÚÂÊÔÃÕÇ][^\n]{2,80})$")
_EDICAO = re.compile(r"(M0\d) \| Edição (didática [\d.]+)", re.I)
_TITULO = re.compile(r"^Título\s*$")


def extrair_trechos(caminho_pdf: str, tamanho_max: int = 1400) -> list[dict]:
    doc = pymupdf.open(caminho_pdf)
    codigo, edicao, titulo = Path(caminho_pdf).stem[:3], "Didática 2.0", Path(caminho_pdf).stem
    trechos: list[dict] = []
    secao_atual, nome_secao = "0", "Identificação"
    for num, pagina in enumerate(doc, start=1):
        texto = pagina.get_text()
        m = _EDICAO.search(texto)
        if m:
            codigo, edicao = m.group(1), m.group(2).capitalize()
        linhas = [l.strip() for l in texto.splitlines()]
        linhas = [l for l in linhas if l and not _CAB.match(l) and not re.fullmatch(r"[ .]+\d*", l)]
        if num == 1 and "Sumário" in linhas:  # descarta o sumário (só títulos e pontilhados)
            linhas = linhas[: linhas.index("Sumário")]
            for i, l in enumerate(linhas):
                if l == "Título" and i + 1 < len(linhas):
                    titulo = linhas[i + 1]
        buffer: list[str] = []

        def fechar():
            corpo = " ".join(buffer).strip()
            while corpo:
                parte, corpo = corpo[:tamanho_max], corpo[tamanho_max:]
                if len(parte) > 40:
                    trechos.append({"codigo": codigo, "titulo": titulo, "edicao": edicao, "secao": secao_atual,
                                    "nome_secao": nome_secao, "pagina": num, "texto": parte})
            buffer.clear()

        for l in linhas:
            ms = _SECAO.match(l)
            if ms and len(l) < 80 and not l.endswith("."):
                fechar()
                secao_atual, nome_secao = ms.group(1), ms.group(2)
                buffer.append(l)
            else:
                buffer.append(l)
        fechar()
    return trechos


def extrair_todos(pasta_manuais: str, tamanho_max: int) -> list[dict]:
    out = []
    for pdf in sorted(Path(pasta_manuais).glob("M0*.pdf")):
        out.extend(extrair_trechos(str(pdf), tamanho_max))
    for i, t in enumerate(out):
        t["id"] = i
    return out
