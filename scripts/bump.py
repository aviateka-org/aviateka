"""Поднять версию и записать её в журнал одной командой.
Bump the version and log it in one command.

    python scripts/bump.py --ru "Что изменилось" --en "What changed"            # PATCH: 0.5.6 → 0.5.7
    python scripts/bump.py --part minor --ru "..." --en "..."                   # MINOR: 0.5.6 → 0.6.0
    python scripts/bump.py --part major --ru "..." --en "..."                   # MAJOR: 0.5.6 → 1.0.0

Что делает / what it does:
- добавляет запись сверху в data/changelog.yaml с сегодняшней датой (UTC);
- ставит новый номер в pyproject.toml, server.json (сервер и пакет) и CITATION.cff (и дату выпуска);
- печатает новый номер.
После слияния в main release.yml сам выпустит эту версию: PyPI, каталог MCP, релиз GitHub.
After merging into main, release.yml releases this version by itself.

Работу делает движок Техтеки (пакет techteka, команда teka bump); файл оставлен, чтобы прежняя команда работала.
The work is done by the Techteka engine (package techteka, command teka bump); this file keeps the old command working."""
import os
import sys

from techteka.cli import main

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    sys.exit(main(["--root", ROOT, "bump"] + sys.argv[1:]))
