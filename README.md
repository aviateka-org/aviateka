# Авиатека / Aviateka

<!-- mcp-name: io.github.aviateka-org/aviateka -->

[![PyPI](https://img.shields.io/pypi/v/aviateka-mcp?label=PyPI)](https://pypi.org/project/aviateka-mcp/) [![Проверка / Check](https://github.com/aviateka-org/aviateka/actions/workflows/check.yml/badge.svg)](https://github.com/aviateka-org/aviateka/actions/workflows/check.yml) [![Data: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-lightgrey)](LICENSE-DATA.md) [![Code: MIT](https://img.shields.io/badge/code-MIT-lightgrey)](LICENSE) [![aviateka MCP server](https://glama.ai/mcp/servers/aviateka-org/aviateka/badges/score.svg)](https://glama.ai/mcp/servers/aviateka-org/aviateka)

**Открытая библиотека инструментов для проектирования летательных аппаратов всех видов: самолётов и винтокрылых, тканевых аппаратов и аэростатов, дирижаблей, гидросамолётов, экранопланов и судов на подводных крыльях, сверхзвуковых и спускаемых аппаратов, гражданских ракет.** Для людей — страница с картой, для ИИ-агентов — MCP-сервер. Данные на русском и английском.

**An open library of design tools for flying craft of every kind: aircraft and rotorcraft, fabric craft and balloons, airships, seaplanes, WIG and hydrofoil craft, high-speed and entry vehicles, civil rockets.** A chart page for people and an MCP server for AI agents. Data in Russian and English.

- О проекте / About: <https://aviateka-org.github.io/aviateka/>
- Каталог / Catalog: <https://aviateka-org.github.io/aviateka/catalog.html>
- Лёгкий каталог для телефона / Light catalog for phones: <https://aviateka-org.github.io/aviateka/lite.html>
- Все инструменты списком / All tools as a list: <https://aviateka-org.github.io/aviateka/tools/>
- Для ИИ-агентов / For AI agents: [llms.txt](https://aviateka-org.github.io/aviateka/llms.txt), [data.json](https://aviateka-org.github.io/aviateka/data.json), `uvx aviateka-mcp`, запись в [каталоге MCP](https://registry.modelcontextprotocol.io/v0/servers?search=aviateka) / [MCP Registry](https://registry.modelcontextprotocol.io/v0/servers?search=aviateka) entry `io.github.aviateka-org/aviateka`
- Как помочь / Contribute: [CONTRIBUTING.md](CONTRIBUTING.md)
- Журнал версий / Changelog: [CHANGELOG.md](CHANGELOG.md)

## Что внутри / What is inside

| Раздел | Section | Где / Where |
|---|---|---|
| Карточки 131 программы: аэродинамика, профили, винты, устойчивость, моделирование полёта, конструкция, аэроупругость, оптимизация, гидродинамика, раскрой ткани, шум, выбросы и климат, системы и требования | Cards for 131 tools across aero, airfoils, propulsion, stability, flight simulation, structures, aeroelasticity, MDO, hydrodynamics, fabric patterns, noise, emissions & climate, systems engineering | `data/tools/` |
| 32 рабочие цепочки: с чего начать и чем проверить | 32 workflows: where to start and how to check | `data/workflows.yaml` |
| Таблица сверки: насколько программы совпали с опытом | Validation matrix: how well codes matched measurements | `data/validation.yaml` |
| Серверы MCP для самих программ (XFOIL, OpenVSP, AVL, SU2, TiGL, Aviary, flow5, JSBSim и др.): что поставить, жив ли, как проверен — [страница](https://aviateka-org.github.io/aviateka/mcp-servers.html) | MCP servers for the programs themselves: what to install, alive or not, how checked — [page](https://aviateka-org.github.io/aviateka/mcp-servers.html) | поле `mcp` в `data/tools/` |
| Задачи-эталоны: три случая с открытыми опытными данными, ответы идут в таблицу сверки — [страница](https://aviateka-org.github.io/aviateka/tasks.html) | Benchmark tasks: three cases with open test data; answers join the validation matrix — [page](https://aviateka-org.github.io/aviateka/tasks.html) | `data/tasks.yaml` |
| Частые вопросы с короткими ответами из каталога — [страницы](https://aviateka-org.github.io/aviateka/q/index.html) | Common questions with short answers from the catalog — [pages](https://aviateka-org.github.io/aviateka/q/index.html) | `data/questions.yaml` |
| 24 пустые ниши с разметкой «окно» и «запрещено» | 24 gaps marked "window" or "forbidden" | `data/gaps.yaml` |
| Эталонные цифры, термины, кейс «Стриж» | Reference numbers, glossary, the Strizh case | `data/` |
| Классификатор летательных аппаратов: 9 ветвей, 34 листа, покрытие каталога по каждому, сквозные признаки, деление у ИКАО, FAA, EASA, РФ и ИМО | Craft classifier: 9 branches, 34 leaves, catalog coverage of each, facets, ICAO, FAA, EASA, Russian and IMO splits | `data/classifier.yaml` |
| Порядок разработки малой командой: этапы с воротами, способы проверки, порядок доработки, карточка испытания, 11 стандартов-источников с датой и доступом | Development process for small teams: stages with gates, verification methods, change procedure, test card, 11 source standards with date and access | `data/process.yaml` |
| Калькуляторы: атмосфера до 86 км, Рейнольдс и Мах, сваливание, нагрузка на крыло, подобие по Фруду, кавитация, спуск на парашюте, подъёмная сила аэростата, мощность висения винта, запас скорости ракеты, нагрев при входе в атмосферу | Calculators: atmosphere to 86 km, Reynolds and Mach, stall, wing loading, Froude scaling, cavitation, parachute descent, balloon lift, rotor hover power, rocket delta-v, entry heating | `aviateka_mcp/calc.py`, `web/calc.js` |

## Что спросить у агента / What to ask your agent

Подключите сервер (ниже) и спросите своими словами / Connect the server (below) and ask in your own words:

- «Чем посчитать крыло экраноплана у воды и чем проверить результат?» / "Which open tool models a WIG wing near water, and how do I check it?"
- «Подбери программы для устойчивости бесхвостки на этапе эскиза» / "Pick tools for flying-wing stability at the sketch stage"
- «Какая скорость сваливания у 150 кг при 10 м² и CLmax 1,2?» / "Stall speed for 150 kg, 10 m², CLmax 1.2?"
- «Когда начнётся кавитация у подводного крыла на 60 км/ч и глубине 0,5 м?» / "When does a hydrofoil start to cavitate at 60 km/h and 0.5 m depth?"
- «Насколько VLM совпадает с продувками для крыла с низким удлинением?» / "How well does VLM match wind-tunnel data for low-aspect-ratio wings?"
- «Каких открытых инструментов не хватает для винтокрылых?» / "Which open tools are missing for rotorcraft?"

## Примеры в Colab / Colab examples

Запускаются в браузере, без установки / Run in the browser, nothing to install:

| Пример / Example | |
|---|---|
| Подводное крыло: поляра профиля (NeuralFoil) → скорость начала кавитации / Hydrofoil: section polar (NeuralFoil) → cavitation onset speed | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/aviateka-org/aviateka/blob/main/notebooks/01_hydrofoil_cavitation.ipynb) |
| Крыло у воды: прирост подъёмной силы и падение индуктивного сопротивления (вихревая решётка с зеркалом) и сверка с опытом / Wing near water: lift gain and induced-drag drop (mirror-image VLM), checked against tests | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/aviateka-org/aviateka/blob/main/notebooks/02_wig_ground_effect.ipynb) |
| Бесхвостка: нейтральная точка, центровка и балансировка при разной крутке / Flying wing: neutral point, CG and trim versus washout | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/aviateka-org/aviateka/blob/main/notebooks/03_flying_wing_stability.ipynb) |
| Квадрокоптер: мощность висения, диаметр винта и время полёта / Quadcopter: hover power, propeller size and flight time | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/aviateka-org/aviateka/blob/main/notebooks/04_quadcopter_hover.ipynb) |
| Парашют: размер купола, снижение и снос, выкройка клина / Parachute: canopy size, descent and drift, gore pattern | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/aviateka-org/aviateka/blob/main/notebooks/05_parachute.ipynb) |

## MCP-сервер / MCP server

**Без установки / Nothing to install:** `https://aviateka-mcp.onrender.com/mcp` (streamable HTTP). В Claude: Настройки → Коннекторы → Добавить свой коннектор, вставить адрес; или по ссылке / In Claude, add it as a custom connector, or follow [this link](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=Aviateka&connectorUrl=https%3A%2F%2Faviateka-mcp.onrender.com%2Fmcp). Бесплатный хостинг засыпает через 15 минут без вызовов: первый ответ после паузы — около минуты. / Free hosting sleeps after 15 idle minutes: the first answer after a pause takes about a minute.

Своя копия / Run your own:

```bash
uvx aviateka-mcp            # или / or: pip install aviateka-mcp && aviateka-mcp
aviateka-mcp --http --port 8000
```

Claude Desktop, Cursor и другие клиенты MCP / and other MCP clients:

```json
{ "mcpServers": { "aviateka": { "command": "uvx", "args": ["aviateka-mcp"] } } }
```

14 инструментов MCP / 14 MCP tools: `search_tools`, `get_tool`, `find_workflows`, `list_gaps`, `list_benchmarks`, `get_validation`, `glossary`, `get_case`, `get_classifier`, `get_process`, `get_taxonomy`, `get_changelog`, `how_to_contribute` и / and `calculate` — 11 калькуляторов по имени / 11 calculators by name (`calculate(name="help")`). Все инструменты только читают каталог; длинные разделы сначала отдают оглавление; язык ответа — язык запроса. Список инструментов с инструкциями занимает около 3,5 тыс. токенов в контексте агента. / All tools only read the catalog; long sections answer with an outline first; answers follow the query language. The tool list with instructions costs about 3.5k tokens of agent context. Работает с официальным MCP SDK 1.x и 2.x. / Works with the official MCP SDK 1.x and 2.x.

Примеры запросов / Example prompts (проверены на сервере 15.12.2026 / checked against the server):

1. «Какие открытые программы подходят для профиля крыла на малых числах Рейнольдса?» / “Which open programs suit a wing airfoil at low Reynolds numbers?” → `search_tools`
2. «С чего начать проект планера: какие программы и в каком порядке?» / “Where do I start designing a glider: which programs, in what order?” → `find_workflows`
3. «Какая скорость сваливания у модели 2 кг с крылом 0,4 м² при CLmax 1,1?» / “What is the stall speed of a 2 kg model with a 0.4 m² wing and CLmax 1.1?” → `calculate` (8,53 м/с / m/s)
4. «Насколько XFOIL ошибается в максимуме подъёмной силы?» / “How far off is XFOIL on maximum lift?” → `get_validation` (+17 %)

Подключение по шагам — [connect.html](https://aviateka-org.github.io/aviateka/connect.html); что сервер хранит и чего не хранит — [privacy.html](https://aviateka-org.github.io/aviateka/privacy.html). / Step-by-step connection: [connect.html](https://aviateka-org.github.io/aviateka/connect.html); what the server keeps: [privacy.html](https://aviateka-org.github.io/aviateka/privacy.html).

## Из исходников / From source

```bash
git clone https://github.com/aviateka-org/aviateka && cd aviateka
pip install jsonschema -e .        # движок techteka ставится сам / the techteka engine comes as a dependency
python scripts/build_catalog.py      # data/ → aviateka_mcp/catalog.json
python web/build_page.py             # → web/dist/index.html (о проекте), catalog.html, data.json
python tests/test_mcp.py             # сквозная проверка / end-to-end test
```

## Как это развивается / How it grows

Люди присылают инструменты, исправления и свои расчёты через формы — Git не нужен. Хранители переводят вклад в формат каталога со ссылкой на источник. Раз в неделю робот обновляет даты последних коммитов и проверяет ссылки, а итог присылает запросом на слияние.

People send tools, corrections and their own calculations through forms — no Git needed. Maintainers turn each contribution into catalog format with a source link. Once a week a bot refreshes last-commit dates and checks links, and proposes the result as a pull request.

## Лицензии / Licences

Код — [MIT](LICENSE). Данные — [CC BY 4.0](LICENSE-DATA.md): берите что угодно, только укажите источник.

Code — [MIT](LICENSE). Data — [CC BY 4.0](LICENSE-DATA.md): use anything, just credit the source.

## Как цитировать / How to cite

См. / See [CITATION.cff](CITATION.cff).
