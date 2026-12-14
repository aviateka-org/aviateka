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
Downloads without OS info (unknown_os) are almost always scanners and mirrors, not people.

Работу делает движок Техтеки (пакет techteka, команда teka stats); файл оставлен, чтобы прежняя команда работала.
The work is done by the Techteka engine (package techteka, command teka stats); this file keeps the old command working."""
import os
import sys

from techteka.cli import main

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    sys.exit(main(["--root", ROOT, "stats"] + sys.argv[1:]))
