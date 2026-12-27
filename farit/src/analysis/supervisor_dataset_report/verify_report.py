"""Independent raw-data and arithmetic audit of the built report, not builder helpers."""
import ast
import base64
import copy
import hashlib
import itertools
import json
from pathlib import Path
import re
import tarfile
import xml.etree.ElementTree as ET

root=Path.cwd()
raw=root/'farit/data/external_dataset_verification_20261101/raw'
log=root/'farit/logs/TASK-040'
payload=json.loads((log/'report-data.json').read_text())
report=root/'farit/results/share_20261103/tac_conditionalqa_research_note.html'
html=report.read_text()
embedded=json.loads(re.search(r'<script id="report-data" type="application/json">(.*?)</script>',html,re.S).group(1))
assert embedded==payload
assert not re.search('[\u0400-\u04ff]',html)
assert 'multihiertt' not in html.lower()
with tarfile.open(raw/'tac_train.tar.gz') as archive:
    names=[m.name for m in archive if m.isfile() and m.name.endswith('.xml')]
    viz=archive.extractfile('train_xml/VIZAMYL.xml').read()
assert len(names)==101
assert base64.b64decode(payload['tac_native']['raw_base64'])==viz
xml=ET.fromstring(viz)
mentions={x.get('id'):x for x in xml.findall('Mentions/Mention')}
sections={x.get('id'):x.text for x in xml.findall('Text/Section')}
for m in mentions.values():
    starts=list(map(int,m.get('start').split(',')));lens=list(map(int,m.get('len').split(',')))
    actual=' '.join(sections[m.get('section')][i:i+n] for i,n in zip(starts,lens))
    assert ' '.join(actual.split())==' '.join(m.get('str').split())
assert payload['tac_input']['section']['text']==sections['S1']
assert payload['tac_input']['candidate_mentions']==[dict(m.attrib) for m in mentions.values() if m.get('section')=='S1']
assert 'relations' not in payload['tac_input']
# Independently calculate typed edge sets with all exact mentions unchanged.
edges={(x.get('type'),x.get('arg1'),x.get('arg2')) for x in xml.findall('Relations/Relation')}
expected={'reference':edges,'missing':edges-{('Effect','M7','M6')},'wrong':edges-{('Effect','M7','M6')}|{('Effect','M4','M6')}}
for mode,pred in expected.items():
    scores=payload['tac_probes'][mode]['relations']
    assert (scores['tp'],scores['fp'],scores['fn'])==(len(edges&pred),len(pred-edges),len(edges-pred))
rows=json.loads((raw/'conditional_dev.json').read_text())
docs={d['url']:d for d in json.loads((raw/'conditional_documents.json').read_text())}
counts={'tac_training_documents':len(names),'conditional_dev_questions':len(rows),'conditional_dev_documents':len(set(r['url'] for r in rows)),'conditional_with_conditions':sum(bool([c for _,cs in r['answers'] for c in cs]) for r in rows),'conditional_without_conditions':sum(not any(cs for _,cs in r['answers']) for r in rows),'conditional_unanswerable':sum(r['not_answerable'] is True for r in rows),'conditional_multiple_answers':sum(len(r['answers'])>=2 for r in rows)}
assert counts==payload['counts']
# Load only imports/functions from the saved official evaluator; never invoke its CLI.
parsed=ast.parse((raw/'conditional_eval.py').read_text());ns={}
exec(compile(ast.Module(body=[n for n in parsed.body if isinstance(n,(ast.Import,ast.ImportFrom,ast.FunctionDef))],type_ignores=[]),str(raw/'conditional_eval.py'),'exec'),ns)
subsets=0
for c in payload['conditional_cases']:
    row=next(r for r in rows if r['id']==c['id']);doc=docs[row['url']]
    assert c['annotation']==row and c['document']==doc
    assert c['model_input']=={'id':row['id'],'document_title':doc['title'],'document':doc['contents'],'scenario':row['scenario'],'question':row['question']}
    assert c['expected']==[{'id':row['id'],'answers':row['answers']}]
    conditions=row['answers'][0][1];n=len(conditions)
    for mask in range(2**n):
        pred=[v for i,v in enumerate(conditions) if mask&(1<<i)];k=len(pred)
        official=list(ns['compute_metrics']([['yes',pred]],copy.deepcopy(row['answers'])))
        arithmetic=2*k/(n+k) if k else 0
        assert official==c['scores_by_count'][str(k)]
        assert official[0]==official[2]==1 and abs(official[1]-arithmetic)<1e-12 and abs(official[3]-arithmetic)<1e-12
        subsets+=1
    assert all(s in doc['contents'] for s in row['evidences']+conditions)
manifest=json.loads((log/'build-manifest.json').read_text())
for path,sha in manifest['source_sha256'].items():assert hashlib.sha256((root/path).read_bytes()).hexdigest()==sha
assert hashlib.sha256(report.read_bytes()).hexdigest()==manifest['output_sha256']
(log/'independent-verification.json').write_text(json.dumps({'status':'PASS','report_sha256':manifest['output_sha256'],'counts':counts,'native_xml_bytes_and_25_offsets':True,'full_gold_free_inputs':True,'independent_relation_set_counts':True,'all_conditional_subsets':subsets,'official_and_independent_arithmetic_agree':True,'all_manifest_sources_match':True,'scope':'Training/development raw data and controlled scorer diagnostics only; no model inference.'},indent=2)+'\n')
print('PASS',counts,'condition subsets',subsets)
