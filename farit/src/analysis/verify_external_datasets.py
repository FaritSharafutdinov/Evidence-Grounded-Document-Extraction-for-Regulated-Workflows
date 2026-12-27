"""Fetch and inspect public candidate datasets. Never loads the SDS corpus.

Run from repository root with ~/ds_env/bin/python. Downloads remain in farit/data;
provenance and extracted records go to farit/logs/TASK-032. Fetch failures are logged,
not replaced with reconstructed records. No downloaded Python code is executed.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
from pathlib import Path
import urllib.request
import urllib.error
import ast
import collections
import decimal
import io
import re
import tarfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'farit/data/external_dataset_verification_20261101/raw'
LOG = ROOT / 'farit/logs/TASK-032'


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch(item: dict) -> dict:
    RAW.mkdir(parents=True, exist_ok=True)
    LOG.mkdir(parents=True, exist_ok=True)
    target = RAW / item['name']
    if target.parent != RAW:
        raise ValueError('Only flat raw filenames are permitted')
    row = {**item, 'attempted_utc': dt.datetime.now(dt.timezone.utc).isoformat()}
    try:
        req = urllib.request.Request(item['url'], headers={'User-Agent': 'ResearchDatasetVerification/1.0'})
        with urllib.request.urlopen(req, timeout=45) as response:
            limit = item.get('max_bytes', 50_000_000)
            data = response.read(limit + 1)
            if len(data) > limit:
                raise ValueError(f'response exceeds {limit} byte cap')
            row.update(status=response.status, final_url=response.url,
                       content_type=response.headers.get('Content-Type'),
                       etag=response.headers.get('ETag'),
                       last_modified=response.headers.get('Last-Modified'))
        target.write_bytes(data)
        row.update(ok=True, bytes=len(data), sha256=digest(data), path=str(target.relative_to(ROOT)))
    except (OSError, ValueError) as error:
        row.update(ok=False, error=f'{type(error).__name__}: {error}')
        if isinstance(error, urllib.error.HTTPError):
            row['status'] = error.code
    return row


def write_json(name: str, value: object) -> None:
    (LOG / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


def inspected_definitions(path: Path, before: str | None = None) -> dict:
    """Load manually inspected definitions, excluding command-line top-level code.

    Only called for the two saved official evaluator files inspected in TASK-032.
    This is not a sandbox for arbitrary downloaded Python.
    """
    source = path.read_text()
    if before:
        source = source.split(before)[0]
    tree = ast.parse(source)
    tree.body = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom,
        ast.FunctionDef, ast.ClassDef, ast.Assign))]
    env = {'__name__': 'inspected_evaluator_definitions'}
    exec(compile(tree, str(path), 'exec'), env)
    return env


def inspect_tac() -> dict:
    types, relations = collections.Counter(), collections.Counter()
    mismatches, bad_refs, selected, files = [], [], [], []
    candidates: dict[str, dict] = {}
    official = inspected_definitions(RAW / 'tac_evaluation_download',
                                    'parser = argparse.ArgumentParser(')
    with tarfile.open(RAW / 'tac_train.tar.gz') as archive:
        for member in sorted(archive.getmembers(), key=lambda m: m.name):
            if not member.isfile() or not member.name.endswith('.xml'):
                continue
            data = archive.extractfile(member).read()
            files.append({'member': member.name, 'bytes': len(data), 'sha256': digest(data)})
            label = official['read'](io.BytesIO(data))
            official['validate_ind'](label)
            root = ET.fromstring(data)
            sections = {s.get('id'): ''.join(s.itertext()) for s in root.findall('./Text/Section')}
            mentions = {m.get('id'): dict(m.attrib) for m in root.findall('.//Mention')}
            rels = [dict(r.attrib) for r in root.findall('.//Relation')]
            for mention in mentions.values():
                types[mention['type']] += 1
                starts = [int(x) for x in mention['start'].split(',')]
                lengths = [int(x) for x in mention['len'].split(',')]
                spans = [sections[mention['section']][s:s+l] for s,l in zip(starts,lengths)]
                actual = ' '.join(re.sub(r'\s+', ' ', s) for s in spans)
                if actual != mention['str'] or len(starts) != len(lengths):
                    mismatches.append({'file': member.name, 'mention': mention, 'actual': actual})
            for relation in rels:
                relations[relation['type']] += 1
                if not all(relation[a] in mentions for a in ('arg1', 'arg2')):
                    bad_refs.append({'file': member.name, 'relation': relation})
                    continue
                a, b = mentions[relation['arg1']], mentions[relation['arg2']]
                purpose = None
                if member.name.endswith('/AFINITOR.xml') and b['str']=='placebo' and a['str']=='pulmonary embolism':
                    purpose = 'placebo_scope'
                elif member.name.endswith('/ARCAPTA.xml') and b['type']=='DrugClass' and relation['type']=='Hypothetical':
                    purpose = 'drug_class_scope'
                elif member.name.endswith('/VIZAMYL.xml') and b['type']=='Severity':
                    purpose = 'severity_relation'
                if purpose and purpose not in candidates:
                    start = int(a['start'].split(',')[0]); section = sections[a['section']]
                    candidates[purpose] = {'selection_purpose': purpose, 'archive_member': member.name,
                        'archive_member_sha256': digest(data), 'drug': root.get('drug'),
                        'relation': relation, 'arg1': a, 'arg2': b,
                        'section_context': section[max(0,start-180):start+300],
                        'note': 'Verbatim attributes plus verbatim section-text excerpt; purpose is analyst interpretation.'}
    selected = list(candidates.values())
    write_json('tac-examples.json', selected)
    write_json('tac-file-inventory.json', files)
    assert not mismatches and not bad_refs
    return {'split':'official training only', 'xml_files':len(files), 'mention_types':dict(types),
        'relation_types':dict(relations), 'offset_mismatches_after_official_whitespace_normalization':mismatches,
        'bad_relation_references':bad_refs, 'official_parser_validate_ind':'passed for every training XML',
        'selected_examples':len(selected)}


def inspect_conditional() -> dict:
    records = json.loads((RAW/'conditional_dev.json').read_text())
    documents = {d['url']:d for d in json.loads((RAW/'conditional_documents.json').read_text())}
    bad = []; counts = collections.Counter()
    for r in records:
        counts['not_answerable'] += bool(r['not_answerable'])
        counts['has_conditions'] += any(a[1] for a in r['answers'])
        counts['multiple_answers'] += len(r['answers'])>1
        if r['url'] not in documents:
            bad.append((r['id'],'missing_document')); continue
        contents = documents[r['url']]['contents']
        for fragment in r['evidences'] + [s for a in r['answers'] for s in a[1]]:
            if fragment not in contents:
                bad.append((r['id'],'fragment_not_in_document',fragment))
        if bool(r['not_answerable']) != (len(r['answers']) == 0):
            bad.append((r['id'],'nonanswer_state_inconsistent'))
    assert not bad
    selected = [r for r in records if r['id'] in ('dev-0','dev-3','dev-12','dev-45','dev-46')]
    selected += [next(r for r in records if r['not_answerable'])]
    write_json('conditional-examples.json', selected)
    official = inspected_definitions(RAW/'conditional_eval.py')
    r = next(r for r in records if r['id']=='dev-46')
    answer, conditions = r['answers'][0]
    probes = {}
    for name, pred in [('all_conditions',conditions),('one_condition_removed',conditions[:-1]),('all_conditions_removed',[])]:
        probes[name] = list(official['compute_em_f1']((answer,pred),(answer,conditions)))
    write_json('conditional-evaluator-probes.json', {'record':'dev-46',
        'metric_order':['answer_EM','conditional_EM','answer_F1','conditional_F1'],
        'type':'controlled scorer-contract probes, not model predictions or model performance', 'probes':probes})
    return {'split':'official dev','records':len(records),'unique_ids':len({r['id'] for r in records}),
        **dict(counts),'bad_document_or_fragment_refs':bad,'schema':'answers=[[text,[condition HTML strings]],...]; evidences=[HTML strings]; not_answerable boolean',
        'condition_probes':probes}


def inspect_multi() -> dict:
    from bs4 import BeautifulSoup
    import pyarrow.parquet as pq
    records = json.loads((RAW/'multi_dev.json').read_text())
    by_id = {r['uid']:r for r in records}; counts=collections.Counter(); bad=[]
    for r in records:
        q=r['qa']; counts['arithmetic_program' if q['program'] else 'span_selection']+=1
        counts['multiple_annotated_tables'] += len({s.split('-')[0] for s in q['table_evidence']})>=2
        for key in q['table_evidence']:
            if key not in r['table_description'] or not 0<=int(key.split('-')[0])<len(r['tables']):
                bad.append((r['uid'],'bad_table_key',key))
        for i in q['text_evidence']:
            if not 0<=i<len(r['paragraphs']):bad.append((r['uid'],'bad_paragraph',i))
    assert not bad
    ids=['56b0aabd1b90483091414bcf1ba4799c','9b1a8a210c654f1aada293d3ea35429e',
         '70ee07d30a8b46e195c791b6d69b9534','3bf510c5baf647d69327dceefaf70bb1',records[0]['uid']]
    selected=[]
    for key in ids:
        r=by_id[key]; q=r['qa']
        selected.append({'uid':key,'qa':q,'table_facts':{k:r['table_description'][k] for k in q['table_evidence']},
            'text_facts':{i:r['paragraphs'][i] for i in q['text_evidence']},
            'raw_html_tables':{i:r['tables'][i] for i in sorted({int(k.split('-')[0]) for k in q['table_evidence']})},
            'note':'Fields copied from official dev; table descriptions are released generated text, not verified human paraphrases.'})
    write_json('multi-examples.json',selected)
    for r in [by_id[k] for k in ids]:
        write_json('multi-record-'+r['uid']+'.json',r)
    mirror=pq.read_table(RAW/'multi_hf_validation.parquet').to_pylist()
    diffs=collections.Counter(); answer_diffs=[]; equivalent_repr=0
    for r in mirror:
        if r['uid'] not in by_id:
            diffs['missing_uid']+=1;continue
        orig=by_id[r['uid']]
        for field in ['paragraphs','tables','table_description','question','answer','program','text_evidence','table_evidence']:
            a=orig[field] if field in orig else orig['qa'][field]; b=r[field]
            if field=='table_description' and isinstance(b,str):b=json.loads(b)
            if field=='answer':
                if str(a)!=str(b):
                    try: same=decimal.Decimal(str(a))==decimal.Decimal(str(b))
                    except decimal.InvalidOperation:same=False
                    if same:equivalent_repr+=1
                    else:
                        answer_diffs.append({'uid':r['uid'],'official':a,'mirror':b,
                            'matches_six_significant_digit_format':format(float(a),'.6g')==b if isinstance(a,(int,float)) else False})
                continue
            if a!=b:diffs[field]+=1
    mirror_check={'rows':len(mirror),'unique_ids':len({r['uid'] for r in mirror}),
        'same_uid_set':{r['uid'] for r in mirror}==set(by_id), 'nonanswer_field_mismatches':dict(diffs),
        'equivalent_numeric_representation_changes':equivalent_repr,
        'answer_value_mismatches':answer_diffs,
        'mirror_sha':json.loads((RAW/'multi_hf_info.json').read_text()).get('sha')}
    write_json('multi-mirror-comparison.json',mirror_check)
    claims={key:key in by_id for key in ['dev_0','17da9c24de4c4a43accd023a2c40b2c7','49ca72c5d69c43d9bca9d73117f85fc5']}
    return {'split':'official dev, Google Drive linked from authors README','records':len(records),
        'unique_ids':len(by_id), **dict(counts),'bad_evidence_references':bad,
        'prior_agent_claimed_ids_present_in_dev':claims,
        'mirror_answer_value_mismatches':len(answer_diffs),'mirror_other_field_mismatches':dict(diffs)}


def inspect_all() -> None:
    LOG.mkdir(parents=True,exist_ok=True)
    result={'scope':'File integrity/schema/scorer contract checks; no model inference, no SDS load; selected cases are exploratory, not random estimates.',
            'tac':inspect_tac(),'conditionalqa':inspect_conditional(),'multihiertt':inspect_multi()}
    write_json('inspection.json',result)
    # Bind every analysis to the actual downloaded bytes, not a claimed checksum.
    manifests=[]
    for p in sorted(LOG.glob('fetch-manifest-*.json')):
        manifests += json.loads(p.read_text())
    for row in manifests:
        if row['ok']:
            assert digest((ROOT/row['path']).read_bytes())==row['sha256'],row['name']
    write_json('download-integrity.json',{'successful_download_rows':sum(r['ok'] for r in manifests),
        'all_recorded_sha256_recomputed':'PASS','manifests':[str(p.relative_to(ROOT)) for p in sorted(LOG.glob('fetch-manifest-*.json'))],
        'script_sha256':digest(Path(__file__).read_bytes())})
    print(json.dumps(result,ensure_ascii=False,indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--fetch-list', type=Path)
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--inspect',action='store_true')
    args = parser.parse_args()
    if args.inspect:
        inspect_all()
        return
    if args.fetch_list is None or args.manifest is None:
        parser.error('--fetch-list and --manifest are required for downloads')
    items = json.loads(args.fetch_list.read_text())
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        rows = list(pool.map(fetch, items))
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n')
    for row in rows:
        print(row['name'], row.get('status'), row.get('bytes'), 'OK' if row['ok'] else row['error'])


if __name__ == '__main__':
    main()
