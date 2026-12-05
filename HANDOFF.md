# Handoff — текущее состояние

## Релизы (теги)
- `pre-1` — ФАЗА 0 + ФАЗА 1 (multi-source index, is_legacy, чек-суммы, payload-only/node_id).
- `pre-3-full` — Слой A: 23 MCP-инструмента + легаси-парсинг + токен-документация.
- `pre-4-cut` — обрезка многословных перечислений в docstring'ах.
- HEAD (`fd6eb57`) — instructions-роутинг + Literal-enum'ы + 7B-friendly docstring'и.

Запушено в https://github.com/axel-avb/mcp-1c-metadata (ветка `master`, дефолтная).

## Что сделано
- **ФАЗА 0** — индексация по `ОтчетПоКонфигурации.txt` (первичный источник).
- **XML-слои** — `xml_manifest.py` (манифест → дерево + `source_key`/`config_version`),
  `xml_config.py` (режимы), `xml_object.py` (`FormType` + легаси).
- **Легаси-формы** — git-субмодуль `v8_ordinary_unpack`; `parse_legacy_object` +
  `_collect_legacy_form_modules` извлекают BSL-код из `Form.bin` (1067 legacy-символов /
  56 legacy-модулей). Схема формы — в text-описании, в граф не раскладывается.
- **is_legacy** — глобальный `DefaultRunMode` + `FormType`; flat-колонка `nodes.is_legacy`.
- **Пообъектные чек-суммы** — `object_checksums`; `--object <имя>`.
- **Инкрементальность** — `payload_only`/`node_id_in_payload`; `--payload-only`/`--kind`.
- **Слой A (23 инструмента)** — метаданные (`get_metadata`, `inspect_metadata_object`,
  `get_metadata_object_structure`, `get_metadata_element_type`, `get_metadata_details`),
  поиск (`search_config`, `search_bsl_code`, `find_metadata_objects/elements/usages`),
  BSL (`get_bsl_modules`, `search_bsl_routines`, `get_bsl_routine_body`,
  `get_bsl_call_graph`, `get_symbol`, `get_callers/callees`), служебные
  (`list_objects`, `get_object_elements`, `get_references`, `reindex`, `reindex_status`,
  `graph_stats`).
- **7B-дружелюбность** — `instructions`-роутинг (задача → инструмент), `Literal`-enum'ы
  в schema (9 тулзов), docstring'и с «USE / что НЕ делать».

## Текущее состояние индекса
- SQLite: 30062 узла / 43254 ребра (2975 объектов + 22785 элементов + 133 модуля +
  3046 символов; после легаси-парсера — ещё 56 legacy-модулей / 1067 legacy-символов).
- Qdrant: object 2975/2975, element 22785/22785, symbol 3045/3046.
  Один дубль-ID (`Печать` в `Документ.Протокол` — условная компиляция `#Если/#Иначе`).

## Известные ограничения (см. PLAN.md §12)
- **Объекты вне `.txt`** (бизнес-процессы, общие модули/формы, веб-сервисы) — есть
  module/symbol, нет object-узла и `HAS_MODULE`.
- **Схема легаси-форм** — код извлекается, но элементы управления не раскладываются в граф.
- **Qdrant RAM** — 6 КБ/вектор (1536 dims); для ЕРП 2.x — десятки ГБ.
- **Условная компиляция** (`#Если/#Иначе`) не раскрывается → возможны дубли-ID символов.
- **Расход токенов** — `tools/list` на 23 инструмента ≈ 21.7K символов (~5.4K токенов).

## Инфраструктура
- Эмбеддер `192.168.31.34:8081` (`jina-code-embeddings-1.5b-GGUF`, dim 1536).
- Qdrant `192.168.31.31:6333`.
- Реранкер `192.168.31.34:8082` (`jina-reranker-v2-base-multilingual-GGUF`).

## Флаги/переменные
| Флаг | Назначение |
|---|---|
| `payload_only` / `ONEC_PAYLOAD_ONLY` / `--payload-only` | обновить payload без переэмбеддинга |
| `node_id_in_payload` / `ONEC_NODE_ID_IN_PAYLOAD` | хранить `node_id` в payload |
| `--kind {object,element,symbol}` | эмбеддить только один слой |
| `--object <имя>` | переиндексировать один объект |

## Пауза / TODO
1. Дополнить `.txt` отсутствующими типами объектов (business_process/common_module) из манифеста.
2. Полный переэмбеддинг legacy-символов в Qdrant после смены парсера.

## Дорожная карта инструментария (PLAN.md §13)
- **Слой A** — ✅ реализован (23 инструмента).
- **Слой B** — с усилиями: интеграция `predefined_parser`, `event_subscription_parser`,
  `role_rights_parser` → `find_predefined_values`, `get_event_subscriptions`,
  `get_access_rights`.
- **Слой C** — отложено: extension diff, form structure/links, dependency paths.

## Замечания по репозиторию
- Git author: `Alexey V. Barnukoff <239055699+axel-avb@users.noreply.github.com>` (noreply).
- Токен из `.git_creditionals.md` — только в `.gitignore` и remote URL; не коммитится.
- Клонирование с субмодулем: `git clone --recurse-submodules` (или `git submodule update --init`).
