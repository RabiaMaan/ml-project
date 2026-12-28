"""PDF of the paper in the IEEE conference layout (A4, two columns, Times 10 pt), without a LaTeX installation.

paper/main.tex is converted to HTML with the same inline converter as build_docx.py and printed to PDF by a
headless Chrome or Edge. The layout follows the IEEE conference template (margins, column width, type sizes,
heading and caption styles) but it is not produced by IEEEtran.cls: tables and figures sit where they occur in
the text instead of floating to the top of a column. For the exact template, compile paper/main.tex with
pdflatex or on Overleaf.

Run from the repository root after paper/make_figures.py:
    python paper/build_pdf.py   ->  docs/CS871_Final_Paper.pdf (and paper/build/paper.html)
"""
import html, re, subprocess, sys
from pathlib import Path

# the parsing and inline-LaTeX half of build_docx.py, shared so that the Word and PDF versions cannot drift
_src = Path("paper/build_docx.py").read_text(encoding="utf-8")
G = {}
exec(_src[:_src.index("# ---------------------------------------------------------------- document helpers")], G)
tex, body, bib, CITE, LABEL, runs, math_runs, ROMAN, title = (G[k] for k in
    ("tex", "body", "bib", "CITE", "LABEL", "runs", "math_runs", "ROMAN", "title"))
FIGS, OUT, BUILD = Path("paper/figs"), Path("docs/CS871_Final_Paper.pdf"), Path("paper/build")
WIDE = {"fig_shares.pdf": "fig_shares.png", "fig_timeseries.pdf": "fig_timeseries.png"}      # figure*: both columns
NARROW = {"fig_placebo.pdf": "fig_placebo.png", "fig_wind.pdf": "fig_wind.png", "fig_pi.pdf": "fig_pi.png"}


def h(items):
    """[(text, fmt)] -> HTML."""
    out = []
    for text, f in items:
        if not text:
            continue
        s = html.escape(text, quote=False)
        if f.get("smallcaps"): s = f'<span class="sc">{s}</span>'
        if f.get("sub"): s = f"<sub>{s}</sub>"
        if f.get("sup"): s = f"<sup>{s}</sup>"
        if f.get("italic"): s = f"<i>{s}</i>"
        if f.get("bold"): s = f"<b>{s}</b>"
        out.append(s)
    return "".join(out)


def table_html(content):
    caption = re.search(r"\\caption\{(.*?)\}\s*\\label", content, re.S).group(1)
    num = LABEL[re.search(r"\\label\{([^}]*)\}", content).group(1)]
    start = content.index("\\begin{tabular}") + len("\\begin{tabular}")
    depth, j = 0, start
    while True:
        depth += content[j] == "{"; depth -= content[j] == "}"; j += 1
        if depth == 0:
            break
    spec = content[start:j]
    rows_tex = content[j:content.index("\\end{tabular}")]
    rows_tex = re.sub(r"\\(?:toprule|bottomrule)|\\cmidrule(?:\([^)]*\))?\{[^}]*\}", "", rows_tex)
    widths = [float(x) for x in re.findall(r"p\{([\d.]+)cm\}", spec)]
    rows, rule_next, seen_rule = [], False, False
    for r in rows_tex.split("\\\\"):
        if "\\midrule" in r:
            rule_next, seen_rule = True, True
            r = r.replace("\\midrule", "")
        if not r.strip():
            continue
        cells, k = [], 0
        for c in r.split("&"):
            m = re.match(r"\s*\\multicolumn\{(\d)\}\{[^{}]*\}\{(.*)\}\s*$", c, re.S)
            text, span = (m.group(2), int(m.group(1))) if m else (c.strip(), 1)
            left = k == 0 or bool(widths) or span > 2
            cells.append(f'<td colspan="{span}" class="{"l" if left else "c"}">{h(runs(text))}</td>')
            k += span
        rows.append(f'<tr class="{"rule" if rule_next else ""}{"" if seen_rule else " head"}">{"".join(cells)}</tr>')
        rule_next = False
    scale = 100 / max(8.6, sum(widths))                  # p{} widths as a share of the 88.9 mm column; other columns take the rest
    cols = "".join(f'<col style="width:{scale * w:.1f}%">' for w in widths)
    return (f'<div class="float"><div class="tabnum">TABLE {num}</div><div class="tabcap">{h(runs(caption, smallcaps=True))}</div>'
            f'<table class="{"fixed" if widths else ""}"><colgroup>{cols}</colgroup>{"".join(rows)}</table></div>')


def figure_html(content, wide):
    name = re.search(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]*)\}", content).group(1)
    caption = re.search(r"\\caption\{(.*?)\}\s*\\label", content, re.S).group(1)
    num = LABEL[re.search(r"\\label\{([^}]*)\}", content).group(1)]
    path = (FIGS / (WIDE if wide else NARROW)[name]).resolve()
    import pymupdf
    pix = pymupdf.Pixmap(str(path))                      # explicit size, so the column breaker knows the height before the image loads
    return (f'<div class="float{" wide" if wide else ""}"><img src="{path.as_uri()}" width="{pix.width}" height="{pix.height}">'
            f'<div class="figcap">Fig.&nbsp;{num}.&nbsp; {h(runs(caption))}</div></div>')


EQ = ('<div class="eq"><span><i>S</i><sub>E1</sub> = 1 &minus; <span class="frac"><span class="num">&sum;<sub><i>t</i></sub> exp <i>f</i>'
      '(<i>w<sub>t</sub></i>, <i>c<sub>t</sub></i>, 0)</span><span>&sum;<sub><i>t</i></sub> exp <i>f</i>(<i>w<sub>t</sub></i>, '
      '<i>c<sub>t</sub></i>, <i>x<sub>t</sub></i>)</span></span>,</span><span class="eqno">(1)</span></div>')

parts_out = []
ENV = re.compile(r"(\\begin\{(abstract|IEEEkeywords|table|figure\*?|itemize|equation)\}.*?\\end\{\2\})", re.S)
parts = ENV.split(body)
nsec = nsub = 0
no_indent = False
i = 0
while i < len(parts):
    chunk = parts[i]
    if chunk.startswith("\\begin{"):
        env = parts[i + 1]; inner = chunk[chunk.index("}") + 1:chunk.rindex("\\end{")]
        if env == "abstract":
            parts_out.append(f'<p class="abs"><b><i>Abstract</i>&mdash;{h(runs(inner))}</b></p>')
        elif env == "IEEEkeywords":
            parts_out.append(f'<p class="abs"><b><i>Index Terms&mdash;{h(runs(inner))}</i></b></p>')
        elif env == "table":
            parts_out.append(table_html(inner))
        elif env.startswith("figure"):
            parts_out.append(figure_html(inner, env.endswith("*")))
        elif env == "itemize":
            parts_out.append("<ul>" + "".join(f"<li>{h(runs(it))}</li>" for it in inner.split("\\item")[1:]) + "</ul>")
        elif env == "equation":
            parts_out.append(EQ); no_indent = True
        i += 2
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
                parts_out.append(f'<h2>{ROMAN[nsec - 1]}.&nbsp;&nbsp;{h(runs(head, smallcaps=True))}</h2>')
            elif kind == "section*":
                parts_out.append(f"<h2>{h(runs(head, smallcaps=True))}</h2>")
            else:
                nsub += 1
                parts_out.append(f"<h3>{chr(64 + nsub)}.&nbsp;&nbsp;{h(runs(head))}</h3>")
            block = block[m.end():]
        if block:
            parts_out.append(f'<p class="{"noindent" if no_indent else ""}">{h(runs(block))}</p>'); no_indent = False
    i += 1

refs = "".join(f'<div class="ref{" url" if "url{" in t else ""}"><span class="refno">[{CITE[k]}]</span>{h(runs(t))}</div>' for k, t in bib)
auth = re.search(r"\\IEEEauthorblockN\{(.*?)\}\s*\\IEEEauthorblockA\{(.*?)\}\}", tex, re.S)
aff = "".join(f'<div class="{"aff1" if n == 0 else "aff"}">{h(runs(line))}</div>' for n, line in enumerate(auth.group(2).split("\\\\")))

CSS = """
@page { size: A4; margin: 19mm 14.32mm 25.4mm 14.32mm; }
html { font-family: "Times New Roman", Times, serif; font-size: 10pt; line-height: 1.14; }
body { margin: 0; }
.title { font-size: 24pt; text-align: center; line-height: 1.1; margin: 0 8mm 5mm; }
.authors { font-size: 11pt; text-align: center; margin-bottom: 1mm; }
.aff1 { font-style: italic; text-align: center; } .aff { text-align: center; }
.cols + .cols { margin-top: 0; }
.cols { column-count: 2; column-gap: 4.22mm; margin-top: 6mm; text-align: justify; hyphens: auto; }
p { margin: 0; text-indent: 3.6mm; orphans: 2; widows: 2; }
p.noindent { text-indent: 0; }
p.abs { font-size: 9pt; margin-bottom: 2mm; }
h2 { font-size: 10pt; font-weight: normal; text-align: center; margin: 3.2mm 0 1.4mm; break-after: avoid; }
h3 { font-size: 10pt; font-weight: normal; font-style: italic; text-align: left; margin: 2.2mm 0 1mm; break-after: avoid; }
.sc { font-variant: small-caps; }
ul { margin: 0; padding-left: 5.5mm; } li { margin: 0; }
sub, sup { font-size: 70%; line-height: 0; }
.float { break-inside: avoid; margin: 2.6mm 0 3mm; text-align: center; text-indent: 0; }
.float.wide { column-span: all; margin: 3mm 0 3.5mm; }
.float img { width: 100%; height: auto; display: block; }
.tabnum { font-size: 8pt; } .tabcap { font-size: 8pt; margin: 0 3mm 1.2mm; hyphens: manual; }
.figcap { font-size: 8pt; text-align: justify; margin-top: 1.2mm; }
table { border-collapse: collapse; margin: 0 auto; font-size: 8pt; line-height: 1.15; border-top: 0.8pt solid #000; border-bottom: 0.8pt solid #000; hyphens: manual; }
table.fixed { table-layout: fixed; width: 100%; }
td { padding: 0.5pt 3pt; vertical-align: top; } td.l { text-align: left; } td.c { text-align: center; white-space: nowrap; }
tr.rule td { border-top: 0.4pt solid #000; }
.eq { display: flex; justify-content: space-between; align-items: center; margin: 2mm 0; text-indent: 0; }
.eq > span:first-child { flex: 1; text-align: center; }
.frac { display: inline-block; vertical-align: middle; text-align: center; }
.frac span { display: block; padding: 0 2pt; } .frac .num { border-bottom: 0.5pt solid #000; }
.ref { font-size: 8pt; padding-left: 6.5mm; text-indent: -6.5mm; text-align: justify; overflow-wrap: anywhere; }
.ref.url { text-align: left; }
.refno { display: inline-block; width: 6.5mm; text-indent: 0; }
"""
ACK = next((n for n, x in enumerate(parts_out) if x.startswith("<h2>") and "cknowledg" in x), len(parts_out))
TITLE_TXT = html.escape("".join(x for x, _ in runs(title)))
doc = (f'<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><title>{TITLE_TXT}</title>'
       f"<style>{CSS}</style></head><body>"
       f'<div class="title">{h(runs(title))}</div><div class="authors">{h(runs(auth.group(1)))}</div>{aff}'
       f'<div class="cols">{"".join(parts_out[:ACK])}</div><div class="cols">{"".join(parts_out[ACK:])}<h2 id="refs"><span class="sc">References</span></h2>{refs}</div></body></html>')
BUILD.mkdir(exist_ok=True)
page = BUILD / "paper.html"; page.write_text(doc, encoding="utf-8")

browsers = [r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser"]
exe = next((b for b in browsers if Path(b).exists()), None)
if exe is None:
    sys.exit(f"wrote {page}; no Chrome or Edge found to print it. Open it in a browser and print to PDF (A4, no headers).")
OUT.parent.mkdir(exist_ok=True)
subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={(BUILD / 'profile').resolve()}",
                f"--print-to-pdf={OUT.resolve()}", page.resolve().as_uri()], check=True, capture_output=True, timeout=180)

import pymupdf
pdf = pymupdf.open(OUT)
ref_page = next((n + 1 for n, pg in enumerate(pdf) if "REFERENCES" in pg.get_text().upper().replace(" ", "")
                 and "[1]" in pg.get_text()), None)
ref_y = None
if ref_page:
    pg = pdf[ref_page - 1]
    hits = [b for b in pg.get_text("blocks") if b[4].strip().upper().replace(" ", "") == "REFERENCES"]
    if hits:
        col = 1 if hits[0][0] < pg.rect.width / 2 else 2
        frac = (hits[0][1] - 54) / (pg.rect.height - 54 - 72)
        ref_y = (ref_page - 1) + ((col - 1) + frac) / 2
print(f"wrote {OUT} | pages {len(pdf)} | references start on page {ref_page}"
      + (f" | length before references: about {ref_y:.2f} pages" if ref_y is not None else ""))
