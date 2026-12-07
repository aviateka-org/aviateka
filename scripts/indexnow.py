"""Сообщает поисковикам через IndexNow, какие страницы сайта изменились.
Tells search engines through IndexNow which site pages changed.

IndexNow принимают Bing, Яндекс, Seznam, Naver и другие: один запрос на api.indexnow.org
расходится по всем. Ключ открытый — он лежит на сайте файлом <ключ>.txt, его задаёт
site.indexnow_key в data/meta.yaml.
IndexNow is accepted by Bing, Yandex, Seznam, Naver and others: one request to api.indexnow.org
reaches all of them. The key is public — it is served as <key>.txt, set by site.indexnow_key.

Два шага, оба в pages.yml / two steps, both in pages.yml:

  python scripts/indexnow.py plan web/dist
      До выкладки: сравнивает опись новой сборки (web/dist/indexnow.json) с описью на живом
      сайте и печатает одной строкой JSON для отправки — новые, изменённые и удалённые
      страницы. Описи на сайте нет (первый запуск) — отправляются все страницы. Ничего
      не изменилось или сайт не ответил — печатает пустую строку.
      Before deploy: compares the new build's page list with the one on the live site and prints
      the payload as one JSON line — new, changed and removed pages. No list on the site (first
      run) means every page. Nothing changed or the site did not answer means an empty line.

  python scripts/indexnow.py submit          (JSON берётся из переменной PAYLOAD / read from PAYLOAD)
      После выкладки: отправляет список. Ошибка ключа (403, 422) или формата (400) роняет шаг —
      это поломка настройки; перегрузка (429) и сбой сети — только предупреждение.
      After deploy: sends the list. A key (403, 422) or format (400) error fails the step — the
      setup is broken; throttling (429) and network failures are only warnings.

Проверка без сети / offline check:
  python scripts/indexnow.py plan web/dist --old old-indexnow.json
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

ENDPOINT = "https://api.indexnow.org/indexnow"
UA = "aviateka-indexnow (+https://github.com/aviateka-org/aviateka)"


def warn(msg):
    print(f"::warning::{msg}", file=sys.stderr)


def fetch_live(url):
    """Опись с живого сайта; {} — описи нет; None — сайт не ответил.
    The live page list; {} if there is none; None if the site did not answer."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r).get("pages", {})
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {}
        warn(f"IndexNow: опись на сайте не прочитана / live page list not read: HTTP {e.code}")
    except Exception as e:  # сеть, разбор / network, parsing
        warn(f"IndexNow: опись на сайте не прочитана / live page list not read: {e}")
    return None


def plan(dist, old_path=None):
    new = json.load(open(os.path.join(dist, "indexnow.json"), encoding="utf-8"))
    loc = new["keyLocation"]
    base = loc.rsplit("/", 1)[0] + "/"
    if old_path:
        old = json.load(open(old_path, encoding="utf-8")).get("pages", {})
    else:
        old = fetch_live(base + "indexnow.json")
    if old is None:
        return ""
    pages = new["pages"]
    changed = sorted(u for u, h in pages.items() if old.get(u) != h)
    removed = sorted(u for u in old if u not in pages)
    urls = changed + removed
    if not urls:
        return ""
    return json.dumps({"host": urllib.parse.urlsplit(base).netloc, "key": new["key"],
                       "keyLocation": loc, "urlList": urls[:10000]}, separators=(",", ":"))


def submit(payload):
    data = json.loads(payload)
    n = len(data["urlList"])
    req = urllib.request.Request(ENDPOINT, data=json.dumps(data).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            code = r.status
    except urllib.error.HTTPError as e:
        code = e.code
    except Exception as e:
        warn(f"IndexNow: не отправлено / not sent: {e}")
        return 0
    meaning = {200: "принято / accepted", 202: "принято, ключ проверяется / accepted, key check pending",
               400: "неверный формат / bad request", 403: "ключ не найден на сайте / key not found on the site",
               422: "адреса не с этого сайта или ключ не подходит / URLs not on this host or key mismatch",
               429: "слишком часто / too many requests"}.get(code, "")
    print(f"IndexNow: {n} адресов / URLs → HTTP {code} {meaning}")
    for u in data["urlList"][:20]:
        print("  " + u)
    if n > 20:
        print(f"  … и ещё {n - 20} / and {n - 20} more")
    if code in (400, 403, 422):
        return 1
    if code not in (200, 202):
        warn(f"IndexNow: HTTP {code} {meaning}")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["plan"] and len(args) >= 2:
        old = args[args.index("--old") + 1] if "--old" in args else None
        print(plan(args[1], old))
    elif args[:1] == ["submit"]:
        payload = os.environ.get("PAYLOAD", "").strip()
        if not payload:
            print("IndexNow: изменений нет / nothing changed")
            sys.exit(0)
        sys.exit(submit(payload))
    else:
        print(__doc__)
        sys.exit(2)
