"use strict";

const deskKey = "sds.explorer.desk.v1";
let desk = {recent:[], notes:{}};
let localOnly = false;
try {
  const saved = JSON.parse(localStorage.getItem(deskKey));
  if (Array.isArray(saved?.recent) && saved.notes) desk = saved;
} catch {localOnly = true;}

function saveDesk() {
  try {localStorage.setItem(deskKey, JSON.stringify(desk));}
  catch {localOnly = true;}
}

function rememberLocation(node) {
  if (state.view==="desk" || state.unavailable || node===root && !state.edge) return;
  const href = route({source:"",anchor:"",compare:false});
  const label = [node.title,state.sample || state.proof || state.doc,viewNames[state.view]].filter(Boolean).join(" · ");
  desk.recent = [{href,label},...desk.recent.filter(item=>item.href!==href)].slice(0,6);
  saveDesk();
}

function auditLink(node) {
  return navLink(node,"Разобрать числа →",{view:"audit",trail:"",subset:"",sample:""});
}

function deskTitle(title,description) {
  return element("header",{class:"desk-title"},element("h1",{id:"page-title",tabindex:"-1"},title),
    element("p",{},description));
}

function workspaceNotes() {
  const href = route({source:"",anchor:"",compare:false});
  const input = element("textarea",{rows:3,placeholder:"Например, проверить область действия цитаты на следующей странице.",
    "aria-label":"Моя заметка"});
  input.value = desk.notes[href]?.text || "";
  const status = element("small",{role:"status"});
  const save = element("button",{class:"quiet",onclick:()=>{
    const label = [nodes[state.entity].title,state.sample || state.proof,viewNames[state.view]].filter(Boolean).join(" · ");
    if (input.value.trim()) desk.notes[href] = {label,text:input.value.trim()};
    else delete desk.notes[href];
    saveDesk();
    status.textContent = localOnly ? "Только в этой вкладке" : desk.notes[href] ? "Сохранено в браузере" : "Заметка удалена";
  }},"Сохранить заметку");
  return element("details",{class:"desk-note"},element("summary",{},desk.notes[href]?"Моя заметка · сохранена":"Оставить заметку"),
    input,save,status);
}

function deskView() {
  const read = researchRead();
  const prior = desk.checkpoint;
  const updated = prior ? catalog.history.filter(chapter=>!prior.chapters.includes(chapter.id)) : catalog.history.slice(-2);
  const changed = prior ? Object.keys(catalog.revisions).filter(id=>prior.revisions[id]!==catalog.revisions[id]) : [];
  const unverified = Object.keys(sources).filter(id=>!["verified","external","indexed"].includes(sources[id].status));
  const affected = allNodes.filter(node=>citedSources(node).some(id=>changed.includes(id)||unverified.includes(id)));
  const notes = Object.entries(desk.notes).filter(([href])=>href.startsWith("#entity="));
  const recent = desk.recent.filter(item=>item.href.startsWith("#entity="));
  const last = catalog.history.at(-1);
  const resume = recent[0] || {href:last.id.startsWith("update.") ? toNode(nodes[last.id],{view:"map"}) : decisionHref(nodes[last.nodes.at(-1)]),label:last.title};
  const mark = element("button",{class:"quiet",onclick:()=>{
    markResearchRead();
    desk.checkpoint={chapters:catalog.history.map(item=>item.id),revisions:catalog.revisions,date:new Date().toISOString()};
    saveDesk();
    byId("main").replaceChildren(deskView());
  }},"Отметить срез просмотренным");
  return element("div",{class:"desk"},deskTitle("Обзор работы","Последняя запись исследования · "+formatDate(last.date)),
    element("section",{class:"desk-resume"},element("small",{},recent.length?"Продолжить с последнего места":"Последняя запись"),
      element("a",{href:resume.href},resume.label+" →"),
      element("p",{},element("b",{},"Последняя запись · "),last.outcome)),
    element("nav",{class:"guide-actions","aria-label":"Быстрые переходы"},
      navLink(root,read?"Что нового · "+catalog.research.docs.filter(d=>read.marks[d.path]!==d.hash).length:"Что нового",{view:"catchup"}),
      navLink(root,"Реестр утверждений",{view:"claims"}),navLink(root,"Git",{view:"git"}),
      element("a",{href:route({source:"brief-dec18",anchor:"",compare:false})},"Разбор 18 декабря"),
      element("a",{href:"exp18_mlx/index.html"},"Ротация маркеров ↗"),
      navLink(root,"Сравнить методы",{view:"audit",subset:"",sample:""}),
      decisionLink(root),navLink(root,"История и письма",{view:"history"}),
      navLink(nodes["experiment.exp15"],"Разбор EXP‑15",{view:"decisions"})),
    element("section",{},element("h2",{},"Визуальные разборы"),lessonLinks()),
    updateLedger(),
    element("div",{class:"desk-columns"},
      element("section",{},element("h2",{},prior?"После отметки от "+formatDate(prior.date):"Последние события"),
        updated.length ? updated.map(ch=>element("article",{},element("small",{},formatDate(ch.date)),
          element("h3",{},ch.title),element("p",{},ch.action),
          element("div",{class:"guide-actions"},ch.nodes.map(id=>navLink(nodes[id],nodes[id].title,{view:"map",trail:"",graph:"network"}))))) :
          element("p",{},"Новых записей в истории нет."),
        changed.length ? element("details",{},element("summary",{},"Новые или обновлённые источники · "+changed.length),changed.map(id=>sourceEntry(id))) : null,
        element("h3",{},"Мои заметки"),notes.length ? notes.map(([href,n])=>element("article",{},element("a",{href},n.label),element("p",{},n.text),
          element("button",{class:"quiet",onclick:()=>{delete desk.notes[href];saveDesk();byId("main").replaceChildren(deskView());}},"Удалить заметку"))) :
          element("p",{},"Заметки из карточек, дерева решений и сравнения появятся здесь."),
        element("h3",{},"Недавно открытые"),recent.map(item=>element("a",{href:item.href},item.label)),
        element("div",{class:"desk-checkpoint"},mark),element("p",{class:"muted"},localOnly?"Память доступна до закрытия вкладки.":"Отметка сохраняется в этом браузере. Сравнение учитывает новые записи истории и версии источников при пересборке.")),
      element("section",{},element("h2",{},"Что требует внимания"),
        ...catalog.issues.map(message=>element("p",{class:"source-state"},message)),
        unverified.length ? unverified.map(id=>sourceEntry(id)) : element("p",{},"При сборке все локальные источники совпали с сохранёнными версиями."),
        affected.length ? element("details",{},element("summary",{},"Связанные узлы для сверки · "+affected.length),
          affected.map(n=>navLink(n,n.title,{view:"map"}))) : null,
        decisionDraft(),
        element("h3",{},"Открытые вопросы"),catalog.home.find(item=>item.node==="question.repair").details.map(t=>element("p",{},t)),
        navLink(nodes["experiment.exp15"],"К опыту с заменой цитаты →",{view:"decisions"}),
        element("a",{href:"ai_research_workflow_20261217.html"},"Как мы работаем с ИИ ↗"))),
    paperShelf());
}

function updateLedger() {
  const entries = catalog.updates.slice().reverse();
  if (!entries.length) return null;
  return grouped("Журнал обновлений · "+entries.length,[
    element("p",{class:"muted"},"Темы выделены локально. Автоматические карточки помогают найти материал. Научные выводы и решения требуют отдельной проверки."),
    ...entries.map(({id,run,topics,focus,actions,feedback},i)=>{
      const node = nodes[id];
      const detail = element("details",{class:"update-entry"},
        element("summary",{},sources[id].title+" · "+node.title),
        focus ? element("h3",{},"Главный вопрос из оригинала") : null,
        element("p",{},node.summary),
        actions.length ? element("details",{},element("summary",{},"Пункты из разбора · "+actions.length),
          element("ol",{},actions.map(item=>element("li",{},item)))) : null,
        element("p",{},element("b",{},"Что проверить · "),node.technical),
        element("div",{class:"guide-actions"},navLink(node,"Открыть на графе →",{view:"map",graph:"network",graphScreen:true,branches:{},trail:""})),
        sourceEntry(id),
        element("h3",{},"Связи с разделами"),
        element("ul",{},topics.map(t=>element("li",{},t.label+" → ",navLink(nodes[t.target],nodes[t.target].title,{view:"map"})))),
        run.session ? element("div",{},
          element("small",{},(feedback?"Архив подсказки · ":"")+run.model+" · "+run.start+" · $"+run.cost),
          element("pre",{},"opencode -s "+run.session),
          element("details",{},element("summary",{},"Запрос и ответ DeepSeek"),
            feedback ? element("p",{},"Архив запроса по ключевым словам. Предложенная моделью трактовка не используется в карточке, графе и истории.") : null,
            element("h4",{},"Отправлено"),element("pre",{},run.prompt),
            element("h4",{},"Получено"),element("pre",{},run.reply))) : element("small",{},"Локальная обработка без модели"));
      detail.open = i === 0;
      return detail;
    })],"update-log");
}

function paperShelf() {
  const papers = allNodes.filter(node=>node.type==="paper");
  return grouped("Библиотека · "+papers.length,[
    element("p",{class:"muted"},"DeepSeek предложил темы по названиям и кратким описаниям. Переходы к проекту подобраны по теме. Это ориентиры для чтения."),
    element("div",{class:"node-grid"},papers.map(node=>element("article",{},
      element("small",{},node.topic.label+" · "+catalog.papers[node.id.slice(6)].year),
      element("h3",{},node.title),element("p",{},node.summary),
      element("div",{class:"guide-actions"},
        navLink(node,"На графе",{view:"map",graph:"network",graphScreen:true,branches:{},trail:""}),
        navLink(nodes[node.topic.node],"В проекте",{view:node.topic.view,trail:""}),
        fileLink(sources[node.id].href,"Оригинал ↗")))))]);
}

const auditMethods = {legacy:"Прежний support",rules:"Правила",qwen35_2b:"Qwen3.5 2B",qwen25_7b:"Qwen2.5 7B"};
const auditLabels = {SUPPORTED:"Принято",UNSUPPORTED:"Отклонено",REVIEW:"На ревью"};
function auditTable(columns, rows, groups) {
  return element("div",{class:"research-table",tabindex:"0"},element("table",{},
    element("thead",{},groups ? element("tr",{class:"matrix-bands"},groups.map(([name,count])=>
      element("th",{colspan:count,scope:"colgroup"},name))) : null,
      element("tr",{},columns.map(title=>element("th",{scope:"col"},title)))),
    element("tbody",{},rows.map(row=>element("tr",{},row.map((cell,index)=>element(index?"td":"th",{},cell)))))));
}

function experimentIndex() {
  const experiments = allNodes.filter(n=>n.type==="experiment").sort((a,b)=>b.date.localeCompare(a.date));
  return element("div",{class:"desk"},deskTitle("Сравнение экспериментов","Выбери число, чтобы увидеть все случаи, которые в него вошли."),
    grouped("Как менялись вердикты",[
      element("p",{},"В EXP‑11 правила разрабатывались на этих примерах. В EXP‑12 их перенесли на другие dev-документы. Различия выборок не позволяют трактовать изменение долей как чистый эффект метода."),
      ...["experiment.exp11","experiment.exp12"].map(id=>verificationMatrix(nodes[id],catalog.audit[id])),
    ]),grouped("Все эксперименты карты",auditTable(["Эксперимент","Что проверяли","Ограничение"],experiments.map(n=>{
      const step=decisionFor(n);
      return [element("div",{class:"audit-index"},navLink(n,n.title,{view:"decisions"}),catalog.audit[n.id]?auditLink(n):null),
        step?.why || n.summary,step?.alternative || n.deep];
    }))));
}

function verificationGroups(data) {
  const main=data.rows.filter(row=>!row.reference.context_mode || row.reference.context_mode==="standard");
  const groups={all:{label:"Основная выборка",rows:main}};
  const controls=data.rows.filter(row=>!main.includes(row));
  if(controls.length) groups.controls={label:"Контроли продолжения страницы",rows:controls};
  for (const [id,label] of Object.entries(auditMethods)) {
    for (const [truth,expected] of [["SUPPORTED","достаточная опора"],["UNSUPPORTED","слабая опора"]]) {
      const cohort=main.filter(row=>row.reference.verdict===truth);
      for (const [verdict,name] of Object.entries(auditLabels)) {
        groups[id+"-"+truth+"-"+verdict]={label:label+" · "+expected+" · "+name,
          total:cohort.length,rows:cohort.filter(row=>row.verdicts[id].verdict===verdict)};
      }
    }
  }
  return groups;
}

function groupLink(node,id,group,label) {
  if (!group.rows.length) return label;
  return element("a",{class:"audit-count",href:route({entity:node.id,view:"audit",edge:"",trail:"",subset:id,sample:""}),
    title:group.label,"aria-current":state.entity===node.id && state.subset===id?"true":null},label);
}

function verificationMatrix(node,data) {
  if (!data.rows.length) return element("p",{class:"source-state"},"Проверьте версии источников "+node.title);
  const groups=verificationGroups(data);
  const rows=Object.entries(auditMethods).map(([id,label])=>{
    const cost=data.cost[id];
    const cells=["SUPPORTED","UNSUPPORTED"].flatMap(truth=>Object.keys(auditLabels).map(verdict=>{
      const key=id+"-"+truth+"-"+verdict;
      const group=groups[key];
      return groupLink(node,key,group,group.rows.length+"/"+group.total);
    }));
    return [label,...cells,(cost.run_wall_s ?? cost.wall_s).toLocaleString("ru-RU",{maximumFractionDigits:3})+" с"];
  });
  return element("article",{class:"audit-matrix"},element("h3",{},node.title),
    auditTable(["Метод","Сохранил","Ложно отклонил","На ревью","Ошибочно принял","Отклонил","На ревью","Время"],rows,
      [["",1],["Достаточная опора по ревью",3],["Недостаточная опора по ревью",3],["Весь запуск",1]]),
    element("div",{class:"guide-actions"},["all","controls"].filter(k=>groups[k]).map(k=>groupLink(node,k,groups[k],groups[k].label+" · "+groups[k].rows.length))),
    element("small",{},"Время всего запуска"+(groups.controls?", включая четыре контроля":"")+". Для правил учтена обработка готовых входов, для моделей — также загрузка и генерация."));
}

function bboxGroups(data) {
  const groups={all:{label:"Все ответы",rows:data.rows}};
  const labels={true:"Прошёл",false:"Провал",null:"Без вердикта"};
  for(const row of data.rows) {
    const current=row.joint.ocr_strict;
    const id=String(row.old_joint)+"-"+current;
    groups[id] ??= {label:labels[row.old_joint]+" → "+labels[current],rows:[]};
    groups[id].rows.push(row);
  }
  return groups;
}

function bboxSummary(node,groups) {
  return element("article",{class:"audit-matrix"},element("h3",{},"Что изменилось у тех же ответов M4/OCR"),
    element("p",{},"Слева в каждой группе — исходный joint с native-рамкой, справа — joint с OCR-эталоном. Пороги остались прежними. Один прежний проход остался без вердикта, поэтому чистый прирост меньше числа восстановленных ответов."),
    element("div",{class:"guide-actions"},Object.entries(groups).map(([id,group])=>groupLink(node,id,group,group.label+" · "+group.rows.length))),
    fileLink("exp09_negative_controls_viewer_20261106.html","Открыть отдельные отрицательные контроли ↗"));
}

function rowCitation(row,cite) {
  const pdf=catalog.corpus[row.document].pdf;
  return element("blockquote",{},cite.text," ",fileLink(pdf?pdf+"#page="+cite.page:null,"стр. "+cite.page+" ↗"));
}

function bboxCase(row) {
  const pred=row.prediction;
  const quotes=pred.evidence?[pred.evidence]:pred.premises || [];
  const metrics=value=>value ? [value.coverage,value.iou].map(n=>Number.isFinite(n)?n.toFixed(3):"—").join(" / ") : "—";
  return [
    element("p",{},element("code",{},pred.state+" · "+(pred.value??"null"))),
    quotes.length?quotes.map(c=>rowCitation(row,c)):element("p",{},"Ответ без цитаты."),
    element("p",{},"Ось bbox · "+row.bbox.native_strict+" → "+row.bbox.ocr_strict),
    row.groups.map(group=>element("article",{},element("strong",{},group.role+" · требуется "+group.minimum+" из "+group.targets.length),
      group.targets.map(target=>element("div",{},rowCitation(row,target),
        element("small",{},"Привязка к OCR · "+target.projection.status),
        auditTable(["Эталон","Coverage / IoU"],[["Native",metrics(target.ocr_metrics?.native)],["OCR",metrics(target.ocr_metrics?.ocr)]]))))),
    row.joint.ocr_strict===null?element("p",{class:"source-state"},"Различие в пробеле помешало точному поиску OCR-эталона. Рамку нельзя оценить по этому протоколу."):null,
  ];
}

function verifierCase(row) {
  const ref=row.reference;
  return [
    element("p",{},row.owner," · ",element("code",{},row.field+" → "+row.claim.state+" / "+(row.claim.value??"null"))),
    row.citations.map(cite=>rowCitation(row,cite)),
    element("p",{},element("strong",{},ref.verdict==="SUPPORTED"?"Опора достаточна":"Опора недостаточна")," · "+ref.origin),
    element("p",{},ref.reason),
    row.key==="REF-saved"?element("p",{},"Статус REF зависит от политики. В EXP‑13 его вынесли за пределы однозначных ошибок."):null,
    auditTable(["Проверка","Вердикт","Пояснение из прогона"],Object.entries(auditMethods).map(([id,label])=>{
      const result=row.verdicts[id];
      return [label,auditLabels[result.verdict],result.parse==="invalid"?"Нарушена схема JSON. Строгий парсер отправил ответ на ревью.":result.reason];
    })),
    row.reference.context_mode ? fileLink("exp12_five_pairs.html#"+row.key,"Сырые ответы моделей для "+row.key+" ↗") : null,
  ];
}

function currentAuditRecord(node) {
  const data=catalog.audit[node.id];
  if (!data) return null;
  const groups=node.id==="experiment.exp09"?bboxGroups(data):verificationGroups(data);
  const group=Object.hasOwn(groups,state.subset)?groups[state.subset]:groups.all;
  return group.rows.find(row=>row.key===state.sample) || group.rows[0];
}

function auditView(node) {
  const data=catalog.audit[node.id];
  if (!data) return experimentIndex();
  const bbox=node.id==="experiment.exp09";
  const groups=bbox?bboxGroups(data):verificationGroups(data);
  const selected=Object.hasOwn(groups,state.subset)?groups[state.subset]:groups.all;
  const row=currentAuditRecord(node);
  const heading=deskTitle(node.title,node.summary);
  const links=element("nav",{class:"guide-actions"},navLink(root,"← К матрице",{view:"audit",sample:"",subset:""}),
    decisionLink(node),navLink(node,"На графе",{view:"map",graph:"network",graphScreen:true,trail:""}),
    navLink(node,"К протоколу и выводам",{view:"evidence"}));
  if(!data.rows.length) return element("div",{class:"desk"},heading,links,element("p",{class:"source-state"},"Нужно сверить источники перед пересчётом."),sourceSection(data.sources));
  return element("div",{class:"desk"},heading,links,
    bbox?bboxSummary(node,groups):verificationMatrix(node,data),
    element("div",{id:"audit-heading"},element("small",{},node.title),
      element("h2",{},selected.label+" · "+selected.rows.length),
      element("button",{class:"quiet",onclick:()=>byId("page-title").scrollIntoView()},"↑ К таблице")),
    state.sample && row?.key!==state.sample ? element("p",{class:"source-state"},"Выбранной записи нет в группе. Показана первая доступная."):null,
    element("div",{class:"audit-grid"},
      element("nav",{class:"audit-list","aria-label":"Случаи результата"},selected.rows.map(item=>
        element("a",{href:route({sample:item.key}),"aria-current":item===row?"true":null},
          element("strong",{},bbox?item.document:item.key),element("small",{},bbox?item.field:item.document+" · "+item.field)))),
      row?element("article",{class:"audit-record"},element("h3",{},row.key),
        bbox?bboxCase(row):verifierCase(row),
        element("details",{class:"raw"},element("summary",{},"Исходные поля и контекст · JSON"),element("pre",{},JSON.stringify(row,null,2))),
        workspaceNotes(),panelActions(node)):null),
    sourceSection(citedSources(node)));
}

function decisionDraft() {
  const block = element("details",{class:"desk-note draft"});
  const inputs = [
    ["origin","Кто предложил и когда?"],
    ["question","Какой вопрос решаем?"],
    ["options","Какие варианты обсуждали?"],
    ["choice","Что выбрали и почему?"],
    ["pending","Что отложили и при каком условии вернёмся?"],
    ["evidence","На какие записи опираемся?"],
  ];
  const form=element("form",{});
  const stored=desk.draft || {};
  for (const [key,label] of inputs) {
    const field=element("textarea",{rows:2,name:key});
    field.value=stored[key] || "";
    form.append(element("label",{},label,field));
  }
  const status=element("p",{role:"status"});
  form.addEventListener("input",()=>{
    desk.draft=Object.fromEntries(new FormData(form));
    saveDesk();
    status.textContent=localOnly?"Черновик доступен до закрытия вкладки.":"Черновик сохранён в этом браузере.";
  });
  form.append(element("button",{type:"submit",class:"quiet"},"Скопировать для агента"),status);
  form.onsubmit=async event=>{
    event.preventDefault();
    const values=Object.fromEntries(new FormData(form));
    const message=["Проверь черновик решения по источникам проекта. Отдели факты от трактовок. Предложи изменения карты для согласования.",
      ...inputs.map(([key,label])=>label+"\n"+(values[key].trim() || "Не указано")),
      "Не меняй файлы и не запускай эксперименты без явного подтверждения."].join("\n\n");
    if (await copy(message)) status.textContent="Запрос скопирован.";
    else status.replaceChildren(element("textarea",{rows:8,readonly:""},message));
  };
  block.append(element("summary",{},"Записать развилку исследования"),
    element("p",{},"Личный черновик. В дерево решений запись попадёт после сверки и обновления проекта."),form);
  return block;
}
