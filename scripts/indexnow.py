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

Работу делает движок Техтеки (пакет techteka, команда teka indexnow); файл оставлен, чтобы прежняя команда работала.
The work is done by the Techteka engine (package techteka, command teka indexnow); this file keeps the old command working."""
import os
import sys

from techteka.cli import main

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    sys.exit(main(["--root", ROOT, "indexnow"] + sys.argv[1:]))
