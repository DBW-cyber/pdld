import markdown, pathlib, re

base = pathlib.Path.home() / "workspace/pdld-site/reports"

md = (base / "muse-hand-report-2026-12.ja.md").read_text(encoding="utf-8")
body = markdown.markdown(md, extensions=["tables", "fenced_code"])
body = body.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
# 2026-12-28 user request: note-style cover image at the very front
body = '<p class="cover-wrap"><img alt="MacBookのそばに置かれたロボットハンド" src="assets-musehand/cover.jpg" /></p>\n' + body

tpl = (base / "chatgpt-dataforce-report-2026-12-01.html").read_text(encoding="utf-8")
title = "プログラミング経験ゼロが挑んだ「Muse Hand」開発記録"
subtitle = "AIに自分のMacを手伝わせる仕組みと、macOS 27の権限の壁——構成・コード・失敗の全記録"
meta = "日付：2026年12月28日　｜　個人プロジェクトの開発記録（助言募集中）"
tpl = re.sub(r"<title>.*?</title>", "<title>" + title + "</title>", tpl, flags=re.S)
tpl = re.sub(r"<h1>.*?</h1>", "<h1>" + title + "</h1>", tpl, flags=re.S)
tpl = re.sub(r'<div class="subtitle">.*?</div>', '<div class="subtitle">' + subtitle + "</div>", tpl, flags=re.S)
tpl = re.sub(r'<div class="meta">.*?</div>', '<div class="meta">' + meta + "</div>", tpl, flags=re.S)
tpl = re.sub(r'<div class="langline">.*?</div>', '<div class="langline">言語：日本語</div>', tpl, flags=re.S)
# footer attribution for this report
tpl = tpl.replace("※本レポートは作成者（ChatGPT）の見解であり、内容の正確性を保証するものではありません。",
                  "※本レポートは個人プロジェクト「Muse Hand」の開発記録であり、内容の正確性や動作を保証するものではありません。")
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
</style>
</head>"""
tpl = tpl.replace("</head>", boost, 1)

tstart = tpl.index('<div class="toprow">')
lend = tpl.index('</div>', tpl.index('langline', tstart))
tend = tpl.index('</div>', lend + len('</div>')) + len('</div>')
fstart = tpl.index("</div>\n<footer>")
html = tpl[:tend] + "\n\n" + body + "\n" + tpl[fstart:]
out = base / "muse-hand-report-2026-12.html"
out.write_text(html, encoding="utf-8")
print("wrote", out.name, len(html), "| div open/close:", html.count("<div"), html.count("</div>"), "| tables:", html.count("<table>"))
