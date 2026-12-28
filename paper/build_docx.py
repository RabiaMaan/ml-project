"""Word version of the paper in the IEEE conference layout (A4, two columns, Times New Roman 10 pt).

The text is read from paper/main.tex so the two versions cannot drift apart; only the layout lives here.
Run from the repository root after paper/make_figures.py:
    python paper/build_docx.py   ->  docs/CS871_Final_Paper.docx
"""
import re
from pathlib import Path
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Mm, Emu

SRC, FIGS, OUT = Path("paper/main.tex"), Path("paper/figs"), Path("docs/CS871_Final_Paper.docx")
COLW = Mm(88.9)                                   # IEEE A4 column width; gutter 4.22 mm
PNG = {"fig_shares.pdf": "fig_shares_col.png", "fig_timeseries.pdf": "fig_timeseries_col.png",
       "fig_placebo.pdf": "fig_placebo.png", "fig_wind.pdf": "fig_wind.png", "fig_pi.pdf": "fig_pi.png"}
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
NBSP = "\u00a0"

tex = SRC.read_text(encoding="utf-8")
title = re.search(r"\\title\{(.*?)\}\n", tex, re.S).group(1)
body = tex[tex.index("\\maketitle") + len("\\maketitle"):tex.index("\\begin{thebibliography}")]
bib = re.findall(r"\\bibitem\{([^}]*)\}\s*(.*?)(?=\\bibitem|\\end\{thebibliography\})", tex, re.S)
CITE = {k: i + 1 for i, (k, _) in enumerate(bib)}

# numbers for \ref: tables (roman), figures and equations in order of appearance
LABEL, nt, nf = {}, 0, 0
for env, content in re.findall(r"\\begin\{(table|figure)\*?\}(.*?)\\end\{\1\*?\}", body, re.S):
    lab = re.search(r"\\label\{([^}]*)\}", content).group(1)
    if env == "table":
        LABEL[lab] = ROMAN[nt]; nt += 1
    else:
        nf += 1; LABEL[lab] = str(nf)
for i, lab in enumerate(re.findall(r"\\begin\{equation\}.*?\\label\{([^}]*)\}", body, re.S)):
    LABEL[lab] = str(i + 1)
ns = nb = 0                                       # section labels, IEEE style: "V" or "V-D"
for kind, lab in re.findall(r"\\(section|subsection)\{(?:[^{}]|\{[^{}]*\})*\}\s*(?:\\label\{([^}]*)\})?", body):
    if kind == "section":
        ns += 1; nb = 0
    else:
        nb += 1
    if lab:
        LABEL[lab] = ROMAN[ns - 1] + (f"-{chr(64 + nb)}" if kind == "subsection" else "")


# ---------------------------------------------------------------- inline LaTeX -> runs
def math_runs(s):
    """A small subset of TeX maths -> [(text, fmt)] with sub/superscripts and italic variables."""
    for a, b in ((r"\pm", "\u00b1"), (r"\log", "log"), (r"\circ", "\u00b0"), (r"\ge", "\u2265"), (r"\mu", "\u00b5"),
                 (r"\sum", "\u2211"), (r"\rightarrow", "\u2192"), (r"\exp", "exp"), (r"\,", " "), (r"\%", "%"), ("-", "\u2212")):
        s = s.replace(a, b)
    s = re.sub(r"\\(?:mathrm|text)\{([^{}]*)\}", lambda m: "\x01" + m.group(1) + "\x02", s)   # upright text
    out, i, upright = [], 0, False

    def emit(txt, **fmt):
        for part in re.findall(r"[A-Za-z]+|[^A-Za-z]+", txt):
            italic = part.isalpha() and len(part) == 1 and not upright
            out.append((part, {**fmt, "italic": italic}))

    while i < len(s):
        ch = s[i]
        if ch in "_^":
            if s[i + 1] == "{":
                j = s.index("}", i); grp = s[i + 2:j]; i = j + 1
            else:
                grp = s[i + 1]; i += 2
            up = "\x01" in grp
            grp = grp.replace("\x01", "").replace("\x02", "")
            old, upright = upright, upright or up
            emit(grp, **({"sub": True} if ch == "_" else {"sup": True})); upright = old
        elif ch == "\x01":
            upright = True; i += 1
        elif ch == "\x02":
            upright = False; i += 1
        elif ch in "{}":
            i += 1
        else:
            j = i
            while j < len(s) and s[j] not in "_^{}\x01\x02":
                j += 1
            emit(s[i:j]); i = j
    return out


def plain(s):
    for a, b in (("\\%", "%"), ("\\&", "&"), ("~", NBSP), ("``", "\u201c"), ("''", "\u201d"), ("---", "\u2014"),
                 ("--", "\u2013"), ('\\"u', "\u00fc"), ("\\ ", " ")):
        s = s.replace(a, b)
    return s


def refnum(m):
    return LABEL[m.group(1)]


TOKEN = re.compile(r"(\$[^$]*\$|\\(?:emph|textsc|url)\{(?:[^{}]|\{[^{}]*\})*\})")


def runs(s, **fmt):
    """Inline LaTeX -> [(text, fmt)]."""
    s = re.sub(r"\s*\n\s*", " ", s.strip())
    s = s.replace("\\PM{}", "PM$_{2.5}$").replace("\\ugm{}", "\u00b5g/m$^3$")
    s = s.replace("\\pass", "\\textsc{pass}").replace("\\fail", "\\textsc{fail}")
    s = re.sub(r"\\cite\{([^}]*)\}", lambda m: ", ".join(f"[{CITE[k.strip()]}]" for k in m.group(1).split(",")), s)
    s = re.sub(r"\\ref\{([^}]*)\}", refnum, s)
    out = []
    for tok in TOKEN.split(s):
        if not tok:
            continue
        if tok.startswith("$"):
            out += [(t, {**fmt, **f, "italic": f.get("italic") or fmt.get("italic", False)}) for t, f in math_runs(tok[1:-1])]
        elif tok.startswith("\\emph{"):
            out += runs(tok[6:-1], **{**fmt, "italic": not fmt.get("italic", False)})
        elif tok.startswith("\\textsc{"):
            out += runs(tok[8:-1].upper(), **fmt)
        elif tok.startswith("\\url{"):
            out.append((tok[5:-1], fmt))
        else:
            out.append((plain(tok), fmt))
    return out


# ---------------------------------------------------------------- document helpers
doc = Document()
st = doc.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(10)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
st.paragraph_format.space_after = Pt(0); st.paragraph_format.space_before = Pt(0)
st.paragraph_format.line_spacing = 1.0


def para(content="", size=10, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent=True, before=0, after=0, keep=False, **fmt):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.alignment, pf.space_before, pf.space_after = align, Pt(before), Pt(after)
    if indent:
        pf.first_line_indent = Mm(3.6)
    if keep:
        pf.keep_with_next = True
    add_runs(p, content if isinstance(content, list) else runs(content, **fmt), size)
    return p


def add_runs(p, items, size):
    for text, f in items:
        if not text:
            continue
        r = p.add_run(text); r.font.size = Pt(size)
        r.italic = bool(f.get("italic")) or None; r.bold = bool(f.get("bold")) or None
        if f.get("sub"):
            r.font.subscript = True
        if f.get("sup"):
            r.font.superscript = True
        if f.get("smallcaps"):
            r.font.small_caps = True


def set_cols(section, n):
    cols = section._sectPr.find(qn("w:cols"))
    if cols is None:
        cols = OxmlElement("w:cols"); section._sectPr.append(cols)
    cols.set(qn("w:num"), str(n)); cols.set(qn("w:space"), "239")           # 4.22 mm gutter


def borders(table, header_rows):
    """Horizontal rules only: top, under the header, bottom."""
    def edge(cell, **kw):
        tcPr = cell._tc.get_or_add_tcPr()
        b = tcPr.find(qn("w:tcBorders"))
        if b is None:
            b = OxmlElement("w:tcBorders"); tcPr.append(b)
        for side, sz in kw.items():
            e = OxmlElement(f"w:{side}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(sz))
            e.set(qn("w:space"), "0"); e.set(qn("w:color"), "000000"); b.append(e)
    last = len(table.rows) - 1
    for i, row in enumerate(table.rows):
        for cell in row.cells:
            kw = {}
            if i == 0:
                kw["top"] = 8
            if i == header_rows - 1:
                kw["bottom"] = 4
            if i == last:
                kw["bottom"] = 8
            if kw:
                edge(cell, **kw)


def cell_margins(table, left_right_twips=45):
    tblPr = table._tbl.tblPr
    m = OxmlElement("w:tblCellMar")
    for side in ("left", "right"):
        e = OxmlElement(f"w:{side}"); e.set(qn("w:w"), str(left_right_twips)); e.set(qn("w:type"), "dxa"); m.append(e)
    tblPr.append(m)


def add_table(content):
    caption = re.search(r"\\caption\{(.*?)\}\s*\\label", content, re.S).group(1)
    num = LABEL[re.search(r"\\label\{([^}]*)\}", content).group(1)]
    start = content.index("\\begin{tabular}") + len("\\begin{tabular}")
    depth, j = 0, start
    while True:                                     # skip the column specification (nested braces)
        depth += content[j] == "{"; depth -= content[j] == "}"; j += 1
        if depth == 0:
            break
    spec = content[start:j]
    rows_tex = content[j:content.index("\\end{tabular}")]
    header_rows = len([r for r in rows_tex.split("\\midrule")[0].split("\\\\") if "&" in r])
    rows_tex = re.sub(r"\\(?:toprule|midrule|bottomrule)|\\cmidrule(?:\([^)]*\))?\{[^}]*\}", "", rows_tex)
    rows = []
    for r in rows_tex.split("\\\\"):
        if not r.strip():
            continue
        cells = []
        for c in r.split("&"):
            m = re.match(r"\s*\\multicolumn\{(\d)\}\{[^{}]*\}\{(.*)\}\s*$", c, re.S)
            cells.append((m.group(2), int(m.group(1))) if m else (c.strip(), 1))
        rows.append(cells)
    ncol = sum(span for _, span in rows[-1])

    para([("TABLE " + num, {})], size=8, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, before=8, keep=True)
    para(runs(caption, smallcaps=True), size=8, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, after=3, keep=True)
    t = doc.add_table(rows=len(rows), cols=ncol); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    cell_margins(t)
    widths_cm = [float(x) for x in re.findall(r"p\{([\d.]+)cm\}", spec)]
    if len(widths_cm) < ncol:                       # l/c columns: share the width by longest cell text
        longest = [1] * ncol
        for cells in rows:
            k = 0
            for text, span in cells:
                if span == 1:
                    longest[k] = max(longest[k], len("".join(x for x, _ in runs(text))))
                k += span
        widths_cm = [8.6 * (n + 2) / (sum(longest) + 2 * ncol) for n in longest]
    scale = 8.6 / sum(widths_cm)
    for i, cells in enumerate(rows):
        k = 0
        for text, span in cells:
            cell = t.cell(i, k)
            if span > 1:
                cell = cell.merge(t.cell(i, k + span - 1))
            cell.width = Emu(int(sum(widths_cm[k:k + span]) * scale * 360000))
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if (k == 0 or "p{" in spec or (spec.count("l") > 1 and k == 1)) else WD_ALIGN_PARAGRAPH.CENTER
            add_runs(p, runs(text), 8)
            k += span
    borders(t, header_rows)
    para("", size=4, indent=False, after=4)


def add_figure(content):
    name = re.search(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]*)\}", content).group(1)
    caption = re.search(r"\\caption\{(.*?)\}\s*\\label", content, re.S).group(1)
    num = LABEL[re.search(r"\\label\{([^}]*)\}", content).group(1)]
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8); p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(FIGS / PNG[name]), width=Mm(87))
    para([(f"Fig.{NBSP}{num}.  ", {})] + runs(caption), size=8, indent=False, before=3, after=8)


def add_equation():
    """Eq. (1), set on one line: centred with the number at the right margin."""
    p = doc.add_paragraph(); pf = p.paragraph_format
    pf.space_before, pf.space_after = Pt(5), Pt(5)
    pf.tab_stops.add_tab_stop(COLW // 2, WD_TAB_ALIGNMENT.CENTER); pf.tab_stops.add_tab_stop(COLW, WD_TAB_ALIGNMENT.RIGHT)
    eq = r"S_{\mathrm{E1}} = 1 - \sum_t \exp f(w_t, c_t, 0) / \sum_t \exp f(w_t, c_t, x_t)"
    add_runs(p, [("\t", {})] + math_runs(eq) + [("\t(1)", {})], 10)


# ---------------------------------------------------------------- page setup and title block
s0 = doc.sections[0]
s0.page_width, s0.page_height = Mm(210), Mm(297)
s0.top_margin, s0.bottom_margin, s0.left_margin, s0.right_margin = Mm(19), Mm(25.4), Mm(14.32), Mm(14.32)
para(runs(title), size=24, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, after=12)
auth = re.search(r"\\IEEEauthorblockN\{(.*?)\}\s*\\IEEEauthorblockA\{(.*?)\}\}", tex, re.S)
para(runs(auth.group(1)), size=11, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, after=2)
for i, line in enumerate(auth.group(2).split("\\\\")):
    para(runs(line), size=10, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, italic=(i == 0))
para("", indent=False, after=10)
body_section = doc.add_section(WD_SECTION.CONTINUOUS)
set_cols(doc.sections[0], 1); set_cols(body_section, 2)

# ---------------------------------------------------------------- body
ENV = re.compile(r"(\\begin\{(abstract|IEEEkeywords|table|figure\*?|itemize|equation)\}.*?\\end\{\2\})", re.S)
parts = ENV.split(body)
nsec = nsub = 0
no_indent_next = False
i = 0
while i < len(parts):
    chunk = parts[i]
    if chunk.startswith("\\begin{"):
        env = parts[i + 1]; inner = chunk[chunk.index("}") + 1:chunk.rindex("\\end{")]
        if env == "abstract":
            para([("Abstract\u2014", {"bold": True, "italic": True})] + runs(inner, bold=True), size=9, after=6)
        elif env == "IEEEkeywords":
            para([("Index Terms\u2014", {"bold": True, "italic": True})] + runs(inner, bold=True, italic=True), size=9, after=4)
        elif env == "table":
            add_table(inner)
        elif env.startswith("figure"):
            add_figure(inner)
        elif env == "itemize":
            for item in inner.split("\\item")[1:]:
                p = para([("\u2022\t", {})] + runs(item), indent=False)
                p.paragraph_format.left_indent = Mm(6.5); p.paragraph_format.first_line_indent = Mm(-3.2)
                p.paragraph_format.tab_stops.add_tab_stop(Mm(6.5))
        elif env == "equation":
            add_equation(); no_indent_next = True
        i += 2                                      # skip the captured environment name
        continue
    for block in re.split(r"\n\s*\n", chunk):
        block = re.sub(r"\\label\{[^}]*\}", "", block).strip()
        while block:
            m = re.match(r"\\(section\*?|subsection)\{((?:[^{}]|\{[^{}]*\})*)\}\s*", block)
            if not m:
                break
            kind, head = m.group(1), m.group(2)
            if kind == "section":
                nsec += 1; nsub = 0
                para(runs(f"{ROMAN[nsec - 1]}.{NBSP}{NBSP}{head}", smallcaps=True), align=WD_ALIGN_PARAGRAPH.CENTER,
                     indent=False, before=9, after=4, keep=True)
            elif kind == "section*":
                para(runs(head, smallcaps=True), align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, before=9, after=4, keep=True)
            else:
                nsub += 1
                para(runs(f"{chr(64 + nsub)}.{NBSP}{NBSP}{head}", italic=True), align=WD_ALIGN_PARAGRAPH.LEFT,
                     indent=False, before=6, after=3, keep=True)
            block = block[m.end():]
        if block:
            para(block, indent=not no_indent_next); no_indent_next = False
    i += 1

# ---------------------------------------------------------------- references
para(runs("References", smallcaps=True), align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, before=9, after=4, keep=True)
for key, text in bib:
    p = para([(f"[{CITE[key]}]\t", {})] + runs(text), size=8, indent=False)
    p.paragraph_format.left_indent = Mm(6.5); p.paragraph_format.first_line_indent = Mm(-6.5)
    p.paragraph_format.tab_stops.add_tab_stop(Mm(6.5))

OUT.parent.mkdir(exist_ok=True)
doc.save(OUT)
text = "\n".join(p.text for p in doc.paragraphs) + "\n".join(c.text for t in doc.tables for r in t.rows for c in r.cells)
left = sorted(set(re.findall(r"\\[A-Za-z]+|[{}$]", text)))
print("wrote", OUT, "| paragraphs", len(doc.paragraphs), "| tables", len(doc.tables), "| figures", len(doc.inline_shapes),
      "| words", len(text.split()), "| leftover LaTeX:", left or "none")
