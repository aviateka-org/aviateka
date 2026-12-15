"""Свежесть данных: даты последних коммитов, статусы и ссылки.
Data freshness: last-commit dates, statuses and links.

    python scripts/freshness.py                      # только отчёт / report only
    python scripts/freshness.py --write              # записать новые даты в data/ / write new dates into data/
    python scripts/freshness.py --report out.md      # отчёт в файл / report to a file
    python scripts/freshness.py --only xfoil,avl     # только эти карточки / only these cards
    python scripts/freshness.py --no-links           # без проверки ссылок / skip link check

Дата берётся из неглубокого клона основной ветки (git clone --depth 1), токены не нужны.
The date comes from a shallow clone of the default branch; no tokens needed.

Работу делает движок Техтеки (пакет techteka, команда teka freshness); файл оставлен, чтобы прежняя команда работала.
The work is done by the Techteka engine (package techteka, command teka freshness); this file keeps the old command working."""
import os
import sys

from techteka.cli import main

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    sys.exit(main(["--root", ROOT, "freshness"] + sys.argv[1:]))
