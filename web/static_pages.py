"""Статические страницы для поиска и ИИ / Static pages for search engines and AI.

Каталог рисуется скриптом в браузере, а поисковые роботы ИИ скрипты не запускают.
Поэтому для каждого инструмента собирается обычная HTML-страница, плюс список всех
инструментов, карта сайта (sitemap.xml) и краткие путеводители для ИИ (llms.txt, llms-full.txt).

The catalog is drawn by a script in the browser, and AI crawlers do not run scripts.
So every tool also gets a plain HTML page, plus a list of all tools, a sitemap and
short guides for AI agents (llms.txt, llms-full.txt)."""
import hashlib
import html
import json
import os
import re

E = html.escape


def site_base(cat):
    owner, name = cat["repo"].split("/")
    return f"https://{owner}.github.io/{name}/"


def head_extra(cat, page, title, description, path, jsonld=None):
    """Метаданные для поисковиков и соцсетей / metadata for search engines and link previews."""
    base = site_base(cat)
    site = cat.get("site") or {}
    out = [
        f'<link rel="canonical" href="{E(base + path)}">',
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="Авиатека / Aviateka">',
        f'<meta property="og:title" content="{E(title)}">',
        f'<meta property="og:description" content="{E(description)}">',
        f'<meta property="og:url" content="{E(base + path)}">',
        '<meta property="og:locale" content="ru_RU">',
        '<meta property="og:locale:alternate" content="en_US">',
        '<meta name="twitter:card" content="summary">',
    ]
    if page != "index":
        out.insert(0, f'<meta name="description" content="{E(description)}">')
    if site.get("google_site_verification"):
        out.append(f'<meta name="google-site-verification" content="{E(site["google_site_verification"])}">')
    if site.get("bing_site_verification"):
        out.append(f'<meta name="msvalidate.01" content="{E(site["bing_site_verification"])}">')
    if site.get("goatcounter"):
        out.append(f'<script data-goatcounter="https://{E(site["goatcounter"])}.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>')
    if jsonld:
        out.append('<script type="application/ld+json">' + json.dumps(jsonld, ensure_ascii=False).replace("</", "<\\/") + "</script>")
    return "\n".join(out) + "\n"


def dataset_jsonld(cat):
    base = site_base(cat)
    return {
        "@context": "https://schema.org",
        "@type": "Dataset",
        "name": "Авиатека / Aviateka: каталог открытых инструментов проектирования летательных аппаратов",
        "alternateName": "Aviateka: catalog of open aircraft design tools",
        "description": (cat["tagline"]["ru"] + ". " + cat["tagline"]["en"] + ". "
                        "Карточки программ с уровнем точности, этапом проекта, статусом и источниками; "
                        "рабочие цепочки, пробелы, эталонные цифры и таблица сверки расчётов с опытом. "
                        "Tool cards with fidelity level, design stage, status and sources; workflows, gaps, "
                        "reference numbers and a validation matrix comparing codes with measurements."),
        "url": base,
        "sameAs": f"https://github.com/{cat['repo']}",
        "version": cat["version"],
        "dateModified": cat["as_of"],
        "inLanguage": ["ru", "en"],
        "isAccessibleForFree": True,
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "keywords": ["aircraft design", "conceptual design", "open source", "vortex lattice", "WIG craft",
                     "ekranoplan", "hydrofoil", "MCP", "проектирование самолётов", "экраноплан",
                     "подводные крылья", "открытые программы"],
        "creator": {"@type": "Organization", "name": "Aviateka contributors", "url": f"https://github.com/{cat['repo']}"},
        "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": base + "data.json"}],
    }


CSS = """:root{color-scheme:light dark;--bg:light-dark(#fbfbf2,#0d1c24);--ink:light-dark(#13242e,#e6eee8);--sea:light-dark(#bfe3ee,#123341);--line:light-dark(#c9d3cf,#2a4351);--muted:light-dark(#4a5d66,#a9bcc2);--route:light-dark(#d6127e,#ff5fb0)}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 Overpass,system-ui,sans-serif}
a{color:inherit;text-underline-offset:3px}a:hover{color:var(--route)}
header,main,footer{max-width:860px;margin:0 auto;padding:16px max(4vw,16px)}
header{display:flex;gap:16px;flex-wrap:wrap;align-items:baseline;border-bottom:1px solid var(--line)}
header .brand{font-weight:800;font-size:20px;text-decoration:none;margin-right:auto}
h1{font-size:clamp(28px,4vw,40px);line-height:1.1;margin:24px 0 8px;letter-spacing:-.02em}
h2{font-size:22px;margin:32px 0 8px}h3{font-size:18px;margin:24px 0 6px}
.lead{font-size:19px;margin:0 0 16px}.muted{color:var(--muted)}
dl{display:grid;grid-template-columns:minmax(120px,190px) 1fr;gap:6px 16px;margin:12px 0}dt{color:var(--muted)}dd{margin:0}
table{border-collapse:collapse;width:100%;margin:8px 0;font-size:15px}td,th{border-top:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
ul{padding-left:20px}li{margin:4px 0}main{overflow-wrap:anywhere}table{table-layout:fixed}td:last-child{width:2.5em}
section+section{border-top:2px solid var(--line);margin-top:32px}
footer{border-top:1px solid var(--line);font-size:15px;color:var(--muted)}
pre{background:var(--sea);padding:10px 12px;border-radius:6px;white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px}
@media(max-width:560px){dl{grid-template-columns:1fr}dt{margin-top:8px}}"""


def page(cat, path, title, description, body, depth, jsonld=None):
    up = "../" * depth
    extra = head_extra(cat, "static", title, description, path, jsonld)
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Overpass:wght@400;600;800&display=swap" rel="stylesheet">
{extra}<style>{CSS}</style>
</head>
<body>
<header><a class="brand" href="{up}index.html">Авиатека</a><a href="{up}catalog.html">Каталог / Catalog</a><a href="{up}tools/index.html">Все инструменты / All tools</a><a href="{up}mcp-servers.html">Серверы MCP / MCP servers</a><a href="{up}tasks.html">Задачи-эталоны / Benchmarks</a><a href="{up}q/index.html">Вопросы / Questions</a></header>
<main>
{body}
</main>
<footer><p>Авиатека {E(cat['version'])} · данные / data CC BY 4.0 · код / code MIT · <a href="https://github.com/{E(cat['repo'])}">GitHub</a> · <a href="{up}llms.txt">llms.txt</a> · <a href="{up}data.json">data.json</a></p></footer>
</body>
</html>
"""


BADGE = ('<svg xmlns="http://www.w3.org/2000/svg" width="118" height="20" role="img" aria-label="Aviateka: listed">'
         '<title>Aviateka: listed</title><linearGradient id="s" x2="0" y2="100%"><stop offset="0" stop-color="#bbb" stop-opacity=".1"/>'
         '<stop offset="1" stop-opacity=".1"/></linearGradient><clipPath id="r"><rect width="118" height="20" rx="3" fill="#fff"/></clipPath>'
         '<g clip-path="url(#r)"><rect width="63" height="20" fill="#555"/><rect x="63" width="55" height="20" fill="#1f6feb"/>'
         '<rect width="118" height="20" fill="url(#s)"/></g><g fill="#fff" text-anchor="middle" '
         'font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="11"><text x="31.5" y="14">Aviateka</text>'
         '<text x="89.5" y="14">listed</text></g></svg>')


def write_api(cat, dist, by_tool_wf, by_tool_val):
    """api/index.json (оглавление), api/tools/<id>.json, api/workflows.json, api/gaps.json, api/validation.json.
    Агент без MCP берёт оглавление и одну-две карточки вместо всего data.json."""
    base = site_base(cat)
    api = os.path.join(dist, "api")
    os.makedirs(os.path.join(api, "tools"), exist_ok=True)
    dump = lambda name, obj: json.dump(obj, open(os.path.join(api, name), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    keys = ("id", "name", "status", "disciplines", "aircraft")
    index = {"name": "Aviateka", "version": cat["version"], "as_of": cat["as_of"],
             "license": {"data": "CC-BY-4.0", "code": "MIT"},
             "card_url": base + "api/tools/{id}.json", "page_url": base + "tools/{id}.html",
             "statuses": {k: v["en"] for k, v in cat["statuses"].items()},
             "mcp_url": base + "api/mcp.json",
             "tools": [{k: t.get(k) for k in keys} | {"summary": t["summary"]["en"], "has_mcp": bool(t.get("mcp"))} for t in sorted(cat["tools"], key=lambda t: t["id"])]}
    dump("index.json", index)
    open(os.path.join(dist, "badge.svg"), "w", encoding="utf-8").write(BADGE)
    for t in cat["tools"]:
        card = dict(t, workflows=[w["id"] for w in by_tool_wf.get(t["id"], [])],
                    validation=by_tool_val.get(t["id"], []), page=base + f"tools/{t['id']}.html",
                    edit=f"https://github.com/{cat['repo']}/edit/main/data/tools/{t['id']}.yaml")
        dump(f"tools/{t['id']}.json", card)
    dump("workflows.json", cat["workflows"])
    dump("gaps.json", cat["gaps"])
    dump("validation.json", cat.get("validation", []))
    dump("mcp.json", cat.get("mcp_servers", []))
    dump("tasks.json", cat.get("tasks", []))
    # лёгкий каталог для телефона / the light phone catalog (lite.html)
    pick = lambda arr: [{"id": x["id"], "ru": x["name"]["ru"], "en": x["name"]["en"]} for x in arr]
    dump("lite.json", {"version": cat["version"], "as_of": cat["as_of"],
                       "aircraft": pick(cat["aircraft"]), "stages": pick(cat["stages"]),
                       "statuses": [{"id": k, "ru": v["ru"], "en": v["en"]} for k, v in cat["statuses"].items()],
                       "tools": [{"id": t["id"], "name": t["name"], "st": t["status"], "lc": t.get("last_commit"),
                                  "d": t["disciplines"], "a": t["aircraft"], "s": t["stages"], "f": t["fidelity"],
                                  "m": 1 if t.get("mcp") else 0, "sr": t["summary"]["ru"], "se": t["summary"]["en"]}
                                 for t in sorted(cat["tools"], key=lambda t: t["name"].lower())]})


def mcp_block(m, lang, L, st):
    state = st.get(m["status"], {}).get(lang, m["status"])
    rows = [(L["mneeds"], E(m["needs"][lang]))]
    if m.get("install"):
        rows.append((L["minst"], f"<code>{E(m['install'])}</code>"))
    rows.append(("", E(f"{m['tools']} {L['mtools']} · {state}, {L['mupd']} {m['updated']} · {m['license']} · {m['author']} · {L['mchk'][m['checked']]} ({m['checked_on']})")))
    note = f"<p>{E(m['note'][lang])}</p>" if m.get("note") else ""
    dl = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows)
    return f'<p><a href="{E(m["url"])}"><b>{E(m["name"])}</b></a></p>{note}<dl>{dl}</dl>'


def write_question_pages(cat, dist):
    """Страницы-ответы: заголовок — вопрос, под ним короткий ответ и всё, на что он опирается.
    Answer pages: the heading is the question, then a short answer and everything it rests on."""
    base = site_base(cat)
    tools = {t["id"]: t for t in cat["tools"]}
    wfs = {w["id"]: w for w in cat["workflows"]}
    val = {v["id"]: v for v in cat.get("validation", [])}
    gaps = {g["id"]: g for g in cat["gaps"]}
    tasks = {t["id"]: t for t in cat.get("tasks", [])}
    st = cat["statuses"]
    os.makedirs(os.path.join(dist, "q"), exist_ok=True)
    paths = []
    for q in cat.get("questions", []):
        secs = []
        for lang, L in (("ru", {"tools": "Программы", "wf": "Цепочка", "check": "Проверка результата", "val": "Сверка с опытом",
                                "task": "Задача-эталон", "gaps": "Чего пока нет", "links": "Ещё", "all": "Все вопросы"}),
                        ("en", {"tools": "Tools", "wf": "Workflow", "check": "Acceptance check", "val": "Validation against tests",
                                "task": "Benchmark task", "gaps": "What does not exist yet", "links": "More", "all": "All questions"})):
            h = "h1" if lang == "ru" else "h2"
            out = [f'<section lang="{lang}"><{h}>{E(q["q"][lang])}</{h}><p class="lead">{E(q["a"][lang])}</p>']
            out.append(f"<h3>{L['tools']}</h3><ul>" + "".join(
                f'<li><a href="../tools/{E(i)}.html">{E(tools[i]["name"])}</a> — {E(tools[i]["summary"][lang])} '
                f'<span class="muted">· {E(st.get(tools[i]["status"], {}).get(lang, tools[i]["status"]))}'
                + (" · MCP" if tools[i].get("mcp") else "") + "</span></li>" for i in q["tools"]) + "</ul>")
            w = wfs.get(q.get("workflow"))
            if w:
                out.append(f"<h3>{L['wf']}: {E(w['title'][lang])}</h3><ol>" + "".join(
                    f'<li><a href="../tools/{E(x["tool"])}.html">{E(tools[x["tool"]]["name"])}</a> — {E(x["what"][lang])}</li>' for x in w["steps"]) + "</ol>")
                if w.get("check"):
                    out.append(f"<p><b>{L['check']}.</b> {E(w['check'][lang])}</p>")
            if q.get("validation"):
                out.append(f"<h3>{L['val']}</h3><ul>" + "".join(
                    f'<li>{E(val[i]["case"][lang])}: {E(val[i]["summary"][lang])} <a href="{E(val[i]["source"])}">↗</a></li>' for i in q["validation"]) + "</ul>")
            if q.get("task"):
                t = tasks[q["task"]]
                out.append(f'<p><b>{L["task"]}.</b> <a href="../tasks.html#{E(t["id"])}">{E(t["title"][lang])}</a> — {E(t["report"][lang])}</p>')
            if q.get("gaps"):
                out.append(f"<h3>{L['gaps']}</h3><ul>" + "".join(f"<li>{E(gaps[g]['title'][lang])}</li>" for g in q["gaps"]) + "</ul>")
            if q.get("links"):
                out.append(f"<p><b>{L['links']}:</b> " + " · ".join(f'<a href="{E(u)}">{E(u)}</a>' for u in q["links"]) + "</p>")
            out.append(f'<p><a href="index.html">{L["all"]}</a></p></section>')
            secs.append("".join(out))
        path = f"q/{q['id']}.html"
        ld = {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": ["ru", "en"],
              "mainEntity": [{"@type": "Question", "name": q["q"][l], "acceptedAnswer": {"@type": "Answer", "text": q["a"][l]}} for l in ("ru", "en")]}
        open(os.path.join(dist, path), "w", encoding="utf-8").write(page(
            cat, path, f"{q['q']['ru']} — {q['q']['en']} | Авиатека", q["a"]["ru"][:150] + " " + q["a"]["en"][:150], "".join(secs), 1, ld))
        paths.append(path)
    items = "".join(f'<li><a href="{E(q["id"])}.html">{E(q["q"]["ru"])}</a> <span class="muted" lang="en">/ {E(q["q"]["en"])}</span></li>'
                    for q in cat.get("questions", []))
    body = ('<h1>Частые вопросы <span class="muted" lang="en">/ Common questions</span></h1>'
            '<p class="lead">Короткие ответы из карточек, цепочек и таблицы сверки. <span lang="en">Short answers built from the cards, workflows and validation matrix.</span></p>'
            f"<ul>{items}</ul>")
    open(os.path.join(dist, "q/index.html"), "w", encoding="utf-8").write(page(
        cat, "q/index.html", "Частые вопросы / Common questions | Авиатека",
        "Чем посчитать крыло экраноплана, чем заменить XFOIL, как посчитать винт и другие вопросы проектирования. "
        "Common aircraft-design questions with short sourced answers.", body, 1))
    return paths + ["q/index.html"]


def write_tasks_page(cat, dist):
    """Задачи-эталоны с ответами из таблицы сверки / benchmark tasks with their answers from the validation matrix."""
    tools = {t["id"]: t for t in cat["tools"]}
    val = {v["id"]: v for v in cat.get("validation", [])}
    form = f"https://github.com/{cat['repo']}/issues/new?template=calculation.yml&task="
    secs = []
    for lang, L in (("ru", {"h": "Задачи-эталоны", "lead": "Один и тот же случай с открытыми опытными данными. Посчитайте его своей программой и пришлите цифры — результат встанет в таблицу сверки с вашим именем. Опытные данные мы не копируем: по ссылке — первоисточник со своими условиями использования.",
                            "why": "Зачем", "case": "Случай", "rep": "Что прислать", "data": "Опыт", "tools": "Чем можно считать", "ans": "Ответы", "none": "Ответов пока нет — будьте первым.", "send": "Прислать расчёт"}),
                    ("en", {"h": "Benchmark tasks", "lead": "One case with open test data. Compute it with your code and send the numbers — the result joins the validation matrix under your name. We do not copy the test data: the link goes to the primary source, which has its own terms.",
                            "why": "Why", "case": "Case", "rep": "What to send", "data": "Test data", "tools": "Codes that can do it", "ans": "Answers", "none": "No answers yet — be the first.", "send": "Send a calculation"})):
        h = "h1" if lang == "ru" else "h2"
        out = [f'<section lang="{lang}"><{h}>{L["h"]}</{h}><p class="lead">{L["lead"]}</p>']
        for t in cat.get("tasks", []):
            srcs = " · ".join(f'<a href="{E(u)}">{E(u)}</a>' for u in t["sources"])
            tl = ", ".join(f'<a href="tools/{E(x)}.html">{E(tools[x]["name"])}</a>' for x in t["tools"])
            ans = "".join(f'<li>{E(tools[val[i]["tool"]]["name"] if val[i]["tool"] else val[i]["tool_name"])}: {E(val[i]["summary"][lang])} '
                          f'<a href="{E(val[i]["source"])}">↗</a></li>' for i in t["entries"])
            out.append(f'<h3 id="{E(t["id"])}">{E(t["title"][lang])}</h3><dl><dt>{L["why"]}</dt><dd>{E(t["why"][lang])}</dd>'
                       f'<dt>{L["case"]}</dt><dd>{E(t["case"][lang])}</dd><dt>{L["rep"]}</dt><dd>{E(t["report"][lang])}</dd>'
                       f'<dt>{L["data"]}</dt><dd>{E(t["data"][lang])} {srcs}</dd><dt>{L["tools"]}</dt><dd>{tl}</dd></dl>'
                       f'<p><b>{L["ans"]}.</b></p>' + (f"<ul>{ans}</ul>" if ans else f'<p class="muted">{L["none"]}</p>')
                       + f'<p><a href="{E(form + t["id"])}">{L["send"]}</a></p>')
        out.append("</section>")
        secs.append("".join(out))
    path = "tasks.html"
    open(os.path.join(dist, path), "w", encoding="utf-8").write(page(
        cat, path, "Задачи-эталоны / Benchmark tasks | Авиатека",
        "Три случая с открытыми опытными данными: профиль при малом Рейнольдсе, экраноплан у воды, малый винт. "
        "Three cases with open test data: a low-Reynolds airfoil, a WIG model near water, a small propeller.", "".join(secs), 0))
    return path


def write_mcp_page(cat, dist):
    """Страница-карта серверов MCP для самих программ / the map of MCP servers for the programs themselves."""
    tools = {t["id"]: t for t in cat["tools"]}
    st = cat["statuses"]
    servers = cat.get("mcp_servers", [])
    def rows(lang):
        out = []
        for m in servers:
            progs = ", ".join(f'<a href="tools/{E(p)}.html">{E(tools[p]["name"])}</a>' for p in m["programs"])
            state = st.get(m["status"], {}).get(lang, m["status"])
            out.append(f'<tr><td><a href="{E(m["url"])}">{E(m["name"])}</a></td><td>{progs}</td><td>{m["tools"]}</td>'
                       f'<td>{E(state)}, {E(m["updated"])}</td><td>{E(m["needs"][lang])}</td></tr>')
        return "".join(out)
    n = len(servers)
    progs = sorted({p for m in servers for p in m["programs"]})
    body = (f'<section lang="ru"><h1>Серверы MCP для авиационных программ</h1>'
            f'<p class="lead">{n} серверов других авторов для {len(progs)} программ из каталога. Через них ИИ-агент сам запускает расчёт: '
            f'строит поляру в XFOIL, правит геометрию в OpenVSP, считает AVL или SU2.</p>'
            '<p>Авиатека подсказывает, чем считать и насколько верить результату. Эти серверы дают сам расчёт. Почти всем нужна '
            'установленная программа — она указана в последнем столбце. Мы читали их код и пересчитали инструменты, но расчёты через '
            'них не запускали. Если вы запускали — <a href="https://github.com/' + E(cat["repo"]) + '/issues/new/choose">напишите</a>, '
            'отметим в карточке. Состояние: «живой» — код менялся за последний год.</p>'
            '<table><tr><th>Сервер</th><th>Программа</th><th>Инструментов</th><th>Состояние</th><th>Что поставить</th></tr>' + rows("ru") + '</table>'
            '<p>Подключить: команда установки и подробности — на странице программы. Сама Авиатека тоже сервер MCP: <code>uvx aviateka-mcp</code>, '
            'а <code>search_tools(has_mcp=True)</code> отдаёт этот список агенту.</p></section>'
            f'<section lang="en"><h2>MCP servers for aircraft-design programs</h2>'
            f'<p class="lead">{n} servers by other authors for {len(progs)} programs in the catalog. Through them an AI agent runs the calculation '
            'itself: an XFOIL polar, an OpenVSP geometry edit, an AVL or SU2 run.</p>'
            '<p>Aviateka tells you what to compute with and how far to trust it; these servers do the computing. Almost all need the program '
            'installed — see the last column. We read their code and counted their tools, but did not run calculations through them. If you have, '
            '<a href="https://github.com/' + E(cat["repo"]) + '/issues/new/choose">tell us</a> and the card will say so. State: "active" means the code changed within a year.</p>'
            '<table><tr><th>Server</th><th>Program</th><th>Tools</th><th>State</th><th>What to install</th></tr>' + rows("en") + '</table>'
            '<p>Install commands and details are on each program page. Aviateka itself is an MCP server too: <code>uvx aviateka-mcp</code>; '
            '<code>search_tools(has_mcp=True)</code> gives this list to an agent. JSON: <a href="api/mcp.json">api/mcp.json</a>.</p></section>')
    path = "mcp-servers.html"
    open(os.path.join(dist, path), "w", encoding="utf-8").write(page(
        cat, path, "Серверы MCP для авиационных программ / MCP servers for aircraft-design programs | Авиатека",
        f"{n} серверов MCP: XFOIL, OpenVSP, AVL, SU2, TiGL, Aviary, flow5, JSBSim — что нужно поставить и живы ли. "
        f"{n} MCP servers for aircraft-design programs: what each needs and whether it is alive.", body, 0))
    return path


def write_indexnow(cat, dist, base, urls):
    """Файл ключа IndexNow и опись страниц с отпечатками для scripts/indexnow.py.
    IndexNow key file and a page list with fingerprints for scripts/indexnow.py.

    Отпечаток считается без номера версии в подвале и без версии и даты в разметке Dataset:
    они стоят на каждой странице, и без этого любой выпуск выглядел бы как правка всех страниц.
    Главная и каталог всё равно меняются с каждым выпуском — на них журнал изменений.
    The fingerprint ignores the footer version and the Dataset markup version and date: they are on
    every page, and otherwise every release would look like an edit of every page. The home page
    and the catalog still change with each release: they carry the changelog."""
    key = ((cat.get("site") or {}).get("indexnow_key") or "").strip()
    if not key:
        return
    open(os.path.join(dist, key + ".txt"), "w", encoding="utf-8").write(key)
    pages = {}
    for u in urls:
        path = os.path.join(dist, u if u and not u.endswith("/") else u + "index.html")
        text = open(path, encoding="utf-8").read()
        text = text.replace(f"Авиатека {cat['version']} ·", "Авиатека ·")
        text = re.sub(r'"(version|dateModified)": ?"[^"]*"', "", text)
        pages[base + u] = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    json.dump({"key": key, "keyLocation": base + key + ".txt", "pages": pages},
              open(os.path.join(dist, "indexnow.json"), "w", encoding="utf-8"), indent=0, sort_keys=True)


def build(cat, dist):
    base = site_base(cat)
    repo = f"https://github.com/{cat['repo']}"
    names = {}
    for key in ("disciplines", "fidelity", "stages", "aircraft"):
        names[key] = {x["id"]: x["name"] for x in cat[key]}
    st = cat["statuses"]
    by_tool_val = {}
    for v in cat.get("validation", []):
        by_tool_val.setdefault(v["tool"], []).append(v)
    by_tool_wf = {}
    for w in cat["workflows"]:
        for s in w["steps"]:
            by_tool_wf.setdefault(s["tool"], []).append(w)
    os.makedirs(os.path.join(dist, "tools"), exist_ok=True)

    def listnames(key, ids, lang):
        return ", ".join(names[key][i][lang] for i in ids if i in names[key]) or "—"

    def fix_link(t):
        from urllib.parse import quote
        return f"{repo}/issues/new?template=correction.yml&tool={quote(t['id'])}&title={quote('[правка / fix] ' + t['name'])}"

    pages = []
    for t in cat["tools"]:
        sec = []
        for lang, L in (("ru", {"use": "Для чего", "cav": "Оговорки", "disc": "Раздел", "fid": "Уровень точности",
                                "stg": "Этапы проекта", "air": "Аппараты", "status": "Статус", "commit": "последний коммит",
                                "lic": "Лицензия", "code": "Язык", "org": "Разработчик", "links": "Ссылки",
                                "site": "Сайт или репозиторий", "src": "Источники", "val": "Сверка с опытом",
                                "wf": "Входит в рабочие цепочки", "none": "не указана", "fix": "Предложить правку карточки",
                                "edit": "править файл карточки на GitHub", "mcp": "Сервер MCP — запуск агентом",
                                "mtools": "инструментов", "mneeds": "Что поставить", "minst": "Установка", "mupd": "обновлён",
                                "mchk": {"listed": "видели в каталоге", "code": "код прочитан, инструменты пересчитаны; расчёт через него не запускали", "run": "расчёт через него запускали"},
                                "mall": "все серверы MCP"}),
                        ("en", {"use": "Use", "cav": "Caveats", "disc": "Discipline", "fid": "Fidelity level",
                                "stg": "Design stages", "air": "Aircraft", "status": "Status", "commit": "last commit",
                                "lic": "Licence", "code": "Language", "org": "Developer", "links": "Links",
                                "site": "Website or repository", "src": "Sources", "val": "Validation against tests",
                                "wf": "Used in workflows", "none": "not stated", "fix": "Suggest a correction to this card",
                                "edit": "edit the card file on GitHub", "mcp": "MCP server — run it from an agent",
                                "mtools": "tools", "mneeds": "What to install", "minst": "Install", "mupd": "updated",
                                "mchk": {"listed": "seen in a directory", "code": "code read, tools counted; no calculation run through it", "run": "a calculation was run through it"},
                                "mall": "all MCP servers"})):
            status = st.get(t["status"], {}).get(lang, t["status"])
            if t.get("last_commit"):
                status += f" ({L['commit']} {t['last_commit']})"
            rows = [(L["use"], E(t["use"][lang]))]
            if t.get("caveat"):
                rows.append((L["cav"], E(t["caveat"][lang])))
            rows += [(L["disc"], E(listnames("disciplines", t["disciplines"], lang))),
                     (L["fid"], E(listnames("fidelity", t["fidelity"], lang))),
                     (L["stg"], E(listnames("stages", t["stages"], lang))),
                     (L["air"], E(listnames("aircraft", t["aircraft"], lang))),
                     (L["status"], E(status)),
                     (L["lic"], E(t.get("license") or L["none"])),
                     (L["code"], E(t.get("code") or "—")),
                     (L["org"], E(t.get("org") or "—"))]
            dl = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows)
            srcs = "".join(f'<li><a href="{E(s)}">{E(s)}</a></li>' for s in t.get("sources", []))
            h = "h1" if lang == "ru" else "h2"
            s = [f'<section lang="{lang}">', f"<{h}>{E(t['name'])}</{h}>", f'<p class="lead">{E(t["summary"][lang])}</p>', f"<dl>{dl}</dl>",
                 f"<h3>{L['links']}</h3><ul><li>{L['site']}: <a href=\"{E(t['url'])}\">{E(t['url'])}</a></li></ul>"]
            if t.get("mcp"):
                s.append(f"<h3>{L['mcp']}</h3>" + "".join(mcp_block(m, lang, L, st) for m in t["mcp"]) + f'<p><a href="../mcp-servers.html">{L["mall"]}</a></p>')
            if srcs:
                s.append(f"<h3>{L['src']}</h3><ul>{srcs}</ul>")
            vals = by_tool_val.get(t["id"], [])
            if vals:
                s.append(f"<h3>{L['val']}</h3><table>" + "".join(
                    f'<tr><td>{E(v["case"][lang])}</td><td>{E(v["summary"][lang])}</td><td><a href="{E(v["source"])}">↗</a></td></tr>' for v in vals) + "</table>")
            wfs = by_tool_wf.get(t["id"], [])
            if wfs:
                s.append(f"<h3>{L['wf']}</h3><ul>" + "".join(f"<li>{E(w['title'][lang])}: {E(w['goal'][lang])}</li>" for w in wfs) + "</ul>")
            edit = f"{repo}/edit/main/data/tools/{t['id']}.yaml"
            s.append(f'<p><a href="{E(fix_link(t))}">{L["fix"]}</a> · <a href="{E(edit)}">{L["edit"]}</a></p></section>')
            sec.append("\n".join(s))
        badge_md = f"[![Aviateka](https://aviateka-org.github.io/aviateka/badge.svg)]({base}tools/{t['id']}.html)"
        sec.append('<section class="authors"><h3>Вы автор {0}? <span lang="en">/ Are you the author of {0}?</span></h3>'
                   '<p>Карточку можно поправить по ссылкам выше. Значок для README — ссылка на эту страницу:'
                   ' <span lang="en">Fix the card with the links above. A badge for your README, linking to this page:</span></p>'
                   '<p><img src="../badge.svg" alt="Aviateka" width="118" height="20"></p>'
                   '<pre><code>{1}</code></pre></section>'.format(E(t["name"]), E(badge_md)))
        title = f"{t['name']} — {t['summary']['ru']} | Авиатека"
        desc = f"{t['summary']['ru']} {t['summary']['en']}"
        path = f"tools/{t['id']}.html"
        open(os.path.join(dist, path), "w", encoding="utf-8").write(page(cat, path, title, desc, "\n".join(sec), 1))
        pages.append(path)

    # список всех инструментов / list of all tools
    groups = []
    for d in cat["disciplines"]:
        ts = sorted((t for t in cat["tools"] if t["map"][0] == d["id"]), key=lambda t: t["name"].lower())
        if not ts:
            continue
        items = "".join(
            f'<li><a href="{E(t["id"])}.html">{E(t["name"])}</a> — {E(t["summary"]["ru"])} <span class="muted" lang="en">{E(t["summary"]["en"])}</span> '
            f'<span class="muted">· {E(st.get(t["status"], {}).get("ru", t["status"]))}</span></li>' for t in ts)
        groups.append(f'<h2>{E(d["name"]["ru"])} <span class="muted" lang="en">/ {E(d["name"]["en"])}</span></h2><ul>{items}</ul>')
    body = (f'<h1>Все инструменты <span class="muted" lang="en">/ All tools</span></h1>'
            f'<p class="lead">{E(cat["tagline"]["ru"])}. <span lang="en">{E(cat["tagline"]["en"])}.</span></p>'
            f'<p>{len(cat["tools"])} карточек. Интерактивная карта, поиск и фильтры — в <a href="../catalog.html">каталоге</a>. '
            f'<span lang="en">{len(cat["tools"])} cards. The interactive chart, search and filters are in the <a href="../catalog.html">catalog</a>.</span></p>'
            + "".join(groups))
    open(os.path.join(dist, "tools/index.html"), "w", encoding="utf-8").write(
        page(cat, "tools/index.html", "Все инструменты / All tools | Авиатека",
             f"{len(cat['tools'])} открытых программ для проектирования летательных аппаратов всех видов. "
             f"{len(cat['tools'])} open tools for designing aircraft, WIG craft and hydrofoils.", body, 1))
    pages.append("tools/index.html")

    # дешёвый JSON для агентов: оглавление + карточка на файл / cheap JSON for agents: an index plus one file per card
    write_api(cat, dist, by_tool_wf, by_tool_val)

    # карта сайта / sitemap
    pages.append(write_mcp_page(cat, dist))
    pages.append(write_tasks_page(cat, dist))
    pages += write_question_pages(cat, dist)
    urls = ["", "catalog.html", "lite.html"] + pages
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"<url><loc>{E(base + u)}</loc><lastmod>{cat['as_of']}</lastmod></url>" for u in urls]
    sm.append("</urlset>")
    open(os.path.join(dist, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(sm) + "\n")
    write_indexnow(cat, dist, base, urls)

    # путеводители для ИИ / guides for AI agents (https://llmstxt.org)
    lt = [f"# Авиатека / Aviateka", "",
          f"> {cat['tagline']['en']}. {cat['tagline']['ru']}. Version {cat['version']}, data as of {cat['as_of']}. "
          f"Data CC BY 4.0, code MIT.", "",
          "Aviateka is an open catalog of design tools for aircraft, WIG craft (ekranoplans) and hydrofoils: what each "
          "program computes, its fidelity level, design stage, whether it is alive, and how well its numbers matched "
          "experiments. It also ships an MCP server so AI assistants can query it: `uvx aviateka-mcp` "
          "(MCP Registry name io.github." + cat["repo"] + ").", "",
          "## Cheapest way for agents", "",
          f"- [Index of all tools]({base}api/index.json): id, name, status, filters and a one-line summary per tool (start here)",
          f"- One card: {base}api/tools/<id>.json — the full card of one tool, its workflows and validation rows (about 1–3 KB)",
          f"- [Workflows]({base}api/workflows.json), [gaps]({base}api/gaps.json), [validation matrix]({base}api/validation.json)",
          "- Calculators: the MCP tool `calculate(name, params)`; `calculate(name='help')` lists them", "",
          "## Data", "",
          f"- [Whole catalog as JSON]({base}data.json): tools, workflows, gaps, benchmarks, glossary, validation matrix (large)",
          f"- [Full text of every card]({base}llms-full.txt): the same content as Markdown",
          f"- [All tools]({base}tools/index.html): one static page per tool", "",
          "## MCP servers for the programs themselves", "",
          f"- [Common questions]({base}q/index.html): short answers built from the cards, workflows and validation matrix — "
          + "; ".join(f"[{q['q']['en']}]({base}q/{q['id']}.html)" for q in cat.get("questions", [])),
          f"- [Benchmark tasks]({base}tasks.html): three cases with open test data (low-Reynolds airfoil, WIG model near water, small propeller) — compute one with any code and send the numbers",
          f"- [List of MCP servers]({base}mcp-servers.html) ([JSON]({base}api/mcp.json)): servers by other authors that let an agent run XFOIL, OpenVSP, AVL, SU2, TiGL, Aviary, flow5, JSBSim and more; what each needs installed, its state, and how we checked it",
          "",
          "## Runnable examples", "",
          f"- [Hydrofoil: section polar to cavitation onset (Colab)](https://colab.research.google.com/github/{cat['repo']}/blob/main/notebooks/01_hydrofoil_cavitation.ipynb)",
          f"- [Wing near water: ground-effect lift and induced drag, checked against tests (Colab)](https://colab.research.google.com/github/{cat['repo']}/blob/main/notebooks/02_wig_ground_effect.ipynb)",
          f"- [Flying wing: neutral point, CG and trim versus washout (Colab)](https://colab.research.google.com/github/{cat['repo']}/blob/main/notebooks/03_flying_wing_stability.ipynb)",
          f"- [Quadcopter: hover power, propeller size and flight time (Colab)](https://colab.research.google.com/github/{cat['repo']}/blob/main/notebooks/04_quadcopter_hover.ipynb)",
          f"- [Parachute: canopy size, descent and drift, gore pattern (Colab)](https://colab.research.google.com/github/{cat['repo']}/blob/main/notebooks/05_parachute.ipynb)", "",
          "## Contribute", "",
          f"- [Forms: new tool, correction, calculation, topic]({repo}/issues/new/choose)",
          f"- [Repository]({repo})", "",
          "## Tools", ""]
    lt += [f"- [{t['name']}]({base}tools/{t['id']}.html): {t['summary']['en']}" for t in sorted(cat["tools"], key=lambda t: t["name"].lower())]
    open(os.path.join(dist, "llms.txt"), "w", encoding="utf-8").write("\n".join(lt) + "\n")

    full = [f"# Авиатека / Aviateka {cat['version']} ({cat['as_of']})", "", cat["tagline"]["en"] + ". " + cat["tagline"]["ru"] + ".", "",
            "Licence: data CC BY 4.0, code MIT. Source: " + repo, "", "## Tools", ""]
    for t in sorted(cat["tools"], key=lambda t: t["name"].lower()):
        full += [f"### {t['name']}", "",
                 f"- URL: {t['url']}",
                 f"- EN: {t['summary']['en']} Use: {t['use']['en']}" + (f" Caveat: {t['caveat']['en']}" if t.get("caveat") else ""),
                 f"- RU: {t['summary']['ru']} Для чего: {t['use']['ru']}" + (f" Оговорки: {t['caveat']['ru']}" if t.get("caveat") else ""),
                 f"- Discipline: {listnames('disciplines', t['disciplines'], 'en')}; fidelity: {listnames('fidelity', t['fidelity'], 'en')}; "
                 f"stages: {listnames('stages', t['stages'], 'en')}; aircraft: {listnames('aircraft', t['aircraft'], 'en')}",
                 f"- Status: {st.get(t['status'], {}).get('en', t['status'])}" + (f", last commit {t['last_commit']}" if t.get("last_commit") else "")
                 + f"; licence: {t.get('license') or 'not stated'}; language: {t.get('code') or '—'}; developer: {t.get('org') or '—'}",
                 f"- Sources: {', '.join(t.get('sources', []))}", ""]
    full += ["## Workflows", ""]
    for w in cat["workflows"]:
        full += [f"### {w['title']['en']} / {w['title']['ru']}", "", w["goal"]["en"], ""]
        full += [f"{i}. {s['tool']}: {s['what']['en']}" for i, s in enumerate(w["steps"], 1)]
        full += [""]
    full += ["## Validation matrix", ""]
    for v in cat.get("validation", []):
        full += [f"- {v['tool']}: {v['case']['en']}. {v['summary']['en']} Source: {v['source']}"]
    open(os.path.join(dist, "llms-full.txt"), "w", encoding="utf-8").write("\n".join(full) + "\n")
    return len(pages)
