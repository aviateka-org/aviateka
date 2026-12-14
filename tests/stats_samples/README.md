Образцы ответов pypistats, каталога MCP и GitHub (сокращённые, 30.11–06.12.2026) для проверки `scripts/collect_stats.py --offline` без сети.
Sample API responses (trimmed, 30 Nov – 6 Dec 2026) to test `scripts/collect_stats.py --offline` without network.

`goat_total.json` и `goat_hits.json` — придуманные образцы ответа GoatCounter в том виде, как его ждёт сборщик; настоящий формат сверить на первом прогоне с токеном (сборщик разбирает ответ мягко и при сбое пишет `goatcounter` в `failed`).
`goat_total.json` and `goat_hits.json` are made-up GoatCounter responses in the shape the collector expects; check the real format on the first run with a token (the collector parses leniently and lists `goatcounter` under `failed` if it cannot).

`discussions.json` — образец ответа GraphQL на запрос обсуждений в том виде, как его ждёт сборщик: одно приветственное обсуждение, время создания приблизительное. Настоящий ответ сверить на первом прогоне (при ошибке сборщик пишет `discussions` в `failed` и печатает текст ошибки GraphQL).
`discussions.json` is a sample GraphQL response for the discussions query in the shape the collector expects: one welcome discussion, creation time approximate. Check the real response on the first run (on error the collector lists `discussions` under `failed` and prints the GraphQL error).
