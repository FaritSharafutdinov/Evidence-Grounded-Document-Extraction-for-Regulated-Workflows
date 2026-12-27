"""Build a standalone Russian dataset explainer from already checked raw data.

No SDS load, model inference, network, or source-data modification. Execute from
repository root with ~/ds_env/bin/python. Assets and outputs stay inside farit/.
"""
from __future__ import annotations

import hashlib
import html
import importlib.util
import json
from pathlib import Path
import re

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'farit/data/external_dataset_verification_20261101/raw'
ASSETS = ROOT / 'farit/src/analysis/dataset_visual_report'
LOG = ROOT / 'farit/logs/TASK-037'
OUTPUT = ROOT / 'farit/results/external_datasets_visual_report_20261102.html'


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build() -> None:
    checked_path = ROOT / 'farit/logs/TASK-035/task-fit-checks.json'
    checked = json.loads(checked_path.read_text())
    for name, expected in checked['source_sha256'].items():
        assert sha(RAW / name) == expected, f'Changed source: {name}'

    cases = json.loads((ROOT / 'farit/logs/TASK-033/case-packet.json').read_text())
    tac = next(c for c in cases if c['case_id'] == 'TAC-001')
    assert tac['gold']['links'][0]['quote'] == 'placebo'
    assert tac['input']['reaction_anchor']['quote'] == 'pulmonary embolism'
    sentence = 'There was one death due to pulmonary embolism on the placebo arm.'
    assert sentence in tac['input']['section']['text']

    cond_data = json.loads((RAW / 'conditional_dev.json').read_text())
    cond = next(r for r in cond_data if r['id'] == 'dev-46')
    assert len(cond['answers']) == 1 and cond['answers'][0][0] == 'yes'
    conditions = cond['answers'][0][1]
    translations = [
        'Полные водительские права',
        'Жить или работать в пределах 30 минут от станции',
        'Учесть возможные дополнительные местные требования',
        'Пройти проверку здоровья, физической подготовки, зрения и слуха',
    ]
    assert len(conditions) == len(translations) == 4

    # Only inspected official evaluator definitions are executed; no CLI or I/O.
    spec = importlib.util.spec_from_file_location('task_fit', ROOT / 'farit/src/analysis/check_external_task_fit.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    official = module.saved_official('conditional_eval.py')
    scores = {}
    for count in range(5):
        answer_em, conditional_em, answer_f1, conditional_f1 = official['compute_em_f1'](
            ('yes', conditions[:count]), ('yes', conditions))
        assert answer_em == answer_f1 == 1
        scores[str(count)] = conditional_f1

    multi_data = json.loads((RAW / 'multi_dev.json').read_text())
    multi = next(r for r in multi_data if r['uid'] == '56b0aabd1b90483091414bcf1ba4799c')
    rows_a = BeautifulSoup(multi['tables'][3], 'html.parser').find_all('tr')
    rows_b = BeautifulSoup(multi['tables'][1], 'html.parser').find_all('tr')
    cells = lambda row: [c.get_text(' ', strip=True) for c in row.find_all(['td', 'th'], recursive=False)]
    years = cells(rows_a[0])[1:]
    wheel = cells(rows_a[2])
    fuel = cells(rows_b[6])
    assert years == ['2013', '2012', '2011']
    assert wheel == ['Wheelabrator', '1', '3', '1']
    assert fuel[0] == 'Fuel'
    fuel_values = [int(fuel[i]) for i in (1, 4, 7)]
    assert fuel_values == [603, 649, 628]
    assert round(sum(fuel_values) / len(fuel_values), 5) == multi['qa']['answer']
    assert multi['qa']['program'] == 'add(603,649), add(#0,628), divide(#1,3)'

    native_spec = importlib.util.spec_from_file_location('tac_native_structure', ASSETS / 'tac_native_structure.py')
    native_module = importlib.util.module_from_spec(native_spec)
    native_spec.loader.exec_module(native_module)
    native_xml = native_module.build_native_xml(RAW / 'tac_train.tar.gz')

    data = {
        'date': '2026-11-03',
        'counts': {'tac': checked['tac']['xml_files'], 'conditional': len(cond_data), 'multi': len(multi_data)},
        'tac': {'document': tac['document'], 'case_id': tac['case_id'], 'sentence': sentence,
                'anchor': tac['input']['reaction_anchor']['quote'], 'qualifier': 'placebo',
                'gold': tac['gold'], 'source': {'member': tac['provenance']['member'],
                    'member_sha256': tac['provenance']['member_sha256'], 'anchor_id': tac['anchor_id'],
                    'relation': 'RL49', 'qualifier_id': 'M172'}},
        'conditional': {'id': cond['id'], 'scenario': cond['scenario'], 'question': cond['question'],
            'conditions': conditions, 'translations': translations, 'scoresByCount': scores,
            'gold': cond['answers'], 'evidences': cond['evidences'], 'source_url': cond['url']},
        'multi': {'uid': multi['uid'], 'question': multi['qa']['question'], 'qa': multi['qa'],
            'years': years, 'wheel': [int(x) for x in wheel[1:]], 'fuel': fuel_values,
            'mean': multi['qa']['answer'], 'source_tables': [3, 1]},
        'scope': 'Illustrations of dataset structure and controlled evaluator behavior; not model results.',
        'tacNative': native_xml,
        'nativeRecords': {'conditional': cond, 'multi': multi},
    }

    condition_markup = []
    for index, (native, translated) in enumerate(zip(conditions, translations)):
        plain = BeautifulSoup(native, 'html.parser').get_text(' ', strip=True)
        condition_markup.append(f'''<label class="condition-choice"><input type="checkbox" data-condition="{index}" checked>
<span><strong>{html.escape(translated)}</strong><span class="native-condition" lang="en">{html.escape(plain)}</span></span></label>''')

    replacements = {
        '@@CSS@@': (ASSETS / 'style.css').read_text(),
        '@@SCRIPT@@': (ASSETS / 'report.js').read_text(),
        '@@DATA@@': json.dumps(data, ensure_ascii=False).replace('<', '\\u003c'),
        '@@TAC_COUNT@@': str(data['counts']['tac']),
        '@@CONDITIONAL_COUNT@@': str(data['counts']['conditional']),
        '@@MULTI_COUNT@@': f"{data['counts']['multi']:,}".replace(',', ' '),
        '@@CONDITIONS@@': '\n'.join(condition_markup),
        '@@TAC_SENTENCE@@': html.escape(sentence).replace('pulmonary embolism', '<mark class="mark-anchor">pulmonary embolism</mark>').replace('placebo', '<mark class="mark-qualifier">placebo</mark>'),
        '@@SCENARIO@@': html.escape(cond['scenario']),
        '@@CONDITIONAL_QUESTION@@': html.escape(cond['question']),
        '@@MULTI_QUESTION@@': html.escape(multi['qa']['question']),
        '@@TAC_ROOT@@': html.escape(native_xml['root_opening_xml']),
        '@@TAC_TEXT_COUNT@@': str(native_xml['blocks']['Text']['count']),
        '@@TAC_MENTION_COUNT@@': str(native_xml['blocks']['Mentions']['count']),
        '@@TAC_RELATION_COUNT@@': str(native_xml['blocks']['Relations']['count']),
        '@@TAC_REACTION_COUNT@@': str(native_xml['blocks']['Reactions']['count']),
    }
    document = (ASSETS / 'index.template.html').read_text()
    for key, value in replacements.items():
        assert key in document, key
        document = document.replace(key, value)
    assert not re.search(r'@@[A-Z_]+@@', document)
    assert not re.search(r'<(?:script|link|img)[^>]+(?:src|href)=["\']https?://', document)
    OUTPUT.write_text(document)
    LOG.mkdir(parents=True, exist_ok=True)
    (LOG / 'embedded-data.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    sources = [checked_path, ROOT / 'farit/logs/TASK-033/case-packet.json',
               RAW / 'conditional_dev.json', RAW / 'multi_dev.json',
               RAW / 'conditional_eval.py', Path(__file__),
               RAW / 'tac_train.tar.gz', ASSETS / 'tac_native_structure.py',
               ASSETS / 'index.template.html', ASSETS / 'style.css', ASSETS / 'report.js']
    manifest = {'output': str(OUTPUT.relative_to(ROOT)), 'output_sha256': sha(OUTPUT),
                'source_sha256': {str(p.relative_to(ROOT)): sha(p) for p in sources},
                'notes': ['Single self-contained HTML; no external assets or runtime requests.',
                          'All displayed corpus counts identify locally checked split and unit.',
                          'Updated original XML/JSON walkthrough; previous TASK-036 snapshot retained in TASK-037.',
                          'Controlled output changes are not model results.']}
    (LOG / 'build-manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    print(f'{OUTPUT}\n{OUTPUT.stat().st_size} bytes')


if __name__ == '__main__':
    build()
