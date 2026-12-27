# TASK-097 · Проверка M5 на подменах и ошибках чтения таблиц

25 декабря 2026 · [Интерактивный разбор](../../results/explorer_probes.html) · [Основной протокол](design.md) · [Последующие проверки](followup.md)

## Что измерялось

| Опыт | Единица анализа | Как понимать результат |
|---|---|---|
| [EXP-23](../../experiments/EXP-23-crossed-evidence/README.md) | Пара названия с цитатой | На искусственной подмене ответ отсутствует в тексте. На настоящих выходах M1 ошибка границ поля может быть буквально воспроизведена в цитате. |
| [EXP-24](../../experiments/EXP-24-cas-owner/README.md) | Позиция ингредиента или контрольное вещество | Номер может присутствовать в документе и принадлежать другому объекту. Четыре условия для каждого случая. |
| [EXP-25](../../experiments/EXP-25-owner-swap/README.md) | Два запроса с противоположными подписями | Требуются оба правильных решения. Перестановка строк отдельно проверяет зависимость от позиции. |
| [EXP-26](../../experiments/EXP-26-owner-transfer/README.md) | Одинаковые сообщения для двух моделей | Все случаи EXP-24 и каждый пятый номер из отсортированного списка EXP-25. Чат-шаблоны и поколения моделей различаются. |
| [EXP-27](../../experiments/EXP-27-page-orders/README.md) | Кандидат, одобренный M5 | Проверка страницы зависит от порядка извлечения текста. Использован отдельный сохранённый результат bf16. Сервер не запускался. |

Новые вычисления ограничены dev. Проектные эталоны, протокол M5, M1 и исходные результаты S4 не изменены. Время в отчётах — сумма задержек генерации из бэкенда без загрузки модели, подготовки входов и верификации. Показаны токены по сохранённому тексту шаблона и ответа без добавления специальных токенов при повторной токенизации. На стороне модели не измерялись служебные токены завершения. Расход запросов Codex в эти величины не входит.

## Повторная проверка

Запуск из корня проекта в окружении с фиксированной версией PyMuPDF. Нужны данные dev, сохранённые результаты, приватные запросы EXP-17/21 и архивы M5. [Архив прошлых опытов](../TASK-096/README.md) и дополнение `farit/data/exp23-26-private.zip` содержат приватные тексты. Они остаются вне Git. При восстановлении в другом локальном рабочем каталоге можно распаковать дополнение командой `unzip -n farit/data/exp23-26-private.zip`. Сверить файлы по [контрольным суммам](private.sha256). Для новой генерации и пересчёта токенов нужны соответствующие локальные снимки моделей и токенизаторов.

```sh
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
P=~/ds_env/bin/python
shasum -a 256 -c farit/logs/TASK-097/private.sha256
$P -B farit/logs/TASK-097/verify.py
$P -B farit/logs/TASK-097/verify_names.py
$P -B farit/logs/TASK-097/verify_transfer.py
$P -B farit/logs/TASK-097/verify_orders.py
$P -B farit/logs/TASK-097/verify_tokens.py
$P -B farit/src/analysis/claims_audit.py
$P -B farit/src/research_explorer/build.py --check
node farit/logs/TASK-097/check.cjs
```

Пересборка производных данных по сохранённым запросам без инференса

```sh
P=~/ds_env/bin/python
$P -B farit/src/analysis/m5_probes.py replay
$P -B farit/src/analysis/owner_swap.py replay
$P -B farit/src/analysis/owner_transfer.py replay
$P -B farit/src/analysis/cas_replay.py
$P -B farit/src/analysis/cas_survivors.py
$P -B farit/src/analysis/name_replay.py
$P -B farit/src/analysis/report_probes.py
$P -B farit/src/analysis/page_orders.py
$P -B farit/src/research_explorer/build.py --offline
```

Режим `generate` первых трёх скриптов создаёт недостающие записи на локальной GPU. Повторный запуск с полным кэшем проверяет сохранённые данные. Он не подтверждает воспроизводимость повторной генерации с пустым кэшем.
