from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,sys,random
from functools import lru_cache
sys.path.insert(0,'farit/data/video_lib')
import imageio_ffmpeg as ff
spoken='--spoken' in sys.argv
base=Path('farit/results/exp16_prior_m1')
rows,stats,_=json.JSONDecoder().raw_decode((base/'play.html').read_text().split('delta]=',1)[1])[0]
assert len(rows)==140 and all(i==r[0]*7+i%7 for i,r in enumerate(rows))
ink='#153641';green='#087967';red='#bd482e';purple='#75539c';grey='#dfe6e4'
@lru_cache(None)
def font(n,b):
 return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if b else '')+'.ttf',n)
def text(x,y,s,n=26,c=ink,b=False,center=False):
 f=font(n,b)
 assert d.textlength(s,font=f)<=(1280-x if not center else 2*min(x,1280-x)),s
 d.text((x,y),s,font=f,fill=c,anchor='mm' if center else 'lm')
def box(x,y,w,h,c,r=10):
 d.rounded_rectangle((x,y,x+w,y+h),min(r,h//2,w//2),c)
def ease(x):
 x=min(1,max(0,x));return x*x*(3-2*x)
titles=['Сколько у нас наблюдений?','Как угадать ответ без документа?','Когда частый ответ ошибается','Что делать при ничьей?','Где значение напечатано явно?','Семь ошибок в четырёх документах','Заново вытянем 20 документов','Насколько устойчива точность?']
notes=[
('В каждом столбце один паспорт безопасности (SDS). В нём семь полей.','Проверяем, верно ли M1 определила состояние и значение каждого поля.'),
('Убираем SDS 04 и берём самый частый ответ остальных 19 SDS. Это prior.','Для молекулярной массы M1 повторила prior, хотя на странице 4 есть число.'),
('В 69 полях prior совпал с эталоном. Приглушим эти клетки.','Осталось 71 расхождение. Посмотрим, всегда ли у нас есть лидер по частоте.'),
('В 40 полях все 19 ответов встречаются по одному разу. Это названия и поставщики.','Исключим ничьи. В 31 поле есть единственный лидер, который расходится с эталоном.'),
('Из 31 поля оставим 19 с конкретным значением в тексте.','За рамками среза остались 5 указаний неприменимости, 6 пропусков и 1 вывод.'),
('На SDS 04 и 13 приходится пять из семи ошибок. Поля одного SDS связаны.','Все семь ошибок совпали с prior. Само совпадение ещё не объясняет причину.'),
('Берём SDS целиком, с возвращением. Повторы учитываем каждый раз.','Число полей с явным значением меняется вместе с составом выборки.'),
('Полосы показывают ориентировочные 95% интервалы по 100 000 выборок SDS.','На 19 полях оценка особенно чувствительна к выбору документов.')]
if spoken:
 titles[0]='Модель прочитала документ или угадала?'
 titles[2]='Когда подсказка частоты подводит'
 titles[4]='Можно показать ответ на странице?'
 captions=['Что мы можем узнать по правильному ответу?', 'Частый ответ (prior) совпал с ошибкой модели', 'Выделяем расхождения с эталоном', 'Нет лидера по частоте — нет однозначного prior', '19 из 31 — вложенная группа', 'Семь ошибок связаны с четырьмя документами', 'Бутстрэп по документам · отбор с возвращением', 'Ориентировочные 95% интервалы · 100 000 выборок']
rng=random.Random(16)
samples=[[rng.randrange(20) for _ in range(20)] for i in range(4)]
def frame(k,t):
 global d
 im=Image.new('RGB',(1280,720),'#f4f3ec');d=ImageDraw.Draw(im)
 text(64,46,'EXP–16     /     M1    ·    NATIVE    ·    DEV',21,green,True)
 text(1100,46,f'0{k+1}   /   08',22,ink,True)
 text(64,119,titles[k],49,ink,True)
 box(60,178,1160,350,'white',22)
 if k==1:
  for j,(label,val) in enumerate([('Prior','Неприменимо'),('Эталон SDS 04','102'),('Ответ M1','Неприменимо')]):
   x=260+j*380
   if t>([3,7,10][j] if spoken else j*1.6):
    y=340+int(35*(1-ease((t-([3,7,10][j] if spoken else j*1.6))*2)))
    text(x,y-48,label,26,ink,False,True)
    text(x,y+21,val,41,green if j==1 else red,True,True)
  text(640,461,'Молекулярная масса   /   R-134a',24,ink,False,True)
 elif k==7:
  for j in range(5):text(370+j*190,233,str(j*25)+'%',21,ink,False,True)
  for j,s in enumerate([2,3]):
   y=313+114*j;lo,hi=stats[s][0];q=[14/31,12/19][j]
   text(102,y,['14 / 31','12 / 19'][j],36,ink,True)
   text(370,y-32,['45,2%','63,2%'][j],25,green,True)
   text(800,y-32,f'{lo} – {hi}%'.replace('.',','),24)
   box(370,y,760,16,grey)
   w=int((hi-lo)*7.6*ease(t/2-j*.45))
   if w:box(370+lo*7.6,y,w,16,'#7dcab7')
   box(370+760*q-4,y-8,8,32,ink)
  text(100,492,'Срезы вложены. В обоих случаях модель и исходный prior те же.',22)
 else:
  s=[0,0,1,2,3,3,3][k];idx=min(3,int(t/3));ids=samples[idx] if k==6 else list(range(20))
  a=n=0
  for i,num in enumerate(ids):
   x=101+i*55
   if k==5 and num in [3,12] and t>(6 if spoken else 1):box(x-5,190,52,268,'#ffe2ce')
   text(x+21,212,f'{num+1:02}',19,ink,True,True)
   for j,(_,stage,r,*_) in enumerate(rows[num*7:num*7+7]):
    active=stage>=s
    if active:n+=1;a+=int(r==0)
    y=234+32*j
    u=ease((t-i*.065)*1.6)
    if k==0:scale=u
    elif k in (2,3,4) and stage==s-1:scale=1-.62*u
    else:scale=1 if active else .38
    if scale>.05:
     color=[green,red,purple][r] if k in (5,6) else green
     box(x+21*(1-scale),y+13*(1-scale),42*scale,26*scale,color if scale>.5 else grey,5)
  msg={0:'20 документов    ×    7 полей    =    140 ответов',2:'140 полей    −    69 совпадений    =    71 расхождение',3:'71 расхождение    −    40 ничьих    =    31 конфликт',4:'19 полей    /    12 документов',5:'12 верных ответов',6:f'Выборка {idx+1}     /     Верно {a} из {n}     /     {100*a/n:.1f}%'.replace('.',',')}[k]
  text(420 if k==5 else 640,490,msg,29,green,True,True)
  if k==5:text(860,490,'7 ошибок как у prior',29,red,True,True)
 if spoken:text(640,604,captions[k],32,ink,True,True)
 for j,line in enumerate([] if spoken else notes[k]):text(64,583+j*47,line,26,ink,j==0)
 for j in range(8):
  box(64+145*j,682,135,6,grey)
  w=int(135*min(1,max(0,k-j+t/durations[k])))
  if w:box(64+145*j,682,w,6,green)
 return im
durations=[10,14,11,12,12,13,14,16] if spoken else [8,11,9,10,10,10,12,12]
for k in range(8):frame(k,6)
output=Path('farit/data/movie16/visual.mp4') if spoken else base/'exp16.mp4'
fps=15
writer=ff.write_frames(str(output),(1280,720),fps=fps,codec='libx264',macro_block_size=1,output_params=['-an','-movflags','+faststart','-preset','veryfast','-crf','17'])
writer.send(None)
for k,length in enumerate(durations):
 for i in range(length*fps):writer.send(frame(k,i/fps).tobytes())
writer.close()
print(ff.count_frames_and_secs(str(output)))
