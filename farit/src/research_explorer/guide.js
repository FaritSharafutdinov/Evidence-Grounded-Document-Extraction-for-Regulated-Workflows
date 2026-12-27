"use strict";

function corpusAction() {
  return element("a", {class:"primary-link", href:toNode(nodes["dataset.sds"], {view:"corpus"})},
    "Открыть каталог документов SDS →");
}

function fileLink(href, label) {
  return href ? element("a", {href, target:"_blank", rel:"noopener"}, label) : null;
}

function corpusView() {
  const corpus = catalog.corpus;
  if (!corpus) return grouped("Документы", element("p", {class:"empty"}, "Замороженная разметка dev отсутствует в этой копии."));
  const entries = Object.entries(corpus);
  const [document, record] = state.doc ? [state.doc, corpus[state.doc]] : entries[0];
  const fields = Object.entries(record.gold.fields);
  const filter = element("input", {type:"search", placeholder:"Документ, поставщик или шаблон", "aria-label":"Поиск по документам"});
  const rows = entries.map(([id, item]) => element("tr", {"data-selected":id === document ? "true" : null},
    element("th", {scope:"row"}, element("a", {href:route({doc:id,field:""}), "aria-current":id === document ? "true" : null}, id)),
    element("td", {}, item.supplier),
    element("td", {}, item.gold.product_form ? element("span",{class:"corpus-form"},item.gold.product_form) : "—"),
    element("td", {class:"corpus-pages"}, String(item.pages)),
    element("td", {}, element("span",{class:"corpus-files"},fileLink(item.pdf,"PDF"),fileLink(item.ocr,"OCR")))));
  filter.addEventListener("input", () => {
    const query = normalizeSearch(filter.value).trim();
    entries.forEach(([id, item], index) => {
      rows[index].hidden = !normalizeSearch([id,item.supplier,item.template,item.gold.product_form].join(" ")).includes(query);
    });
  });
  const card = element("div", {class:"research-note corpus-record"},
    element("div", {class:"corpus-record-heading"},
      element("p", {class:"corpus-record-meta"},
        element("strong",{},record.supplier),
        element("span",{},[record.template, record.regime, record.scan ? "скан" : "PDF с текстовым слоем"].join(" · "))),
      element("div", {class:"guide-actions"}, fileLink(record.pdf,"Открыть PDF ↗"), fileLink(record.ocr,"Открыть OCR JSON ↗"),
        fileLink(sources["corpus-gold"].href,"Замороженный gold v1.3 ↗"))),
    fields.map(([key, field]) => {
      const references = field.resolved_evidence.length ? field.resolved_evidence : field.resolved_premises;
      return element("details", {class:"field-record", open:state.field === key ? "" : null},
        element("summary", {}, element("code",{class:"corpus-field-key"},key),
          element("span",{class:"corpus-field-state","data-state":field.state},field.state),
          field.value ? element("span",{class:"corpus-field-value"},field.value) : null),
        element("div",{class:"field-record-body"},
          element("p", {class:"corpus-derivation"}, "Тип gold · ",element("code",{},field.derivation),
            field.rule ? [" · ",element("code",{},field.rule)] : null),
          references.map(ref => element("blockquote", {},
            fileLink(record.pdf ? record.pdf + "#page=" + ref.page : null,"Стр. " + ref.page + " ↗"),
            element("p", {}, ref.text))),
          !references.length ? element("p", {}, "Эталонная цитата отсутствует.") : null,
          field.note ? element("p", {}, field.note) : null,
          element("details", {class:"raw"}, element("summary",{},"Открыть запись gold"),element("pre",{},JSON.stringify(field,null,2)))));
    }),
    element("details", {class:"field-record"}, element("summary", {}, "Состав · " + record.gold.ingredients.items.length + " строк"),
      element("div",{class:"field-record-body"},
        element("p", {}, "Состояние блока · " + record.gold.ingredients.state),
        element("pre",{},JSON.stringify(record.gold.ingredients,null,2)))));
  const recordSection = grouped("Разметка · " + document, card, "corpus-selection");
  recordSection.id = "corpus-record";
  return [
    grouped("Выберите документ", [
      element("div",{class:"corpus-toolbar"},
        element("p", {class:"guide-lead"},
          element("strong",{},String(entries.length))," документов · ",
          element("strong",{},String(entries.reduce((sum,[,item])=>sum+item.pages,0)))," страница · gold v1.3 · dev"),
        filter),
      element("div",{class:"research-table corpus-table",role:"region","aria-label":"Каталог dev SDS",tabindex:"0"},
        element("table",{},element("thead",{},element("tr",{},["Документ","Поставщик","Форма в gold","Стр.","Файлы"].map(text=>element("th",{scope:"col"},text)))),
          element("tbody",{},rows)))],"corpus-catalog"),
    recordSection,
  ];
}

const answerStates = {
  PRESENT: ["concept.state-present", "state-present"],
  NO_DATA: ["concept.state-no-data", "state-no-data"],
  NOT_APPLICABLE: ["concept.state-not-applicable", "state-na"],
  NOT_STATED: ["concept.state-not-stated", "state-not-stated"],
};
const comparisonAxes = {
  state: "concept.score-state",
  value: "concept.score-value",
  page: "concept.score-page",
  span: "concept.score-span",
  bbox: "concept.bbox",
  derivation: "concept.score-derivation",
  support: "concept.support",
  verbatim: "concept.score-verbatim",
  joint: "concept.score-joint",
};

function answerView(node) {
  const selected = branchContains(nodes["concept.answer"], node) ? node : nodes["concept.answer"];
  const flow = [
    ["dataset.sds","Документ","PDF, native или OCR","corpus"],
    ["concept.fields","Поле","Что извлекаем"],
    ["concept.states","Claim","Что утверждаем"],
    ["concept.evidence","Evidence","На что ссылаемся"],
    ["concept.derivation","Derivation","Как получили ответ"],
    ["concept.scoring","Оценка","Семь осей и joint"],
  ];
  const examplesByNode = allNodes.filter(item => item.scoredExample);
  const stateExample = Object.values(answerStates).find(([id])=>id === selected.id);
  const definition = selected.id !== "concept.answer" && !selected.scoredExample
    ? element("article",{class:"research-note answer-definition"},
    element("h3",{},selected.title),
    element("p",{},formatted(selected.summary)),
    element("p",{},formatted(selected.technical)),
    stateExample ? stateCorpusLink(stateExample[1]) : null,
    selected.id === "concept.score-status" ? scoreStatuses() : null,
    element("div",{class:"guide-actions"},examplesByNode
      .filter(item=>selected.sources.includes(item.scoredExample.score))
      .map(item=>navLink(item,item.scoredExample.label,{view:"answer"})),
      selected.id === "concept.fields" ? definitionLink("concept.forms","Категории формы продукта",selected) : null),
    sourceSection(selected.sources)) : null;
  const scored = ["concept.scoring","concept.support","concept.bbox"].includes(selected.id)
    ? grouped("Открыть сохранённый пример", element("div",{class:"guide-actions"},
      fileLink(sources["mass-pdf"].href,"PDF · стр. 4 ↗"),
      navLink(nodes["case.score-mass"],"Разбор всех этапов",{view:"answer"}),
      fileLink(sources["slice-view"].href,"Таблица всех осей ↗"),
      navLink(nodes["experiment.exp12"],"Как support использован в EXP‑12",{view:"evidence"})),
      "scored-shortcuts") : null;
  const supportExample = selected.id === "concept.support"
    ? grouped("Проверка на конкретном ответе",element("div",{class:"source-list"},["form-score","form-gold","form-pdf"].map(sourceEntry))) : null;
  const comparison = grouped("Три ответа из сохранённых прогонов", [
    element("p", {class:"guide-lead"}, "Сравните, что сказал извлекатель, на что он сослался и по каким критериям прошёл ответ."),
    element("nav",{class:"guide-actions answer-tabs","aria-label":"Примеры ответов SDS"},examplesByNode.map(item =>
      element("a",{href:toNode(item,{view:"answer"}),"aria-current":selected === item ? "page" : null},item.scoredExample.label))),
    selected.scoredExample ? scoredExample(selected) : null,
  ],"answer-examples");
  const assessment = branchContains(nodes["concept.scoring"],selected);
  const stateTopic = branchContains(nodes["concept.states"],selected) && !selected.scoredExample;
  const mainDefinition = !assessment && !stateTopic ? definition : null;
  return [
    grouped("Из документа к ответу и оценке",[
      element("ol",{class:"answer-flow"},flow.map(([id,title,subtitle,view])=>
      element("li",{"data-current-section":branchContains(nodes[id],selected) ? "true" : null},
        element("a",{href:toNode(nodes[id],{view:view || "answer"}),"aria-current":selected.id===id?"page":null},
        element("strong",{},title),element("span",{},subtitle))))),
      mainDefinition,
      navLink(selected,"Показать на графе →",{view:"map",graph:"branch",graphScreen:true,trail:""}),
    ],"answer-route"),
    mainDefinition ? researchNotes(selected) : null,
    grouped("Состояния поля",[
      element("nav",{class:"guide-actions answer-tabs answer-tabs-keys","aria-label":"Состояния поля"},
        Object.entries(answerStates).map(([label,[id]])=>definitionLink(id,label,selected))),
      stateTopic ? definition : null,
      element("p",{class:"label-distinction"},element("code",{},"NOT_APPLICABLE"),
        " означает, что поле неприменимо к объекту. Статус оси ",
        definitionLink("concept.score-status","n/a",selected)," означает, что оценщик пропустил конкретную проверку."),
    ],"answer-reference"),
    stateTopic ? researchNotes(selected) : null,
    grouped("Как читается оценка",[
      element("nav",{class:"guide-actions answer-tabs answer-tabs-keys","aria-label":"Критерии сравнения"},
        Object.entries(comparisonAxes).map(([label,id])=>definitionLink(id,label,selected)),
        definitionLink("concept.score-status","Статусы осей",selected)),
      assessment ? definition : null,
      assessment ? element("p",{class:"label-distinction"},element("code",{},"verbatim"),
        " проверяет, есть ли цитата в источнике. ",element("code",{},"support"),
        " проверяет, подтверждает ли она утверждение по правилам оценщика.") : null,
    ],"answer-reference"),
    !mainDefinition && !stateTopic ? researchNotes(selected) : null,
    supportExample, scored,
    comparison,
  ];
}

function definitionLink(id, label, selected) {
  return element("a",{href:toNode(nodes[id],{view:"answer"}),"aria-current":selected.id === id ? "page" : null},label);
}

function stateCorpusLink(id) {
  const source = sources[id];
  const doc = source.record.document;
  return navLink(nodes["dataset.sds"],"Эталон в " + doc,{view:"corpus",doc,field:source.afterRecord.at(-1)});
}

function scoreStatuses() {
  const labels = [
    ["satisfied","Проверка прошла"],
    ["violated","Проверка провалена"],
    ["undecidable","Правила не смогли вынести вердикт"],
    ["n/a","Проверка пропущена"],
  ];
  return element("dl",{class:"claim-fields"},labels.flatMap(([status,label])=>[
    element("dt",{},element("code",{},status)),element("dd",{},label),
  ]));
}

function scoredExample(node) {
  const {score, gold, prediction, recheck} = node.scoredExample;
  if (!sources[score].preview) return element("p",{class:"empty"},"Запись оценки недоступна в этой сборке.");
  const trace = JSON.parse(sources[score].preview);
  const pdf = catalog.corpus?.[trace.document]?.pdf;
  function refPage(page) {
    return page && fileLink(pdf ? pdf + "#page=" + page : null,"Стр. " + page + " ↗");
  }
  const claim = (state,value,derivation,rule) => element("dl",{class:"claim-fields"},
    [["state",state],["value",value],["derivation",derivation],["rule",rule]].flatMap(([key,value])=>[
      element("dt",{},key),element("dd",{},element("code",{},
        key === "state" && Object.hasOwn(answerStates,value)
          ? navLink(nodes[answerStates[value][0]],value,{view:"answer"}) : value ?? "null")),
    ]));
  return [
    element("div",{class:"example-header"},
      element("p", {class:"example-id"}, element("code",{},trace.document + " / " + trace.field),
        element("span",{},trace.method + " / " + trace.layer + " · S4, gold v1.3"),fileLink(pdf,"PDF ↗")),
      element("p",{class:"example-result"},
        navLink(nodes[comparisonAxes.joint],"joint",{view:"answer"}),
        element("strong",{class:"axis-status","data-status":trace.joint_pass ? "satisfied" : "violated"},
          trace.joint_pass ? "Ответ прошёл" : "Ответ не прошёл"),
        trace.failed_axes.length ? element("span",{},trace.failed_axes.join(", ")) : null)),
    element("div",{class:"answer-compare"},
      element("article",{class:"research-note"},
        element("h3",{},"Эталон"), claim(trace.gold_state,trace.gold_value,trace.kind,trace.gold_rule),
        trace.gold_targets.length ? trace.gold_targets.map(target =>
          element("blockquote",{},refPage(target.page),element("p",{},target.text))) :
          element("p",{class:"muted"},"В эталоне нет цитаты."), sourceSection([gold])),
      element("article",{class:"research-note"},
        element("h3",{},"Ответ модели"), claim(trace.predicted_state,trace.predicted_value,trace.predicted_derivation,trace.predicted_rule),
        trace.predicted_evidence ? element("blockquote",{},refPage(trace.predicted_page),element("p",{},trace.predicted_evidence)) :
          element("p",{class:"muted"},"Ответ без цитаты."), sourceSection(prediction ? [prediction] : [score]))),
    scoringSteps(trace),
    recheck && sources[recheck].preview ? bboxReplay(JSON.parse(sources[recheck].preview)) : null,
    sourceSection([score]),
  ];
}

function scoringSteps(trace) {
  const rows = nodes["concept.scoring"].table.rows;
  const status = {satisfied:"Прошла", violated:"Не прошла", undecidable:"Не определено", "n/a":"Пропущена"};
  const explain = {
    state: "Эталон " + trace.gold_state + " · ответ " + trace.predicted_state + ".",
    value: "Эталон " + (trace.gold_value ?? "null") + " · ответ " + (trace.predicted_value ?? "null") + ".",
    page: "Эталон " + (trace.gold_pages.join(", ") || "без страницы") + " · ответ " + (trace.predicted_page ?? "без страницы") + ".",
    span: "Требуемые фрагменты в эталоне · " + trace.n_targets + ".",
    bbox: "Сохранённая оценка S4 использует native-рамку эталона.",
    derivation: "Эталон " + trace.kind + " · ответ " + trace.predicted_derivation + ".",
    support: trace.support_note ? "Пояснение оценщика ниже в оригинале." : "Отдельного пояснения в этой записи нет.",
  };
  const checks = [
    ...rows.map(([axis,what]) => [axis,what,trace.axes[axis] === "n/a" ? "Проверка пропущена для этого поля в данной записи." : explain[axis],trace.axes[axis]]),
    ["verbatim","Промежуточный флаг дословности. Ищет цитату в текстовом слое указанной страницы после нормализации.",
      trace.predicted_evidence ? "Записанный флаг · " + trace.verbatim + "." :
        "Цитаты нет. Сохранённый флаг true означает, что проверять дословность было нечего.",
      !trace.predicted_evidence ? "n/a" : trace.verbatim ? "satisfied" : "violated"],
    ["joint","Совместный итог по семи осям.",
      trace.failed_axes.length ? "Не прошли · " + trace.failed_axes.join(", ") + "." : "Все применимые оси прошли.",
      trace.joint_pass ? "satisfied" : "violated"],
  ];
  const cards = checks.map(([axis,what,example,value])=>element("li",{},element("details",{},
    element("summary",{},element("code",{},axis),element("span",{class:"axis-status","data-status":value},status[value])),
    element("p",{},what),element("p",{},example),
    axis === "support" && trace.support_note ? element("blockquote",{},trace.support_note) : null,
    navLink(nodes[comparisonAxes[axis]],"Что проверяет " + axis,{view:"answer"}))));
  return grouped("Раскройте каждую проверку",element("ol",{class:"axis-checks"},cards),"answer-axis-section");
}

function bboxReplay(record) {
  const comparisons = record.groups[0].targets[0].ocr_metrics;
  const buttons = new Map();
  const readout = element("p",{class:"bbox-readout","aria-live":"polite"});
  const percent = new Intl.NumberFormat("ru-RU",{style:"percent",maximumFractionDigits:1});
  function show(layer) {
    for (const [id,button] of buttons) button.setAttribute("aria-pressed", String(id === layer));
    const metric = comparisons[layer];
    const rule = layer + "_strict";
    readout.replaceChildren(
      "Coverage " + percent.format(metric.coverage) + " · IoU " + metric.iou.toFixed(3) + " · ",
      element("strong",{},record.joint[rule] ? "joint прошёл" : "joint не прошёл"));
  }
  for (const [layer,label] of [["native","Native-эталон"],["ocr","OCR-эталон"]])
    buttons.set(layer, element("button",{type:"button",class:"quiet",onclick:()=>show(layer)},label));
  show("native");
  return grouped("Одна и та же рамка модели, два эталона",[
    element("p",{},"В EXP‑09 изменили рамку сравнения. Текст ответа, рамка модели и пороги остались прежними."),
    element("div",{class:"button-row"},[...buttons.values()]), readout,
    sourceSection(["mass-ocr"]),
  ],"bbox-replay");
}

function trailChoices(view) {
  return grouped("Маршруты по решениям",element("div",{class:"node-grid trail-choices"},
    Object.values(trails).map(trail=>element("a",{
      class:"node-card", href:toNode(nodes[trail.steps[0].node],{view,trail:trail.id,graph:"network",origin:"",layer:"both",expanded:false}),
      "aria-current":state.trail === trail.id ? "true" : null,
    },element("strong",{},trail.title),element("span",{class:"node-summary"},trail.summary)))));
}

function trailNavigator(trail, node, view) {
  const active = trail.steps.find(step=>step.node===node.id);
  const otherView = view === "map" ? "history" : "map";
  const otherHref = toNode(nodes[active?.node || trail.steps[0].node],{view:otherView,graph:"network"});
  return element("section",{class:"trail-panel"+(view === "history" ? " history-route" : ""),"aria-label":trail.title},
    element("div",{class:"trail-heading"},
      element("h3",{},trail.title),
      element("div",{class:"guide-actions"},
        element("a",{href:otherHref},view === "map" ? "Показать в истории" : "Показать на графе"),
        element("a",{href:toNode(view === "history" ? root : node,{view,trail:"",expanded:false})},"Закрыть маршрут"))),
    element("ol",{class:"trail-steps"},trail.steps.map(({node:id,role,link})=>{
      const item = nodes[id];
      const edge = links[link];
      return element("li",{},
        element("a",{href:toNode(item), "aria-current":item === node ? "step" : null},
          element("span",{},role),element("strong",{},item.title)),
        edge ? element("a",{class:"trail-relation",href:toNode(item,{edge:edge.id}),
          "aria-label":edge.summary},(edge.to === id ? "→ " : "← ") + linkNames[edge.type]) : null);
    })),
    active ? element("p", {class:"trail-summary"}, formatted(node.summary)) : null);
}

function historyChapters(node) {
  const area = ancestorPath(node)[1];
  const related = area && catalog.history.filter(chapter => chapter.nodes.some(id=>branchContains(area,nodes[id])));
  const trail = trails[state.trail];
  const chapters = trail ? catalog.history.filter(chapter=>trail.chapters.includes(chapter.id)) :
    related?.length ? related : catalog.history;
  return grouped("Почему менялся план",[
    node !== root ? navLink(root,"Открыть историю всего проекта",{view:"history"}) : null,
    element("ol",{class:"history-chapters"},chapters.map(chapter =>
    element("li", {id:chapter.id},
      element("time",{datetime:chapter.date},formatDate(chapter.date)),
      element("article",{class:"history-chapter"},
        element("h3",{},chapter.title),
        element("dl",{class:"history-story-grid"},[
          ["trigger","Что привело к вопросу",chapter.trigger],
          ["action","Что сделали",chapter.action],
          ["outcome","Что выяснили",chapter.outcome],
          ["lesson","Какой исследовательский приём здесь виден",chapter.lesson],
        ].map(([kind,label,text])=>element("div",{"data-kind":kind},element("dt",{},label),element("dd",{},text)))),
        element("div",{class:"guide-actions"},chapter.nodes.map(id=>navLink(nodes[id],nodes[id].title,{view:"map"}))),
        sourceSection(chapter.sources)))))],"history-section");
}
