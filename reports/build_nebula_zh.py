import markdown, pathlib

src = pathlib.Path.home() / "workspace/pdld-site/reports/nebula-obrio-report-2026-11-29.md"
text = src.read_text(encoding="utf-8")
lines = text.split("\n")
assert lines[0].startswith("# ")
title = lines[0][2:].strip()
body_md = "\n".join(lines[1:])
body = markdown.markdown(body_md, extensions=["tables", "fenced_code"])

tpl = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
:root{
  --navy:#142b46; --blue:#265a86; --ink:#243346; --muted:#66758a;
  --line:#dce4ed; --paper:#ffffff; --bg:#edf2f7; --gold:#b48735;
  --green:#187450; --red:#ad3740;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:"Microsoft YaHei","PingFang SC",Arial,sans-serif;line-height:1.8;}
main{max-width:1120px;margin:28px auto;background:var(--paper)}
header{background:linear-gradient(125deg,#142b46,#285d87);color:white;padding:48px 46px;}
.eyebrow{font-size:12px;letter-spacing:3px;color:#c7d8e9}
h1{font-size:32px;line-height:1.35;margin:14px 0}
.subtitle{color:#d7e4ef;font-size:16px}
.meta{margin-top:22px;font-size:13px;color:#d7e4ef}
.content{padding:28px 46px 46px}
h2{font-size:23px;color:var(--navy);padding-bottom:9px;border-bottom:2px solid var(--line);margin-top:38px}
h3{font-size:18px;color:var(--blue);margin-top:23px}
p{margin:12px 0}
a{color:var(--blue);overflow-wrap:anywhere}
blockquote{padding:15px 20px;margin:18px 0;border-left:4px solid var(--blue);background:#f0f5fa}
blockquote p{margin:6px 0}
pre{padding:15px 18px;background:#162c43;color:#e9f1f8;font-family:Consolas,monospace;
  overflow-x:auto;border-radius:6px;line-height:1.6;font-size:13.5px}
code{font-family:Consolas,monospace}
table{width:100%;border-collapse:collapse;margin:16px 0;font-size:14px}
th{background:var(--navy);color:white;text-align:left;padding:11px 12px;vertical-align:top}
td{padding:11px 12px;border-bottom:1px solid var(--line);vertical-align:top}
tr:nth-child(even) td{background:#f7f9fc}
ul,ol{padding-left:23px}
li{margin:7px 0}
hr{border:none;border-top:1px solid var(--line);margin:30px 0}
footer{padding:22px 46px 34px;border-top:1px solid var(--line);font-size:13px;color:var(--muted)}
footer a{color:var(--blue)}
@media(max-width:640px){header{padding:34px 22px}.content{padding:20px 22px 34px}footer{padding:18px 22px 28px}h1{font-size:26px}}
</style>
<style id="pdld-dark-theme">
/* Dark theme (VS Code style) - user request 2026-12-02 */
:root{
  --navy:#e8ecf3; --blue:#4da3ff; --ink:#d4d4d4; --muted:#9da3ad;
  --line:#3c3c3c; --paper:#252526; --bg:#1e1e1e; --gold:#d7ba7d;
  --green:#89d185; --red:#f48771;
}
html,body{background:#1e1e1e !important;color:#d4d4d4 !important}
main,article,.content,.wrap,.container,.paper{background-color:#252526 !important}
header{background:linear-gradient(125deg,#252526,#2d2d30) !important;color:#ffffff !important}
h1,h2,h3,h4,h5,h6{color:#ffffff !important;border-color:#3c3c3c !important}
p,li,td,span,div{color:inherit}
a{color:#3794ff !important}
blockquote,.notice,.callout,.warning,.note,.alert{background:#2d2d30 !important;color:#d4d4d4 !important;border-color:#4da3ff !important}
table{border-color:#3c3c3c !important}
th{background:#333337 !important;color:#ffffff !important;border-color:#3c3c3c !important}
td{border-color:#3c3c3c !important;color:#d4d4d4 !important}
tr:nth-child(even) td{background:#2a2a2c !important}
tr:nth-child(odd) td{background:transparent !important}
code,pre{background:#111111 !important;color:#ce9178 !important;border-color:#3c3c3c !important}
hr{border-color:#3c3c3c !important}
img{border-color:#3c3c3c !important}
input,select,textarea{background:#3c3c3c !important;color:#ffffff !important;border-color:#555555 !important}
button{background:#0e639c !important;color:#ffffff !important;border-color:#0e639c !important}
.eyebrow,.subtitle,.meta,.small{color:#9da3ad !important}
footer{background:#252526 !important;color:#9da3ad !important}
</style>
</head>
<body>
<main>
<header>
  <div class="eyebrow">报告链接集｜收录报告</div>
  <h1>__TITLE__</h1>
  <div class="subtitle">乌克兰 OBRIO 占星产品 Nebula 的经营机制、可复制性与合规风险核查</div>
  <div class="meta">日期：2026年11月29日　｜　撰写：AI 研究报告（用户提供）　｜　中文原稿</div>
</header>
<div class="content">
__BODY__
</div>
<footer>
<p>※本报告为撰写方的独立研究，内容按原稿存档，不代表本站立场。涉及的收入与用户数字均为公开报道口径，未经审计。</p>
<p><a href="../reports.html">&larr; 返回报告链接集</a></p>
</footer>
</main>
</body>
</html>
"""
html = tpl.replace("__TITLE__", title).replace("__BODY__", body)
out = src.with_name("nebula-obrio-report-2026-11-29.zh.html")
out.write_text(html, encoding="utf-8")
print("wrote", out, len(html))
