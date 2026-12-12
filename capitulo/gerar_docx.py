"""Converte Capitulo_CAP04.md em .docx sobre o modelo do professor, usando SÓ ESTILOS.

Nenhuma formatação direta é aplicada ao texto: cada parágrafo e cada trecho
recebe um estilo nomeado. Para mudar a aparência de todo o capítulo, altere o
estilo no Word (Página Inicial > Estilos > Modificar). Estilos usados:

  Parágrafo: Title, Heading 1, Heading 2, List Bullet, List Number (do modelo) e
             Corpo do texto, Legenda de figura, Título de tabela, Fonte,
             Figura, Equação, Código, Citação, Texto de tabela, Cabeçalho de tabela
  Caractere: Strong, Emphasis (do Word) e Código no texto

Uso:  python gerar_docx.py
"""
import re
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

AQUI = Path(__file__).resolve().parent
MODELO = AQUI.parent / "atividade" / "Modelo_do_Capitulo.docx"
ENTRADA = AQUI / "Capitulo_CAP04.md"
SAIDA = AQUI / "Capitulo_CAP04.docx"

INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`)")


# ------------------------------------------------------------------ estilos
def estilo_par(doc, nome, base="Normal", tamanho=None, fonte=None, alinhamento=None, negrito=None,
               italico=None, recuo=None, antes=None, depois=None, junto_proximo=None):
    st = doc.styles
    s = st[nome] if nome in [x.name for x in st] else st.add_style(nome, WD_STYLE_TYPE.PARAGRAPH)
    s.base_style = st[base]
    s.quick_style = True
    if tamanho: s.font.size = Pt(tamanho)
    if fonte:
        s.font.name = fonte
        s.element.rPr.rFonts.set(qn("w:eastAsia"), fonte)
    if negrito is not None: s.font.bold = negrito
    if italico is not None: s.font.italic = italico
    pf = s.paragraph_format
    if alinhamento is not None: pf.alignment = alinhamento
    if recuo is not None: pf.left_indent = recuo
    if antes is not None: pf.space_before = antes
    if depois is not None: pf.space_after = depois
    if junto_proximo is not None: pf.keep_with_next = junto_proximo
    return s


def estilo_car(doc, nome, fonte=None, negrito=None, italico=None):
    st = doc.styles
    if nome in [x.name for x in st]:
        return st[nome]
    s = st.add_style(nome, WD_STYLE_TYPE.CHARACTER)
    s.quick_style = True
    if fonte:
        s.font.name = fonte
    if negrito is not None: s.font.bold = negrito
    if italico is not None: s.font.italic = italico
    return s


def criar_estilos(doc):
    J, C = WD_ALIGN_PARAGRAPH.JUSTIFY, WD_ALIGN_PARAGRAPH.CENTER
    estilo_par(doc, "Corpo do texto", alinhamento=J)
    estilo_par(doc, "Figura", alinhamento=C, antes=Pt(6), depois=Pt(2), junto_proximo=True)
    estilo_par(doc, "Legenda de figura", tamanho=9, alinhamento=C, depois=Pt(2))
    estilo_par(doc, "Título de tabela", tamanho=10, negrito=True, antes=Pt(8), depois=Pt(3), junto_proximo=True)
    estilo_par(doc, "Fonte", tamanho=9, depois=Pt(10))
    estilo_par(doc, "Equação", fonte="Cambria Math", alinhamento=C, antes=Pt(4), depois=Pt(4))
    estilo_par(doc, "Código", fonte="Consolas", tamanho=8, recuo=Cm(0.5), depois=Pt(0))
    estilo_par(doc, "Citação", tamanho=10, recuo=Cm(1), depois=Pt(2))
    estilo_par(doc, "Texto de tabela", tamanho=8.5, depois=Pt(0))
    estilo_par(doc, "Cabeçalho de tabela", base="Texto de tabela", negrito=True)
    estilo_car(doc, "Strong", negrito=True)
    estilo_car(doc, "Emphasis", italico=True)
    estilo_car(doc, "Código no texto", fonte="Consolas")


# ------------------------------------------------------------------ texto
def runs(par, texto):
    """Marcações inline viram estilos de caractere (nunca formatação direta)."""
    for parte in INLINE.split(texto):
        if not parte:
            continue
        if parte.startswith("**") and parte.endswith("**"):
            par.add_run(parte[2:-2], style="Strong")
        elif parte.startswith("`") and parte.endswith("`"):
            par.add_run(parte[1:-1], style="Código no texto")
        elif parte.startswith("*") and parte.endswith("*") and len(parte) > 2:
            par.add_run(parte[1:-1], style="Emphasis")
        else:
            par.add_run(parte)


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
            p = t.cell(i, j).paragraphs[0]
            p.style = "Cabeçalho de tabela" if i == 0 else "Texto de tabela"
            runs(p, r[j] if j < len(r) else "")
    # repete o cabeçalho em quebras de página
    from docx.oxml import OxmlElement
    trPr = t.rows[0]._tr.get_or_add_trPr()
    h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true"); trPr.append(h)


def main():
    doc = Document(str(MODELO))
    limpar_corpo(doc)
    criar_estilos(doc)
    linhas = ENTRADA.read_text(encoding="utf-8").splitlines()
    i, titulo_feito = 0, False
    while i < len(linhas):
        l = linhas[i]
        if not l.strip():
            i += 1; continue
        if l.startswith("```"):
            i += 1
            while i < len(linhas) and not linhas[i].startswith("```"):
                doc.add_paragraph(linhas[i], style="Código"); i += 1
            i += 1; continue
        if l.startswith("|"):
            bloco = []
            while i < len(linhas) and linhas[i].startswith("|"):
                bloco.append(linhas[i]); i += 1
            tabela(doc, bloco); continue
        if l.startswith("> "):
            while i < len(linhas) and linhas[i].startswith(">"):
                runs(doc.add_paragraph(style="Citação"), linhas[i][1:].strip()); i += 1
            continue
        if l.startswith("# ") and not titulo_feito:
            doc.add_paragraph(l[2:].strip(), style="Title"); titulo_feito = True
        elif l.startswith("## "):
            doc.add_paragraph(l[3:].strip(), style="Heading 1")
        elif l.startswith("### "):
            doc.add_paragraph(l[4:].strip(), style="Heading 2")
        elif l.startswith("!["):
            m = re.match(r"!\[(.*?)\]\((.*?)\)", l)
            doc.add_paragraph(style="Figura").add_run().add_picture(str((AQUI / m.group(2)).resolve()), width=Cm(15.5))
            runs(doc.add_paragraph(style="Legenda de figura"), m.group(1))
        elif l.startswith("$$"):
            doc.add_paragraph(re.sub(r"\s{2,}(\(\d+\))\s*$", r"\t\1", l[2:].strip()), style="Equação")
        elif l.startswith("- "):
            runs(doc.add_paragraph(style="List Bullet"), l[2:].strip())
        elif re.match(r"^\d+\. ", l):
            runs(doc.add_paragraph(style="List Number"), re.sub(r"^\d+\.\s", "", l).strip())
        elif l.startswith(("Fonte:", "Nota:")):
            runs(doc.add_paragraph(style="Fonte"), l.strip())
        elif re.match(r"^\*\*Tabela [\w]+:", l):
            runs(doc.add_paragraph(style="Título de tabela"), l.strip()[2:-2])
        else:
            runs(doc.add_paragraph(style="Corpo do texto"), l.strip())
        i += 1
    for sec in doc.sections:  # identificação do capítulo no rodapé do modelo
        for parte in (sec.footer, sec.header, sec.first_page_footer, sec.first_page_header):
            for par in parte.paragraphs:
                for r in par.runs:
                    if "Modelo de capítulo" in r.text:
                        r.text = r.text.replace("Modelo de capítulo", "CAP04 · Quanto comprar e o que muda se o fornecedor atrasar")
    doc.core_properties.title = "Quanto comprar de cada peça e o que muda se o fornecedor atrasar?"
    doc.core_properties.author = "Jonas Ernesto Poli; Wellington Fabio Cervini; Savana Danuza Zama"
    doc.save(str(SAIDA))
    print("gerado:", SAIDA)


if __name__ == "__main__":
    main()
