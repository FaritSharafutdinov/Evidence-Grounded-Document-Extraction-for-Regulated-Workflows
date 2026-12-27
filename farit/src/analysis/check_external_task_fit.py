"""Local task-fit checks, not a model benchmark or a domain-gold audit.

Reads only previously downloaded TAC training / other candidates' development
files. Executes inspected official TAC/ConditionalQA definitions without their
CLI entry points. MultiHiertt's scorer is inspected statically, not reimplemented.
Run from repository root with ~/ds_env/bin/python and PYTHONDONTWRITEBYTECODE=1.
"""
from __future__ import annotations

import ast
import collections
import copy
from decimal import Decimal
import hashlib
import io
import json
from pathlib import Path
import re
import tarfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'farit/data/external_dataset_verification_20261101/raw'
LOG = ROOT / 'farit/logs/TASK-035'


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def saved_official(name: str) -> dict:
    assert name in {'tac_evaluation_download', 'conditional_eval.py'}
    path = RAW / name
    source = path.read_text()
    if name == 'tac_evaluation_download':
        source = source.split('parser = argparse.ArgumentParser(')[0]
    tree = ast.parse(source)
    tree.body = [node for node in tree.body if isinstance(node, (
        ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef, ast.Assign))]
    env = {'__name__': 'inspected_official_definitions'}
    exec(compile(tree, str(path), 'exec'), env)
    return env


def check_tac() -> dict:
    official = saved_official('tac_evaluation_download')
    types = collections.Counter()
    reltypes = collections.Counter()
    pairtypes = collections.Counter()
    xmls = {}
    with tarfile.open(RAW / 'tac_train.tar.gz') as archive:
        for member in archive.getmembers():
            if member.isfile() and member.name.endswith('.xml'):
                data = archive.extractfile(member).read()
                root = ET.fromstring(data)
                xmls[member.name] = (data, root)
                mentions = {m.get('id'): m.attrib for m in root.findall('.//Mention')}
                types.update(m['type'] for m in mentions.values())
                for relation in root.findall('.//Relation'):
                    a, b = mentions[relation.get('arg1')], mentions[relation.get('arg2')]
                    assert a['section'] == b['section']
                    reltypes[relation.get('type')] += 1
                    pairtypes[f"{relation.get('type')} -> {b['type']}"] += 1

    packet = json.loads((ROOT / 'farit/logs/TASK-033/case-packet.json').read_text())
    checked = []
    for case in packet:
        data, root = xmls[case['provenance']['member']]
        mentions = {m.get('id'): m.attrib for m in root.findall('.//Mention')}
        anchor = mentions[case['anchor_id']]
        section = next(s for s in root.findall('Text/Section') if s.get('id') == anchor['section'])
        assert case['input']['section']['text'] == section.text
        assert hashlib.sha256(data).hexdigest() == case['provenance']['member_sha256']
        native = []
        for relation in root.findall('.//Relation'):
            if relation.get('arg1') != case['anchor_id']:
                continue
            qualifier = mentions[relation.get('arg2')]
            spans = [{'start': int(s), 'length': int(n)} for s, n in zip(
                qualifier['start'].split(','), qualifier['len'].split(','))]
            quoted = ' '.join(re.sub(r'\s+', ' ', section.text[s['start']:s['start']+s['length']]) for s in spans)
            assert quoted == qualifier['str']
            native.append({'relation_type': relation.get('type'), 'qualifier_type': qualifier['type'],
                           'spans': spans, 'quote': quoted})
        assert native == case['gold']['links']
        checked.append(case['case_id'])

    source = xmls['train_xml/AFINITOR.xml'][0]
    label = official['read'](io.BytesIO(source))
    official['validate_ind'](label)
    target = next(r for r in label.relations if r.id == 'RL49')
    assert (target.type, target.arg1, target.arg2) == ('Negated', 'M171', 'M172')
    assert next(m.str for m in label.mentions if m.id == 'M172') == 'placebo'
    outputs = {}
    for mode in ('reference', 'drop_placebo_link', 'attach_same_placebo_to_wrong_anchor'):
        guess = copy.deepcopy(label)
        if mode == 'drop_placebo_link':
            guess.relations = [r for r in guess.relations if r.id != 'RL49']
        elif mode == 'attach_same_placebo_to_wrong_anchor':
            altered = next(r for r in guess.relations if r.id == 'RL49')
            assert next(m.type for m in guess.mentions if m.id == 'M4') == 'AdverseReaction'
            altered.arg1 = 'M4'
        official['validate_ind'](guess)
        result = official['Results'](True, True, False, False)
        official['eval_task1'](label, guess, result)
        official['eval_task2'](label, guess, result)
        outputs[mode] = {'task1_exact_type': vars(result.task1.exact_type),
                         'task2_binary_type': vars(result.task2.binary_type),
                         'task2_full_type': vars(result.task2.full_type)}
    base = outputs['reference']
    assert all(row['task1_exact_type'] == base['task1_exact_type'] for row in outputs.values())
    assert outputs['drop_placebo_link']['task2_binary_type']['fn'] == 1
    assert outputs['attach_same_placebo_to_wrong_anchor']['task2_binary_type']['fn'] == 1
    assert outputs['attach_same_placebo_to_wrong_anchor']['task2_binary_type']['fp'] == 1
    return {'split': 'official training only', 'xml_files': len(xmls),
            'mention_types': dict(types), 'relation_types': dict(reltypes),
            'native_relation_target_pairs': dict(pairtypes),
            'packet_independently_reconstructed_from_raw': checked,
            'official_scorer_controlled_mutations': outputs,
            'probe_scope': 'Same mentions/spans/text in all variants; only relation edge changed. No clinical gold judgment or model inference.'}


def check_conditional() -> dict:
    data = json.loads((RAW / 'conditional_dev.json').read_text())
    documents = {d['url']: d for d in json.loads((RAW / 'conditional_documents.json').read_text())}
    for row in data:
        contents = documents[row['url']]['contents']
        for fragment in row['evidences'] + [c for _, cs in row['answers'] for c in cs]:
            assert fragment in contents
        assert bool(row['not_answerable']) == (not row['answers'])
    official = saved_official('conditional_eval.py')
    row = next(r for r in data if r['id'] == 'dev-46')
    answer, conditions = row['answers'][0]
    unrelated = next(s for s in documents[row['url']]['contents'] if s not in conditions)
    predictions = {'reference': row['answers'],
                   'drop_one_condition': [[answer, conditions[:-1]]],
                   'drop_all_conditions': [[answer, []]],
                   'add_extra_document_fragment': [[answer, conditions + [unrelated]]],
                   'wrong_answer_same_conditions': [['no', conditions]]}
    probes = {name: list(official['compute_metrics'](copy.deepcopy(pred), copy.deepcopy(row['answers'])))
              for name, pred in predictions.items()}
    assert probes['reference'] == [1, 1, 1, 1]
    assert probes['drop_all_conditions'] == [1, 0, 1, 0]
    assert 0 < probes['drop_one_condition'][1] < 1
    assert 0 < probes['add_extra_document_fragment'][1] < 1
    assert probes['wrong_answer_same_conditions'] == [0, 0, 0, 0]
    unanswerable = next(r for r in data if r['id'] == 'dev-7')
    assert official['compute_metrics']([], []) == [1, 1, 1, 1]
    assert official['compute_metrics']([['yes', []]], []) == [0, 0, 0, 0]
    # Evidence is not a predicted field in this evaluator. This is a static
    # contract check; it does not run an unimplemented evidence metric.
    source = (RAW / 'conditional_eval.py').read_text()
    keys = sorted({n.slice.value for n in ast.walk(ast.parse(source))
                   if isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Constant)
                   and isinstance(n.slice.value, str)})
    assert 'evidences' not in keys
    return {'split': 'official dev only', 'records': len(data),
            'unique_source_urls': len({r['url'] for r in data}),
            'records_with_conditions': sum(any(cs for _, cs in r['answers']) for r in data),
            'records_with_multiple_answers': sum(len(r['answers']) > 1 for r in data),
            'not_answerable': sum(r['not_answerable'] for r in data),
            'all_evidence_and_condition_strings_in_source': True,
            'controlled_mutation_id': row['id'], 'reference': row,
            'official_scorer_controlled_mutations': probes,
            'metric_order': ['answer_EM', 'conditional_EM', 'answer_F1', 'conditional_F1'],
            'abstention_control_id': unanswerable['id'],
            'scorer_has_predicted_evidence_field': False,
            'probe_scope': 'Artificial changes to reference; not model accuracy or legal verification.'}


def check_multi() -> dict:
    data = json.loads((RAW / 'multi_dev.json').read_text())
    by_id = {r['uid']: r for r in data}
    for row in data:
        for key in row['qa']['table_evidence']:
            assert key in row['table_description']
            assert 0 <= int(key.split('-')[0]) < len(row['tables'])
        assert all(0 <= i < len(row['paragraphs']) for i in row['qa']['text_evidence'])
    tree = ast.parse((RAW / 'multi_eval.py').read_text())
    keys = sorted({n.slice.value for n in ast.walk(tree) if isinstance(n, ast.Subscript)
                   and isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, str)})
    assert not {'table_evidence', 'text_evidence'} & set(keys)
    assert {'uid', 'predicted_ans', 'predicted_program'} <= set(keys)
    example = by_id['56b0aabd1b90483091414bcf1ba4799c']
    q = example['qa']
    assert q['program'] == 'add(603,649), add(#0,628), divide(#1,3)'
    independently_computed = (Decimal(603) + Decimal(649) + Decimal(628)) / 3
    assert independently_computed.quantize(Decimal('0.00001')) == Decimal(str(q['answer']))
    descriptions = {k: example['table_description'][k] for k in q['table_evidence']}
    issue = by_id['70ee07d30a8b46e195c791b6d69b9534']
    issue_descriptions = {k: issue['table_description'][k] for k in ('5-4-1', '5-4-2')}
    assert all('2007' in v for v in issue_descriptions.values())
    assert '2008' in issue['tables'][5] and '2007' in issue['tables'][5]
    # Exact fingerprints are a grouping aid only. They do not establish that
    # distinct fingerprints originate from distinct companies/reports.
    fingerprints = {hashlib.sha256(json.dumps([r['paragraphs'], r['tables']],
                         ensure_ascii=False).encode()).hexdigest() for r in data}
    return {'split': 'official dev only', 'records': len(data),
            'arithmetic_program_records': sum(bool(r['qa']['program']) for r in data),
            'span_answer_records': sum(not r['qa']['program'] for r in data),
            'multiple_annotated_tables': sum(len({k.split('-')[0] for k in r['qa']['table_evidence']}) >= 2 for r in data),
            'exact_document_content_fingerprints': len(fingerprints),
            'all_released_evidence_references_resolve': True,
            'official_scorer_static_string_subscript_keys': keys,
            'official_scorer_reads_predicted_evidence': False,
            'scorer_check_method': 'AST field-read audit of saved official evaluate.py; no full official pipeline run and no new evidence metric implemented.',
            'selected_arithmetic_readback': {'uid': example['uid'], 'qa': q,
                'independent_value_rounded_5dp': str(independently_computed.quantize(Decimal('0.00001'))),
                'released_descriptions': descriptions},
            'representation_warning': {'uid': issue['uid'], 'released_descriptions': issue_descriptions,
                'raw_table_has_both_years': True,
                'limit': 'Inspect raw table in stored TASK-032 record; this check alone does not resolve its full header structure.'},
            'scope_limit': 'Multiple annotated tables does not establish logical necessity or a minimal sufficient evidence set.'}


def main() -> None:
    LOG.mkdir(parents=True, exist_ok=True)
    names = ['tac_train.tar.gz', 'tac_evaluation_download', 'tac_guidelines.txt', 'tac_paper.txt',
             'multi_dev.json', 'multi_eval.py', 'multi_paper.txt',
             'conditional_dev.json', 'conditional_documents.json', 'conditional_eval.py',
             'conditional_readme.txt', 'conditional_paper.txt']
    recorded = {}
    for path in (ROOT / 'farit/logs/TASK-032').glob('fetch-manifest-*.json'):
        for row in json.loads(path.read_text()):
            if row.get('ok'):
                recorded[row['name']] = row['sha256']
    hashes = {name: digest(RAW / name) for name in names}
    for name, value in hashes.items():
        if name in recorded:
            assert value == recorded[name], name
    result = {'date': '2026-11-02', 'scope': 'Task fit and evaluation sensitivity; no new model inference, no SDS load, no domain-gold audit.',
              'source_sha256': hashes, 'script_sha256': digest(Path(__file__)),
              'tac': check_tac(), 'conditionalqa': check_conditional(), 'multihiertt': check_multi()}
    (LOG / 'task-fit-checks.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'TAC': result['tac']['xml_files'],
        'ConditionalQA': result['conditionalqa']['records'], 'MultiHiertt': result['multihiertt']['records'],
        'checks': 'PASS', 'model_calls': 0}, ensure_ascii=False))


if __name__ == '__main__':
    main()
