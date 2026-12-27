def collect(dev,rows,load,Path,base64,re,R):
 import pymupdf
 clips={}
 for n in ('04','13','16'):
  assert f'sds_{n}.pdf' in dev
  for p in (R/'exp16_prior_m1').glob(f'sds_{n}-p*.png'):
   clips[p.stem[4:]]=base64.b64encode(p.read_bytes()).decode()
 assert 'sds_19.pdf' in dev
 with pymupdf.open('documents/sds_19.pdf') as pdf:
  clips['19-p1']=base64.b64encode(pdf[0].get_pixmap(matrix=pymupdf.Matrix(1.4,1.4)).tobytes('png')).decode()
 def read(i,f):
  r=load(Path(f'farit/data/exp{i}_mlx/{f}.json'))
  assert r['config']['split']=='dev' and r['config']['document'] in dev
  return r['messages'][1]['content'].splitlines()
 inputs={}
 for r in rows[20]+rows[22]:
  d=r.get('document',r.get('name'))[:-4]
  k=d+'_'+r['layer']+'_'+r['arm']
  edit=r['edit']
  if 'columns' in r:lines=read(22,k+'_'+edit)
  elif edit=='original':lines=read(17,k)
  else:lines=read(20,k+'_'+edit)
  pos=next((i for i,v in enumerate(lines) if 'molecular weight' in v.lower()),None)
  if pos is None:assert edit=='removed'
  r['input_excerpt']='[Mass row removed]' if pos is None else '\n'.join(lines[max(0,pos-1):pos+2])
  if edit=='original' and 'columns' not in r:
   inputs[k]=[v for v in lines if re.search('811-97-2|7440-37-1|14808-60-7|formula|molecular weight',v,re.I)][:5]
 for r in rows[23]:
  if r.get('exp')==23:assert r['donor'] in dev
 return dict(clips=clips,inputs=inputs)
