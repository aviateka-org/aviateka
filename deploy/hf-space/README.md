---
title: Aviateka MCP
emoji: ✈️
colorFrom: blue
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
license: mit
short_description: Open aircraft-design tools catalog as a remote MCP server
---

# Авиатека — MCP без установки / Aviateka — MCP with nothing to install

Открытый каталог инструментов проектирования летательных аппаратов, экранопланов и судов на подводных крыльях: карточки программ, рабочие цепочки, таблица сверки с опытом и инженерные калькуляторы. Здесь он работает как удалённый MCP-сервер: подключите адрес — ставить ничего не нужно.

An open catalog of design tools for aircraft, WIG craft and hydrofoils: tool cards, workflows, a validation matrix and engineering calculators, served here as a remote MCP server. Add the address — nothing to install.

**Адрес / Endpoint:** `https://SPACE_HOST/mcp` (streamable HTTP; `SPACE_HOST` — адрес этого Space вида `owner-name.hf.space` / this Space's host)

- claude.ai, Claude Desktop и другие клиенты с удалённым MCP: добавить свой коннектор (custom connector) с этим адресом / add a custom connector with this endpoint.
- Клиенты только со stdio / stdio-only clients: `npx mcp-remote https://SPACE_HOST/mcp`.
- Локально без сети / locally: `uvx aviateka-mcp`.

Бесплатный Space засыпает после двух суток без обращений; первый запрос после сна идёт около полуминуты. / A free Space sleeps after 48 h idle; the first request after that takes about half a minute.

Сайт / Site: <https://aviateka-org.github.io/aviateka/> · Код / Code: <https://github.com/aviateka-org/aviateka> (MIT; данные / data CC BY 4.0)
