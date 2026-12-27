"""Build a training-only, anchor-given TAC relation diagnostic packet. No inference.

The scope is named deliberately: supplied reaction anchors make this a relation
extraction subtask, not full ADR extraction and not SDS semantic support scoring.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import html
import json
import re
import tarfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ARCHIVE = ROOT/'farit/data/external_dataset_verification_20261101/raw/tac_train.tar.gz'
LOG = ROOT/'farit/logs/TASK-033'
DATA = ROOT/'farit/data/tac_scope_cases_20261101'
PAGE = ROOT/'farit/results/tac_scope_cases_20261101.html'


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def dump(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n')


def spans(mention: dict) -> list[dict]:
    starts=mention['start'].split(','); sizes=mention['len'].split(',')
    assert len(starts)==len(sizes)
    return [{'start':int(s),'length':int(n)} for s,n in zip(starts,sizes)]


def quote(text: str, ss: list[dict]) -> str:
    assert isinstance(ss,list) and ss and all(type(s['start']) is int and type(s['length']) is int
        and s['start']>=0 and s['length']>0 and s['start']+s['length']<=len(text) for s in ss)
    return ' '.join(re.sub(r'\s+',' ',text[s['start']:s['start']+s['length']]) for s in ss)


def link_key(link: dict) -> tuple:
    return (link['relation_type'],link['qualifier_type'],
        tuple((s['start'],s['length']) for s in link['spans']))


def score(case: dict, prediction: dict) -> dict:
    """Exact native-annotation proxy and quote alignment, never entailment."""
    errors=[]; keys=[]; aligned=[]
    if prediction.get('case_id')!=case['case_id']:errors.append('case_id mismatch')
    links=prediction.get('links')
    if not isinstance(links,list):links=[];errors.append('links must be a list')
    for link in links:
        try:
            if link['relation_type'] not in {'Effect','Negated','Hypothetical'}:
                raise ValueError('unknown relation_type')
            if link['qualifier_type'] not in {'Severity','Factor','DrugClass','Animal','Negation'}:
                raise ValueError('unknown qualifier_type')
            if type(link['quote']) is not str:
                raise ValueError('quote must be a string')
            observed=quote(case['input']['section']['text'],link['spans'])
            keys.append(link_key(link))
            aligned.append(observed==link['quote'])
        except (KeyError,TypeError,ValueError,AssertionError) as e:
            errors.append(type(e).__name__+': '+str(e))
    if len(set(keys))!=len(keys):errors.append('duplicate predicted links')
    gold={link_key(l) for l in case['gold']['links']}; pred=set(keys)
    return {'valid_contract':not errors,
        'exact_native_annotation_match':not errors and gold==pred and all(aligned),
        'quote_alignment':'violated' if errors else (('satisfied' if all(aligned) else 'violated') if aligned else 'n/a'),
        'matched_links':len(gold&pred),'missing_links':len(gold-pred),'extra_links':len(pred-gold),
        'errors':errors,'semantic_support':'not assessed'}


def build() -> list[dict]:
    selection=json.loads((LOG/'case-selection.json').read_text())
    manifest=json.loads((ROOT/'farit/logs/TASK-032/fetch-manifest-1.json').read_text())
    recorded=next(r['sha256'] for r in manifest if r['name']=='tac_train.tar.gz')
    assert sha(ARCHIVE.read_bytes())==recorded
    cases=[]
    with tarfile.open(ARCHIVE) as archive:
        for meta in selection:
            member=f"train_xml/{meta['document']}.xml"
            data=archive.extractfile(member).read(); root=ET.fromstring(data)
            mentions={m.get('id'):dict(m.attrib) for m in root.findall('.//Mention')}
            anchor=mentions[meta['anchor_id']]
            section=next(s for s in root.findall('Text/Section') if s.get('id')==anchor['section'])
            text=section.text or ''; assert quote(text,spans(anchor))==anchor['str']
            gold_links=[]; refs=[]
            for rel in root.findall('.//Relation'):
                if rel.get('arg1')!=meta['anchor_id']:continue
                qualifier=mentions[rel.get('arg2')]
                assert qualifier['section']==anchor['section'],'Selected task requires all arguments in input section'
                assert quote(text,spans(qualifier))==qualifier['str']
                gold_links.append({'relation_type':rel.get('type'),'qualifier_type':qualifier['type'],
                    'spans':spans(qualifier),'quote':qualifier['str']})
                refs.append({'relation':dict(rel.attrib),'qualifier_mention':qualifier})
            input_record={'case_id':meta['case_id'],'target_drug':root.get('drug'),
                'section':{'id':section.get('id'),'name':section.get('name'),'text':text},
                'reaction_anchor':{'spans':spans(anchor),'quote':anchor['str']}}
            gold={'case_id':meta['case_id'],'links':gold_links}
            bounds=[s for l in gold_links for s in l['spans']]+spans(anchor)
            lo=max(0,min(s['start'] for s in bounds)-110)
            hi=min(len(text),max(s['start']+s['length'] for s in bounds)+150)
            case={**meta,'provenance':{'archive':str(ARCHIVE.relative_to(ROOT)),
                'archive_sha256':recorded,'member':member,'member_sha256':sha(data),
                'anchor_id':meta['anchor_id'],'anchor_xml':anchor,'outgoing_relations':refs},
                'input':input_record,'gold':gold,
                'viewer_excerpt':{'section_start':lo,'text':text[lo:hi],
                    'selection':'Gold-informed display window only; NOT the model input. Full section supplied in input.'}}
            assert score(case,gold)['exact_native_annotation_match']
            cases.append(case)
    DATA.mkdir(parents=True,exist_ok=True)
    dump(DATA/'inputs.json',[c['input'] for c in cases])
    dump(DATA/'gold.json',[c['gold'] for c in cases])
    dump(LOG/'case-packet.json',cases)
    summary={'source_split':'TAC training only','cases':len(cases),
        'documents':len({c['document'] for c in cases}),'slices':dict(Counter(c['slice'] for c in cases)),
        'readiness':dict(Counter(c['readiness'] for c in cases)),
        'gold_links':sum(len(c['gold']['links']) for c in cases),
        'empty_gold_link_controls':sum(not c['gold']['links'] for c in cases),
        'scope':'Purposefully selected anchors, correlated within documents; no prevalence/performance inference.',
        'model_calls':0,'source_archive_sha256':recorded}
    dump(LOG/'summary.json',summary)
    return cases


def probes(cases: list[dict]) -> None:
    by={c['case_id']:c for c in cases};rows=[]
    def record(name: str,cid: str,pred: dict):
        rows.append({'name':name,'case_id':cid,'prediction':pred,'result':score(by[cid],pred),
            'origin':'Controlled mutation of native gold, not LLM output.'})
    record('gold reference reproduction','TAC-001',by['TAC-001']['gold'])
    record('drop placebo relation','TAC-001',{'case_id':'TAC-001','links':[]})
    pred=copy.deepcopy(by['TAC-004']['gold']);pred['links']=[l for l in pred['links'] if l['relation_type']!='Negated']
    record('keep severity but drop negation','TAC-004',pred)
    pred={'case_id':'TAC-010','links':[copy.deepcopy(by['TAC-004']['gold']['links'][0])]}
    record('attach an aligned neighbor qualifier to wrong anchor','TAC-010',pred)
    record('native gold passes despite flagged interpretation','TAC-008',by['TAC-008']['gold'])
    assert rows[0]['result']['exact_native_annotation_match']
    assert all(not r['result']['exact_native_annotation_match'] for r in rows[1:4])
    assert rows[3]['result']['quote_alignment']=='satisfied'
    assert rows[4]['result']['exact_native_annotation_match']
    dump(LOG/'scorer-contract-probes.json',rows)


def render(cases: list[dict]) -> None:
    cards=[]
    for c in cases:
        view=c['viewer_excerpt']; txt=view['text']; base=view['section_start']
        marks=[]
        for s in c['input']['reaction_anchor']['spans']:marks.append((s['start']-base,s['start']+s['length']-base,'anchor'))
        for link in c['gold']['links']:
            for s in link['spans']:marks.append((s['start']-base,s['start']+s['length']-base,'qual'))
        cuts=sorted({0,len(txt)}|{v for a,b,_ in marks for v in [a,b]})
        fragments=[]
        for a,b in zip(cuts,cuts[1:]):
            classes=' '.join(sorted({kind for l,r,kind in marks if l<=a and b<=r}))
            fragment=html.escape(txt[a:b]);fragments.append(f'<mark class="{classes}">{fragment}</mark>' if classes else fragment)
        links=''.join(f'<li><b>{html.escape(l["relation_type"])}</b> → {html.escape(l["qualifier_type"])}: <code>{html.escape(l["quote"])}</code></li>' for l in c['gold']['links']) or '<li>Нет исходящих gold-связей. Это не утверждение об отсутствии любых квалификаторов.</li>'
        flag={'ready_for_annotation_diagnostic':'Основной диагностический набор',
            'alias_policy_question':'Отдельно: политика алиасов',
            'quarantined_annotation_question':'Отдельно: спорная gold-интерпретация'}[c['readiness']]
        cards.append(f'''<article id="{c['case_id']}" data-status="{c['readiness']}" data-slice="{c['slice']}">
<h2>{c['case_id']} · {c['document']} / {c['anchor_id']}</h2><p class="tag">{flag} · {c['slice']}</p>
<p class="excerpt">{''.join(fragments)}</p><p class="legend">Синий — заданная реакция; жёлтый — связанные gold-квалификаторы. Окно показано для чтения; будущий метод получает полный Section.</p>
<ul>{links}</ul><p>{html.escape(c['analyst_note'])}</p>
<details><summary>Проверяемый JSON и исходные XML-атрибуты</summary><pre>{html.escape(json.dumps({'gold':c['gold'],'provenance':c['provenance']},ensure_ascii=False,indent=2))}</pre></details></article>''')
    PAGE.write_text('''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TAC: scope и квалификаторы</title>
<style>body{font:16px/1.6 system-ui;background:#f4f5f7;color:#18263a;max-width:1050px;margin:35px auto;padding:0 22px}h1{line-height:1.2}h2{font-size:21px}article{background:white;border:1px solid #d6deea;border-radius:12px;padding:22px;margin:18px 0}.excerpt{white-space:pre-wrap;font-family:Georgia,serif;line-height:1.8;border-left:4px solid #7792b4;padding-left:16px}.tag,.legend{font-size:13px;color:#56657a}mark{color:inherit;padding:1px 0}mark.anchor{background:#cfe3ff}mark.qual{background:#ffe8a3}mark.anchor.qual{background:#d9d3ff}pre{overflow:auto;font-size:12px;background:#f1f4f8;padding:15px}select,input{font:inherit;padding:8px;border:1px solid #bbc8d8;border-radius:6px;margin:4px}header{background:#f4f5f7;position:sticky;top:0;padding:8px 0;border-bottom:1px solid #ced6df}li{margin:8px 0}.note{background:#fff3d4;padding:14px;border-radius:8px}</style>
<h1>TAC training: принадлежность и квалификаторы</h1><p>12 реальных anchors из 5 документов. Это набор для разбора, не результаты модели. Реакция задана на входе; проверяется восстановление связанных qualifiers.</p>
<p class="note">Gold match и правильная цитата не доказывают смысловую корректность. Два случая вынесены отдельно: алиасы класса и спорная область отрицания. В основном наборе 10 anchors; четыре из них — контроли с пустыми gold links.</p>
<header><input id="search" placeholder="Документ, термин или case ID"><select id="status"><option value="">Все случаи</option><option value="ready_for_annotation_diagnostic">Основной набор</option><option value="alias_policy_question">Алиасы</option><option value="quarantined_annotation_question">Спорная разметка</option></select><span id="count"></span></header>
'''+''.join(cards)+'''<p>Отбор целенаправленный, записи из одних документов зависимы. SDS остаётся основным setting. Источник: официальный TAC training XML; все offsets и relations воспроизведены из архива.</p>
<script>function filter(){const q=document.getElementById('search').value.toLowerCase(),s=document.getElementById('status').value;let n=0;document.querySelectorAll('article').forEach(c=>{const show=(!s||c.dataset.status===s)&&c.textContent.toLowerCase().includes(q);c.hidden=!show;if(show)n++});document.getElementById('count').textContent='Показано: '+n}document.getElementById('search').addEventListener('input',filter);document.getElementById('status').addEventListener('change',filter);filter()</script></html>''')


def main() -> None:
    parser=argparse.ArgumentParser();parser.add_argument('--predictions',type=Path)
    args=parser.parse_args();cases=build();probes(cases);render(cases)
    if args.predictions:
        preds=json.loads(args.predictions.read_text()); by={p['case_id']:p for p in preds}
        if len(by)!=len(preds):raise ValueError('duplicate case_id predictions')
        if set(by)!={c['case_id'] for c in cases}:raise ValueError('prediction case_id set must equal packet')
        dump(LOG/'prediction-scores.json',[{'case_id':c['case_id'],'readiness':c['readiness'],
            'score':score(c,by[c['case_id']])} for c in cases])
    print((LOG/'summary.json').read_text())
    print('Viewer:',PAGE)


if __name__=='__main__':main()
