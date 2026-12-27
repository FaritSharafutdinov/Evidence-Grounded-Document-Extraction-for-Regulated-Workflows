# EXP-16–22 · разбор рецензий DeepSeek и Muse Ember 1.1

25 декабря 2026. Только dev. Локальный пересчёт из сохранённых данных без вызовов моделей. [Реестр](../../results/claims_audit.md) · [Код](../../src/analysis/experiment_claims.py)

| Замечание | Проверка и решение |
|---|---|
| DeepSeek 1 | TASK-083 без аргумента действительно падал. Теперь по умолчанию dev, есть pilot и справка argparse. Проверены оба режима. |
| DeepSeek 2 | Семь ответов не разобрались. У всех 120 запросов есть сохранённый текст. Ошибка парсинга не означает сбой генерации. В EXP-17 разделены валидность JSON, строгая схема и итог парсера. |
| DeepSeek 3 | Согласен с ограничениями. Повторно проверены TASK-082–088, включая обе дополнительные ветви TASK-086. Первичные журналы повторной проверки лежат рядом в 082–088.txt. |
| Muse 1 | В прежнем реестре ни одна из 29 проверок не сверяла README этой серии. Весь протокол также требует критики. Добавлены семь групп проверок по выбранным утверждениям. Пересчёт и сверка текста запускаются по умолчанию. Прохождение не гарантирует корректности каждого предложения или будущего письма. |
| Muse 2 | Перенос MLX на bf16 остаётся открытым. Утверждение о разном доступе к странице ошибочно. [Исходный M5](../../src/extraction/methods.py#L825) и [локальный вызов](../../src/analysis/m5_after_prompts.py) проверяют предложенную цитату. Для EXP-19 входной контракт известен из кода, исходных ответов сервера нет. [План IDH](../TASK-088/idh/README.md) покрывает M1. Для EXP-21 понадобятся также новые вызовы M5 на выходах реплики. |
| Muse 3 | Пять ошибок выбраны по исходу. Для 19 полей критерии зависят от gold, типа доказательства и частотной метки, успех M1 в условие не входит. Анализ разведочный. Уточнены заголовки и происхождение примеров. В EXP-22 разница в отслеживании обоих чисел на OCR связана только с 04. Это не исчерпывает наблюдения по цитатам. |
| Muse 4 | Приватные входы действительно нужны. Собран локальный архив, см. ниже. Для EXP-16/19 доступны предсказания, для M5 также журнал вызовов. Возможность найти другие копии исходных ответов на сервере неизвестна. |
| Muse 5 | [Фильтр](../../src/analysis/m5_page_check.py) и оценщик используют occurs_on_page. Ограничение уже указано. Потеря SV содержательна, нулевая потеря joint не служит независимой валидацией. Фильтр оставлен диагностическим. |
| Muse 6 | [Отдельная рецензия](../../steering/reviews/2026-12-25-critic-exp16-bootstrap.md) и пересчёт подтвердили границы. Изменены подписи и тесты. |
| Muse 7 | Для CAS полные тройки отсутствовали на native у 09, 18, 19, на OCR у 02, 03, 18. Пересечение полных наборов равно 15. Уточнён README. Доли 2/17 и 4/17 относятся к разным наборам. |

## Offline replay

Use the repository root, project Python environment, the same dev gold, PDFs and OCR layers, source files, reports and derived results. The supplementary archive contains private dev text. Keep it offline and outside Git. It contains 908 MLX records, 12 frozen prediction files, two M5 call ledgers and five tokenizer files. No weights or canonical raw completions. It supports rescoring rather than inference.

To restore missing inputs into a matching checkout, place the private archive under farit/data. Existing files are preserved. Stop on any checksum error.

```sh
unzip -n farit/data/exp16-22-private.zip
shasum -a 256 -c farit/logs/TASK-096/private.sha256 &&
FARIT_REPLAY_TOKENIZER="$PWD/farit/data/replay-tokenizer" ~/ds_env/bin/python -B farit/src/analysis/experiment_claims.py
```

The general pre-send command is `~/ds_env/bin/python -B farit/src/analysis/claims_audit.py`. Set the same tokenizer variable when the HF snapshot is unavailable. The general gate additionally depends on legacy local documents and corpus artifacts. Missing inputs block verification. To regenerate the archive and manifest from the original reviewed files and pinned HF snapshot use [pack.py](pack.py). Do not regenerate the manifest to resolve a mismatch.

The archive passed ZIP integrity checks. All SHA-256 values matched the local inputs with the extracted tokenizer. The full gate passed with an empty HF home and offline mode. A clean checkout on a second machine has not been tested.
