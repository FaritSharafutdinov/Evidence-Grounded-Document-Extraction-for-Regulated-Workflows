"""Frozen, training-only, supplied-anchor/paragraph MLX development smoke.

prepare/run read no gold. score is an explicit later phase. No SDS imports,
no remote inference, no model downloads, no schema or prompt repair calls.
"""
from __future__ import annotations
import argparse
import collections
import datetime as dt
import hashlib
import importlib.metadata
import itertools
import json
import os
from pathlib import Path
import re
import time

ROOT=Path(__file__).resolve().parents[3]
LOG=ROOT/'farit/logs/TASK-034'
DATA=ROOT/'farit/data/tac_local_smoke_20261101'
INPUTS=ROOT/'farit/data/tac_scope_cases_20261101/inputs.json'
MODEL=Path.home()/'.cache/huggingface/hub/models--mlx-community--Qwen3.5-2B-MLX-4bit/snapshots/93760be4f1f69842a46bc13dbdc0f19e291392a3'
VERSION='v1'
IDS=['TAC-001','TAC-003','TAC-004','TAC-005','TAC-006','TAC-007','TAC-009','TAC-010','TAC-011','TAC-012']
SYSTEM='''You perform TAC adverse-reaction modifier relation extraction, not clinical advice.
The reaction occurrence between <reaction_anchor> tags is supplied. Return all modifier links
attached to THAT occurrence in the provided paragraph, not to neighboring reaction occurrences.
Use the TAC inventory: Effect for Severity; Negated for Negation or a Factor excluding the
event from the target drug (including placebo or background disease); Hypothetical for
Animal, DrugClass or hedging Factor. These are annotation categories, not general truth values.
Do not invent links for every contextual number or phrase: frequency, a generic section reference,
or 'more common than placebo' alone is not a modifier link in this inventory.
For each link return relation_type, qualifier_type and quote_parts copied verbatim from the
UNMARKED paragraph. qualifier_type is Severity, Factor, Negation, Animal or DrugClass.
quote_parts is a nonempty array of strings, normally one string; use multiple ordered fragments
only for a discontinuous modifier. Preserve distinct modifiers such as separately stated grades.
Do not give character offsets. If there are no links in this inventory return links: [].
Output only JSON: {"case_id": "the supplied ID", "links": [{"relation_type": "...",
"qualifier_type": "...", "quote_parts": ["..."]}]}. No explanations or markdown.'''

def digest(data:bytes)->str:return hashlib.sha256(data).hexdigest()
def canonical(value)->bytes:return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def write(path:Path,value):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
def filehash(path:Path)->str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(8*1024*1024),b''):h.update(block)
    return h.hexdigest()

def paragraph(record:dict)->dict:
    text=record['section']['text'];spans=record['reaction_anchor']['spans']
    start=min(s['start'] for s in spans);end=max(s['start']+s['length'] for s in spans)
    breaks=list(re.finditer(r'\n\s*\n',text))
    lo=max([m.end() for m in breaks if m.end()<=start] or [0])
    hi=min([m.start() for m in breaks if m.start()>=end] or [len(text)])
    raw=text[lo:hi];marked=raw
    for s in reversed(spans):
        a=s['start']-lo;b=a+s['length']
        marked=marked[:a]+'<reaction_anchor>'+marked[a:b]+'</reaction_anchor>'+marked[b:]
    return {'section_start':lo,'section_end':hi,'text':raw,'marked_text':marked}

def prepare():
    inputs=json.loads(INPUTS.read_text());by={r['case_id']:r for r in inputs}
    requests=[]
    for cid in IDS:
        r=by[cid];p=paragraph(r)
        payload={'case_id':cid,'target_drug':r['target_drug'],
            'reaction_text':r['reaction_anchor']['quote'],'paragraph':p['marked_text']}
        messages=[{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(payload,ensure_ascii=False)}]
        requests.append({'case_id':cid,'paragraph':p,'messages':messages,'messages_sha256':digest(canonical(messages))})
    protocol={'version':'tac-quote-parts-paragraph-'+VERSION,'case_ids':IDS,'input_sha256':filehash(INPUTS),
        'requests_sha256':digest(canonical(requests)),'system_prompt_sha256':digest(SYSTEM.encode()),
        'model_snapshot':str(MODEL),'model_label':'mlx-community/Qwen3.5-2B-MLX-4bit (development smoke only)',
        'temperature':0,'seed':0,'enable_thinking':False,'max_tokens':1200,
        'context':'gold-free paragraph around supplied reaction anchor; no gold-informed viewer window',
        'target':'typed qualifier text set, not full-section native-offset or semantic-support score',
        'no_examples_or_repairs':True,'model_downloads':False,'remote_inference':False,
        'limits':'10 purpose-selected, previously viewed training anchors in 5 correlated documents; not unbiased evaluation.'}
    LOG.mkdir(parents=True,exist_ok=True);DATA.mkdir(parents=True,exist_ok=True)
    frozen=LOG/'protocol.json'
    if frozen.exists() and json.loads(frozen.read_text())!=protocol:
        raise RuntimeError('Frozen protocol changed; create a new version/run, never overwrite it')
    write(frozen,protocol);write(DATA/'requests.json',requests)
    write(LOG/'preflight.json',{'requests':len(requests),'paragraph_characters':{r['case_id']:len(r['paragraph']['text']) for r in requests},
        'input_fields_used':['case_id','target_drug','section.text','reaction_anchor.spans','reaction_anchor.quote'],
        'no_gold_files_read_in_prepare':True,'protocol_sha256':filehash(frozen)})
    print('PREPARED',len(requests),'requests; frozen protocol',filehash(frozen),flush=True)

def run():
    # Set before importing runtime. A local snapshot path forbids accidental downloads.
    os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
    protocol=json.loads((LOG/'protocol.json').read_text());requests=json.loads((DATA/'requests.json').read_text())
    assert digest(canonical(requests))==protocol['requests_sha256']
    assert filehash(INPUTS)==protocol['input_sha256']
    assert MODEL.is_dir()
    started=time.perf_counter();import mlx.core as mx
    from mlx_lm import load,stream_generate
    from mlx_lm.sample_utils import make_sampler
    mx.random.seed(0)
    # Existing cached model, no remote code or downloads.
    mx.set_memory_limit(4*1024**3)
    mx.set_cache_limit(512*1024**2)
    weights={f.name:{'bytes':f.stat().st_size,'sha256':filehash(f)} for f in MODEL.glob('*.safetensors')}
    model,tokenizer=load(str(MODEL),tokenizer_config={'trust_remote_code':False})
    metadata={'model_label':protocol['model_label'],'snapshot':str(MODEL),'weights':weights,
        'packages':{n:importlib.metadata.version(n) for n in ['mlx','mlx-lm','transformers']},
        'config_sha256':filehash(MODEL/'config.json'),'tokenizer_config_sha256':filehash(MODEL/'tokenizer_config.json'),
        'model_load_and_hash_wall_s':time.perf_counter()-started,'started_utc':dt.datetime.now(dt.timezone.utc).isoformat(),
        'device':str(mx.default_device()),'memory_limit_bytes':4*1024**3,'protocol_sha256':filehash(LOG/'protocol.json')}
    write(LOG/'runtime.json',metadata)
    outdir=LOG/'responses';outdir.mkdir(exist_ok=True)
    print('MODEL LOADED',metadata['model_load_and_hash_wall_s'],'seconds',flush=True)
    for req in requests:
        target=outdir/(req['case_id']+'.json')
        if target.exists():
            existing=json.loads(target.read_text());assert existing['messages_sha256']==req['messages_sha256']
            assert existing['protocol_sha256']==metadata['protocol_sha256']
            print('REUSE',req['case_id'],flush=True);continue
        prompt=tokenizer.apply_chat_template(req['messages'],tokenize=False,add_generation_prompt=True,enable_thinking=False)
        t=time.perf_counter();chunks=[];final=None
        print('GENERATE',req['case_id'],'input chars',len(prompt),flush=True)
        try:
            for response in stream_generate(model,tokenizer,prompt=prompt,max_tokens=1200,sampler=make_sampler(temp=0)):
                chunks.append(response.text);final=response
            row={'case_id':req['case_id'],'messages_sha256':req['messages_sha256'],
                'protocol_sha256':metadata['protocol_sha256'],'rendered_prompt_sha256':digest(prompt.encode()),
                'raw_text':''.join(chunks),'prompt_tokens':final.prompt_tokens,
                'generation_tokens':final.generation_tokens,'finish_reason':final.finish_reason,
                'peak_memory_gb':final.peak_memory,'generation_wall_s':time.perf_counter()-t,'error':None}
        except Exception as e:
            row={'case_id':req['case_id'],'messages_sha256':req['messages_sha256'],
                'protocol_sha256':metadata['protocol_sha256'],'raw_text':''.join(chunks),
                'generation_wall_s':time.perf_counter()-t,'error':type(e).__name__+': '+str(e)}
            write(target,row);raise
        write(target,row);print('DONE',req['case_id'],row['generation_tokens'],row['finish_reason'],round(row['generation_wall_s'],2),flush=True)
        mx.clear_cache()
    write(LOG/'run-completion.json',{'complete':True,'case_ids':protocol['case_ids'],
        'response_files':[str(p.relative_to(ROOT)) for p in sorted(outdir.glob('*.json'))],
        'observed_wall_s_this_invocation':time.perf_counter()-started})

def norm(text:str)->str:return re.sub(r'\s+',' ',text).strip()

def align_parts(text:str,parts:list[str])->dict:
    """Count ordered literal placements, never selecting by gold or nearest distance."""
    patterns=[]
    for part in parts:
        words=norm(part).split(' ')
        pat=r'\s+'.join(re.escape(w) for w in words)
        if words[0][0].isalnum():pat=r'(?<!\w)'+pat
        if words[-1][-1].isalnum():pat+=r'(?!\w)'
        patterns.append([(m.start(),m.end()) for m in re.finditer(pat,text)])
    combos=1
    for xs in patterns:combos*=len(xs)
    if combos>10000:return {'status':'ambiguous','count':None,'reason':'placement enumeration cap reached'}
    chains=[list(c) for c in itertools.product(*patterns) if all(a[1]<=b[0] for a,b in zip(c,c[1:]))]
    return {'status':'unique' if len(chains)==1 else 'ambiguous' if chains else 'unmatched',
        'count':len(chains),'unique_spans':chains[0] if len(chains)==1 else None}

def parse(raw:str)->tuple[dict,str]:
    raw=raw.strip();mode='strict_json'
    if raw.startswith('```') and raw.endswith('```'):
        raw=re.sub(r'^```(?:json)?\s*','',raw)[:-3].strip();mode='stripped_markdown_fence'
    return json.loads(raw),mode

def score():
    # Gold is intentionally first read in this post-generation phase.
    gold={r['case_id']:r for r in json.loads((ROOT/'farit/data/tac_scope_cases_20261101/gold.json').read_text())}
    requests=json.loads((DATA/'requests.json').read_text());rows=[]
    for req in requests:
        path=LOG/'responses'/(req['case_id']+'.json')
        if not path.exists():raise RuntimeError('Incomplete run: '+req['case_id'])
        response=json.loads(path.read_text());errors=[];predkeys=[];alignments=[];payload=None;mode=None
        try:
            payload,mode=parse(response['raw_text'])
            if not isinstance(payload,dict) or payload.get('case_id')!=req['case_id']:raise ValueError('case_id/root mismatch')
            if not isinstance(payload.get('links'),list):raise ValueError('links must be list')
            for link in payload['links']:
                rt=link['relation_type'];qt=link['qualifier_type'];parts=link['quote_parts']
                if rt not in ['Negated','Hypothetical','Effect'] or qt not in ['Severity','Factor','Negation','Animal','DrugClass']:raise ValueError('unknown relation/qualifier type')
                if not isinstance(parts,list) or not parts or any(type(p) is not str or not norm(p) for p in parts):raise ValueError('quote_parts requires nonempty strings')
                predkeys.append((rt,qt,' '.join(norm(p) for p in parts)))
                alignments.append(align_parts(req['paragraph']['text'],parts))
            if len(predkeys)!=len(set(predkeys)):raise ValueError('duplicate typed-text links')
        except (ValueError,TypeError,KeyError) as e:errors.append(type(e).__name__+': '+str(e))
        gkeys={(l['relation_type'],l['qualifier_type'],norm(l['quote'])) for l in gold[req['case_id']]['links']}
        pkeys=set(predkeys);unmatched=any(a['status']=='unmatched' for a in alignments)
        if response.get('error'):errors.append(response['error'])
        exact=not errors and not unmatched and gkeys==pkeys
        rows.append({'case_id':req['case_id'],'payload':payload,'parse_mode':mode,'valid_schema':not errors,
            'typed_qualifier_text_exact':exact,'gold_links':sorted(gkeys),'predicted_links':sorted(pkeys),
            'missing_links':sorted(gkeys-pkeys),'extra_links':sorted(pkeys-gkeys),'quote_placements':alignments,
            'errors':errors,'generation_finish_reason':response.get('finish_reason'),
            'semantic_support':'not assessed','native_offset_score':'not computed'})
    write(LOG/'scores.json',rows)
    responses=[json.loads((LOG/'responses'/(r['case_id']+'.json')).read_text()) for r in requests]
    summary={'scope':'10 selected training anchors; supplied reaction/paragraph; MLX4bit development smoke, no canonical SDS comparison',
        'cases':len(rows),'model_calls_recorded':len(responses),'valid_schema':sum(r['valid_schema'] for r in rows),
        'typed_qualifier_text_exact':sum(r['typed_qualifier_text_exact'] for r in rows),
        'failed_case_ids':[r['case_id'] for r in rows if not r['typed_qualifier_text_exact']],
        'ambiguous_quote_links':sum(a['status']=='ambiguous' for r in rows for a in r['quote_placements']),
        'unmatched_quote_links':sum(a['status']=='unmatched' for r in rows for a in r['quote_placements']),
        'prompt_tokens':sum(r.get('prompt_tokens',0) for r in responses),
        'completion_tokens':sum(r.get('generation_tokens',0) for r in responses),
        'sum_generation_wall_s':sum(r['generation_wall_s'] for r in responses),
        'finish_reasons':dict(collections.Counter(r.get('finish_reason') for r in responses)),
        'interpretation':'Typed qualifier-text reference matching, NOT semantic entailment, full extraction, or unbiased generalization.'}
    write(LOG/'summary.json',summary);print(json.dumps(summary,ensure_ascii=False,indent=2))

def main():
    global LOG,DATA,SYSTEM,VERSION
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['prepare','run','score']);p.add_argument('--version',choices=['v1','v2'],default='v1');a=p.parse_args()
    VERSION=a.version
    if VERSION=='v2':
        LOG=LOG/'v2';DATA=DATA/'v2'
        SYSTEM=SYSTEM.replace('Use the TAC inventory: Effect for Severity; Negated for Negation or a Factor excluding the\nevent from the target drug (including placebo or background disease); Hypothetical for\nAnimal, DrugClass or hedging Factor. These are annotation categories, not general truth values.',
            'The relation_type enum contains exactly these literal strings: ["Effect", "Negated", "Hypothetical"].\nMapping: relation_type="Effect" for qualifier_type="Severity"; relation_type="Negated" for\nNegation or a Factor excluding the event from the target drug (including placebo or background\ndisease); relation_type="Hypothetical" for Animal, DrugClass or hedging Factor.\nReturn only the enum string in relation_type. These are annotation categories, not general truth values.')
    {'prepare':prepare,'run':run,'score':score}[a.phase]()
if __name__=='__main__':main()
