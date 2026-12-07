Образцы ответов pypistats, каталога MCP и GitHub (сокращённые, 30.11–06.12.2026) для проверки `scripts/collect_stats.py --offline` без сети.
Sample API responses (trimmed, 30 Nov – 6 Dec 2026) to test `scripts/collect_stats.py --offline` without network.

`goat_total.json` и `goat_hits.json` — придуманные образцы ответа GoatCounter в том виде, как его ждёт сборщик; настоящий формат сверить на первом прогоне с токеном (сборщик разбирает ответ мягко и при сбое пишет `goatcounter` в `failed`).
`goat_total.json` and `goat_hits.json` are made-up GoatCounter responses in the shape the collector expects; check the real format on the first run with a token (the collector parses leniently and lists `goatcounter` under `failed` if it cannot).
