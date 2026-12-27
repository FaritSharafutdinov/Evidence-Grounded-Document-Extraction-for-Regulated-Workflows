"use strict";

function introLink(label = "Введение · с чего начать →") {
  return navLink(nodes["concept.introduction"],label,{view:"intro"});
}

function researchSnapshot() {
  const dateOfStatus = catalog.history.map(chapter=>chapter.date).sort().at(-1);
  const destinations = {
    "area.verification": [
      ["experiment.exp13","Сравнение верификаторов","evidence"],
      ["decision.compare-verifiers","Почему сравниваем на одинаковых входах","history"],
    ],
    "area.evaluation": [
      ["experiment.exp09","Проверка рамок OCR","evidence"],
      ["decision.kit-policy","Решения по комплектам","map"],
    ],
    "question.repair": [
      ["experiment.exp15","Первый опыт замены цитаты","evidence"],
      ["question.repair","Что ещё нужно проверить","map"],
    ],
  };
  return element("div",{class:"snapshot"},
    element("p",{class:"snapshot-date"},"По материалам до ",element("time",{datetime:dateOfStatus},formatDate(dateOfStatus))),
    catalog.home.map(item=>{
    const actions = destinations[item.node] || [[item.node,nodes[item.node].title,"map"]];
    return element("details",{class:"snapshot-item"},
      element("summary",{},element("strong",{},item.title),element("span",{},item.text)),
      element("div",{class:"snapshot-expanded"},
        item.details.map(text=>element("p",{},text)),
        element("div",{class:"guide-actions"},actions.map(([id,label,view])=>navLink(nodes[id],label,{view}))),
        sourceSection(item.sources)));
  }));
}

function introductionView() {
  const sample = catalog.introduction;
  const prediction = JSON.parse(sources["mass-pred"].preview);
  return element("div",{class:"introduction"},
    element("section",{class:"intro-opening"},
      element("p",{class:"intro-lead"},"Мы хотим получать из документа ответ, который можно проверить по самому документу."),
      element("p",{},"Например, паспорт безопасности сообщает свойства химического продукта, состав и меры предосторожности. Человек ищет конкретную характеристику, читает нужный фрагмент и определяет, к какому объекту он относится. Мы проверяем, насколько надёжно это делает система извлечения."),
      introTrace(sample,prediction),
      element("div",{class:"intro-purpose"},
        element("article",{},element("h2",{},"Практическая задача"),
          element("p",{},"Дать системе документ и список полей. По каждому полю получить состояние, значение, если его можно установить, и опору в документе, когда она нужна.")),
        element("article",{},element("h2",{},"Исследовательский вопрос"),
          element("p",{},"Почему правильное значение иногда сопровождается слабым доказательством? Помогает ли проверка объекта, условий и предпосылок обнаружить такие случаи, сохранив хорошие ответы?"))),
      element("p",{},"SDS служат основной экспериментальной площадкой. Вопрос о научном вкладе уточняется по мере проверки результатов. Дальнейшее восстановление недостающей опоры — отдельная открытая задача."),
      sourceSection(["thesis","steering-oct19","steering-nov05"])),
    grouped("Посмотрим на один ответ от начала до конца",[
      element("p",{},"Берём реальный sds_04.pdf, продукт R-134a. Ищем molecular_weight — молекулярную массу. Ниже показаны документ и сохранённый прогон M4/OCR. Кнопки открывают этапы уже выполненного извлечения."),
      introWalkthrough(sample,prediction),
    ],"intro-example"),
    grouped("Что измеряет оценщик",[
      element("p",{},"Gold — сохранённая эталонная разметка. С ней сравнивают ответ и местоположение цитаты. Support дополнительно проверяет, подтверждает ли приведённый текст собственное утверждение ответа."),
      element("div",{class:"intro-checks"},[
        ["Ответ","state и value","Верно ли указаны состояние и значение?","concept.states"],
        ["Место","page, span и bbox","Найдена ли нужная страница, текст и рамка?","concept.bbox"],
        ["Обоснование","derivation и support","Совпадает ли способ вывода и подтверждает ли цитата утверждение?","concept.support"],
        ["Общий итог","joint","Прошли ли все применимые проверки?","concept.score-joint"],
      ].map(([title,keys,text,id])=>element("a",{href:toNode(nodes[id],{view:"answer"})},
        element("h3",{},title),element("code",{},keys),element("p",{},text)))),
      element("p",{},"Состояние поля показывает, что известно о нужном объекте. PRESENT означает установленное значение, NO_DATA — явное сообщение об отсутствии данных, NOT_APPLICABLE — неприменимость характеристики, NOT_STATED — отсутствие достаточных сведений о поле в документе."),
      navLink(nodes["concept.answer"],"Открыть весь справочник состояний и проверок →",{view:"answer"}),
      sourceSection(["schema","scorer","ontology"])]),
    grouped("Почему правильного значения может быть мало",[
      element("p",{},"В том же документе M1/native правильно ответил SUBSTANCE на вопрос о форме продукта, но сослался на заголовок раздела 1. В заголовке нет утверждения о форме."),
      introWeakEvidence(),
      element("p",{},"На других разобранных случаях похожее затруднение возникает, когда число относится к ингредиенту, свойство — к Part A, а вопрос задан обо всём комплекте, или из цитаты пропало существенное условие. Так возникла рабочая постановка о проверке смысла найденной опоры."),
      element("div",{class:"guide-actions"},
        navLink(nodes["case.score-form"],"Открыть полное сравнение",{view:"answer"}),
        navLink(nodes["case.cas-saved"],"Пример CAS ингредиента",{view:"system"}),
        navLink(nodes["case.qualifier-flash"],"Пример условия",{view:"system"})),
      sourceSection(["form-score","steering-oct30","exp13"])]),
    grouped("Как мы пришли к текущему этапу",[
      element("ol",{class:"intro-evolution"},[
        ["Сначала искали доказательства","Сравнивали порядок страниц, поисковые методы и ранжирование. Измеряли, попали ли все нужные фрагменты в ограниченный контекст.","experiment.retrieval-baselines"],
        ["Проверили измерение и разметку","Разобрали native/OCR, исправили сопоставление рамок, добавили отрицательные контроли, сохранили gold и отдельно рассмотрели спорные цели.","area.evaluation"],
        ["Сравнили способы проверки цитаты","На тех же утверждениях и цитатах сравнили прежний support, простые правила и контекстные Qwen. Измеряли пропуски плохой опоры, сохранение хороших пар, отклонения, ревью и затраты.","experiment.exp13"],
        ["Открытые проверки","Предстоит определить итоговый критерий локализации, оценить извлечение по целям компонентов и измерить результат восстановления опоры.","question.repair"],
      ].map(([title,text,id])=>element("li",{},element("h3",{},title),element("p",{},text),navLink(nodes[id],"Открыть на карте",{view:"map"})))),
      element("p",{},"Результаты относятся к dev-материалам и условиям каждого эксперимента. Примеры для сравнения верификаторов выбирались целенаправленно. По ним можно изучать механизмы ошибок, а частоту во всём корпусе нужно измерять отдельным дизайном."),
      element("div",{class:"guide-actions"},
        navLink(root,"Читать историю с письмами и решениями",{view:"history"}),
        navLink(nodes["experiment.exp13"],"Открыть сравнение верификаторов",{view:"evidence"})),
      researchSnapshot(),
    ]),
  );
}

function introTrace(sample,prediction) {
  const [x,y,width,height] = sample.highlight;
  const arrow = () => element("span",{class:"intro-trace-arrow","aria-hidden":"true"},"→");
  const evidence = prediction.evidence;
  return element("ol",{class:"intro-trace","aria-label":"Пример входа и ответа"},
    element("li",{class:"intro-trace-document"},
      element("span",{class:"intro-trace-label"},"Документ"),
      element("code",{},sample.document),
      element("div",{class:"intro-trace-sheet","aria-hidden":"true"},
        element("div",{class:"intro-trace-image",style:`--trace-x:${-x*100}%;--trace-y:${-(y+height/2)*100}%`},
          element("img",{src:sample.image,alt:""}),
          element("span",{class:"intro-trace-ink",style:`left:${x*100}%;top:${y*100}%;width:${width*100}%;height:${height*100}%`}))),
      arrow()),
    element("li",{class:"intro-trace-field"},
      element("span",{class:"intro-trace-label"},"Ищем молекулярную массу"),
      element("code",{},sources["mass-pred"].afterRecord.at(-1)),
      arrow()),
    element("li",{class:"intro-trace-result"},
      element("span",{class:"intro-trace-label"},"Ответ с цитатой"),
      element("div",{class:"intro-trace-value"},
        element("strong",{},prediction.value),
        element("span",{class:"intro-trace-label"},"Страница " + evidence.page)),
      element("q",{},evidence.text)));
}

function introWalkthrough(sample,prediction) {
  const tablist = element("div",{class:"intro-stage-tabs",role:"tablist","aria-label":"Этапы разбора SDS"});
  const content = element("div",{class:"intro-stage-content",id:"intro-stage-content",role:"tabpanel",tabindex:"0"});
  const stages = [
    ["Страница",()=>{
      const [x,y,width,height] = sample.highlight;
      const marker = element("span",{class:"intro-highlight",style:`left:${x*100}%;top:${y*100}%;width:${width*100}%;height:${height*100}%`});
      return [
        element("h3",{},"В документе есть таблица свойств"),
        element("p",{},"На странице 4 строка MOLECULAR WEIGHT содержит значение 102. Цветная рамка отмечает участок, на который ссылается сохранённый ответ."),
        element("div",{class:"intro-page-evidence"},
          element("figure",{class:"intro-source-figure"},
            element("div",{class:"intro-image-wrap"},
              element("img",{src:sample.image,alt:"Фрагмент страницы 4 sds_04 с физическими и химическими свойствами"}),marker),
            element("figcaption",{},"Реальный фрагмент PDF. Цветная рамка добавлена для пояснения.")),
          element("div",{class:"intro-page-citation"},
            element("span",{class:"intro-trace-label"},"Сохранённая цитата"),
            element("blockquote",{},prediction.evidence.text),
            fileLink(catalog.corpus[sample.document].pdf + "#page=" + sample.page,"Открыть всю страницу PDF ↗"))),
        sourceSection(["mass-pdf","mass-pred"]),
      ];
    }],
    ["Текст и поиск",()=>[
      element("h3",{},"M4 работает с распознанным текстом"),
      element("p",{},"OCR даёт слова и их координаты. В этом примере M4 — извлекатель на правилах. Он находит подпись молекулярной массы и значение 102. Другие методы в проекте используют LLM."),
      element("div",{class:"intro-io"},
        element("article",{},element("h4",{},"Фрагмент OCR вокруг строки"),
          element("pre",{},sample.ocrExcerpt)),
        element("article",{},element("h4",{},"Выбранная цитата"),
          element("blockquote",{},prediction.evidence.text),
          element("p",{},"Слова взяты из сохранённого OCR. Переносы строк добавлены для чтения. Координаты этих слов образуют рамку цитаты."))),
      sourceSection(["intro-ocr","mass-pred","s4-report"]),
    ]],
    ["Ответ",()=>[
      element("h3",{},"Получаем структурированный ответ с опорой"),
      element("div",{class:"intro-io"},
        element("article",{},element("h4",{},"Смысл записи"),
          element("ul",{},
            element("li",{},"state = PRESENT — значение указано."),
            element("li",{},"value = 102 — найденная молекулярная масса."),
            element("li",{},"evidence — текст, страница 4 и координаты."),
            element("li",{},"derivation = DIRECT — ответ взят прямо из цитаты."))),
        element("article",{},element("h4",{},"Полная сохранённая запись M4/OCR"),
          element("pre",{},sources["mass-pred"].preview))),
      element("p",{},"Сочетание поля, состояния и значения — утверждение, или claim. Цитата позволяет вернуться к документу и проверить, на чём ответ основан."),
      sourceSection(["mass-pred","schema"]),
    ]],
    ["Проверка",()=>[
      element("h3",{},"Оцениваем тот же ответ"),
      element("p",{},"В исходном S4 состояние, значение, страница, текст, способ ответа и support прошли. Рамка OCR была уже native-рамки эталона, и bbox провалился. При пересчёте с OCR-эталоном тот же ответ прошёл joint."),
      element("p",{},"Переключение ниже показывает сохранённые результаты двух сравнений."),
      bboxReplay(JSON.parse(sources["mass-ocr"].preview)),
      navLink(nodes["case.score-mass"],"Посмотреть gold и ответ по всем осям →",{view:"answer"}),
    ]],
  ];
  const buttons = stages.map(([label],index)=>element("button",{
    role:"tab",id:"intro-tab-"+index,type:"button","aria-controls":"intro-stage-content",
    onclick:()=>select(index),
  },label));
  function select(index,focus = false) {
    buttons.forEach((button,i)=>{
      button.setAttribute("aria-selected",String(i===index));
      button.tabIndex = i===index ? 0 : -1;
    });
    content.setAttribute("aria-labelledby",buttons[index].id);
    const next = stages[index+1];
    content.replaceChildren(...stages[index][1](),
      ...(next ? [element("div",{class:"intro-stage-next"},element("button",{
        type:"button",class:"quiet",onclick:()=>select(index+1,true),
      },"Далее · "+next[0]+" →"))] : []));
    if (focus) buttons[index].focus();
  }
  tablist.append(...buttons);
  tablist.addEventListener("keydown",event=>{
    if (!["ArrowLeft","ArrowRight","Home","End"].includes(event.key)) return;
    event.preventDefault();
    const selected = buttons.findIndex(button=>button.getAttribute("aria-selected")==="true");
    const next = event.key==="Home" ? 0 : event.key==="End" ? stages.length-1 :
      (selected + (event.key==="ArrowRight" ? 1 : -1) + stages.length) % stages.length;
    select(next,true);
  });
  select(0);
  return element("div",{class:"intro-walkthrough"},tablist,content);
}

function introWeakEvidence() {
  const row = JSON.parse(sources["form-score"].preview);
  return element("div",{class:"intro-io"},
    element("article",{},element("h3",{},"Что утверждает M1/native"),
      element("p",{},row.predicted_state + " · " + row.predicted_value),
      element("h4",{},"На что он ссылается"),
      element("blockquote",{},row.predicted_evidence),
      fileLink(catalog.corpus[row.document].pdf + "#page=1","Открыть страницу 1 ↗")),
    element("article",{},element("h3",{},"Что можно проверить"),
      element("p",{},"State и value совпадают с исходным gold. Verbatim подтверждает присутствие цитаты. Для support оценщик не смог распознать форму продукта в заголовке."),
      element("p",{},element("code",{},"support = " + row.axes.support)),
      sourceSection(["form-score","form-pred","form-gold"])));
}

function sourceCanRead(source) {
  return Boolean(source && source.status !== "missing" &&
    (source.reading || source.code));
}

function sourceCanCompare(source) {
  return Boolean(source && source.status !== "missing" &&
    (sourceCanRead(source) || source.pageImage || source.preview != null));
}

function compareSourceLink(id, label = "Рядом с объяснением") {
  return element("a",{href:route({source:id,anchor:"",compare:true}),class:"source-compare-link","aria-haspopup":"dialog"},label);
}

function comparisonSources(target) {
  const ids = target.from ? target.sources : citedSources(target);
  return ids.filter(id => sourceCanCompare(sources[id]));
}

function sourceCompareAction(target) {
  const available = comparisonSources(target);
  const id = available.find(id => sources[id].reading || sources[id].pageImage) || available[0];
  return id ? compareSourceLink(id,"Сверить с источником") : null;
}

function readerExplanation() {
  const edge = state.edge ? links[state.edge] : null;
  const node = nodes[state.entity];
  const ids = [...new Set([...comparisonSources(edge || node),state.source])];
  const select = element("select",{id:"reader-source-choice",onchange:event=>{
    location.hash = route({source:event.currentTarget.value,anchor:""});
  }},ids.map(id=>element("option",{value:id},sources[id].title)));
  select.value = state.source;
  return [
    element("span",{class:"kicker"},"Объяснение"),
    element("h3",{},edge ? linkNames[edge.type] : node.title),
    edge
      ? element("p",{class:"reader-edge-names"},nodes[edge.from].title," → ",nodes[edge.to].title)
      : element("nav",{class:"depths","aria-label":"Глубина объяснения в режиме сверки"},
        Object.entries(depthNames).map(([id,label]) =>
          element("a",{href:route({depth:id}),"aria-current":state.depth === id ? "true" : null},label))),
    element("p",{class:"reader-explanation-text"},formatted(edge ? edge.summary : node[depthFields[state.depth]])),
    ids.length > 1 ? element("div",{class:"reader-source-choice"},
      element("label",{for:"reader-source-choice"},"Источник для сверки"),select) : null,
  ];
}

function readerMarkdown(source, content) {
  // Markdown was rendered with raw HTML disabled and sanitised during the local build.
  content.innerHTML = source.reading.html;
  const base = new URL(source.href,location.href);
  const lookup = new Map(Object.entries(sources).filter(([,item])=>sourceCanRead(item))
    .map(([id,item])=>[new URL(item.href.split("#")[0],location.href).href,id]));
  for (const link of content.querySelectorAll("a[href]")) {
    const address = new URL(link.getAttribute("href"),base);
    const documentId = lookup.get(address.href.split("#")[0]);
    if (documentId) {
      link.href = route({source:documentId,anchor:decodeURIComponent(address.hash.slice(1))});
    } else {
      link.href = address.href;
      link.target = "_blank";
      link.rel = "noopener";
    }
  }
  for (const img of content.querySelectorAll("img[src]")) img.src = new URL(img.getAttribute("src"),base).href;
  for (const table of [...content.querySelectorAll("table")]) {
    const scroll = element("div",{class:"reader-table",tabindex:"0",role:"region","aria-label":"Таблица документа"});
    table.replaceWith(scroll);
    scroll.append(table);
  }
}

function readerCode(source, content) {
  const {language, text, lines} = source.code;
  const status = element("span",{id:"reader-code-status",role:"status"});
  const lineInput = element("input",{id:"reader-go-to-line",type:"number",min:"1",max:lines.length,required:"",inputmode:"numeric"});
  const goToLine = element("form",{class:"reader-code-jump",onsubmit:event=>{
    event.preventDefault();
    const anchor = "L" + lineInput.valueAsNumber;
    const href = route({anchor});
    if (location.hash === href) byId(anchor)?.scrollIntoView({block:"start",inline:"nearest"});
    else location.hash = href;
  }},
    element("label",{for:lineInput.id},"Строка"),lineInput,
    element("button",{type:"submit",class:"quiet"},"Перейти"));
  const toolbar = element("div",{class:"reader-code-toolbar"},
    element("span",{class:"reader-code-language"},language),
    goToLine,
    element("button",{id:"reader-copy-code",type:"button",class:"quiet",onclick:async()=>{
      status.textContent = await copy(text) ? "Код скопирован" : "Не удалось скопировать код";
    }},"Копировать код"),
    status);
  const code = element("code",{class:"reader-code-body"});
  for (const [index, html] of lines.entries()) {
    const number = index + 1;
    const id = "L" + number;
    const line = element("span",{class:"reader-code-text"});
    // The build escapes Python tokens before applying syntax spans.
    line.innerHTML = html;
    code.append(element("span",{class:"reader-code-line",id},
      element("a",{class:"reader-line-number",href:route({anchor:id}),tabindex:"-1",
        "aria-label":"Строка " + number}, String(number)),line));
  }
  content.replaceChildren(toolbar,
    element("pre",{class:"reader-code",tabindex:"0",role:"region","aria-label":"Код " + language},code));
}

function renderReaderSource(source, keepTocOpen) {
  const pdf = source.pageImage;
  const content = byId("reader-content");
  const scroll = content.closest(".reader-scroll");
  const navigation = byId("reader-navigation");
  byId("document-reader").dataset.sourceFormat = source.code ? "code" : source.reading ? "markdown" : pdf ? "pdf" : "data";
  byId("reader-title").textContent = state.compare ? "Сверка с источником" : source.title;
  byId("reader-close").textContent = state.compare ? "Закрыть сверку" : "Вернуться к исследованию";
  scroll.setAttribute("role","region");
  scroll.setAttribute("aria-label","Источник · " + source.title);
  byId("reader-provenance").replaceChildren(...[
    state.compare ? element("strong",{class:"reader-source-title"},source.title) : null,
    element("span",{class:"reader-path"},source.path + (pdf ? " · стр. " + pdf.number : "")),
    source.reading ? element("span",{},"Текст источника сохранён на языке оригинала.") : null,
    !source.reading && !pdf && (source.select || source.record || source.afterRecord)
      ? element("span",{},"Записанный фрагмент исходного файла.") : null,
    sourceStates[source.status] ? element("span",{class:"source-state"},sourceStates[source.status]) : null,
    element("a",{class:"reader-original",href:source.href,target:"_blank",rel:"noopener"},
      source.reading ? "Открыть исходный Markdown ↗" : pdf ? "Открыть страницу PDF ↗" : "Открыть исходный файл ↗")].filter(Boolean));
  navigation.hidden = !source.reading;
  navigation.replaceChildren();
  scroll.querySelector(".reader-inline-toc")?.remove();
  if (source.reading) {
    const headings = source.reading.headings.filter(item=>item.level<=3).map(item=>
      element("a",{href:route({anchor:item.anchor}),class:"reader-level-"+item.level},item.title));
    readerMarkdown(source,content);
    const toc = element("nav",{class:"reader-toc","aria-label":"Оглавление документа"},headings);
    if (state.compare && headings.length) {
      content.before(element("details",{class:"reader-inline-toc",open:keepTocOpen ? "" : null},
        element("summary",{},"Оглавление"),toc));
    } else if (headings.length) {
      navigation.append(element("h3",{},"В документе"),toc);
    }
  } else if (source.code) {
    readerCode(source,content);
  } else {
    content.replaceChildren(pdf
      ? element("img",{class:"reader-pdf-page",src:pdf.image,alt:source.title + ", изображение страницы PDF"})
      : element("pre",{tabindex:"0"},source.preview));
  }
}

function renderDocument() {
  const dialog = byId("document-reader");
  const source = sources[state.source];
  if (!source) {
    if (dialog.open) dialog.close();
    return;
  }
  const explanation = byId("reader-explanation");
  const comparisonChanged = dialog.dataset.compare !== String(state.compare);
  const sourceChanged = dialog.dataset.source !== state.source;
  const context = route({anchor:"",source:"",compare:false});
  const contextChanged = dialog.dataset.context !== context;
  const anchorChanged = dialog.dataset.anchor !== state.anchor;
  dialog.dataset.compare = String(state.compare);
  dialog.dataset.source = state.source;
  dialog.dataset.context = context;
  dialog.dataset.anchor = state.anchor;
  explanation.hidden = !state.compare;
  if (state.compare && (comparisonChanged || sourceChanged || contextChanged)) {
    const sourceWasFocused = document.activeElement === byId("reader-source-choice");
    const depthWasFocused = document.activeElement?.closest("#reader-explanation .depths");
    explanation.replaceChildren(...readerExplanation().filter(Boolean));
    if (sourceWasFocused) byId("reader-source-choice")?.focus({preventScroll:true});
    if (depthWasFocused) explanation.querySelector(".depths [aria-current]")?.focus({preventScroll:true});
  }
  const scroll = dialog.querySelector(".reader-scroll");
  const refreshed = comparisonChanged || sourceChanged || contextChanged;
  if (refreshed) {
    const scrollPosition = scroll.scrollTop;
    const sameSource = !comparisonChanged && !sourceChanged;
    const code = scroll.querySelector(".reader-code");
    const codePosition = sameSource && code ? [code.scrollTop,code.scrollLeft] : null;
    renderReaderSource(source,sameSource && scroll.querySelector(".reader-inline-toc")?.open);
    if (sameSource) scroll.scrollTop = scrollPosition;
    if (codePosition) scroll.querySelector(".reader-code")?.scrollTo(codePosition[1],codePosition[0]);
  }
  if (!dialog.open) dialog.showModal();
  if (comparisonChanged || sourceChanged || anchorChanged && !state.anchor) {
    scroll.scrollTop = 0;
    scroll.querySelector(".reader-code")?.scrollTo(0,0);
  }
  const jump = comparisonChanged || sourceChanged || anchorChanged;
  if (source.code && (refreshed || anchorChanged)) {
    scroll.querySelector(".reader-line-number[aria-current]")?.removeAttribute("aria-current");
    const match = /^L([1-9][0-9]*)(?:-L[1-9][0-9]*)?$/i.exec(state.anchor);
    const target = match ? byId("L" + match[1]) : null;
    target?.querySelector(".reader-line-number").setAttribute("aria-current","location");
    byId("reader-go-to-line").value = target ? match[1] : "";
    if (jump) target?.scrollIntoView({block:"start",inline:"nearest"});
  } else if (state.anchor && jump) {
    const target = [...byId("reader-content").querySelectorAll("[id]")].find(item=>item.id===state.anchor);
    target?.scrollIntoView({block:"start"});
  }
}
