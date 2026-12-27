"""Build the English TAC/ConditionalQA scoping note. No model inference.

All data come from previously saved official training/development sources.
The artifact is standalone; original examples are bundled for inspection.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tarfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'farit/data/external_dataset_verification_20261101/raw'
ASSETS = ROOT / 'farit/src/analysis/supervisor_dataset_report'
OUT = ROOT / 'farit/results/share_20261103/tac_conditionalqa_research_note.html'
LOG = ROOT / 'farit/logs/TASK-040'


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def dump(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')


def build() -> None:
    prior = json.loads((ROOT / 'farit/logs/TASK-035/task-fit-checks.json').read_text())
    for name in ['tac_train.tar.gz', 'tac_evaluation_download', 'conditional_dev.json',
                 'conditional_documents.json', 'conditional_eval.py']:
        assert sha(RAW / name) == prior['source_sha256'][name], name
    helper = load_module('native_tac', ROOT / 'farit/src/analysis/dataset_visual_report/tac_native_structure.py')
    source = helper.build_native_xml(RAW / 'tac_train.tar.gz')
    # Retain original records, but replace learner-facing prose with report prose.
    native = {k: v for k, v in source.items() if k not in {'cases', 'mapping_disclosure'}}
    english = {
        'severity': ('Severity attachment', 'M7 is an occurrence of hypersensitivity reaction; RL1 links it to M6, serious. AR6 is a separate document-level reaction string.',
                     'Severity is represented in Mentions/Relations. The document-level Reaction record does not retain the serious modifier.'),
        'repeated': ('Repeated reaction mention', 'M4 (nausea) and M14 (Nausea) occur at different positions in S1. The document reaction list contains AR4, nausea.',
                     'Multiple mention occurrences can correspond to one reaction string. The correspondence shown here is an analyst string match, not an XML foreign key.'),
        'factor': ('Hypothetical Factor', 'RL2 links M25 (cancer) to M24 (risk) as Hypothetical; cancer is also present in the document reaction list as AR12.',
                   'Hypothetical is a native qualification category. Factor, Animal and DrugClass require distinct treatment; not all Hypothetical mentions are excluded from the reaction list.')
    }
    native['cases'] = []
    for case in source['cases']:
        item = {k: v for k, v in case.items() if k not in {'label', 'summary', 'takeaway'}}
        item['label'], item['summary'], item['takeaway'] = english[case['id']]
        native['cases'].append(item)

    labels = []
    with tarfile.open(RAW / 'tac_train.tar.gz') as archive:
        for member in archive.getmembers():
            if member.isfile() and member.name.endswith('.xml'):
                labels.append(member.name)
        viz_bytes = archive.extractfile('train_xml/VIZAMYL.xml').read()
        afin_bytes = archive.extractfile('train_xml/AFINITOR.xml').read()
    viz = ET.fromstring(viz_bytes)
    section = next(s for s in viz.findall('Text/Section') if s.get('id') == 'S1')
    candidate_mentions = [dict(m.attrib) for m in viz.findall('Mentions/Mention') if m.get('section') == 'S1']
    tac_input = {'case_id': 'VIZAMYL:S1:M7', 'target_drug': viz.get('drug'),
        'section': {'id': 'S1', 'name': section.get('name'), 'text': section.text},
        'reaction_anchor_id': 'M7', 'candidate_mentions': candidate_mentions}
    tac_gold = {'case_id': 'VIZAMYL:S1:M7', 'relations': [
        {'type': r.get('type'), 'arg1': r.get('arg1'), 'arg2': r.get('arg2')}
        for r in viz.findall('Relations/Relation') if r.get('arg1') == 'M7']}
    assert tac_gold['relations'] == [{'type': 'Effect', 'arg1': 'M7', 'arg2': 'M6'}]

    officials = load_module('fit_checks', ROOT / 'farit/src/analysis/check_external_task_fit.py')
    tac_scorer = officials.saved_official('tac_evaluation_download')
    reference = tac_scorer['read'](io.BytesIO(viz_bytes))
    tac_probe = {}
    for mode in ['reference', 'missing', 'wrong']:
        guess = copy.deepcopy(reference)
        if mode == 'missing':
            guess.relations = [r for r in guess.relations if r.id != 'RL1']
        elif mode == 'wrong':
            next(r for r in guess.relations if r.id == 'RL1').arg1 = 'M4'
        result = tac_scorer['Results'](True, True, False, False)
        tac_scorer['validate_ind'](guess)
        tac_scorer['eval_task1'](reference, guess, result)
        tac_scorer['eval_task2'](reference, guess, result)
        tac_probe[mode] = {'mentions': vars(result.task1.exact_type), 'relations': vars(result.task2.binary_type)}
    assert tac_probe['reference']['relations']['tp'] == 2
    assert tac_probe['missing']['relations']['fn'] == 1
    assert tac_probe['wrong']['relations']['fn'] == tac_probe['wrong']['relations']['fp'] == 1
    assert all(v['mentions'] == tac_probe['reference']['mentions'] for v in tac_probe.values())

    afin = ET.fromstring(afin_bytes)
    am = {m.get('id'): m.attrib for m in afin.findall('Mentions/Mention')}
    placebo_relation = next(r.attrib for r in afin.findall('Relations/Relation') if r.get('id') == 'RL49')
    placebo_sentence = 'There was one death due to pulmonary embolism on the placebo arm.'
    afin_section = next(s.text for s in afin.findall('Text/Section') if s.get('id') == am['M171']['section'])
    assert placebo_sentence in afin_section
    placebo = {'file': 'AFINITOR.xml', 'sentence': placebo_sentence, 'mentions': [am['M171'], am['M172']], 'relation': placebo_relation}

    records = json.loads((RAW / 'conditional_dev.json').read_text())
    documents = {d['url']: d for d in json.loads((RAW / 'conditional_documents.json').read_text())}
    counts = {'tac_training_documents': len(labels), 'conditional_dev_questions': len(records),
              'conditional_dev_documents': len({r['url'] for r in records}),
              'conditional_with_conditions': sum(any(cs for _, cs in r['answers']) for r in records),
              'conditional_unanswerable': sum(r['not_answerable'] for r in records),
              'conditional_multiple_answers': sum(len(r['answers']) > 1 for r in records)}
    counts['conditional_without_conditions'] = counts['conditional_dev_questions'] - counts['conditional_with_conditions']
    assert (counts['tac_training_documents'], counts['conditional_dev_questions'], counts['conditional_dev_documents']) == (101, 285, 59)
    cqa = []
    cond_scorer = officials.saved_official('conditional_eval.py')
    for cid in ['dev-141', 'dev-46']:
        row = next(r for r in records if r['id'] == cid)
        doc = documents[row['url']]
        assert len(row['answers']) == 1 and row['answers'][0][0] == 'yes'
        conditions = row['answers'][0][1]
        assert len(set(conditions)) == len(conditions)
        for fragment in row['evidences'] + conditions:
            assert fragment in doc['contents']
        model_input = {'id': row['id'], 'document_title': doc['title'], 'document': doc['contents'],
                       'scenario': row['scenario'], 'question': row['question']}
        assert not {'answers', 'evidences', 'not_answerable'} & model_input.keys()
        native_gold = [{'id': row['id'], 'answers': row['answers']}]
        scores = {str(k): list(cond_scorer['compute_metrics'](
            [['yes', conditions[:k]]], copy.deepcopy(row['answers']))) for k in range(len(conditions) + 1)}
        cqa.append({'id': cid, 'annotation': row, 'document': doc, 'model_input': model_input,
                    'expected': native_gold, 'scores_by_count': scores,
                    'condition_indices': [doc['contents'].index(c) for c in conditions],
                    'evidence_indices': [i for i, s in enumerate(doc['contents']) if s in row['evidences']]})
    data = {'date': '2026-11-03', 'counts': counts, 'tac_native': native,
            'tac_input': tac_input, 'tac_expected': tac_gold, 'tac_probes': tac_probe,
            'placebo': placebo, 'conditional_cases': cqa,
            'scope': 'Selected training/development examples and controlled evaluator diagnostics; no new model-performance results.'}

    text = (ASSETS / 'index.template.html').read_text()
    replacements = {'@@CSS@@': (ASSETS / 'style.css').read_text(), '@@JS@@': (ASSETS / 'report.js').read_text(),
        '@@DATA@@': json.dumps(data, ensure_ascii=False).replace('<', '\\u003c'),
        '@@TAC_N@@': str(counts['tac_training_documents']), '@@CQA_N@@': str(counts['conditional_dev_questions']),
        '@@CQA_DOC_N@@': str(counts['conditional_dev_documents']), '@@CQA_COND_N@@': str(counts['conditional_with_conditions']),
        '@@CQA_NO_COND_N@@': str(counts['conditional_without_conditions']),
        '@@CQA_NA_N@@': str(counts['conditional_unanswerable']), '@@CQA_MULTI_N@@': str(counts['conditional_multiple_answers'])}
    for token, value in replacements.items():
        assert token in text, token
        text = text.replace(token, value)
    assert '@@' not in text
    assert not __import__('re').search(r'[\u0400-\u04ff]', text), 'Unexpected Cyrillic in English deliverable'
    assert 'multihiertt' not in text.lower(), 'Excluded dataset leaked into deliverable'
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text)
    dump(LOG / 'report-data.json', data)
    inputs = [RAW / n for n in ['tac_train.tar.gz', 'tac_evaluation_download', 'tac_index.html', 'tac_guidelines.txt',
              'tac_paper.txt', 'conditional_dev.json', 'conditional_documents.json', 'conditional_eval.py', 'conditional_paper.txt']]
    inputs += [Path(__file__), ASSETS / 'index.template.html', ASSETS / 'style.css', ASSETS / 'report.js',
               ROOT / 'farit/src/analysis/dataset_visual_report/tac_native_structure.py']
    dump(LOG / 'build-manifest.json', {'output': str(OUT.relative_to(ROOT)), 'output_sha256': sha(OUT),
         'source_sha256': {str(p.relative_to(ROOT)): sha(p) for p in inputs},
         'scope': 'Raw data/source binding; independent report verification and project gate recorded separately.'})
    print(f'{OUT}\n{OUT.stat().st_size} bytes')


if __name__ == '__main__':
    build()
