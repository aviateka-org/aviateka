"""Собирает каталог Авиатеки из файлов data/ в один catalog.json и проверяет его.
Builds the Aviateka catalog from data/ into one catalog.json and checks it.

    python scripts/build_catalog.py           # собрать / build
    python scripts/build_catalog.py --check   # только проверить, ничего не писать / check only, write nothing

Ошибки печатаются по-русски и по-английски с именем файла. Errors name the file.

Работу делает движок Техтеки (пакет techteka, команда teka build); файл оставлен, чтобы прежняя команда работала.
The work is done by the Techteka engine (package techteka, command teka build); this file keeps the old command working."""
import os
import sys

from techteka.cli import main

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    sys.exit(main(["--root", ROOT, "build"] + sys.argv[1:]))
