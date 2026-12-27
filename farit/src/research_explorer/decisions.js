"use strict";

function decisionFor(node) {
  for (const item of ancestorPath(node).reverse()) {
    const step = catalog.decisions.find(entry=>entry.node === item.id);
    if (step && (item !== root || node === root)) return step;
  }
  return catalog.decisions.find(step=>branchContains(node,nodes[step.node]));
}

function decisionHref(node) {
  return toNode(nodes[decisionFor(node)?.node || root.id],{view:"decisions",trail:"",origin:""});
}

function decisionLink(node) {
  return element("a",{class:"decision-link",href:decisionHref(node)},
    node === root ? "Открыть дерево решений →" : "Почему мы к этому пришли →");
}

function decisionTree(step, selected) {
  const children = catalog.decisions.filter(child=>child.parent === step.node);
  const current = step.node === selected.node;
  return element("li",{},
    element("a",{href:decisionHref(nodes[step.node]),"aria-current":current ? "page" : null,
      style:"--branch:"+palette(nodes[step.node])},step.label),
    children.length ? element("ul",{},children.map(child=>decisionTree(child,selected))) : null);
}

function savedProofs() {
  const source = sources["repair-saved"];
  return source.status === "verified" && source.preview ? JSON.parse(source.preview) : [];
}

function selectedProof() {
  const rows = savedProofs();
  return rows.find(row=>row.case_id === state.proof) || rows.find(row=>row.case_id === "A03");
}

function evidenceProof(item, doc, title) {
  return element("article",{class:"proof-quote"},element("h4",{},title),
    item ? [
      element("code",{},[item.claim.derivation,item.claim.rule].filter(Boolean).join(" · ")),
      item.citations.map(cite=>element("blockquote",{},cite.text,
        fileLink(catalog.corpus[doc].pdf+"#page="+cite.page,"Стр. "+cite.page+" ↗"))),
      item.reviewed_matches ? element("small",{},item.reviewed_matches.length ?
        "Совпадает с ревью · "+item.reviewed_matches.join(", ") : "Этот вариант отдельно не оценивали") : null,
    ] : element("p",{},"Нет предложения"));
}

function repairEvidence() {
  const rows = savedProofs();
  const current = selectedProof();
  if (!current) return element("p",{class:"source-state"},"Для разбора требуется сверить записи EXP‑15.");
  const matched = rows.filter(row=>row.proposals.full_document?.reviewed_matches.length);
  const blocked = rows.filter(row=>row.reference === "UNSUPPORTED" && row.gate === "SUPPORTED");
  const groups = [
    ["Нашли замену",matched],
    ["Правила пропустили ошибку",blocked],
    ["На ревью",rows.filter(row=>row.gate === "REVIEW")],
    ["Сохранили верную пару",rows.filter(row=>row.reference === "SUPPORTED" && row.gate === "SUPPORTED")],
  ];
  const change = current.proposals.full_document;
  const message = change ? "Сравните, на чём основан тот же ответ до и после поиска. На исходной странице узкий поиск не нашёл замены." :
    current.gate === "REVIEW" ? "Случай требует проверки поставщика. Поиск декларации смеси к нему неприменим." :
    current.reference === "SUPPORTED" ? "Правила и ревью согласны. Исходная пара осталась без изменений." :
    "Правила приняли цитату, хотя по разметке пилота опора недостаточна. Поэтому поиск даже не запускался.";
  return element("section",{class:"proof-panel"},
    element("h3",{},"Из каких случаев получился результат?"),
    element("p",{},matched.length+" поля · "+new Set(matched.map(row=>row.document)).size+
      " документа. A33, A34 и A36 используют одну строку со страницы 9."),
    groups.map(([label,items])=>element("div",{class:"proof-group"},
      element("span",{},label+" · "+items.length),
      items.map(item=>element("a",{href:route({proof:item.case_id}),"aria-current":current.case_id===item.case_id?"true":null},
        item.case_id.replace(/-saved$/,""))))),
    element("section",{class:"proof-selected","aria-live":"polite"},
      element("strong",{},current.case_id+" · "+current.document+" · "+current.owner),
      element("p",{},element("code",{},current.field+" → "+current.claim.state+" / "+(current.claim.value ?? "null"))),
      element("p",{},message),
      current.case_id==="REF-saved" ? element("p",{},"REF зависит от определения названия продукта. В EXP‑13 его исключили из группы однозначных ошибок.") : null,
      element("div",{class:change ? "proof-pair" : ""},
        evidenceProof(current,current.document,"Исходный ответ M4"),
        change ? evidenceProof(change,current.document,"Поиск по документу") : null),
      change ? element("details",{},element("summary",{},"Что нашёл более широкий поиск?"),
        evidenceProof(current.proposals.first_cue,current.document,"Первая подсказка о смеси")) : null,
      element("details",{class:"raw"},element("summary",{},"Запись эксперимента · JSON"),
        element("pre",{},JSON.stringify(current,null,2)))));
}

function decisionDetail(step) {
  const node = nodes[step.node];
  const next = catalog.decisions.filter(item=>item.parent === step.node);
  const source = sourceEntry(step.source,{compare:true});
  return element("article",{class:"decision-detail"},
    element("div",{class:"node-meta"},typeNames[node.type],stateBadge(node),node.date ? formatDate(node.date) : null),
    element("h2",{},node.title),
    element("div",{class:"decision-actions"},catalog.audit[node.id] ? auditLink(node) : null,
      navLink(node,"На графе",{view:"map",graph:"network",graphScreen:true}),
      navLink(node,"Материалы",{view:"evidence"}),navLink(node,"История",{view:"history"})),
    element("dl",{class:"decision-reasons"},
      element("dt",{},"Почему возник вопрос"),element("dd",{},step.why),
      element("dt",{},"К чему пришли"),element("dd",{},step.result),
      element("dt",{},"Что учитывать"),element("dd",{},step.alternative)),
    element("div",{class:"decision-origin"},source),
    step.node==="experiment.exp15" ? repairEvidence() : null,
    step.node==="experiment.exp18" ? element("a",{href:"exp18_mlx/index.html"},"Сравнить маркеры A, B и C →") : null,
    node.table ? researchNotes(node) : null,
    next.length ? element("section",{class:"decision-next"},element("h3",{},next.length>1 ? "Как разошлись направления" : "Следующий вопрос"),
      next.map(item=>element("a",{href:decisionHref(nodes[item.node])},element("strong",{},item.label+" →"),element("span",{},item.why)))) : null,
    sourceSection(citedSources(node),{compare:true}),workspaceNotes(),panelActions(node));
}

function decisionsView(node) {
  const step = decisionFor(node) || catalog.decisions[0];
  const tree = element("nav",{class:"decision-tree","aria-label":"Ход исследования"},
    element("ul",{},decisionTree(catalog.decisions[0],step)));
  const latest = catalog.decisions.filter(item=>nodes[item.node].type==="experiment").reverse()
    .sort((a,b)=>nodes[b.node].date.localeCompare(nodes[a.node].date))[0];
  return element("section",{class:"reasoning"},
    element("header",{},element("h1",{id:"page-title",tabindex:"-1"},"Дерево решений"),
      element("a",{href:decisionHref(nodes[latest.node])},"Последний эксперимент · "+latest.label+" →")),
    element("div",{class:"decision-layout"},tree,decisionDetail(step)));
}

const bookmarkKey = "sds.explorer.saved.v1";
let savedLocations = [];
try {
  const saved = JSON.parse(localStorage.getItem(bookmarkKey) || "[]");
  if (Array.isArray(saved)) savedLocations = saved.filter(item=>item?.href?.startsWith("#entity=") && typeof item.title === "string");
} catch { /* The browser may disable file storage. Keep this session usable. */ }

function bookmarkButton(target) {
  const href = route({source:"",anchor:"",compare:false});
  const label = target.title || nodes[target.from].title+" → "+nodes[target.to].title;
  const title = [label,state.sample || state.subset || state.proof || state.doc,viewNames[state.view]].filter(Boolean).join(" · ");
  const button = element("button",{class:"quiet bookmark-toggle",type:"button","data-location":href});
  button.onclick = ()=>{
    if (savedLocations.some(item=>item.href===href)) savedLocations = savedLocations.filter(item=>item.href!==href);
    else savedLocations.unshift({href,title});
    try { localStorage.setItem(bookmarkKey,JSON.stringify(savedLocations)); }
    catch { byId("bookmarks").querySelector("summary").textContent="Закладки этой вкладки"; }
    renderBookmarks();
    byId("bookmarks").open = true;
  };
  syncBookmark(button);
  return button;
}

function syncBookmark(button) {
  const saved = savedLocations.some(item=>item.href===button.dataset.location);
  button.setAttribute("aria-pressed",String(saved));
  button.textContent = saved ? "★ В закладках" : "☆ В закладки";
}

function renderBookmarks() {
  byId("bookmarks").hidden = !savedLocations.length;
  byId("bookmark-list").replaceChildren(...savedLocations.map(item=>element("a",{href:item.href},item.title)));
  document.querySelectorAll(".bookmark-toggle").forEach(syncBookmark);
}
