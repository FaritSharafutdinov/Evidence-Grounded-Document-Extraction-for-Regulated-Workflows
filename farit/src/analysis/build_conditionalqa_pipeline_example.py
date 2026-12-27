"""Build a concrete full-document ConditionalQA example; no model inference."""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'farit/data/external_dataset_verification_20261101/raw'
OUT = ROOT / 'farit/results/conditionalqa_pipeline_example_dev141_20261103'
LOG = ROOT / 'farit/logs/TASK-039'


def save(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    LOG.mkdir(parents=True, exist_ok=True)
    records = json.loads((RAW / 'conditional_dev.json').read_text())
    documents = json.loads((RAW / 'conditional_documents.json').read_text())
    row = next(r for r in records if r['id'] == 'dev-141')
    associated = [d for d in documents if d['url'] == row['url']]
    assert len(associated) == 1
    document = associated[0]
    # Document selection reads url only; never use gold evidence as context.
    model_input = {'id': row['id'], 'document_title': document['title'],
                   'document': document['contents'], 'scenario': row['scenario'],
                   'question': row['question']}
    assert not {'answers', 'evidences', 'not_answerable'} & model_input.keys()
    assert model_input['document'] == document['contents']
    for fragment in row['evidences'] + [c for _, cs in row['answers'] for c in cs]:
        assert fragment in document['contents']
    prediction = [{'id': row['id'], 'answers': row['answers']}]
    save(OUT / 'model_input.json', model_input)
    save(OUT / 'expected_output.json', prediction)
    save(OUT / 'original_annotation.json', row)
    save(OUT / 'original_document.json', document)
    (OUT / 'model_instruction.txt').write_text(
        'Read the supplied document, scenario and question. Use the supplied historical document, not live web content.\n'
        'Return all answers applicable to the scenario. When an answer depends on conditions not established by the scenario, '
        'return the corresponding original HTML elements from the document as conditions. Do not repeat already established conditions.\n'
        'If the question is not answerable from the supplied information, return an empty answers list.\n'
        'Output a JSON list containing {"id": input_id, "answers": [[answer_text, [condition_HTML_strings]], ...]}.\n'
        'No reference answers or selected gold evidence are provided in the input.\n')

    spec = importlib.util.spec_from_file_location('task_fit', ROOT / 'farit/src/analysis/check_external_task_fit.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    scorer = module.saved_official('conditional_eval.py')
    variants = {'reference': row['answers'], 'same_yes_without_condition': [['yes', []]],
                'wrong_no': [['no', []]], 'abstain': []}
    probes = {name: list(scorer['compute_metrics'](copy.deepcopy(answers), copy.deepcopy(row['answers'])))
              for name, answers in variants.items()}
    assert probes['reference'] == [1, 1, 1, 1]
    assert probes['same_yes_without_condition'] == [1, 0, 1, 0]
    assert probes['wrong_no'] == probes['abstain'] == [0, 0, 0, 0]
    save(OUT / 'controlled_scoring.json', {'origin': 'Artificial modifications of gold, not model outputs.',
        'metric_order': ['answer_EM', 'conditional_EM', 'answer_F1', 'conditional_F1'], 'scores': probes})
    sources = [RAW / 'conditional_dev.json', RAW / 'conditional_documents.json', RAW / 'conditional_eval.py', Path(__file__)]
    save(LOG / 'manifest.json', {'case': row['id'], 'full_associated_document': True,
         'context_selection': 'url join; no gold evidence crop', 'model_calls': 0,
         'source_sha256': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
         'files': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob('*')) if p.is_file()}})
    print(OUT)


if __name__ == '__main__':
    main()
