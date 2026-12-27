"use strict";

const catalog = JSON.parse(document.getElementById("knowledge").textContent);
const {nodes, links, sources, scenarios, trails} = catalog;
const root = nodes.project;
const allNodes = Object.values(nodes);
const edges = Object.values(links);
const children = new Map();
for (const node of allNodes) {
  if (!children.has(node.parent)) children.set(node.parent, []);
  children.get(node.parent).push(node);
}
const getChildren = id => children.get(id) || [];
const areas = getChildren(root.id).filter(node => node.type === "area");
const viewNames = {
  desk: "Обзор работы", catchup:"Что нового", claims:"Утверждения", git:"Git", audit: "Сравнение",
  intro: "Введение", map: "Карта понятий", answer: "Ответ и оценка", corpus: "Корпус SDS", evidence: "Доказательства и эксперименты",
  system: "Система и данные", decisions: "Дерево решений", history: "История",
};
const depthNames = {plain: "Интуитивно", technical: "Точно", deep: "Подробно"};
const stateNames = {
  current: "Актуально", historical: "Историческое", open: "Открыто",
  observed: "Наблюдалось", diagnostic: "Диагностика", approved: "Утверждено", planned: "Запланировано",
};
const typeNames = {
  paper: "Публикация",
  project: "Исследование", area: "Направление", question: "Вопрос", hypothesis: "Гипотеза",
  concept: "Понятие", dataset: "Датасет", experiment: "Эксперимент", method: "Метод",
  model: "Модель", observation: "Наблюдение",
  conclusion: "Вывод", interpretation: "Интерпретация", decision: "Решение", case: "Кейс",
};
const linkNames = {
  thematic: "Связано по теме",
  motivates: "Мотивирует", revises: "Пересматривает", consumes: "Использует",
  tests: "Проверяет", refines: "Уточняет", supports: "Поддерживает",
  limits: "Ограничивает", illustrates: "Показывает на примере", depends: "Зависит от",
  contradicts: "Ставит под сомнение", produces: "Даёт",
};
const sourceStates = {
  indexed: "Автоматическая карточка · содержание не сверено",
  missing: "Источник отсутствует", changed: "Источник изменился",
  unreviewed: "Источник ещё не сверен", selection_missing: "Запись в источнике отсутствует",
};
const depthFields = {plain: "summary", technical: "technical", deep: "deep"};
const byId = id => document.getElementById(id);
const date = new Intl.DateTimeFormat("ru-RU", {day: "numeric", month: "long", year: "numeric", timeZone: "UTC"});
const formatDate = value => date.format(new Date(value));
let state;
let previous;
let agentTarget;

function element(tag, attrs = {}, ...items) {
  const result = document.createElement(tag);
  for (const [name, value] of Object.entries(attrs)) {
    if (name === "class") result.className = value;
    else if (name.startsWith("on")) result.addEventListener(name.slice(2), value);
    else if (value !== null) result.setAttribute(name, value);
  }
  for (const item of items.flat(Infinity)) {
    if (item != null) result.append(item);
  }
  return result;
}

function formatted(text) {
  return text.split("`").map((value, index) => index % 2 ? element("code", {}, value) : value);
}

function ancestorPath(node) {
  const path = [node];
  while (node.parent) {
    node = nodes[node.parent];
    path.unshift(node);
  }
  return path;
}

function branchContains(parent, node) {
  return ancestorPath(node).some(item => item.id === parent.id);
}

function parseRoute() {
  const params = new URLSearchParams(location.hash.slice(1));
  const id = params.get("entity") || root.id;
  const edge = params.get("edge") || "";
  const requestedView = params.get("view");
  const view = Object.hasOwn(viewNames, requestedView) ? requestedView : "map";
  const depth = params.get("depth");
  const source = params.get("source") || "";
  const compare = params.get("compare") === "1";
  const branches = Object.fromEntries(params.getAll("branch").filter(entry =>
    ["+", "-"].includes(entry[0]) && getChildren(entry.slice(1)).length)
    .map(entry => [entry.slice(1), entry[0] === "+"]));
  return {
    entity: Object.hasOwn(nodes, id) ? id : root.id,
    edge: Object.hasOwn(links, edge) ? edge : "",
    view,
    sample: view==="audit" ? params.get("sample") || "" : "",
    subset: view==="audit" ? params.get("subset") || "" : "",
    graphScreen: view === "map" && params.get("screen") === "graph",
    depth: Object.hasOwn(depthNames, depth) ? depth : "plain",
    variant: params.get("variant") || "",
    proof: id === "experiment.exp15" ? params.get("proof") || "" : "",
    graph: ["links", "branch"].includes(params.get("graph")) ? params.get("graph") : "network",
    doc: Object.hasOwn(catalog.corpus || {}, params.get("doc")) ? params.get("doc") : "",
    field: params.get("field") || "",
    expanded: params.get("expanded") === "1",
    branches,
    layer: ["hierarchy","semantic"].includes(params.get("layer")) ? params.get("layer") : "both",
    origin: Object.hasOwn(nodes, params.get("origin")) ? params.get("origin") : "",
    trail: Object.hasOwn(trails, params.get("trail")) ? params.get("trail") : "",
    source: Object.hasOwn(sources, source) && (compare ? sourceCanCompare(sources[source]) : sourceCanRead(sources[source])) ? source : "",
    compare,
    anchor: params.get("anchor") || "",
    unavailable: !Object.hasOwn(nodes, id) || Boolean(edge && !Object.hasOwn(links, edge)),
  };
}

function route(changes = {}) {
  const target = {...state, ...changes};
  const params = new URLSearchParams({entity: target.entity, view: target.view, depth: target.depth});
  if (target.view === "audit" && (target.entity === state.entity || Object.hasOwn(changes,"subset"))) {
    if (target.sample) params.set("sample",target.sample);
    if (target.subset) params.set("subset",target.subset);
  }
  if (target.edge) params.set("edge", target.edge);
  if (target.variant) params.set("variant", target.variant);
  if (target.proof && target.entity === "experiment.exp15") params.set("proof",target.proof);
  if (target.graph !== "network") params.set("graph", target.graph);
  if (target.doc) params.set("doc", target.doc);
  if (target.field) params.set("field", target.field);
  if (target.expanded) params.set("expanded", "1");
  for (const [id, open] of Object.entries(target.branches)) params.append("branch", (open ? "+" : "-") + id);
  if (target.layer !== "both") params.set("layer", target.layer);
  if (target.origin) params.set("origin", target.origin);
  if (target.trail) params.set("trail", target.trail);
  if (target.source) params.set("source",target.source);
  if (target.source && target.compare) params.set("compare","1");
  if (target.source && target.anchor) params.set("anchor",target.anchor);
  if (target.view === "map" && target.graphScreen) params.set("screen", "graph");
  return "#" + params.toString();
}

function toNode(node, options = {}) {
  return route({entity: node.id, edge: "", variant: "", source:"", anchor:"", compare:false, ...options});
}

function navLink(node, text = node.title, options) {
  return element("a", {href: toNode(node, options)}, text);
}

function stateBadge(node) {
  return element("span", {class: "state " + node.status}, stateNames[node.status]);
}

function nodeCard(node, options = {}) {
  return element("a", {class: "node-card", href: toNode(node, options)},
    element("span", {class: "node-meta"}, node.type === "area" ? null : typeNames[node.type], stateBadge(node)),
    element("strong", {}, node.title),
    element("span", {class: "node-summary"}, formatted(node.summary)),
    element("span", {class: "node-arrow", "aria-hidden": "true"}, "↗"));
}

function grouped(title, content, className = "") {
  return element("section", {class: "section " + className}, element("h2", {}, title), content);
}

function sourceEntry(id, options = {}) {
  const source = sources[id];
  const open = source.status !== "missing"
    ? sourceCanRead(source)
      ? element("a",{href:route({source:id,anchor:source.code && source.anchor ? source.anchor : "",compare:false}),class:"source-link"},
        source.code ? "Читать код" : "Читать документ")
      : element("a", {href: source.href, target: "_blank", rel: "noopener", class: "source-link"}, "Открыть оригинал ↗")
    : null;
  const suffix = source.anchor?.startsWith("page=") ? " · стр. " + source.anchor.slice(5) : "";
  return element("div", {class: "source-entry"},
    element("div", {class: "source-top"}, element("strong", {}, source.title),
      element("div", {class: "source-actions"}, options.compare && sourceCanCompare(source) ? compareSourceLink(id) : null, open)),
    element("span", {class: "source-path"}, source.path + suffix),
    sourceStates[source.status] ? element("span", {class: "source-state"}, sourceStates[source.status]) : null,
    source.preview != null ? element("details", {class: "raw"},
      element("summary", {}, "Показать записанные данные"),
      element("pre", {tabindex: "0"}, source.preview)) : null);
}

function sourceSection(ids, options) {
  return element("details", {class: "sources"},
    element("summary", {}, "Источники и артефакты"),
    element("div", {class: "source-list"}, ids.map(id => sourceEntry(id, options))));
}

function relatedEdges(node) {
  return edges.filter(edge => edge.from === node.id || edge.to === node.id);
}

function citedSources(node) {
  return [...new Set([...node.sources, ...(node.notes || []).flatMap(note => note.sources),
    ...(catalog.audit[node.id]?.sources || []),
    ...(node.table?.sources || [])])];
}

function relationshipList(node) {
  const matches = relatedEdges(node);
  if (!matches.length) return null;
  return grouped("Связи",
    element("ul", {class: "relationship-list"}, matches.map(edge => {
      const outgoing = edge.from === node.id;
      const other = nodes[outgoing ? edge.to : edge.from];
      return element("li", {},
        element("a", {href: route({edge: edge.id})},
          element("span", {class: "relation-kind"}, outgoing ? "→ " : "← ", linkNames[edge.type]),
          element("strong", {}, other.title)),
        element("p", {}, edge.summary));
    })));
}

function sidePanel(node) {
  const edge = state.edge ? links[state.edge] : null;
  if (edge) {
    return element("aside", {class: "detail", "aria-label": "Описание связи"},
      element("span", {class: "kicker"}, "Связь"),
      element("h2", {tabindex: "-1"}, linkNames[edge.type]),
      element("p", {class: "edge-nodes"}, navLink(nodes[edge.from]), " → ", navLink(nodes[edge.to])),
      element("p", {}, edge.summary),
      sourceCompareAction(edge),
      sourceSection(edge.sources, {compare:true}),
      panelActions(edge),
      element("a", {href: route({edge: ""}), class: "quiet inline-button"}, "К выбранной сущности"));
  }
  const explanation = node[depthFields[state.depth]];
  const relations = state.view === "map" ? relatedEdges(node) : [];
  const responseTopic = state.view === "map" && branchContains(nodes["concept.answer"],node);
  const subtopics = state.view === "map" && node !== root && !state.trail ? getChildren(node.id) : [];
  return element("aside", {class: "detail", "aria-label": "Объяснение и источники"},
    element("div", {class: "node-meta"}, element("span", {class: "kicker"}, typeNames[node.type]), stateBadge(node),
      node.date ? element("time", {datetime:node.date},formatDate(node.date)) : null),
    element("h2", {}, node.title),
    element("nav", {class: "depths", "aria-label": "Глубина объяснения"},
      Object.entries(depthNames).map(([id, label]) =>
        element("a", {href: route({depth: id}), "aria-current": state.depth === id ? "true" : null}, label))),
    element("p", {class: "explanation"}, formatted(explanation)),
    methodGuide(node),
    /^experiment\.exp2[3-7]$/.test(node.id) ? element("a",{class:"m5-open",
      href:"explorer_probes.html#"+({"experiment.exp23":"names","experiment.exp24":"cas","experiment.exp27":"orders"}[node.id]||"swap")},
      "Открыть интерактивный разбор ↗") : null,
    element("div", {class:"detail-quick"},
      state.view !== "decisions" && decisionFor(node) ? decisionLink(node) : null,
      node.id === "concept.introduction" && state.view !== "intro" ? introLink("Открыть введение →") : null,
      node.id === "dataset.sds" && state.graphScreen ? corpusAction() : null,
      node.type === "experiment" && state.view === "map" ? navLink(node,"Результаты и данные →",{view:"evidence",trail:""}) : null,
      catalog.audit[node.id] ? auditLink(node) : null,
      catalog.research.docs.some(d=>d.node===node.id) ? [navLink(node,"Утверждения",{view:"claims"}),navLink(node,"История Git",{view:"git"})] : null,
      node.topic ? [fileLink(sources[node.id].href,"Оригинал ↗"),
        navLink(nodes[node.topic.node],node.topic.label+" →",{view:node.topic.view,trail:""}),
        navLink(root,"Все публикации",{view:"desk"})] : null,
      sourceCompareAction(node),
      node === root ? introLink("Введение в исследование →") : null),
    node === root ? researchSnapshot() : null,
    subtopics.length ? element("details",{class:"sources graph-children",open:subtopics.length <= 5 ? "" : null},
      element("summary",{},"В этой ветке · " + subtopics.length),
      element("nav",{"aria-label":"Узлы ветки"}, subtopics.map(child=>navLink(child,child.title,{graph:"network"})))) : null,
    responseTopic ? navLink(node,"Открыть в справочнике →",{view:"answer"}) : null,
    relations.length ? element("details", {class:"sources"}, element("summary",{},"Связи узла · " + relations.length),
      element("ul",{class:"graph-inspector-links"},relations.map(edge => {
        const outgoing = edge.from === node.id;
        const other = nodes[outgoing ? edge.to : edge.from];
        return element("li",{},element("a",{href:route({edge:edge.id,layer:"both"})},
          (outgoing ? "→ " : "← ") + linkNames[edge.type] + " · " + other.title));
      }))) : null,
    sourceSection(citedSources(node), {compare:true}),
    workspaceNotes(),
    panelActions(node));
}

function panelActions(target) {
  return element("div", {class: "panel-actions"},
    bookmarkButton(target),
    element("button", {onclick: () => showAgent(target)}, "Запрос агенту"),
    element("button", {class: "quiet", onclick: async event => {
      const button = event.currentTarget;
      if (await copy(location.href)) button.textContent = "Ссылка скопирована";
      else button.textContent = "Ссылка в адресной строке";
    }}, "Копировать ссылку"));
}

function headline(node, home = false) {
  const rootViewTitle = node === root && !home && (state.view === "history" ? "История исследования" : viewNames[state.view]);
  return element("div", {class: "hero" + (home ? " home-hero" : "")},
    rootViewTitle ? null : element("div", {class: "hero-meta"},
      element("span", {class: "kicker"}, home ? "Рабочий вопрос исследования" : typeNames[node.type]),
      home ? stateBadge({status: "open"}) : stateBadge(node)),
    element("h1", {id: "page-title", tabindex: "-1"}, rootViewTitle || node.title),
    rootViewTitle ? null : element("p", {class: "lead"}, formatted(node.summary)));
}

function homeWorkflow() {
  const stages = [
    ["dataset.sds", "corpus", "Документы SDS", "PDF, native и OCR", "document"],
    ["area.extraction", "system", "Извлечение", "Поле, значение и цитата", "extract"],
    ["concept.answer", "answer", "Ответ и оценка", "Разметка и семь осей", "check"],
  ];
  return element("nav", {class: "home-workflow", "aria-label": "Этапы работы с документом"},
    element("ol", {}, stages.map(([id, view, label, subtitle, icon]) => element("li", {},
      element("a", {href: toNode(nodes[id], {view})},
        element("span", {class: "workflow-icon", "data-icon": icon, "aria-hidden": "true"}),
        element("span", {class: "workflow-label"}, element("strong", {}, label), element("small", {}, subtitle)),
        element("span", {class: "workflow-arrow", "aria-hidden": "true"}, "↗"))))));
}

function homeMap() {
  return [
    element("section", {class: "home-opening"},
      element("div", {class: "home-copy"}, headline(root, true),
        element("nav",{class:"guide-actions start-guide","aria-label":"Введение в проект"},
          introLink("Введение на примере SDS →"),
          element("a",{href:"explorer_journey.html"},"Эксперименты по шагам →"),
          decisionLink(root),
          navLink(root,"Почему менялся план →",{view:"history"}))),
      homeWorkflow()),
    element("div", {class: "work-grid map-layout"},
      element("div", {class: "view-content"}, graphSection(root)),
      state.edge ? sidePanel(root) : element("aside", {class: "detail overview-panel", "aria-label": "Состояние исследования"},
        element("h2", {}, "Состояние исследования"),
        researchSnapshot(),
        sourceCompareAction(root),
        sourceSection(root.sources, {compare:true}), panelActions(root))),
    researchNotes(root),
  ];
}

function mapView(node) {
  if (node.id === root.id) return homeMap();
  return [node.id === "dataset.sds" ? corpusAction() : null,
    graphSection(node), researchNotes(node)];
}

function graphGuide(node) {
  const trail = trails[state.trail];
  const position = trail?.steps.findIndex(step=>step.node === node.id) ?? -1;
  const guide = element("div",{class:"map-guide"});
  if (position < 0) {
    const picker = element("select",{"aria-label":"Выбрать маршрут",onchange:event=>{
      const selected = trails[event.target.value];
      if (selected) location.hash = toNode(nodes[selected.steps[0].node],{
        graph:"network",trail:selected.id,expanded:false,origin:"",layer:"both"});
    }},element("option",{value:""},"Пройти по истории решений…"),
      Object.values(trails).map(item=>element("option",{value:item.id},item.title)));
    guide.append(picker);
    if (node === root) {
      const latest = allNodes.filter(item=>item.type === "experiment" && item.date)
        .sort((a,b)=>b.date.localeCompare(a.date))[0];
      if (latest) guide.append(navLink(latest,"Последний опыт · " + latest.title,
        {graph:"network",trail:"",origin:"",layer:"both",expanded:false,branches:{}}));
    } else {
      const path = ancestorPath(node);
      guide.append(element("nav",{class:"map-location","aria-label":"Путь на графе"},
        path.map(item=>item === node ? element("strong",{},item.title) :
          navLink(item,item === root ? "Обзор" : areaStyles[item.id]?.[0] || item.title,{trail:"",graph:"network"}))));
    }
    return guide;
  }
  const step = trail.steps[position];
  const follow = (index,label)=>navLink(nodes[trail.steps[index].node],label,{graph:"network"});
  guide.append(element("div",{class:"guide-progress"},
    element("strong",{},trail.title),
    element("span",{},`Шаг ${position+1} из ${trail.steps.length}`),
    position ? follow(position-1,"← Назад") : null,
    position+1 < trail.steps.length ? follow(position+1,"Далее →") :
      navLink(node,"К результатам →",{view:"evidence",trail:""}),
    navLink(node,"К сети",{trail:"",expanded:false,graph:"network"})),
    element("p",{},element("b",{},step.role+" · "),step.why || (step.link ? links[step.link].summary : trail.summary)));
  return guide;
}

function graphSection(node, openPanels = {}) {
  const nested = getChildren(node.id);
  const relations = relatedEdges(node);
  const showLinks = Boolean(relations.length && state.graph === "links");
  const modes = element("nav", {class: "graph-modes", "aria-label": "Связи на графе"},
    ...[["network",state.trail ? "Маршрут на графе" : "Вся сеть"], ["branch","Ветка"], ...(relations.length ? [["links","Смысловые связи"]] : [])]
      .map(([id,label]) => element("a", {href: route({graph: id, edge: ""}), "aria-current": state.graph === id ? "true" : null}, label)));
  const scene = showLinks
    ? [...new Set(relations.map(edge => edge.from === node.id ? edge.to : edge.from))].map(id => nodes[id])
    : nested;
  const graph = network(node, scene, showLinks, state.graph === "network");
  const filters = state.graph === "network" && !state.trail ? element("nav", {class:"graph-modes graph-filters", "aria-label":"Фильтры рёбер"},
    element("a", {href:route({expanded:!state.expanded, branches:{}}), "aria-pressed": String(state.expanded), role:"button"},
      state.expanded ? "Свернуть сеть" : "Показать все узлы"),
    element("a",{href:route({expanded:false,branches:{},origin:"",edge:"",entity:root.id}),role:"button"},"К основным веткам"),
    ...[["both","Все рёбра"],["hierarchy","Иерархия"],["semantic","Смысловые"]].map(([id,label]) =>
      element("a", {href:route({layer:id,edge:""}), "aria-current":state.layer === id ? "true" : null}, label))) : null;
  const controls = element("div",{class:"graph-bar"},modes,filters,
    state.graph === "network" && state.trail
      ? element("div",{class:"graph-modes graph-filters"},element("a",{href:route({expanded:!state.expanded}),
        role:"button","aria-pressed":String(state.expanded)},state.expanded ? "Скрыть соседние узлы" : "Показать соседние узлы")) : null);
  const context = [
    state.graph === "network" && state.trail ? trailNavigator(trails[state.trail], node, "map") : null,
    state.graph === "network" && !state.trail ? pathPanel(node) : null,
    state.graph === "network" && !state.trail ? trailChoices("map") : null,
  ];
  if (state.graphScreen) {
    const dock = element("div",{class:"graph-screen-dock"},
      element("details",{id:"graph-inspector",open:openPanels.inspector ? "" : null},
        element("summary",{},state.edge ? "Описание связи" : node === root ? "Об исследовании" : "Об узле"),
        sidePanel(node)),
      state.graph === "network" ? element("details",{id:"graph-context",open:openPanels.context ? "" : null},
        element("summary",{},state.trail ? "Шаги маршрута" : "Маршруты и пути"),
        element("div",{class:"graph-context-body"},context)) : null);
    return [
      element("header",{class:"graph-screen-header"},
        element("h1",{id:"page-title",tabindex:"-1"},"Граф исследования"),
        element("a",{class:"graph-screen-link graph-screen-exit",href:route({graphScreen:false})},"← К обзору"),
        controls,graphGuide(node)),
      element("div",{class:"graph-screen-body"},graph,dock),
    ];
  }
  return element("section", {class: "section graph-section"},
    element("header", {class: "section-heading"}, element("h2", {}, "Граф исследования"),
      element("a",{class:"graph-screen-link graph-screen-open",href:route({graphScreen:true})},"⤢ Открыть на весь экран")),
    graphGuide(node), controls, graph, context);
}

let graphObserver;
let measureGraph;

function researchNotes(node) {
  if (!node.notes?.length && !node.table) return null;
  const notes = (node.notes || []).map(note => element("article", {class: "research-note"},
    element("h3", {}, note.title), element("p", {}, formatted(note.text)), sourceSection(note.sources)));
  const table = node.table;
  const results = table ? element("div", {class: "research-note"},
    element("h3", {}, table.title), element("p", {}, formatted(table.scope)),
    element("div", {class: "research-table", tabindex: "0", role: "region", "aria-label": table.title},
      element("table", {},
        element("thead", {}, element("tr", {}, table.columns.map(label => element("th", {scope: "col"}, label)))),
        element("tbody", {}, table.rows.map(([label, ...values]) =>
          element("tr", {}, element("th", {scope: "row"}, label), values.map(value => element("td", {}, value))))))),
    sourceSection(table.sources)) : null;
  return grouped("Материалы по этому узлу", [
    notes.length ? element("div", {class: "notes-grid"}, notes) : null, results,
  ], "research-materials");
}

function evidenceView(node) {
  if (node.id === root.id) {
    return grouped("Выбрать направление", element("div", {class: "node-grid"}, areas.map(area => nodeCard(area))));
  }
  const chain = ancestorPath(node).filter(item => item.id !== root.id);
  const nested = getChildren(node.id);
  const relevant = node.type === "hypothesis"
    ? relatedEdges(node).map(edge => nodes[edge.from === node.id ? edge.to : edge.from])
    : nested.filter(item => ["experiment", "observation", "interpretation", "conclusion"].includes(item.type));
  const direct = nested.filter(item => !relevant.includes(item));
  return [
    grouped("Путь к доказательству", element("ol", {class: "trace"}, chain.map(item =>
      element("li", {}, element("span", {class: "kicker"}, typeNames[item.type]), navLink(item))))),
    relevant.length ? grouped("Проверки и выводы", element("div", {class: "node-grid"}, relevant.map(item => nodeCard(item)))) : null,
    direct.length ? grouped("Материалы выбранного узла", element("div", {class: "node-grid"}, direct.map(item => nodeCard(item)))) : null,
    researchNotes(node),
    relationshipList(node),
  ];
}

function scenarioOptions(node) {
  const currentPath = ancestorPath(node);
  return Object.values(scenarios).filter(item => {
    const owner = nodes[item.node];
    return (currentPath.includes(owner) && node.type !== "case") || item.node === node.id ||
      item.steps.some(step => step.node === node.id) || branchContains(node, owner);
  });
}

function scenarioView(scenario, node) {
  const variant = selectedVariant(scenario, node);
  return [
    grouped(scenario.title, element("ol", {class: "steps"}, scenario.steps.map(step =>
      element("li", {},
        element("div", {},
          navLink(nodes[step.node], step.title),
          element("p", {}, formatted(step.text)),
          step.sources ? sourceSection(step.sources) : null))))),
    variant ? grouped("Варианты записанного контроля",
      element("div", {class: "variant-card"},
        element("nav", {class: "variants", "aria-label": "Входы контроля"},
          scenario.variants.map(item => element("a", {
            href: route({variant: item.id}), "aria-current": item.id === variant.id ? "true" : null,
          }, item.label))),
        element("div", {class: "source-list"}, variant.sources.map(sourceEntry)))) : null,
  ];
}

function selectedVariant(scenario, node) {
  if (!scenario?.variants?.length || scenario.steps[0].node !== node.id) return null;
  return scenario.variants.find(item => item.id === state.variant) || scenario.variants[0];
}

function systemView(node) {
  const options = scenarioOptions(node);
  const active = options.find(item => item.node === node.id || node.type === "case" &&
    item.steps.some(step => step.node === node.id));
  if (active) return scenarioView(active, node);
  if (!options.length) return element("p", {class: "empty"}, "Для этой сущности отдельный сценарий пока не добавлен. Связанные материалы доступны в карте и панели источников.");
  return grouped("Сценарии", element("div", {class: "node-grid"}, options.map(scenario =>
    element("a", {class: "node-card", href: toNode(nodes[scenario.node])},
      element("strong", {}, scenario.title), element("span", {class: "node-summary"}, nodes[scenario.node].summary),
      element("span", {class: "node-arrow", "aria-hidden": "true"}, "↗")))));
}

function lessonLinks() {
  const pages = [["journey","Хронология EXP-05–22"], ["retrieval","Бюджет чтения"],
    ["geometry","Лишняя строка"], ["verdicts","JSON и вердикты"], ["review","Что теряет M5"]];
  return element("nav",{class:"guide-actions","aria-label":"Визуальные разборы"},
    pages.map(([page,title])=>element("a",{href:"explorer_"+page+".html"},title+" ↗")));
}

function historyView(node) {
  const scope = ancestorPath(node)[1] || root;
  const dated = allNodes.filter(item => item.date && item.type !== "case" && branchContains(scope, item))
    .sort((a, b) => a.date.localeCompare(b.date));
  const timeline = dated.length ? grouped("Эксперименты и решения по датам", element("ol", {class: "timeline"}, dated.map(item =>
    element("li", {},
      element("time", {datetime: item.date}, formatDate(item.date)),
      element("div", {}, element("span", {class: "node-meta"}, typeNames[item.type], stateBadge(item)),
        navLink(item), element("p", {}, formatted(item.summary))))))) : null;
  return [lessonLinks(),trailChoices("history"), state.trail ? trailNavigator(trails[state.trail], node, "history") : null,
    historyChapters(node), state.trail ? null : timeline];
}

function render() {
  const inspectorWasOpen = byId("graph-inspector")?.open;
  const contextWasOpen = byId("graph-context")?.open;
  const activeBranch = document.activeElement?.dataset.branchControl;
  previous = state;
  state = parseRoute();
  const contentState = value => JSON.stringify({...value,source:"",anchor:"",compare:false});
  if (previous && contentState(previous) === contentState(state)) {
    renderDocument();
    return;
  }
  graphObserver?.disconnect();
  measureGraph = undefined;
  const node = nodes[state.entity];
  const path = ancestorPath(node);
  byId("route-notice").hidden = !state.unavailable;
  byId("route-notice").textContent = state.unavailable ? "Эта ссылка больше не соответствует записи. Открыт доступный контекст." : "";
  byId("brand").href = toNode(root, {view: "map", depth: "plain", graph: "network",
    trail: "", origin: "", layer: "both", expanded: false, branches:{}});
  byId("areas").replaceChildren(...areas.map(area => element("a", {
    href: toNode(area, {view: "map", trail: "", origin: ""}),
    "aria-current": path.includes(area) ? "location" : null,
    style: "--area-accent:" + palette(area),
  }, element("span", {class: "area-point", "aria-hidden": "true"}), area.title)));
  byId("breadcrumbs").replaceChildren(...path.map((item, i) =>
    i === path.length - 1
      ? element("span", {"aria-current": "location"}, item.id === root.id ? "Обзор исследования" : item.title)
      : navLink(item, item.id === root.id ? "Обзор" : item.title)));
  byId("views").replaceChildren(...Object.entries(viewNames).map(([id, name]) => {
    const href = id === "desk" ? toNode(root,{view:id,trail:"",doc:"",field:""}) :
      id === "audit" ? toNode(catalog.audit[node.id]?node:root,{view:id,trail:""}) :
      id === "decisions" ? decisionHref(node) :
      id === "intro" ? toNode(nodes["concept.introduction"],{view:id}) :
      id === "corpus" ? toNode(nodes["dataset.sds"], {view: id}) :
      id === "answer" && !branchContains(nodes["concept.answer"], node)
        ? toNode(nodes["concept.answer"], {view: id}) : route({view: id});
    return element("a", {href, "aria-current": state.view === id ? "page" : null}, name);
  }));
  byId("rail-footer").replaceChildren(element("span", {}, "Карта обновлена"),
    element("time", {datetime: catalog.updated}, formatDate(catalog.updated)));
  const main = byId("main");
  rememberLocation(node);
  renderBookmarks();
  const treeScroll = document.querySelector(".decision-tree")?.scrollTop;
  const searchWrap = document.querySelector(".search-wrap");
  if (!state.graphScreen) document.querySelector(".top").append(searchWrap);
  main.dataset.view = state.view;
  main.classList.toggle("map-page", state.view === "map");
  document.body.classList.toggle("graph-screen", state.graphScreen);
  if (["catchup","claims","git"].includes(state.view)) {
    main.replaceChildren(researchView(node));
  } else if (state.view === "desk" || state.view === "audit") {
    main.replaceChildren(state.view === "desk" ? deskView() : auditView(node));
    const activeRecord=main.querySelector(".audit-list [aria-current]");
    if (activeRecord) {
      const list=activeRecord.parentElement;
      list.scrollTop=activeRecord.offsetTop-list.firstElementChild.offsetTop-list.clientHeight/2;
    }
  } else if (state.view === "intro") {
    main.replaceChildren(headline(nodes["concept.introduction"]),introductionView());
  } else if (state.view === "decisions") {
    main.replaceChildren(decisionsView(node));
    const tree = main.querySelector(".decision-tree");
    const active = tree.querySelector("[aria-current]");
    tree.scrollTop = treeScroll || 0;
    const offset = active.getBoundingClientRect().top - tree.getBoundingClientRect().top;
    if (offset < 0 || offset + active.offsetHeight > tree.clientHeight) tree.scrollTop += offset - tree.clientHeight/2;
  } else if (state.graphScreen) {
    const selectionChanged = previous?.graphScreen
      ? previous.entity !== state.entity || state.edge && previous.edge !== state.edge
      : Boolean(state.edge || node !== root);
    main.replaceChildren(...graphSection(node,{
      inspector:previous?.graphScreen && (inspectorWasOpen || selectionChanged),
      context:contextWasOpen,
    }));
    document.querySelector(".graph-screen-header h1").after(searchWrap);
  } else if (state.view === "map" && node === root) {
    main.replaceChildren(...homeMap());
  } else {
    const content = {map: mapView, answer: answerView, corpus: corpusView, evidence: evidenceView, system: systemView, history: historyView}[state.view](node);
    main.replaceChildren(headline(node),
      element("div", {class: "work-grid" + (state.view === "map" ? " map-layout" : "")},
        element("div", {class: "view-content"}, content), sidePanel(node)));
  }
  const sameNetwork = previous && previous.view === "map" && state.view === "map" &&
    previous.graph === "network" && state.graph === "network" && previous.trail === state.trail;
  if (activeBranch) {
    measureGraph?.();
    document.querySelector(`[data-branch-control="${CSS.escape(activeBranch)}"]:not([hidden])`)?.focus({preventScroll:true});
  }
  if (previous && previous.graphScreen !== state.graphScreen) {
    const toggle = document.querySelector(state.graphScreen ? ".graph-screen-exit" : ".graph-screen-open");
    toggle?.focus();
  } else if (previous && (previous.entity !== state.entity || previous.view !== state.view || previous.trail !== state.trail) && !sameNetwork) {
    window.scrollTo(0, 0);
    byId("page-title").focus({preventScroll: true});
  } else if (previous && previous.depth !== state.depth) {
    document.querySelector(".depths [aria-current]")?.focus();
  } else if (previous && previous.variant !== state.variant) {
    document.querySelector(".variants [aria-current]")?.focus();
  } else if (previous && previous.edge !== state.edge && state.edge) {
    document.querySelector(".detail h2")?.focus();
  } else if (previous && previous.graph !== state.graph) {
    document.querySelector(".graph-modes [aria-current]")?.focus();
  }
  if (state.view === "audit" && (state.sample || state.subset)) byId("audit-heading")?.scrollIntoView({block:"start"});
  if (state.view === "corpus" && state.doc && (!previous || previous.doc !== state.doc || previous.view !== "corpus"))
    byId("corpus-record")?.scrollIntoView({block:"start"});
  renderDocument();
}

function normalizeSearch(text) {
  return text.normalize("NFKC").toLowerCase().replaceAll("ё", "е").replace(/[‐‑–—]/g, "-")
    .replace(/exp[ -]*0*(\d+)/g,"exp$1");
}

function search() {
  const words = normalizeSearch(byId("search").value).trim().split(/\s+/).filter(Boolean);
  const panel = byId("search-results");
  panel.hidden = !words.length;
  if (!words.length) return;
  const matches = allNodes.map(node => {
    const heading = normalizeSearch(node.title + " " + node.id);
    const text = normalizeSearch([node.summary,node.technical,node.deep,...(node.table?.rows.flat() || [])].join(" "));
    const score = words.map(word => node.id === "method."+word ? 9 : heading.includes(word) ? 3 : text.includes(word) ? 1 : 0);
    return {node, score: score.every(Boolean) ? score.reduce((a, b) => a + b, 0) : 0};
  }).filter(item => item.score > 0).sort((a, b) => b.score - a.score).slice(0, 10);
  const documents = Object.entries(catalog.corpus || {}).filter(([id,item]) => {
    const label = normalizeSearch(id + " " + item.supplier);
    return words.every(word=>label.includes(word));
  }).slice(0,4);
  const results = [
    ...documents.map(([id,item]) =>
      element("a",{href:toNode(nodes["dataset.sds"],{view:"corpus",doc:id,field:""}),onclick:closeSearch},
        element("strong",{},id),element("span",{},"Корпус SDS · " + item.supplier))),
    ...matches.map(({node}) =>
      element("a", {href: toNode(node, {view: !state.graphScreen && branchContains(nodes["concept.answer"],node) ? "answer" : "map",
        trail:"",graph:"network",origin:""}), onclick: closeSearch},
        element("strong", {}, node.title), element("span", {}, ancestorPath(node).slice(1, -1).map(item => item.title).join(" / ") || typeNames[node.type]))),
  ];
  panel.replaceChildren(...(results.length ? results : [element("p", {}, "Совпадений нет.")]));
}

function closeSearch() {
  byId("search").value = "";
  byId("search-results").hidden = true;
}

async function copy(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    const textarea = element("textarea", {class: "copy-buffer", "aria-label": "Копируемый текст"});
    const active = document.activeElement;
    (document.querySelector("dialog[open]") || document.body).append(textarea);
    textarea.value = text;
    textarea.select();
    const copied = document.execCommand("copy");
    textarea.remove();
    active?.focus();
    return copied;
  }
}

function showAgent(target) {
  agentTarget = target;
  byId("agent-question").value = "";
  byId("agent-action").selectedIndex = 0;
  byId("copy-status").textContent = "";
  byId("agent-entity").textContent = target.title || linkNames[target.type];
  updateAgentRequest();
  byId("agent").showModal();
}

function updateAgentRequest() {
  const target = agentTarget;
  const entity = target.title ? target : nodes[state.entity];
  const context = target.title ? relatedEdges(target) : [target];
  const scenario = Object.values(scenarios).find(item => item.variants && item.steps[0].node === entity.id);
  const variant = state.view === "system" || state.variant ? selectedVariant(scenario, entity) : null;
  const refs = [...new Set([...citedSources(target), ...context.flatMap(edge => edge.sources), ...(variant?.sources || [])])];
  const step = state.view === "decisions" ? decisionFor(entity) : null;
  const proof = step?.node === "experiment.exp15" ? selectedProof() : null;
  const record = state.view === "audit" ? currentAuditRecord(entity) : null;
  if (step && !refs.includes(step.source)) refs.push(step.source);
  byId("agent-output").value = [
    "## Запрос по исследованию",
    "Действие — " + byId("agent-action").value,
    "Выбор — " + (target.title || linkNames[target.type]) + " (" + target.id + ")",
    "Адрес — " + route(),
    "Контекст — " + ancestorPath(entity).map(node => node.title).join(" / "),
    record ? "Выбранный случай — " + record.key + "\n" + JSON.stringify(record,null,2) : null,
    variant ? "Выбранный вариант — " + variant.label : null,
    state.trail ? "Маршрут — " + trails[state.trail].title + " (" + state.trail + ")" : null,
    "Описание — " + (target.summary || entity.summary),
    "Область и ограничения — " + entity.deep,
    step ? "Причина выбора — " + step.why + "\nОграничение — " + step.alternative : null,
    proof ? "Запись EXP-15 · " + sources["repair-saved"].path + "\n" + JSON.stringify(proof,null,2) : null,
    byId("agent-question").value.trim() ? "Уточнение — " + byId("agent-question").value.trim() : null,
    "### Связи",
    ...context.map(edge => "- " + edge.id + " · " + nodes[edge.from].title + " → " + linkNames[edge.type] +
      " → " + nodes[edge.to].title + ". " + edge.summary),
    "### Источники",
    ...refs.map(id => {
      const source = sources[id];
      return "- " + source.title + " — " + source.path + (source.anchor ? "#" + source.anchor : "") +
        (source.select ? " · ключ " + source.select.join(" / ") : "") +
        (source.record ? " · запись " + Object.entries(source.record).map(([key, value]) => key + "=" + value).join(", ") : "") +
        (source.afterRecord ? " · поле записи " + source.afterRecord.join(" / ") : "") +
        (sourceStates[source.status] ? " · " + sourceStates[source.status] : "");
    }),
    "Изменения файлов и запуск экспериментов требуют отдельного явного подтверждения.",
  ].filter(Boolean).join("\n");
}

byId("search").addEventListener("input", search);
byId("search").addEventListener("keydown", event => {
  if (event.key === "Escape") {event.preventDefault(); closeSearch();}
  if (event.key === "ArrowDown") {
    event.preventDefault();
    byId("search-results").querySelector("a")?.focus();
  }
  if (event.key === "Enter") byId("search-results").querySelector("a")?.click();
});
byId("search-results").addEventListener("keydown", event => {
  if (event.key === "Escape") {
    event.preventDefault();
    closeSearch();
    byId("search").focus();
  }
  if (event.key === "ArrowDown" || event.key === "ArrowUp") {
    event.preventDefault();
    if (event.key === "ArrowDown") event.target.nextElementSibling?.focus();
    else (event.target.previousElementSibling || byId("search")).focus();
  }
});
document.addEventListener("click", event => {
  if (!event.target.closest(".search-wrap")) byId("search-results").hidden = true;
});
document.querySelector(".skip").addEventListener("click", event => {
  event.preventDefault();
  byId("main").focus();
});
byId("agent-action").addEventListener("change", updateAgentRequest);
byId("agent-question").addEventListener("input", updateAgentRequest);
byId("agent-copy").addEventListener("click", async () => {
  const copied = await copy(byId("agent-output").value);
  byId("copy-status").textContent = copied ? "Запрос скопирован." : "Выделите текст запроса для копирования.";
  if (!copied) byId("agent-output").select();
});
byId("agent-export").addEventListener("click", () => {
  const file = URL.createObjectURL(new Blob([byId("agent-output").value], {type: "text/markdown;charset=utf-8"}));
  element("a", {href: file, download: "research-" + agentTarget.id + ".md"}).click();
  setTimeout(() => URL.revokeObjectURL(file), 1000);
});
const compactRail = matchMedia("(max-width: 760px)");
const applyRailLayout = () => {byId("rail-menu").open = !compactRail.matches;};
compactRail.addEventListener("change",applyRailLayout);
applyRailLayout();
byId("reader-close").addEventListener("click",()=>{location.hash=route({source:"",anchor:""});});
byId("document-reader").addEventListener("cancel",event=>{
  event.preventDefault();
  location.hash=route({source:"",anchor:""});
});
let graphOwnsScreen = false;
function toggleGraphScreen() {
  if (!state.graphScreen) {
    location.hash = route({graphScreen:true});
    const page = document.documentElement;
    if (document.fullscreenEnabled && !document.fullscreenElement && page.requestFullscreen) {
      graphOwnsScreen = true;
      page.requestFullscreen().catch(()=>{graphOwnsScreen=false;});
    }
  } else {
    location.hash = route({graphScreen:false});
  }
}
document.addEventListener("fullscreenchange",()=>{
  if (!document.fullscreenElement && graphOwnsScreen) {
    graphOwnsScreen=false;
    if (state.graphScreen) location.hash=route({graphScreen:false});
  }
});
window.addEventListener("hashchange", ()=>{
  render();
  if (!state.graphScreen && graphOwnsScreen && document.fullscreenElement) {
    graphOwnsScreen=false;
    document.exitFullscreen().catch(()=>{});
  }
});
document.addEventListener("click",event=>{
  if (event.target.closest(".graph-screen-open") && !event.defaultPrevented &&
      !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) {
    event.preventDefault();
    toggleGraphScreen();
  }
});
document.addEventListener("keydown",event=>{
  if (state.view==="map" && event.code==="KeyF" && !event.repeat && !event.defaultPrevented &&
      !event.ctrlKey && !event.metaKey && !event.altKey && !event.shiftKey &&
      !event.target.closest("input,textarea,select,dialog,[contenteditable]")) {
    event.preventDefault();
    toggleGraphScreen();
  }
});
document.addEventListener("keydown",event => {
  if (event.key !== "Escape" || event.defaultPrevented || !state.graphScreen || byId("agent").open || byId("document-reader").open) return;
  event.preventDefault();
  location.hash = route({graphScreen:false});
});
render();

function methodGuide(node) {
  const isS4 = node.id === "experiment.s4";
  if (!isS4 && !node.flow) return null;
  const methods = getChildren("experiment.s4").filter(n=>n.flow);
  const links = methods.map(n=>element("a",{
    href:toNode(n,{view:"map",graph:"network",trail:"",origin:"",expanded:false,branches:{}}),
    title:n.title,"aria-label":n.title,"aria-current":n===node?"page":null
  },isS4?n.title:n.title.split(" ")[0]));
  const menu = element("nav",{class:"method-switch","aria-label":"Методы S4"},links);
  if(isS4) return element("section",{class:"method-guide"},element("strong",{},"Как работают M1–M6"),menu);
  const code=node.id.slice(7);
  if(code==="m5") return m5Panel(menu);
  const raw=sources[code+"-mass-record"].preview;
  const sample=raw && JSON.parse(raw);
  const meter=(name,count)=>element("div",{class:"method-meter"},
    element("span",{},name),element("meter",{min:0,max:140,value:count,"aria-label":name}),count+" / 140");
  const results=nodes["experiment.s4"].table.rows.find(row=>row[0].startsWith(code.toUpperCase()));
  const more=code==="m1"?[16,17,18]:[];
  return element("section",{class:"method-guide"},menu,
    element("ol",{class:"method-flow"},node.flow.map(label=>element("li",{},label))),
    element("a",{href:route({source:code+"-code",anchor:sources[code+"-code"].anchor})},"Открыть реализацию ↗"),
    element("article",{class:"method-case"},
      element("strong",{},"SDS 04 · Молекулярная масса"),
      element("p",{},"Native · На странице 4 напечатано 102."),
      sample ? [
        element("b",{class:sample.sv?"pass":"miss"},code.toUpperCase()+" → "+(sample.prediction[1]||sample.prediction[0])),
        element("p",{},sample.quote?"Стр. "+sample.page+" · «"+sample.quote+"»":"Цитаты в итоговом ответе нет."),
        element("p",{},node.caseText),
        element("a",{href:route({source:code+"-mass-record"})},"Запись JSON")," · ",
        element("a",{href:route({source:"mass-pdf",anchor:"page=4"})},"Страница PDF")
      ]:element("p",{},"Запись недоступна")),
    element("strong",{},"S4 · Все семь осей пройдены"),
    meter("Native",parseInt(results[1])),meter("OCR",parseInt(results[2])),
    element("details",{},element("summary",{},"Алгоритм и ограничения"),element("p",{},node.technical),element("p",{},node.deep)),
    navLink(nodes["experiment.s4"],"Сравнить методы в S4",{view:"map",trail:""}),
    more.map(n=>navLink(nodes["experiment.exp"+n],"EXP-"+n+" →",{view:"map",trail:""})));
}

function m5Panel(menu) {
  const block=(label,body)=>element("div",{class:"method-case"},element("strong",{},label),element("p",{},body));
  const code=(id,line,title)=>element("a",{href:route({source:id,anchor:"L"+line})},title);
  const steps=(...items)=>element("ol",{class:"method-flow"},items.map(label=>element("li",{},label)));
  const lesson=(part,title)=>element("a",{class:"m5-open",href:"explorer_m5.html#"+part},title+" ↗");
  const levels={
    plain:()=>[
      block("SDS 04 · Что видит M5","M1 считает массу неприменимой. На стр. 1 он нашёл «OTHER NAME: 1,1,1,2-Tetrafluoroethane»."),
      steps("Другое название вещества","Доказывает неприменимость массы?","No · недостаточно оснований"),
      block("Что видно только в документе","На стр. 4 напечатано 102. Отказ M5 сам по себе не даёт этого числа."),
      lesson("case","Сыграть роль проверяющего")],
    technical:()=>[
      lesson("logic","Разобрать алгоритм и запрос"),
      steps("7 полей продукта M1","Есть ответ и цитата?","Да → один запрос на поле","Yes / No / сбой разбора"),
      block("Когда запрос пропускается","Нет кандидата, M1 уже вернул NOT_STATED или нет фрагментов. Ингредиенты остаются без изменений."),
      block("Внутри запроса","Имя поля, состояние, значение, страницы и дословные фрагменты. Для DIRECT берётся цитата, для DERIVED — все предпосылки сразу."),
      block("За пределами запроса","Текст страниц, рамки, само правило вывода, другие поля и эталон. M3, в отличие от M5, получает окно соседних страниц."),
      code("m5-code",825,"Промпт и реализация"),code("m5-route",5,"Маршрутизация EXP-19")],
    deep:()=>[
      lesson("results","Изучить все 280 решений и потери"),
      block("Native · Что стало со 119 верными ответами M1?","61 прошёл в автоматический канал. Ещё 58 остались для проверки в EXP-19."),
      element("div",{class:"m5-bar"},element("span",{style:"flex:61"},"61"),element("span",{style:"flex:58"},"58")),
      block("Почему в старой таблице 66?","S4 потерял 58 верных ответов, но в пяти других полях замена на NOT_STATED случайно совпала с эталоном. Итого 119 − 58 + 5 = 66."),
      steps("SDS 19 · OCR · EXP-21","Ответ и цитата совпадают","Yes · на странице числа нет"),
      lesson("marker","Разобрать ложное подтверждение")]
  };
  return element("section",{class:"method-guide"},menu,
    block("После No · две версии","EXP-19 и EXP-21 сохраняют кандидата M1 для проверки. Исходный запуск S4 по-прежнему заменяет его на NOT_STATED."),
    levels[state.depth](),
    lesson("case","Полный разбор M5"),
    element("a",{class:"m5-open",href:"explorer_probes.html"},"Проверить M5 на подменах · EXP-23–27 ↗"),
    [19,21,23,24,25,26,27].map(n=>navLink(nodes["experiment.exp"+n],"EXP-"+n+" →",{view:"map",trail:""})));
}
