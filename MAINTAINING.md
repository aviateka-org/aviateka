# Для хранителей / For maintainers

## Как разбирать вклад / How to process contributions

Вклад приходит через формы свободным текстом. Хранитель переводит его в формат каталога — это второй, строгий слой.

1. **Ответить в течение недели.** Даже коротко: «спасибо, смотрю». Первый ответ решает, придёт ли человек снова.
2. **Проверить источник.** Открыть ссылку, найти дату. Число без первоисточника не принимается или идёт с пометкой «заявлено».
3. **Перевести в формат.** Карточка — `data/tools/<id>.yaml`, сверка — `data/validation.yaml`. Тексты на двух языках.
4. **Указать автора.** В сверке — поле `added_by`; в запросе на слияние — `Co-authored-by` или ссылка на обращение.
5. **Закрыть обращение** ссылкой на запрос на слияние и словами благодарности.

Если обращение не подходит, объяснить почему и что можно сделать вместо. Не закрывать молча.

## Выпуск / Release

1. `python scripts/bump.py --ru "Что изменилось" --en "What changed"` — запись в `data/changelog.yaml` и новый номер в `pyproject.toml`, `server.json`, `CITATION.cff` одной командой (`--part minor` или `--part major` для крупных изменений). Робот свежести делает это сам, если изменились карточки.
2. `python scripts/build_catalog.py` — проверка сама сверит версии во всех файлах.
3. Слить в `main`. Метку ставить не нужно: `release.yml` сам видит, что такой версии ещё нет на PyPI, и выпускает её — PyPI, каталог MCP, релиз GitHub с меткой `vX.Y.Z` (Zenodo выдаст DOI, если включён). Если версия не менялась, выпуск пропускается.
4. После первого выпуска на PyPI поставить `pypi_published: true` в `data/meta.yaml`, чтобы страница показывала установку одной командой.

## Роботы / Bots

- **Свежесть** (`freshness.yml`, понедельник). Обновляет даты коммитов программ и их серверов MCP, проверяет ссылки, при изменениях поднимает версию и открывает запрос `bot/freshness`. Перед этим робот сам прогоняет все проверки из `check.yml`; если они упали, запроса не будет. Поэтому на его запросе кнопку «Approve and run» нажимать не обязательно: GitHub с 2026 года запускает проверки на запросах от `github-actions[bot]` только после ручного одобрения, но они уже пройдены. Сайты, которые не пускают робота (издательства, форумы), перечислены в `ROBOT_HOSTILE` в движке (`techteka/ops/freshness.py`; свои добавляются ключом `robot_hostile` в `teka.yaml`) и идут в отчёте списком под катом.
- **Статистика** (`stats.yml`, понедельник). Скачивания с PyPI, запись в каталоге MCP, звёзды; посетители сайта — из GoatCounter, если в секретах репозитория есть `GOATCOUNTER_TOKEN` (ключ API GoatCounter с правом чтения статистики). Пишет только в ветку `stats`.
- **IndexNow** (часть `pages.yml`, при каждой выкладке сайта). До выкладки `scripts/indexnow.py plan` сравнивает опись страниц новой сборки (`indexnow.json`, отпечаток каждой страницы без номера версии) с описью на живом сайте; после выкладки `submit` отправляет новые, изменённые и удалённые адреса на api.indexnow.org — оттуда их получают Bing, Яндекс, Seznam, Naver. Ключ задан в `site.indexnow_key` в `data/meta.yaml`; он открытый и лежит на сайте файлом `<ключ>.txt`. Обычный выпуск без правок карточек отправляет две страницы: главную и каталог. Ответ 403 или 422 роняет шаг — значит, ключ на сайте не найден; 429 и сбой сети — только предупреждение. Сайт в Bing Webmaster Tools подтверждён метатегом (`site.bing_site_verification`), карта сайта отправлена 07.12.2026.

**Bots, in short.** The freshness bot runs every `check.yml` check itself before opening its pull request, so "Approve and run" on that pull request is optional. The stats bot reads site visits from GoatCounter when the `GOATCOUNTER_TOKEN` secret is set. Every site deploy reports new, changed and removed pages to IndexNow (Bing, Yandex and others); the public key is `site.indexnow_key`.

## Движок Техтека / The Techteka engine

Авиатека — один из каталогов семьи Техтеки (вместе с Принтекой). Код сборки, сайта, сервера MCP и роботов общий и живёт в пакете [`techteka`](https://github.com/techteka/techteka); здесь остались данные (`data/`, `schema/`), шаблоны сайта (`web/*.html`, `web/calc.js`), калькуляторы (`*_mcp/calc.py`) и `*_mcp/teka.yaml` — всё, чем этот каталог отличается от соседей: имя, вид аппаратов, тексты страниц и описаний инструментов. Команды прежние: `python scripts/build_catalog.py`, `python web/build_page.py` и остальные — это тонкие обёртки над `teka build`, `teka site`, `teka bump`, `teka stats`, `teka freshness`, `teka indexnow`. Правка общего поведения (поиск, страницы, роботы) — запрос в `techteka/techteka`; правка текстов и данных — здесь. Версия движка закреплена в `pyproject.toml` (`techteka>=0.1,<0.2`): новая несовместимая версия движка не приходит сама.

Aviateka is one catalog of the Techteka family (with Printeka). The build, site, MCP server and bots live in the shared [`techteka`](https://github.com/techteka/techteka) package; this repo keeps the data (`data/`, `schema/`), site templates (`web/*.html`, `web/calc.js`), calculators (`*_mcp/calc.py`) and `*_mcp/teka.yaml` with everything that sets this catalog apart. The old commands still work as thin wrappers over `teka build`, `teka site`, `teka bump`, `teka stats`, `teka freshness`, `teka indexnow`. Shared behaviour is changed in `techteka/techteka`, texts and data here. The engine version is pinned in `pyproject.toml` (`techteka>=0.1,<0.2`).

## Разовая настройка / One-time setup

```bash
bash scripts/setup_repo.sh owner/name
```

Вручную: PyPI → Publishing → trusted publisher (репозиторий, `release.yml`, окружение `pypi`); в окружении `pypi` на GitHub не ограничивать ветки (или разрешить `main`); по желанию Zenodo → GitHub → включить репозиторий.

Если владелец или имя репозитория не `aviateka-org/aviateka`, заменить их во всех файлах:

```bash
grep -rl "aviateka-org/aviateka" --exclude-dir=.git . | xargs sed -i "s#aviateka-org/aviateka#OWNER/NAME#g"
grep -rl "io.github.aviateka-org/" --exclude-dir=.git . | xargs sed -i "s#io.github.aviateka-org/#io.github.OWNER/#g"
grep -rl "aviateka-org.github.io/aviateka" --exclude-dir=.git . | xargs sed -i "s#aviateka-org.github.io/aviateka#OWNER.github.io/NAME#g"
```

---

**English, in short.** Contributions arrive as free text through forms; maintainers turn them into catalog format (the strict second layer). Reply within a week, check the source, write both `ru` and `en`, credit the author, close with thanks. To release: `python scripts/bump.py --ru ... --en ...` (adds the changelog entry and bumps `pyproject.toml`, `server.json`, `CITATION.cff`; the freshness bot does it itself when cards change), run `python scripts/build_catalog.py`, merge into `main`. No tag needed: `release.yml` sees the version is not on PyPI yet and releases it (PyPI, MCP Registry, GitHub release tagged `vX.Y.Z`); unchanged versions are skipped. One-time setup: `scripts/setup_repo.sh`, a PyPI trusted publisher, optionally Zenodo.

## Каталоги MCP / MCP directories

Официальный каталог MCP обновляется сам при каждом выпуске (`release.yml`). Остальные каталоги наполняются вручную, и именно они приводят людей и агентов. Порядок:

1. **Glama** — войти на <https://glama.ai/mcp/servers> через GitHub (аккаунт хранителя из `glama.json`), «Add Server» → `https://github.com/aviateka-org/aviateka`. Glama сам соберёт сервер и проверит инструменты; файл `glama.json` подтверждает, кто хранитель. Адрес карточки: `https://glama.ai/mcp/servers/aviateka-org/aviateka`.

   **Сборка на Glama** (Admin → Dockerfile). Glama собирает сервер из исходников, а `aviateka_mcp/catalog.json` в git не хранится — его нужно собрать вторым шагом, иначе сервер падает при запуске с `FileNotFoundError: catalog.json`. Рабочие настройки (сборка и выпуск 0.18.0 на Glama прошли 07.12.2026):

   ```json
   Build steps:    ["uv sync", "uv run --with pyyaml --with jsonschema python scripts/build_catalog.py"]
   CMD arguments:  ["mcp-proxy", "--", "uv", "run", "aviateka-mcp"]
   ```

   После нового выпуска на PyPI: Admin → Repository → Sync Server, затем Admin → Dockerfile → Build и, если сборка зелёная, Create Release с тем же номером версии.

   **Glama build.** Glama builds from source and `catalog.json` is not in git, so a second build step must generate it (see the JSON above). After each PyPI release: Sync Server, Build, Create Release.
2. **awesome-mcp-servers** (punkpeye) — только после того, как карточка на Glama закреплена. Их правила (CONTRIBUTING, 12.2026): в README проекта должна быть обратная ссылка на карточку Glama — она уже есть, значок под заголовком README; запись — в раздел **«🚀 Aerospace & Astrodynamics»**, по алфавиту (мы встаём первыми); в описании запроса на слияние упомянуть эту обратную ссылку. Форк, одна строка, запрос на слияние. Строка:

```markdown
- [aviateka-org/aviateka](https://github.com/aviateka-org/aviateka) [![aviateka-org/aviateka MCP server](https://glama.ai/mcp/servers/aviateka-org/aviateka/badges/score.svg)](https://glama.ai/mcp/servers/aviateka-org/aviateka) 🐍 🏠 🍎 🪟 🐧 - Open catalog of aircraft design tools (114 codes: aero, stability, structures, WIG, rotorcraft, rockets) with workflows, a validation matrix against tests, a map of MCP servers for XFOIL/OpenVSP/AVL/SU2, and engineering calculators. `uvx aviateka-mcp`
```

   Подано 07.12.2026 от имени хранителя: https://github.com/punkpeye/awesome-mcp-servers/pull/22037 (бот поставил метки has-emoji, has-glama, valid-name; ждёт хранителя списка). / Filed 2026-12-07 as #22037.

   Текст запроса на слияние:

```text
Add aviateka-org/aviateka to Aerospace & Astrodynamics

Aviateka is an open, bilingual (EN/RU) catalog of aircraft-design tools exposed as an MCP server:
search 114 open codes by discipline, fidelity and aircraft type, get design workflows, a validation
matrix (how far codes were from wind-tunnel data, with sources), a map of MCP servers for XFOIL,
OpenVSP, AVL, SU2, TiGL, Aviary, flow5 and JSBSim, and simple engineering calculators.
Install: uvx aviateka-mcp. Listed in the official MCP Registry as io.github.aviateka-org/aviateka.

Glama backlink: the README links the Glama listing with its score badge, right under the title.
```

3. **mcp.so** — форма «Submit» на сайте (нужен вход). Название: Aviateka; ссылка: `https://github.com/aviateka-org/aviateka`; описание — первая фраза из запроса выше.
4. **Авиационные awesome-списки** — пока не подаём. `mahran-sayed/awesome-aerospace-engineering` прямо запрещает самопродвижение и не обновлялся с 07.2024. `awesomelistsio/awesome-aerospace-engineering` живой, но пишет, что отклоняет ранние проекты и добавленные ради продвижения. Вернуться, когда появятся внешние пользователи (звёзды, обращения, присланные сверки); строка для раздела «Aerospace Software and Tools»:

```markdown
- **[Aviateka](https://aviateka-org.github.io/aviateka/)** - Open catalog of aircraft design tools with workflows, a validation matrix against wind-tunnel data and an MCP server for AI agents.
```

The official MCP Registry updates itself on every release. Other directories are manual and they are what brings people and agents: Glama first (sign in with the maintainer's GitHub account listed in `glama.json`, Add Server), then awesome-mcp-servers (needs the Glama backlink in our README, already there; section Aerospace & Astrodynamics; entry and PR text above), then mcp.so. Aviation awesome lists: not yet — one forbids self-promotion, the other declines early-stage projects.

## MCP без установки / Remote MCP (Hugging Face Space)

> С июля 2026 Hugging Face требует платную подписку PRO (на 12.2026 — $9 в месяц) для новых Space на Docker и Gradio; бесплатны только статические. 07.12.2026 создание Space на бесплатном аккаунте хранителя было отклонено именно с этой причиной. Пока подписки нет, удалённым доступом служит выпуск на Glama (см. выше).
> Since July 2026 Hugging Face requires a PRO subscription for new Docker and Gradio Spaces; only static Spaces are free. Until there is one, the Glama release serves as remote access.

Файлы Space лежат в `deploy/hf-space/` (Dockerfile и карточка). Создать Space типа Docker на аккаунте хранителя, загрузить оба файла — Space соберёт образ из PyPI и поднимет сервер на `/mcp`. После нового выпуска на PyPI нажать в настройках Space «Factory rebuild», чтобы подтянуть версию. Проверка: `npx @modelcontextprotocol/inspector` с адресом `https://<space-host>/mcp`.

Space files are in `deploy/hf-space/`. Create a Docker Space on the maintainer's account and upload both files; it builds from PyPI and serves `/mcp`. After a PyPI release, use Factory rebuild in the Space settings.

## Сетевой адрес на Render / Remote address on Render

Файл `render.yaml` в корне — готовый Blueprint. В Render: New → Blueprint → репозиторий aviateka-org/aviateka. Сервис соберёт каталог из `data/` и поднимет сервер на `https://<имя>.onrender.com/mcp`; после каждого слияния в main пересобирается сам. Бесплатный тариф засыпает через 15 минут без вызовов и просыпается около минуты ([Render, free](https://render.com/docs/free)); перед подачей в каталог коннекторов Claude перевести на тариф без сна или на свою машину. Проверка на месте до выкладки: `python -m aviateka_mcp.server --http --host 0.0.0.0 --port 8765` и вызов с чужим заголовком Host — 07.12.2026 прошло (initialize, 14 инструментов, calculate).

Работает с 07.12.2026: Blueprint «aviateka», сервис aviateka-mcp, адрес https://aviateka-mcp.onrender.com/mcp; приложение Render на GitHub установлено на aviateka-org с доступом только к этому репозиторию. Адрес записан в `server.json` (`remotes`) и уходит в каталог MCP с каждым выпуском.

Live since 2026-12-07 at https://aviateka-mcp.onrender.com/mcp; listed in `server.json` `remotes`.

`render.yaml` is a ready Blueprint: Render → New → Blueprint → this repository. It builds the catalog from `data/`, serves `/mcp`, and redeploys on every merge to main. The free plan sleeps after 15 idle minutes; switch to an always-on plan before submitting to the Claude connectors directory.
