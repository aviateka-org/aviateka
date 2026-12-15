"""Собирает сайт в web/dist из aviateka_mcp/catalog.json:
  index.html   — страница «о проекте» / the about page (landing.html)
  catalog.html — каталог / the catalog (template.html)
  data.json    — весь каталог одним файлом / the whole catalog as one file
  tools/       — по странице на инструмент и общий список (для поиска и ИИ) / a page per tool and a list (for search and AI)
  sitemap.xml, llms.txt, llms-full.txt — карта сайта и путеводители для ИИ / sitemap and AI guides
Builds the site from the compiled catalog. Run scripts/build_catalog.py first.

Работу делает движок Техтеки (пакет techteka, команда teka site); файл оставлен, чтобы прежняя команда работала.
The work is done by the Techteka engine (package techteka, command teka site); this file keeps the old command working."""
import os
import sys

from techteka.cli import main

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    sys.exit(main(["--root", ROOT, "site"] + sys.argv[1:]))
