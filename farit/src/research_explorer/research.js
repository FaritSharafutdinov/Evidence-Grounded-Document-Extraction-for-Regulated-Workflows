function researchRead(){
  try{return JSON.parse(localStorage.getItem('sds.explorer.read.v2'))}catch{return null}
}
function researchChecks(){
  return Object.fromEntries(catalog.research.claims.map(c=>[c.id,JSON.stringify([c.status,c.expect_str,c.found])]))
}
function markResearchRead(){
  const {docs,repo}=catalog.research;
  const marks=Object.fromEntries(docs.map(x=>[x.path,x.hash]));
  try{localStorage.setItem('sds.explorer.read.v2',JSON.stringify({marks,cv:researchChecks(),head:repo?.commits[0]?.sha,at:Date.now()}));return true}
  catch{return false}
}

function researchView(node) {
  const {docs,repo,claims,checked,stale,error,split,derived,warnings}=catalog.research;
  const h=element, wrap=h("div",{class:"desk research"}), text=v=>h("p",{},v),
    row=(...items)=>h("div",{class:"actions"},...items),
    article=(...items)=>h("article",{},...items), minor=s=>h("div",{class:"stamp"},s),
    fold=(title,...items)=>h("details",{},h("summary",{},title),...items),
    badge=(title,bad)=>h("b",{class:bad?"alert":"ok"},title),
    stats=items=>h("div",{class:"pulse"},items.map(([count,title])=>h("div",{},h("b",{},String(count)),title))),
    title=(s,t)=>wrap.append(h("div",{class:"desk-title"},h("h1",{id:"page-title",tabindex:"-1"},s),text(t))),
    dest=(n,s,v)=>navLink(n,s,{view:v,trail:"",doc:"",field:""}),
    url="https://github.com/FaritSharafutdinov/Evidence-Grounded-Document-Extraction-for-Regulated-Workflows/",
    web=(path,t)=>h("a",{href:url+path,target:"_blank",rel:"noopener noreferrer"},t),
    local=(path,t)=>h("a",{href:"../"+path.slice(6).split("/").map(encodeURIComponent).join("/"),target:"_blank",rel:"noopener"},t),
    exp=docs.filter(d=>d.code),selected=exp.find(d=>d.node===node.id),
    records=d=>claims.filter(c=>c.id.split('.')[0]===d.code),
    fail=c=>c.status!=="PASS", dirty=new Set(repo?.dirty||[]),
    decision=d=>catalog.decisions.find(x=>x.node===d.node),
    versions=d=>repo?.history[d.path]||[], commit=s=>repo?.commits.find(x=>x.sha===s),
    linkCommit=s=>web("commit/"+s,s.slice(0,8)+" · "+commit(s)?.label),
    changedSource=d=>Object.values(sources).some(x=>x.path===d.path&&["changed","unreviewed","selection_missing"].includes(x.status)),
    summary=d=>changedSource(d)?d.summary||"Откройте изменённый отчёт.":decision(d)?.result||nodes[d.node]?.summary||d.summary||"Откройте первоисточник для разбора.",
    tools=d=>row(local(d.path,"Источник ↗"),d.node?dest(nodes[d.node],"Карточка","map"):null,
      decision(d)?dest(nodes[d.node],"Почему так","decisions"):null,
      d.node&&state.view!=="claims"?dest(nodes[d.node],"Утверждения","claims"):null,
      d.node&&state.view!=="git"?dest(nodes[d.node],"Git","git"):null);
  function card(d){
    const c=decision(d), last=versions(d)[0], r=records(d);
    return article(minor(d.kind+" · файл изменён "+new Date(d.mtime*1000).toLocaleDateString('ru-RU')),
      h("h3",{},nodes[d.node]?.title||d.title),text(summary(d)),
      changedSource(d)?badge("Источник изменён · требуется сверка карточки",true):c?.alternative?fold("Ограничения и альтернативы",text(c.alternative)):null,
      d.code?row(badge(!r.length?"Нет числовой проверки":stale?"Сверка устарела":r.some(fail)?"Расхождение":"Проверены выбранные числа",stale||!r.length||r.some(fail)),
      !repo?"Git недоступен":dirty.has(d.path)?"Есть локальные изменения":last?linkCommit(last):"Нет истории"):null,tools(d))
  }
  function select(options){
    return h("select",{"aria-label":"Фильтр"},options.map(s=>h("option",{value:s},s)))
  }
  function list(items,filters,match,paint,initial=""){
    const q=h("input",{type:"search",placeholder:"Найти эксперимент, тему или файл…","aria-label":"Поиск по разделу"}),
      f=select(filters),out=h("div",{}),count=minor("");
    q.value=initial;
    function draw(){
      const a=items.filter(x=>match(x,f.value)&&q.value.toLowerCase().trim().split(/\s+/).every(t=>JSON.stringify(x).toLowerCase().includes(t)));
      count.textContent="Показано "+a.length+" из "+items.length;
      out.replaceChildren(...a.map(paint))
    }
    q.oninput=f.onchange=draw;
    wrap.append(row(q,f,h("button",{onclick:()=>{q.value="";f.selectedIndex=0;draw()}},"Сбросить")),count,out);draw()
  }
  if(state.view==="catchup"){
    const old=researchRead();
    const marks=Object.fromEntries(docs.map(x=>[x.path,x.hash])),
      cv=researchChecks(),
      delta=old?docs.filter(d=>old.marks[d.path]!==d.hash):docs,
      gone=Object.keys(old?.marks||{}).filter(p=>!marks[p]),
      changes=old?[...new Set([...Object.keys(cv),...Object.keys(old.cv)])].filter(k=>cv[k]!==old.cv[k]):[],
      start=repo?.commits.findIndex(c=>c.sha===old?.head)??-1,
      commits=repo?.commits.slice(0,start<0?5:start)||[];
    title("Что нового",old?"С отметки "+new Date(old.at).toLocaleString("ru-RU")+". Просмотр не сбрасывает отметку.":"Первый обзор · показана текущая история. Отметьте её прочитанной, чтобы видеть только последующие изменения.");
    wrap.append(stats([[delta.filter(x=>x.code).length,"эксперименты"],[delta.filter(x=>x.kind==="Решение").length,"решения"],[delta.filter(x=>!x.code&&x.kind!=="Решение").length,"отзывы и рецензии"],[changes.length,"изменения проверок"]]));
    const actions=row(h("button",{onclick:()=>{
      try{if(!markResearchRead())throw Error();wrap.replaceWith(researchView(node))}
      catch{actions.append("Хранилище браузера недоступно")}
    }},"Отметить всё прочитанным"),dest(root,"Реестр","claims"),dest(root,"История Git","git"));
    wrap.append(actions,minor("Отметка хранится в этом браузере. Сравнение по содержимому отчётов, решений и отзывов. Обновите открытую страницу после синхронизации."));
    if(stale||claims.some(fail)||catalog.issues.length||!split||derived.length||warnings)wrap.append(article(badge("Нужна сверка",true),text([stale?"Устарела проверка чисел.":"",...claims.filter(fail).map(x=>x.id),...catalog.issues,...derived,!split?"Проверьте split":"",warnings?"Замечания к формулировкам: "+warnings:""].join(" "))));
    if(changes.length)wrap.append(fold("Изменения в реестре",changes.map(k=>article(k,text(old.cv[k]||"Новая запись"),text(cv[k]||"Удалена")))));
    if(gone.length)wrap.append(fold("Больше нет в индексе",gone.map(text)));
    if(commits.length)wrap.append(fold(start<0?"Последние коммиты по исследованию":"Коммиты после отметки · "+commits.length,commits.map(c=>linkCommit(c.sha))));
    if(!delta.length)wrap.append(text("Новых версий материалов нет."));
    const ordered=old?delta:[...exp.slice().sort((a,b)=>b.code.localeCompare(a.code)),...delta.filter(x=>!x.code)];
    wrap.append(...ordered.slice(0,4).map(card));
    if(ordered.length>4)wrap.append(fold("Остальные материалы · "+(ordered.length-4),ordered.slice(4).map(card)));
    wrap.append(fold("Открытые вопросы в карте",allNodes.filter(n=>n.status==="open").map(n=>dest(n,n.title,"map"))))
  }else if(state.view==="claims"){
    title("Реестр утверждений","Научный вывод и проверка чисел показаны отдельно. PASS относится только к зарегистрированным строкам, а не ко всему эксперименту.");
    const pending=exp.filter(d=>!records(d).length),others=claims.filter(c=>!exp.some(d=>records(d).includes(c)));
    wrap.append(stats([[exp.length,"отчёты"],[pending.length,"без числовой проверки"],[claims.length,"проверки всего"],[claims.filter(fail).length,"не PASS при сверке"]]),
      article(badge(stale?"Снимок устарел · нужна повторная проверка":"Последняя проверка · "+checked,stale),
      text("Разбиение: "+(split?"OK":"ошибка")+" · замечания к производным данным: "+derived.length+" · к формулировкам: "+warnings),error?text(error):null));
    function claim(c){
      const file=c.source.split(" ")[0];
      const path=file.startsWith("farit/")?file:(["gold_evidence.jsonl","corpus_stats.json"].includes(file)?"farit/data/corpus/":"farit/results/")+file;
      return fold(c.id+" · "+(stale?"архив · ":"")+c.status,minor(c.scope),text(c.expect_str+" "+(c.unit||"")),text(JSON.stringify(c.found)),text("Основание пересмотра: "+c.falsifier),local(path,c.source))
    }
    const items=exp.map(d=>({...d,result:summary(d),checks:records(d)})).sort((a,b)=>b.code.localeCompare(a.code));
    list(items,["Все отчёты","Без проверки","Проверены числа","Нужна сверка"],(x,f)=>f==="Все отчёты"||(f==="Без проверки"?!x.checks.length:f==="Проверены числа"?x.checks.length&&!stale&&!x.checks.some(fail):stale||!x.checks.length||x.checks.some(fail)),x=>{
      let a=card(x);a.append(...x.checks.map(claim));return a
    },selected?.code);
    wrap.append(fold("Другие проверки · "+others.length,others.map(claim)))
  }else{
    title("История Git","Состояние локальной ветки при сборке. Сравнение с последней известной копией upstream без сетевых запросов. Совпадение не подтверждает текущее состояние GitHub.");
    if(!repo){wrap.append(article("Git недоступен"));return wrap}
    wrap.append(stats([[repo.branch,"ветка"],[repo.head.slice(0,8),"HEAD"],[repo.ahead??"—","впереди"],[repo.behind??"—","позади"]]),
      row(web("tree/"+repo.head+"/farit","Открыть снимок на GitHub ↗"),repo.upstream||"Нет upstream"),
      fold("Локальные пути вне коммита · "+dirty.size,minor("Включая старые черновики. Игнорируемые файлы сюда не входят."),[...dirty].map(minor)),
      fold("Журнал изменений farit/",repo.commits.map(c=>row(c.date,linkCommit(c.sha)))));
    list(exp.map(d=>({...d,log:versions(d).map(commit)})).sort((a,b)=>b.code.localeCompare(a.code)),["Все отчёты","Локальные изменения","Без истории"],(x,f)=>f==="Все отчёты"||(f==="Без истории"?!x.log.length:dirty.has(x.path)),x=>{
      const first=x.log.at(-1),last=x.log[0];
      return article(h("h3",{},x.title),badge(dirty.has(x.path)?"Есть изменения вне коммита":last?"Версия сохранена":"Нет истории",dirty.has(x.path)||!last),
        last?row("Последний",linkCommit(last.sha),web("blob/"+last.sha+"/"+x.path,"Версия отчёта ↗")):null,
        first?minor("Первый снимок по этому пути · "+first.date+" · "+first.sha.slice(0,8)+" · даты опытов могут отличаться"):null,
        x.log.length>1?fold("Все версии",x.log.map(c=>row(c.date,linkCommit(c.sha)))):null,tools(x))
    },selected?.code)
  }
  return wrap
}
