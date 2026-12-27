from extra import collect
from pathlib import Path
import json,csv,base64,re
D=Path(__file__).parent
R=Path('farit/results')
O=R/'SDS-follow-up'
O.mkdir(exist_ok=True)
dev={r['document'] for r in csv.DictReader(open('data/manifest.csv')) if r['split']=='dev'}
def load(p): return json.loads(p.read_text())
def data(i,f):
 a=load(next(R.glob(f'exp{i}*/{f}.json')))
 if isinstance(a,dict):
  assert a['split']=='dev'
  a=a.get('rows',a.get('fields'))
 for r in a:
  for k in ('name','doc','document','donor'):
   if k in r: assert r[k] in dev
 return a
rows={}
for i,f in enumerate('instances dev rotation decisions scores fields pairs rows rows rows rows orders'.split(),16):
 a=data(23 if i==24 else i,f)
 if i==16:a=[r for r in a if r['method'] in ['M1','LOO']]
 if i in (23,24):a=[r for r in a if r['exp']==i]
 rows[i]=a
refs={r['key']:r for i in [24,25] for r in rows[i]}
for r in rows[26]:r['matched_2B']=refs[r['reference']]
for i in [21,23,24,25,26]:
 for r in rows[i]:
  k=r.get('request') if i==21 else r['key']
  if k and (i!=21 or r['marker']):
   x=load(Path('farit/data')/('exp23_24_mlx' if i in [23,24] else f'exp{i}_mlx')/(k+'.json'))
   r.update(messages=x['request']['messages'],completion=x['text'])
data18=load(next(R.glob("exp18*/responses.json")))
assert all(x["split"]=="dev" and x["document"] in dev for x in data18)
for r in rows[18]:
 if r['field']=='product_cas_number':
  r['controls']={x['arm']: {k:v['raw_item'] for k,v in x['fields'].items() if k in ('substance_or_mixture','product_cas_number','chemical_formula','molecular_weight')} for x in data18 if x['document']==r['document'] and x['layer']==r['layer'] and x['arm'] in ['P0','P3','P4','P5']}
rows[23]+=data(23,'name_replay')
for r in rows[21]:
 if r['marker']:r['extractor']=next(x['raw_object'] for x in rows[17] if all(r[k]==x[k] for k in ('doc','arm','layer','field')))
rows[21].sort(key=lambda r:not r['marker'])
for i in (17,18):
 for key,value in load(next(R.glob(f'exp{i}*/formats.json'))).items():rows[i].append(dict(format_example=key,prompt=value))
pics={}
for i,file in [(16,'04-p2'),(17,'04-p4'),(20,'16-p5'),(22,'04-p4'),(24,'8-4'),(27,'20-1')]:
 p=next(R.glob('exp16*/sds_'+file+'.png')) if 'p' in file else Path('farit/data/probe-previews/out'+file+'.png')
 pics[i]=[file.replace('-p',' · page ').replace('-',' · page '),base64.b64encode(p.read_bytes()).decode()]
story=[x.split('|') for x in (D/'story.txt').read_text().splitlines()]
obj=json.dumps([story,rows,pics,collect(dev,rows,load,Path,base64,re,R)],ensure_ascii=False).replace('<',r'\u003c')
assert not re.search(r'sds_2[1-9]|/Users/|[А-Яа-я]',obj)
(O/'SDS_Research_Update_EXP16-27.html').write_text((D/'page.html').read_text().replace('ROTATION',(D/'rotation.html').read_text()).replace('TOOLS_HERE',(D/'tools.html').read_text()).replace('DATA_HERE',obj))
