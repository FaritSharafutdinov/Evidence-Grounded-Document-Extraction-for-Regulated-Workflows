"""From repo root: ~/ds_env/bin/python -B farit/logs/TASK-089/verify.py"""
import sys
from pathlib import Path
from collections import Counter
sys.path[:0] = ['.', 'farit/src/research_explorer']
from sdsbench import annotations
from sdsbench.schema import PredictionSet
from sdsbench.evaluator import evaluate
from lessons import RESULTS, read, dev_rows, retrieval, verdicts, HERE

gold = annotations.load_gold(split='dev')
dev = {r.document for r in gold}
nodes = {r['id']:r for f in ('evaluation','extraction','verification','retrieval')
         for r in read(HERE/'knowledge'/(f+'.json'))['nodes']}
def table(name):
    return nodes['experiment.'+name]['table']['rows']

for protocol in retrieval(dev):
    print('retrieval', protocol['n'], {l:[m['3'][0] for m in methods.values()] for l,methods in protocol['layers'].items()})
for i,row in enumerate(table('s4'),1):
    for j,layer in enumerate(('native','ocr'),1):
        ps = PredictionSet.load(Path(f'farit/data/predictions/s4_M{i}_{layer}.json'))
        assert ps.split=='dev' and set(ps.document_names)==dev
        result = evaluate(gold,ps)
        assert len(result.instances)==140 and len(result.evidence_bearing)==134
        count = round(result.joint_rate()*140)
        assert row[j]==f'{count}/140'
        print('S4',i,layer,count)

s5=read(RESULTS/'s5_cases.json')
assert s5['configuration']['split']=='dev'
unresolved={(r['document'],r['field']) for r in s5['cases'] if r['document'] in dev and max(r['per_method_passes'].values())<2}
for version in ('','v2/'):
    rows=read(Path('farit/logs/TASK-034')/version/'scores.json')
    print('TAC',version,len(rows),sum(r['valid_schema'] for r in rows),
          sum(r['valid_schema'] and sorted(r['gold_links'])==sorted(r['predicted_links']) for r in rows))
rows=dev_rows('m4_modality_consistent_bbox_20261104',dev)
cohort=[r for r in rows if r['native_success_ocr_bbox_only']]
print('S5 unresolved, bbox',len(unresolved),sum((r['document'],r['field']) in unresolved for r in cohort))
print('EXP-08',len(cohort),Counter(r['new_ocr_joint'] for r in cohort))
rows=dev_rows('bbox_negative_controls_20261105',dev)
for j,m in enumerate(('native_strict','ocr_strict')):
    c=Counter(r['joint'][m] for r in rows)
    print('EXP-09',m,c)
    assert list(map(int,table('exp09')[j][1:]))==[c[True],c[False],c[None]]
print('EXP-09 cohort',Counter(r['joint']['ocr_strict'] for r in rows if r['cohort']))
boxes=dev_rows('bbox_boundary_owner_controls_20261107',dev,group='geometry')
def area(b):
    return (b[2]-b[0])*(b[3]-b[1])
for r in boxes:
    assert (area(r['reference_box'])/area(r['box'])>=.5)==r['criteria']['ocr_strict']
print('EXP-10',len(boxes),sum(r['criteria']['ocr_strict'] for r in boxes))
folder=next(Path('farit/experiments').glob('EXP-11-*'))
ids={r['case_id'] for r in read(folder/'cases.json') if r['document'] in dev}
refs={r['case_id']:r['verdict'] for r in read(folder/'reference.json') if r['case_id'] in ids}
for name,pred in read(folder/'results.json')['predictions'].items():
    print('EXP-11',name,Counter((ref,pred[k]['verdict']) for k,ref in refs.items()))
votes=verdicts(dev)
for i in range(6):
    c=Counter((r['good'],r['votes'][i]) for r in votes)
    print('EXP-12/13/14',i,c)
    pair=[str(c[True,'SUPPORTED'])+'/10',str(c[False,'SUPPORTED'])+'/12']
    if i<4:
        assert table('exp13')[i][1:]==pair+[str(c[True,'UNSUPPORTED'])+'/10',f"{c[True,'REVIEW']} / {c[False,'REVIEW']}"]
    if i in (2,4,5):
        assert table('exp14')[(2,4,5).index(i)][2:]==pair
data=read(next(Path('farit/experiments').glob('EXP-15-*/results.json')))
assert data['split']=='dev'
for i,key in enumerate(('first_cue','full_document')):
    c=Counter(r['candidate_form']=='MIXTURE' for r in data['synthetic_mixture_probe'] if r['document'] in dev and r[key])
    print('EXP-15',key,c)
    assert [c[True],c[False]]==list(map(int,table('exp15')[i][1:]))
print('EXP-15 reviewed matches',[(r['case_id'],r['document']) for r in data['saved'] if r['document'] in dev and (r['proposals']['full_document'] or {}).get('reviewed_matches')])
