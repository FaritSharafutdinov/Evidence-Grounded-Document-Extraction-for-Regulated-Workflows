"""Render the already completed local TAC runs; performs no model calls."""
from pathlib import Path
import hashlib
import html
import json

ROOT=Path(__file__).resolve().parents[3]
LOG=ROOT/'farit/logs/TASK-034'
OUT=ROOT/'farit/results'

def read(p):return json.loads(p.read_text())
def esc(x):return html.escape(str(x))

def main():
    requests=read(ROOT/'farit/data/tac_local_smoke_20261101/requests.json')
    scores={'v1':{r['case_id']:r for r in read(LOG/'scores.json')},'v2':{r['case_id']:r for r in read(LOG/'v2/scores.json')}}
    summaries={'v1':read(LOG/'summary.json'),'v2':read(LOG/'v2/summary.json')}
    notes=read(LOG/'case-readback.json')['notes'];cards=[];mdrows=[];files=[]
    for req in requests:
        cid=req['case_id'];s1=scores['v1'][cid];s2=scores['v2'][cid]
        text=esc(req['paragraph']['marked_text']).replace('&lt;reaction_anchor&gt;','<mark>').replace('&lt;/reaction_anchor&gt;','</mark>')
        gold=''.join(f'<li>{esc(rt)} → {esc(qt)}: <code>{esc(q)}</code></li>' for rt,qt,q in s1['gold_links']) or '<li>Нет native gold links</li>'
        panels=[]
        for v in ['v1','v2']:
            folder=LOG/('v2' if v=='v2' else '');raw=read(folder/'responses'/(cid+'.json'));s=scores[v][cid]
            state='Совпадение typed-text gold' if s['typed_qualifier_text_exact'] else 'Расхождение с typed-text gold' if s['valid_schema'] else 'Невалидная структура / обрыв'
            short=''.join(f'<li>{esc(rt)} → {esc(qt)}: <code>{esc(q[:150])}{"…" if len(q)>150 else ""}</code></li>' for rt,qt,q in s['predicted_links']) or '<li>Пустой список' + (' / структура не разобрана' if not s['valid_schema'] else '')+'</li>'
            panels.append(f'<section><h3>{v}: {state}</h3><ul>{short}</ul><p>{esc(notes[cid][v])}</p><p class="meta">finish={esc(raw.get("finish_reason"))}; generated tokens={raw.get("generation_tokens")}</p><details><summary>Полный исходный ответ модели</summary><pre>{esc(raw["raw_text"])}</pre></details></section>')
            files.append(folder/'responses'/(cid+'.json'))
        cards.append(f'<article id="{cid}" data-mismatch="{str(not s2["typed_qualifier_text_exact"]).lower()}"><h2>{cid} · {esc(req["messages"][1]["content"] and json.loads(req["messages"][1]["content"])["target_drug"])}</h2><p class="context">{text}</p><h3>Gold: typed qualifier texts</h3><ul>{gold}</ul><div class="panels">{"".join(panels)}</div></article>')
        mdrows.append(f'| {cid} | {"match" if s1["typed_qualifier_text_exact"] else "mismatch" if s1["valid_schema"] else "invalid"} | {"match" if s2["typed_qualifier_text_exact"] else "mismatch" if s2["valid_schema"] else "invalid"} | {notes[cid]["category"]} |')
    html_page='''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TAC: локальный smoke — реальные ответы</title><style>body{font:16px/1.6 system-ui;max-width:1150px;margin:30px auto;padding:0 20px;background:#f3f5f8;color:#1b293d}article{background:white;border:1px solid #d3dce7;padding:23px;border-radius:12px;margin:22px 0}h1{line-height:1.25}h2{font-size:21px}h3{font-size:16px}.context{white-space:pre-wrap;font-family:Georgia,serif;line-height:1.8;border-left:4px solid #7d95b9;padding-left:15px}mark{background:#d7e8ff;color:inherit}.panels{display:grid;grid-template-columns:1fr 1fr;gap:24px}.panels section{min-width:0;border-top:2px solid #cdd7e3}pre{font:12px/1.5 monospace;white-space:pre-wrap;overflow-wrap:anywhere;background:#f2f4f8;padding:12px;max-height:420px;overflow:auto}.meta{font-size:12px;color:#56667b}.note{background:#fff1ca;border-radius:8px;padding:14px}input{font:inherit;padding:7px}header{position:sticky;top:0;background:#f3f5f8;padding:12px 0;border-bottom:1px solid #cad5e3}li{overflow-wrap:anywhere}@media(max-width:800px){.panels{grid-template-columns:1fr}}</style>
<h1>TAC: первый локальный smoke</h1><p>Реальные ответы cached Qwen3.5-2B MLX 4-bit. Десять уже просмотренных training anchors. Реакция и её абзац заданы; model input не содержит gold. Это development diagnostic, не каноническая bf16-оценка.</p>
<p class="note">v1 — исходная фиксированная инструкция. v2 — уточнение enum после чтения v1 на тех же случаях. Это post-hoc prompt development, не независимое улучшение. Gold match здесь означает совпадение typed qualifier texts, а не semantic support или правильность всего извлечения.</p>
<p>Начни с TAC-006 (формат), TAC-004 (потерянные qualifiers), TAC-011 (соседние реакции как Severity). Синий — заданная реакция. Два спорных случая TASK-033 не запускались.</p><header><input id="q" placeholder="Case ID или слово"><label><input type="checkbox" id="bad"> Только расхождения v2</label><span id="n"></span></header>'''+''.join(cards)+'''<p>Все исходные ответы сохранены, включая повторы и обрывы. Ни одного исправляющего model call; v1 не заменён v2. Browser visual QA не заявляется; файл автономный, без внешних ресурсов.</p><script>function f(){const q=document.getElementById('q').value.toLowerCase(),b=document.getElementById('bad').checked;let n=0;document.querySelectorAll('article').forEach(c=>{const ok=c.textContent.toLowerCase().includes(q)&&(!b||c.dataset.mismatch==='true');c.hidden=!ok;if(ok)n++});document.getElementById('n').textContent=' Показано: '+n}document.getElementById('q').addEventListener('input',f);document.getElementById('bad').addEventListener('change',f);f()</script></html>'''
    (OUT/'tac_local_smoke_20261101.html').write_text(html_page)
    s1,s2=summaries['v1'],summaries['v2']
    totals={'model_calls':s1['model_calls_recorded']+s2['model_calls_recorded'],'prompt_tokens':s1['prompt_tokens']+s2['prompt_tokens'],
        'completion_tokens':s1['completion_tokens']+s2['completion_tokens'],
        'sum_generation_wall_s':s1['sum_generation_wall_s']+s2['sum_generation_wall_s'],
        'model_load_hash_wall_s':read(LOG/'runtime.json')['model_load_and_hash_wall_s']+read(LOG/'v2/runtime.json')['model_load_and_hash_wall_s'],
        'sum_full_invocation_wall_s':read(LOG/'run-completion.json')['observed_wall_s_this_invocation']+read(LOG/'v2/run-completion.json')['observed_wall_s_this_invocation'],
        'scope':'All 20 fresh generations including failed/truncated outputs; observed local runtime, not a speed benchmark or remote/API cost.'}
    (LOG/'combined-cost.json').write_text(json.dumps(totals,indent=2)+'\n')
    report=f'''# TAC: локальный development smoke — что удалось выяснить

1 ноября 2026. SDS остаётся основным экспериментальным setting. Это первый ограниченный диагностический прогон, не канонический bf16 benchmark.

**Полезный результат:** runner и output contract работают на реальной модели, но качество генерации/соблюдение TAC inventory пока мешает чисто измерить scope. Есть конкретный кандидат на потерю qualifiers в отрицательном событии; нельзя объявлять все failures reasoning/grounding errors или обосновывать ими новую архитектуру.

[Реальные ответы рядом с gold](tac_local_smoke_20261101.html) · [Исходный case audit](tac_scope_manual_review_20261101.md) · [Подготовленный, не запущенный bf16 handoff](tac_hub_handoff_20261101.zip)

## Что запускалось

- Cached `mlx-community/Qwen3.5-2B-MLX-4bit`, snapshot `93760be4f1f69842a46bc13dbdc0f19e291392a3`, MLX 0.32.3 / mlx-lm 0.32.0, Apple GPU. Weight SHA в runtime.json. Это **dev-only по DEC-007**, не сопоставимо напрямую с каноническими SDS numbers.
- Десять primary training anchors TASK-033; alias TAC-002 и спорный TAC-008 не запускались. Уже просмотренный, целенаправленно подобранный набор, записи зависимы по документам.
- Чтобы не заставлять модель считать абсолютные character offsets, дан anchor-marked paragraph, выбранный только по anchor и paragraph breaks. Это **новая узкая версия подзадачи**, а не Task-033 full-Section exact-offset evaluation.
- Выход: relation_type / qualifier_type / quote_parts. Prepare и run не читают gold. Gold читается отдельной score-фазой после сохранения raw responses. Проверяется точное множество typed qualifier texts; ordered literal placements проверяются отдельно, несколько возможных позиций не выбираются по gold.
- Temperature0, non-thinking, seed0, max1200tokens. v1: одна фиксированная zero-shot инструкция. После её просмотра заморожена v2 с уточнением только enum/mapping syntax; тот же набор и runtime. **v2 post-hoc на training**, не независимая валидация. Ни repair calls, ни тихой замены исходных ответов.

## Результаты в пределах этого протокола

| Версия | Cases | Valid schema | Typed-text exact match | Завершилось по stop | Обрезано по length |
|---|---:|---:|---:|---:|---:|
| v1 | 10 | {s1['valid_schema']} | {s1['typed_qualifier_text_exact']} | {s1['finish_reasons'].get('stop',0)} | {s1['finish_reasons'].get('length',0)} |
| v2, post-v1 development | 10 | {s2['valid_schema']} | {s2['typed_qualifier_text_exact']} | {s2['finish_reasons'].get('stop',0)} | {s2['finish_reasons'].get('length',0)} |

Эти counts — не оценка общей точности LLM, не end-to-end extraction и не semantic support. В v1 все три совпадения — пустые controls. В v2 четыре совпадения — пустые controls, одно — Severity(serious). Рост числа совпадений нельзя выдавать за новый метод или независимое улучшение; число обрывов одновременно выросло.

| Case | v1 | v2 | Агентская категория для разбора |
|---|---|---|---|
'''+ '\n'.join(mdrows)+f'''

Категории — AI analyst readback, не human/expert adjudication. Подробные наблюдения: `farit/logs/TASK-034/case-readback.json`.

## Три случая, с которых стоит начать

**TAC-006 — форматный confound.** В v1 serious найден, qualifier_type Severity верен, но relation_type записан как `Effect for Severity`, что не входит в enum. После уточнения v2 получен `Effect`. Не следует описывать v1 как потерю смысла serious.

**TAC-004 — кандидат на потерю квалификации.** В обоих прогонах валидный `links=[]`; в reference no и Grade3/4. Это кандидат на omission в данной TAC-подзадаче. Причина не установлена: возможны чтение отрицательного события как события, которое следует совсем исключить, или непонимание задачи annotation. Нужен более надёжный baseline прежде, чем считать это остаточной исследовательской проблемой.

**TAC-011 — роль и ownership, чувствительные к инструкции.** В v1 названия нескольких соседних реакций, включая сам anchor, названы Severity. Все цитаты в paragraph реально есть. В v2 gold-empty ответ воспроизведён. Это показывает различие цитирования и корректной связи, но также чувствительность к prompt; ошибка не устойчива между версиями.

TAC-003 — широкий animal quote и отсутствие отдельного Severity link: несовпадение annotation granularity не доказывает отсутствия supporting content. TAC-007 — scheme-specific Negated/Negation background-disease annotation, а не простое clinical false. Cases с length-stop относятся к генерации/интерфейсу, их нельзя автоматически называть неверным рассуждением.

## Полная стоимость и границы

Всего **{totals['model_calls']} fresh local generations**, включая невалидные и обрезанные: {totals['prompt_tokens']} prompt tokens, {totals['completion_tokens']} generated tokens. Сумма generation wall time {totals['sum_generation_wall_s']:.3f}s; загрузка/хеширование модели по двум вызовам {totals['model_load_hash_wall_s']:.3f}s отдельно; полное время двух inference invocations с overhead {totals['sum_full_invocation_wall_s']:.3f}s. Это наблюдения одного local dev run, не speed benchmark и не сравнение с hub. Платных API/model downloads не было. Все responses сохранены, повторный scoring не вызывает модель.

## Что подготовлено без дальнейших действий пользователя

1. Frozen prompts, exact requests, raw responses, token/finish metadata и weight hash: TASK-034, v1 и v2 отдельно.
2. Статический автономный viewer с gold и обоими ответами. Проверяется его структура и JS syntax; browser visual QA не заявляется.
3. BF16 handoff: 10 v1 + 10 v2 prospective schema-constrained request bodies, точные hashes, client и README. **Он не запускался.** Нужен уже работающий сервер; client не бронирует GPU, не устанавливает пакеты и не снимает schema при ошибке. Серверную precision он сам не подтверждает. Structured decoding — отдельный фактор, поэтому это не MLX-vs-bf16 parity experiment.

Следующий полезный эксперимент — надёжный schema-constrained baseline на подключённом bf16 server с тем же fixed training packet и отдельным разбором format/reading/reference. До этого недостаточно оснований добавлять сложный grounding pipeline или переносить наблюдённые counts на другие документы. Спорные gold policies остаются открытыми.

## Проверка и воспроизведение

Код: `farit/src/analysis/tac_local_smoke.py`; reporting: `build_tac_smoke_report.py`. Промпты не читают gold, request hashes привязаны к protocol. Raw/model usage пересчитываются независимо; 68 legacy tests прошли отдельно от TAC experiment. Source/model environment не обновлялись. SDS inference, frozen outputs и locked evaluation не использовались этим runner.

```bash
~/ds_env/bin/python farit/src/analysis/tac_local_smoke.py score
~/ds_env/bin/python farit/src/analysis/tac_local_smoke.py score --version v2
~/ds_env/bin/python farit/src/analysis/build_tac_smoke_report.py
```

`run` повторно переиспользует сохранённые responses с тем же protocol/request hash. Это воспроизведение сохранённого результата, не доказательство детерминизма новой cold генерации.
'''
    (OUT/'tac_local_smoke_20261101.md').write_text(report)
    exp=ROOT/'farit/experiments/EXP-07-tac-scope-dev-smoke';exp.mkdir(exist_ok=True)
    exp.joinpath('README.md').write_text(f'''# EXP-07 — TAC scope/qualification development smoke

**Status:** completed, raw-backed; verification and review scope below. **Date:** 2026-11-01.
**Code:** `farit/src/analysis/tac_local_smoke.py`. **Report:** `farit/results/tac_local_smoke_20261101.md`. **Evidence:** `farit/logs/TASK-034/`.

## Why

Following the supervisor's bounded external-dataset scoping request and Farit's authorization to continue autonomously, test whether the proposed TAC supplied-anchor task is operational. No new-method or cross-domain-performance hypothesis is treated as established.

## Method

```mermaid
flowchart LR
 A[TAC training inputs: supplied reaction] --> B[Anchor-only paragraph and markers]
 B --> C[Frozen zero-shot v1]
 C --> D[Cached local MLX4bit: raw output]
 D --> E[Later gold scoring and case readback]
 D --> F[Post-v1 enum clarification v2]
 F --> G[Same training cases: second raw run]
 G --> E
```

## Config

Qwen3.5-2B MLX 4bit snapshot93760be4…, Apple GPU; MLX0.32.3/mlx-lm0.32.0, temp0/seed0/nonthinking/max1200. Ten purpose-selected training anchors in five correlated documents; full-section/native-offset task narrowed to provided paragraph and typed qualifier texts. DEC-007: development only, not canonical hub bf16. No SDS inference or TAC test evaluation.

## Results

v1: {s1['valid_schema']}/10 valid schema, {s1['typed_qualifier_text_exact']}/10 exact typed-text matches, 1 length-stop. v2: {s2['valid_schema']}/10 valid schema, {s2['typed_qualifier_text_exact']}/10 matches, 3 length-stops. All v1 matches are empty-link controls; v2 adds the serious modifier and the remaining empty control. v2 was developed after viewing v1 on the same training cases: no independent gain claim.

## Nuances

Schema failures, repetition/truncation, native-inventory granularity and content omissions coexist. Quote presence is not correct attachment. Twenty fresh local calls: {totals['prompt_tokens']} input / {totals['completion_tokens']} generated tokens, all failures counted. Timing is reported as observed local cost, not comparative efficiency. No model/API purchases or downloads. A schema-constrained bf16 handoff is prepared but has no results.

## Verification

Frozen request hashes, source-input hash, model weight hash, raw outputs and finish/usage stored. Gold is first read in the later scoring phase. Independent recount is recorded in TASK-034; focused review: `farit/steering/reviews/2026-11-01-critic-tac-smoke.md`. Legacy suite:68 passed. No fresh-generation determinism claim.

## Decisions for Farit

- Autonomously used cached MLX4bit for a bounded smoke because no canonical endpoint was configured locally; no replacement of canonical SDS results.
- Narrowed the operational task to supplied-anchor paragraph/typed quotes to avoid absolute-character counting as the main failure source. This does not validate full-section extraction.
- Preserved v1 and separately tested one global enum clarification as v2; no further prompt search. Interpret both as development observations.
- Kept alias and disputed-negation cases outside this run. Domain/gold-policy decisions remain open. No complex method, external send, or infrastructure booking was performed.
''')
    print('Rendered report/viewer and EXP-07; all figures derived from stored responses.')

if __name__=='__main__':main()
