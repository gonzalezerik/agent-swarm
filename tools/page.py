#!/usr/bin/env python3
"""Builds one self-contained HTML page from README.md, figures, templates and scripts.
Needs pandoc:  python3 tools/page.py out.html"""
import html, pathlib, re, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import figures

ROOT = pathlib.Path(__file__).resolve().parent.parent
md = (ROOT / "README.md").read_text()
body = subprocess.run(["pandoc", "-f", "gfm", "-t", "html5", "--no-highlight", "--wrap=none"], input=md, text=True, capture_output=True, check=True).stdout

def figure(m):
    svg = (ROOT / m[1]).read_text()
    svg = re.sub(r"<style>.*?</style>", "", svg, flags=re.S)
    return f'<figure class="scroll" tabindex="0" role="group" aria-label="Figure: {re.search("<title[^>]*>(.*?)</title>", svg)[1]}">{svg}</figure>'
body = re.sub(r'<p><img[^>]*?src="(figures/[^"]+)"[^>]*?/?></p>', figure, body)
body = re.sub(r'<figure>\s*<img[^>]*?src="(figures/[^"]+)"[^>]*?/?>.*?</figure>', figure, body, flags=re.S)
assert "<img" not in body

slug = lambda p: "file-" + re.sub(r"[^a-z]+", "-", p.lower()).strip("-")
files = sorted(ROOT.glob("templates/*")) + sorted(ROOT.glob("scripts/*"))
names = [str(p.relative_to(ROOT)) for p in files]
for n in names: body = body.replace(f'href="{n}"', f'href="#{slug(n)}"')

body = re.sub(r"<table>", '<div class="scroll" tabindex="0" role="region" aria-label="Table"><table>', body).replace("</table>", "</table></div>")
n = iter(range(1, 999))
body = re.sub('aria-label="Table"', lambda m: f'aria-label="Table {next(n)}"', body)
body = body.replace("<pre", '<pre tabindex="0"')
toc = re.search(r'<h2 id="contents">.*?</h2>\s*<ul>(.*?)</ul>', body, re.S)
links = re.findall(r"<a .*?</a>", toc[1], re.S) + ['<a href="#files">Templates and scripts</a>']
body = body.replace(toc[0], '<nav aria-label="Contents">' + "".join(links) + "</nav>")
extra = '<h2 id="files">Templates and scripts</h2><p>Open one to read or copy it.</p>' + "".join(
    f'<details id="{slug(s)}"><summary>{s}</summary><button type="button">Copy</button><pre tabindex="0"><code>{html.escape(p.read_text())}</code></pre></details>'
    for s, p in zip(names, files))
body = body.replace('<h2 id="license">', extra + '<h2 id="license">')
head, rest = body.split("<nav ", 1)
var = lambda: ";".join(f"--{k}:light-dark({figures.LIGHT[k]},{figures.DARK[k]})" for k in figures.LIGHT)

page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>How I run a swarm of coding agents</title>
<meta name="claude:search" content="A guide to running a group of coding agents: one coordinator, several workers, files as messages, self-prompting loops, hidden tests and cross-checks. Has diagrams, tables, and templates and scripts to copy.">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=Space+Grotesk:wght@500&display=swap">
<style>
:root{{color-scheme:light dark;{var()};--ice:light-dark(#dff1f7,#06222e);--deep:light-dark(#06222e,#dff1f7);--link:light-dark(#0b5cad,#7cbcff)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
html{{scroll-padding-top:72px}}
body{{margin:0;background:var(--bg);color:var(--ink);font:1.0625rem/1.6 Inter,system-ui,sans-serif;overflow-x:clip}}
h1,h2,h3{{font-family:"Space Grotesk",Inter,sans-serif;font-weight:500;line-height:1.1;text-wrap:balance}}
h1{{font-size:clamp(2.1rem,5vw,3.25rem);margin:0 0 20px}}h2{{font-size:2rem;margin:72px 0 16px}}h3{{font-size:1.35rem;margin:40px 0 12px}}
header{{background:var(--ice);color:var(--deep);padding:48px 0 40px}}
header>*,main>*{{width:min(1080px,100% - 32px);margin-inline:auto}}
header p,main>p,main>ul,main>ol,main>blockquote{{max-width:min(1080px,100% - 32px)}}
header>p>span,main>p,main li{{text-wrap:pretty}}
main>p,main>ul,main>ol{{padding-inline-end:max(0px,calc(100% - 72ch))}}header>p,header>ol{{padding-inline-end:max(0px,calc(100% - 72ch))}}
a{{color:var(--link)}}header a{{color:inherit}}
figure{{margin:28px auto;border:1px solid var(--line);border-radius:10px;background:var(--bg)}}
figure svg{{display:block;width:100%;min-width:760px;height:auto}}
pre,.scroll{{overflow-x:auto}}
nav{{display:flex;flex-wrap:wrap;gap:4px 22px;padding:20px 0;border-bottom:1px solid var(--line)}}nav a{{padding:6px 0;min-height:32px}}
table{{border-collapse:collapse;width:100%;font-size:.95rem;line-height:1.45}}.scroll:has(table){{margin-block:20px}}
th,td{{text-align:start;vertical-align:top;padding:10px 16px 10px 0;border-bottom:1px solid color-mix(in srgb,var(--line) 45%,transparent)}}
th{{border-bottom:2px solid var(--ink)}}td{{min-width:8em}}
code{{font:.92em ui-monospace,Menlo,Consolas,monospace;overflow-wrap:anywhere;background:var(--box);border-radius:4px;padding:1px 4px}}
pre{{background:var(--box);border-radius:8px;padding:16px;font-size:.9rem;line-height:1.5}}pre code{{background:none;padding:0;overflow-wrap:normal}}
li>pre{{max-width:100%}}
blockquote{{margin-block:20px;padding:16px 22px;background:var(--ice);color:var(--deep);border-radius:8px}}blockquote>:first-child{{margin-top:0}}blockquote>:last-child{{margin-bottom:0}}
details{{border-bottom:1px solid var(--line);padding:4px 0}}summary{{cursor:pointer;padding:10px 0;font-weight:600;min-height:44px}}
details button{{font:inherit;min-height:44px;padding:8px 18px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);cursor:pointer}}
:focus-visible{{outline:3px solid var(--link);outline-offset:2px}}
footer{{height:64px}}
@media(max-width:600px){{table{{min-width:560px}}h2{{margin-top:56px}}}}
{figures.RULES}
</style></head><body><header>{head}</header><main><nav {rest}</main><footer></footer>
<script>{{
const open=()=>{{const d=document.getElementById(location.hash.slice(1));if(d?.tagName==='DETAILS'){{d.open=true;d.scrollIntoView()}}}};
addEventListener('hashchange',open);open();
document.querySelectorAll('a[href^="#file-"]').forEach(a=>a.addEventListener('click',()=>{{const d=document.querySelector(a.hash);if(d)d.open=true}}));
document.querySelectorAll('details button').forEach(b=>b.addEventListener('click',async()=>{{
try{{await navigator.clipboard.writeText(b.nextElementSibling.textContent);b.textContent='Copied'}}catch{{b.textContent='Copy failed, select the text'}}}}));
}}</script></body></html>"""
pathlib.Path(sys.argv[1]).write_text(page)
