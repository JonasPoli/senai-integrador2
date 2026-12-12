"""Converte Capitulo_CAP04.md em .docx usando os estilos de atividade/Modelo_do_Capitulo.docx.

Uso:  python gerar_docx.py
"""
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

AQUI = Path(__file__).resolve().parent
MODELO = AQUI.parent / "atividade" / "Modelo_do_Capitulo.docx"
ENTRADA = AQUI / "Capitulo_CAP04.md"
SAIDA = AQUI / "Capitulo_CAP04.docx"

INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`)")


def runs(par, texto, tamanho=None, italico=False):
    for parte in INLINE.split(texto):
        if not parte:
            continue
        if parte.startswith("**") and parte.endswith("**"):
            r = par.add_run(parte[2:-2]); r.bold = True
        elif parte.startswith("`") and parte.endswith("`"):
            r = par.add_run(parte[1:-1]); r.font.name = "Consolas"
        elif parte.startswith("*") and parte.endswith("*") and len(parte) > 2:
            r = par.add_run(parte[1:-1]); r.italic = True
        else:
            r = par.add_run(parte)
        if tamanho:
            r.font.size = Pt(tamanho)
        if italico:
            r.italic = True


def limpar_corpo(doc):
    corpo = doc.element.body
    for el in list(corpo):
        if el.tag != qn("w:sectPr"):
            corpo.remove(el)


def tabela(doc, linhas):
    cel = [[c.strip() for c in l.strip().strip("|").split("|")] for l in linhas if not re.match(r"^\|\s*-", l)]
    n = max(len(r) for r in cel)
    t = doc.add_table(rows=len(cel), cols=n)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, r in enumerate(cel):
        for j in range(n):
            c = t.cell(i, j)
            c.paragraphs[0].text = ""
            runs(c.paragraphs[0], r[j] if j < len(r) else "", tamanho=8.5)
            if i == 0:
                for run in c.paragraphs[0].runs:
                    run.bold = True
                sh = c._tc.get_or_add_tcPr()
                from docx.oxml import OxmlElement
                shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:fill"), "DCE6F0")
                sh.append(shd)


def main():
    doc = Document(str(MODELO))
    limpar_corpo(doc)
    linhas = ENTRADA.read_text(encoding="utf-8").splitlines()
    i = 0
    titulo_feito = False
    while i < len(linhas):
        l = linhas[i]
        if not l.strip():
            i += 1; continue
        if l.startswith("```"):
            i += 1
            while i < len(linhas) and not linhas[i].startswith("```"):
                p = doc.add_paragraph(); r = p.add_run(linhas[i]); r.font.name = "Consolas"; r.font.size = Pt(8)
                p.paragraph_format.space_after = Pt(0); p.paragraph_format.left_indent = Cm(0.5)
                i += 1
            i += 1; continue
        if l.startswith("|"):
            bloco = []
            while i < len(linhas) and linhas[i].startswith("|"):
                bloco.append(linhas[i]); i += 1
            tabela(doc, bloco); continue
        if l.startswith("# ") and not titulo_feito:
            doc.add_paragraph(l[2:].strip(), style="Title"); titulo_feito = True
        elif l.startswith("## "):
            doc.add_paragraph(l[3:].strip(), style="Heading 1")
        elif l.startswith("### "):
            doc.add_paragraph(l[4:].strip(), style="Heading 2")
        elif l.startswith("!["):
            m = re.match(r"!\[(.*?)\]\((.*?)\)", l)
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.add_run().add_picture(str((AQUI / m.group(2)).resolve()), width=Cm(15.5))
            c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
            runs(c, m.group(1), tamanho=9)
            if c.runs:
                c.runs[0].bold = False
        elif l.startswith("$$"):
            texto = l[2:].strip()
            mnum = re.search(r"\s+(\(\d+\))\s*$", texto)
            num = mnum.group(1) if mnum else ""
            eq = texto[: mnum.start()] if mnum else texto
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(eq.strip()); r.font.name = "Cambria Math"; r.font.size = Pt(11)
            if num:
                r2 = p.add_run("      " + num); r2.font.size = Pt(11)
        elif l.startswith("> "):
            bloco = []
            while i < len(linhas) and linhas[i].startswith(">"):
                bloco.append(linhas[i][1:].strip()); i += 1
            for b in bloco:
                p = doc.add_paragraph(); p.paragraph_format.left_indent = Cm(1); p.paragraph_format.space_after = Pt(2)
                runs(p, b, tamanho=10)
            continue
        elif re.match(r"^- ", l):
            p = doc.add_paragraph(style="List Bullet"); runs(p, l[2:].strip())
        elif re.match(r"^\d+\. ", l):
            p = doc.add_paragraph(style="List Number"); runs(p, re.sub(r"^\d+\.\s", "", l).strip())
        elif l.startswith("Fonte:") or l.startswith("Nota:"):
            p = doc.add_paragraph(); runs(p, l.strip(), tamanho=9)
        elif re.match(r"^\*\*Tabela [\w]+:", l):
            p = doc.add_paragraph(); runs(p, l.strip(), tamanho=10)
            p.paragraph_format.keep_with_next = True; p.paragraph_format.space_after = Pt(3)
        else:
            p = doc.add_paragraph(); runs(p, l.strip())
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        i += 1
    for sec in doc.sections:  # rodapé/cabeçalho do modelo -> identificação do capítulo
        for parte in (sec.footer, sec.header, sec.first_page_footer, sec.first_page_header):
            for par in parte.paragraphs:
                for r in par.runs:
                    if "Modelo de capítulo" in r.text:
                        r.text = r.text.replace("Modelo de capítulo", "CAP04 · Quanto comprar e o que muda se o fornecedor atrasar")
    doc.core_properties.title = "Quanto comprar de cada peça e o que muda se o fornecedor atrasar?"
    doc.save(str(SAIDA))
    print("gerado:", SAIDA)


if __name__ == "__main__":
    main()
