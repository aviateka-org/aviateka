"""Статистика интереса к Авиатеке: скачивания с PyPI, запись в каталоге MCP, звёзды и обсуждения на GitHub.
Usage statistics for Aviateka: PyPI downloads, MCP Registry entry, GitHub stars and discussions.

    python scripts/collect_stats.py --out stats            # собрать и дописать CSV / collect and update CSV files
    python scripts/collect_stats.py --out stats --offline  # без сети, из файлов --samples / no network, from --samples

Пишет в папку --out (на GitHub это ветка stats):
Writes into --out (on GitHub this is the stats branch):
  pypi_daily.csv  date,without_mirrors,with_mirrors,linux,darwin,windows,unknown_os
  registry.csv    date,latest_version,status,versions
  repo.csv        date,stars,forks,watchers,open_issues
  site.csv        date,pageviews_7d,top_pages — посетители сайта из GoatCounter, если задан GOATCOUNTER_TOKEN / site visits from GoatCounter
  discussions.csv date,total,new_7d,active_7d — обсуждения на GitHub (только через GraphQL, нужен GITHUB_TOKEN) / GitHub Discussions (GraphQL only)
  latest.json     итог последних 7 дней для еженедельной сводки / last-7-days summary for the weekly digest

PyPI хранит дневную статистику 180 дней, поэтому дни, которые уже есть, обновляются, новые дописываются.
Скачивания без сведений о системе (unknown_os) — почти всегда сканеры и зеркала, а не люди.
Downloads without OS info (unknown_os) are almost always scanners and mirrors, not people."""
import csv, datetime, json, os, sys, time, urllib.error, urllib.request

PACKAGE = "aviateka-mcp"
SERVER = "io.github.aviateka-org/aviateka"
REPO = os.environ.get("GITHUB_REPOSITORY", "aviateka-org/aviateka")
UA = "aviateka-stats/1.0 (+https://github.com/aviateka-org/aviateka)"
PYPI_COLS = ["date", "without_mirrors", "with_mirrors", "linux", "darwin", "windows", "unknown_os"]
GOAT = os.environ.get("GOATCOUNTER_SITE", "aviateka")      # https://aviateka.goatcounter.com


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def get_json(url, token=None, tries=3, body=None):
    """body — словарь для POST (запрос GraphQL); без него GET. / body is a dict to POST (GraphQL); GET without it."""
    headers = {"User-Agent": UA, "Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=30) as r:
                return json.load(r)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            if i == tries - 1:
                print(f"не удалось / failed: {url}: {e}", file=sys.stderr)
                return None
            time.sleep(5 * (i + 1))


# --- разбор ответов / parsing (без сети, чтобы проверять на образцах) ---

def pypi_rows(overall, system):
    """overall: ответ /overall (обе категории зеркал); system: ответ /system. -> {date: row}"""
    rows = {}
    def row(d):
        return rows.setdefault(d, {c: 0 for c in PYPI_COLS} | {"date": d})
    for e in (overall or {}).get("data", []):
        if e.get("category") in ("without_mirrors", "with_mirrors"):
            row(e["date"])[e["category"]] = int(e.get("downloads") or 0)
    os_col = {"Linux": "linux", "Darwin": "darwin", "Windows": "windows"}
    for e in (system or {}).get("data", []):
        col = os_col.get(e.get("category"), "unknown_os")
        row(e["date"])[col] += int(e.get("downloads") or 0)
    return rows


def registry_row(listing, today):
    """listing: ответ /v0/servers?search=... -> строка про последнюю версию нашей записи."""
    ours = [s for s in (listing or {}).get("servers", []) if (s.get("server") or {}).get("name") == SERVER]
    if not ours:
        return {"date": today, "latest_version": "", "status": "not_found", "versions": 0}
    meta = lambda s: (s.get("_meta") or {}).get("io.modelcontextprotocol.registry/official") or {}
    latest = [s for s in ours if meta(s).get("isLatest")] or ours[-1:]
    return {"date": today, "latest_version": latest[0]["server"].get("version", ""),
            "status": meta(latest[0]).get("status", ""), "versions": len(ours)}


def repo_row(repo, today):
    if not repo:
        return None
    return {"date": today, "stars": repo.get("stargazers_count", 0), "forks": repo.get("forks_count", 0),
            "watchers": repo.get("subscribers_count", 0), "open_issues": repo.get("open_issues_count", 0)}


# --- файлы / files ---

def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, cols, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in sorted(rows, key=lambda r: r["date"]):
            w.writerow({c: r.get(c, "") for c in cols})


def upsert(path, cols, new_rows):
    """Строки с той же датой заменяются свежими, остальные сохраняются. / Same-date rows are replaced."""
    by_date = {r["date"]: r for r in read_csv(path)}
    for r in new_rows:
        by_date[r["date"]] = r
    write_csv(path, cols, by_date.values())
    return sorted(by_date.values(), key=lambda r: r["date"])


def site_row(total, hits, today):
    """GoatCounter: просмотры за 7 дней и самые посещаемые страницы. Ответ разбирается мягко — формат API может меняться.
    GoatCounter: pageviews over 7 days and the top pages. Parsed leniently — the API format may change."""
    if total is None and hits is None:
        return None
    n = None
    if isinstance(total, dict):
        n = total.get("total", total.get("count"))
    pages = []
    for h in (hits or {}).get("hits", []) if isinstance(hits, dict) else []:
        c = h.get("count")
        if c is None:
            c = sum(int(d.get("daily") or 0) for d in h.get("stats") or [])
        pages.append({"path": h.get("path"), "count": c})
    pages.sort(key=lambda x: -(x["count"] or 0))
    if n is None and pages:
        n = sum(x["count"] or 0 for x in pages)
    return {"date": today, "pageviews_7d": n, "top_pages": json.dumps(pages[:10], ensure_ascii=False)}


# Обсуждения есть только в GraphQL; GITHUB_TOKEN в Actions нужно право discussions: read.
# Discussions exist only in GraphQL; GITHUB_TOKEN in Actions needs the discussions: read permission.
DISCUSSIONS_QUERY = """query($owner: String!, $name: String!) {
  repository(owner: $owner, name: $name) {
    discussions(first: 20, orderBy: {field: UPDATED_AT, direction: DESC}) {
      totalCount
      nodes {
        number title url createdAt updatedAt upvoteCount
        author { login }
        category { name }
        comments(last: 1) { totalCount nodes { createdAt author { login } } }
      }
    }
  }
}"""


def discussions_summary(resp, today):
    """resp: ответ GraphQL на DISCUSSIONS_QUERY -> итог за 7 дней; None, если ответа нет или в нём ошибки.
    «Активное» обсуждение — создано, изменено или получило комментарий за 7 дней.
    resp: GraphQL response -> 7-day summary; None if missing or has errors. Active = created, updated or commented within 7 days."""
    if not isinstance(resp, dict) or resp.get("errors"):
        return None
    d = ((resp.get("data") or {}).get("repository") or {}).get("discussions")
    if not isinstance(d, dict):
        return None
    start = (datetime.date.fromisoformat(today) - datetime.timedelta(days=7)).isoformat()
    items = []
    for n in d.get("nodes") or []:
        if not n:
            continue
        com = n.get("comments") or {}
        last = (com.get("nodes") or [None])[-1] or {}
        items.append({"number": n.get("number"), "title": (n.get("title") or "")[:200], "url": n.get("url"),
                      "category": (n.get("category") or {}).get("name"), "author": (n.get("author") or {}).get("login"),
                      "created": (n.get("createdAt") or "")[:10], "updated": (n.get("updatedAt") or "")[:10],
                      "comments": com.get("totalCount", 0), "upvotes": n.get("upvoteCount", 0),
                      "last_comment": (last.get("createdAt") or "")[:10] or None,
                      "last_comment_by": (last.get("author") or {}).get("login")})
    active = lambda i: max(i["created"], i["updated"], i["last_comment"] or "") >= start
    return {"date": today, "total": d.get("totalCount", len(items)),
            "new_7d": sum(i["created"] >= start for i in items),
            "active_7d": sum(active(i) for i in items),
            "no_reply_7d": sum(active(i) and not i["comments"] for i in items),
            "items": items[:10]}


def week_summary(pypi, today):
    end = datetime.date.fromisoformat(today)
    start = (end - datetime.timedelta(days=7)).isoformat()
    week = [r for r in pypi if start <= r["date"] < today]
    tot = {c: sum(int(r.get(c) or 0) for r in week) for c in PYPI_COLS[1:]}
    tot["days"] = len(week)
    tot["from"], tot["to"] = (week[0]["date"], week[-1]["date"]) if week else ("", "")
    tot["people_os"] = tot["linux"] + tot["darwin"] + tot["windows"]
    return tot


def main():
    out = arg("--out", "stats")
    os.makedirs(out, exist_ok=True)
    today = arg("--today", datetime.date.today().isoformat())
    if "--offline" in sys.argv:
        s = arg("--samples", "tests/stats_samples")
        load = lambda n: json.load(open(os.path.join(s, n), encoding="utf-8")) if os.path.exists(os.path.join(s, n)) else None
        overall, system, listing, repo = load("overall.json"), load("system.json"), load("registry.json"), load("repo.json")
        g_total, g_hits = load("goat_total.json"), load("goat_hits.json")
        goat_token = "offline" if g_total or g_hits else None
        disc = load("discussions.json")
    else:
        base = f"https://pypistats.org/api/packages/{PACKAGE}"
        overall = get_json(f"{base}/overall")
        system = get_json(f"{base}/system")
        listing = get_json("https://registry.modelcontextprotocol.io/v0/servers?search=aviateka&limit=100")
        repo = get_json(f"https://api.github.com/repos/{REPO}", token=os.environ.get("GITHUB_TOKEN"))
        goat_token = os.environ.get("GOATCOUNTER_TOKEN")
        g_total = g_hits = None
        if goat_token:
            end = datetime.date.fromisoformat(today)
            q = f"start={(end - datetime.timedelta(days=7)).isoformat()}&end={end.isoformat()}"
            g = f"https://{GOAT}.goatcounter.com/api/v0"
            g_total = get_json(f"{g}/stats/total?{q}", token=goat_token)
            g_hits = get_json(f"{g}/stats/hits?{q}&limit=20", token=goat_token)
        owner, name = REPO.split("/", 1)
        disc = get_json("https://api.github.com/graphql", token=os.environ.get("GITHUB_TOKEN"),
                        body={"query": DISCUSSIONS_QUERY, "variables": {"owner": owner, "name": name}})

    problems = []
    pypi = read_csv(os.path.join(out, "pypi_daily.csv"))
    if overall or system:
        pypi = upsert(os.path.join(out, "pypi_daily.csv"), PYPI_COLS, pypi_rows(overall, system).values())
    else:
        problems.append("pypistats")
    reg = None
    if listing is not None:
        reg = registry_row(listing, today)
        upsert(os.path.join(out, "registry.csv"), ["date", "latest_version", "status", "versions"], [reg])
    else:
        problems.append("registry")
    rr = repo_row(repo, today)
    if rr:
        upsert(os.path.join(out, "repo.csv"), ["date", "stars", "forks", "watchers", "open_issues"], [rr])
    else:
        problems.append("github")

    site = None
    if goat_token:
        site = site_row(g_total, g_hits, today)
        if site:
            upsert(os.path.join(out, "site.csv"), ["date", "pageviews_7d", "top_pages"], [site])
        else:
            problems.append("goatcounter")
    ds = discussions_summary(disc, today)
    if ds:
        upsert(os.path.join(out, "discussions.csv"), ["date", "total", "new_7d", "active_7d"], [ds])
    else:
        if isinstance(disc, dict) and disc.get("errors"):
            print(f"GraphQL: {json.dumps(disc['errors'], ensure_ascii=False)[:500]}", file=sys.stderr)
        problems.append("discussions")
    latest = {"generated": today, "pypi_last_7_days": week_summary(pypi, today), "registry": reg, "repo": rr,
              "site": (dict(site, top_pages=json.loads(site["top_pages"])) if site else
                       None if goat_token else "нет токена GOATCOUNTER_TOKEN / no GOATCOUNTER_TOKEN secret"),
              "discussions": ds,
              "failed": problems,
              "note_ru": "unknown_os — сканеры и зеркала; людей ищи в linux/darwin/windows, и то не все они люди.",
              "note_en": "unknown_os = scanners and mirrors; people are in linux/darwin/windows, and not all of those."}
    with open(os.path.join(out, "latest.json"), "w", encoding="utf-8") as f:
        json.dump(latest, f, ensure_ascii=False, indent=1)
    print(json.dumps(latest, ensure_ascii=False, indent=1))
    # Сеть подвела во всём — это ошибка; частичный сбор — нет. / Total failure is an error; partial is not.
    sys.exit(1 if {"pypistats", "registry", "github"} <= set(problems) else 0)


if __name__ == "__main__":
    main()
