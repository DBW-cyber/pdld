import markdown, pathlib, re

base = pathlib.Path.home() / "workspace/pdld-site/reports"

md = (base / "ai-fukugyo-jigyo-keikaku-2026-12.ja.md").read_text(encoding="utf-8")
body = markdown.markdown(md, extensions=["tables", "fenced_code"])
body = body.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")

# --- 2026-12-28 user request: cover image first, TOC with anchor links, page-fit images ---
# assign ids to h2/h3 and collect TOC entries
toc_entries = []
_h2n = [0]
_h3n = [0]
def _head_repl(m):
    tag, inner = m.group(1), m.group(2)
    text = re.sub(r"<[^>]+>", "", inner).strip()
    if tag == "h2":
        _h2n[0] += 1
        _h3n[0] = 0
        hid = "sec%d" % _h2n[0]
    else:
        _h3n[0] += 1
        hid = "sec%d-%d" % (_h2n[0], _h3n[0])
    toc_entries.append((tag, hid, text))
    return '<%s id="%s">%s</%s>' % (tag, hid, inner, tag)
body = re.sub(r"<(h2|h3)>(.*?)</\1>", _head_repl, body, flags=re.S)
toc_html = ['<nav class="toc"><div class="toc-title">目次</div><ul>']
for tag, hid, text in toc_entries:
    cls = ' class="toc-sub"' if tag == "h3" else ""
    toc_html.append('<li%s><a href="#%s">%s</a></li>' % (cls, hid, text))
toc_html.append("</ul></nav>")
# move the cover image to the very front, TOC right after it
_cover = re.search(r'<img[^>]*assets-fukugyo/cover\.jpg[^>]*/?>', body)
cover_html = ""
if _cover:
    cover_html = '<p class="cover-wrap">%s</p>' % _cover.group(0)
    body = body.replace(_cover.group(0), "", 1)
body = cover_html + "\n".join(toc_html) + "\n" + body

tpl = (base / "chatgpt-dataforce-report-2026-12-01.html").read_text(encoding="utf-8")
title = "大阪発・AIデジタル副業 実践事業計画書 2026年12月版"
subtitle = "テーマ：Museを収益化するのではなく、Museを使って複数の収益源を構築する。"
meta = "日付：2026年12月27日　｜　日本語版（中日混在の原稿を全文翻訳・省略なし）"
tpl = re.sub(r"<title>.*?</title>", "<title>" + title + "</title>", tpl, flags=re.S)
tpl = re.sub(r"<h1>.*?</h1>", "<h1>" + title + "</h1>", tpl, flags=re.S)
tpl = re.sub(r'<div class="subtitle">.*?</div>', '<div class="subtitle">' + subtitle + "</div>", tpl, flags=re.S)
tpl = re.sub(r'<div class="meta">.*?</div>', '<div class="meta">' + meta + "</div>", tpl, flags=re.S)
tpl = re.sub(r'<div class="langline">.*?</div>', '<div class="langline">言語：日本語</div>', tpl, flags=re.S)
# footer attribution for this report
tpl = tpl.replace("※本レポートは作成者（ChatGPT）の見解であり、内容の正確性を保証するものではありません。",
                  "※本レポートは収録した調査報告の日本語訳であり、内容の正確性を保証するものではありません。")
# larger type for this page (user: myopia + presbyopia)
boost = """<style id="pdld-font-boost">
body{font-size:17.5px}
.content p,.content li{font-size:17.5px}
table{font-size:15.5px}
h1{font-size:34px}
h2{font-size:25px}
h3{font-size:20px}
.subtitle{font-size:18px}
.content img{max-width:100%;max-height:72vh;width:auto;height:auto;display:block;margin:14px auto;border-radius:10px}
.cover-wrap{margin:6px 0 4px}
.toc{background:var(--card,#f6f6f8);border:1px solid #e3e3e8;border-radius:12px;padding:14px 18px;margin:16px 0 22px}
.toc-title{font-weight:700;font-size:19px;margin-bottom:8px}
.toc ul{margin:0;padding-left:20px}
.toc li{margin:4px 0;font-size:16.5px}
.toc li.toc-sub{margin-left:18px;font-size:15.5px}
.toc a{text-decoration:none}
.toc a:hover{text-decoration:underline}
</style>
</head>"""
tpl = tpl.replace("</head>", boost, 1)

tstart = tpl.index('<div class="toprow">')
lend = tpl.index('</div>', tpl.index('langline', tstart))
tend = tpl.index('</div>', lend + len('</div>')) + len('</div>')
fstart = tpl.index("</div>\n<footer>")
html = tpl[:tend] + "\n\n" + body + "\n" + tpl[fstart:]
out = base / "ai-fukugyo-jigyo-keikaku-2026-12.html"
out.write_text(html, encoding="utf-8")
print("wrote", out.name, len(html), "| div open/close:", html.count("<div"), html.count("</div>"), "| tables:", html.count("<table>"))
