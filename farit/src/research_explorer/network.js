"use strict";

const areaStyles = {
  "concept.updates": ["Обновления", "#dbbd8c", [.24,.83]],
  "area.retrieval": ["Поиск доказательств", "#d5c18a", [.21,.23]],
  "area.extraction": ["Извлечение", "#94c6b3", [.76,.23]],
  "area.evaluation": ["Разметка и оценка", "#b3a6d9", [.79,.65]],
  "area.verification": ["Проверка доказательств", "#d29db6", [.48,.72]],
  "area.transfer": ["Перенос между доменами", "#a2b983", [.17,.64]],
  "concept.answer": ["Поля и оценка ответа", "#91becb", [.49,.18]],
  "concept.introduction": ["Введение", "#b6a6c9", [.76,.44]],
  "decision.pivot": ["Смена фокуса", "#b8ad94", [.31,.48]],
};

function graphGroup(node) {
  return ancestorPath(node)[1]?.id;
}

function palette(node) {
  return areaStyles[graphGroup(node)]?.[1] || "#d6d9ce";
}

let pendingBranch = "";
const networkCamera = {scale:1,x:0,y:0};
const manualAnchors = new Map();
const manualPositions = new Map();

function shortestRoute(from, to, includeParents) {
  if (!from || from === to) return [];
  const available = [
    ...(state.layer === "hierarchy" ? [] : edges),
    ...(includeParents ? allNodes.filter(node=>node.parent).map(node=>({from:node.parent,to:node.id})) : []),
  ];
  const previous = new Map([[from,null]]);
  const pending = [from];
  for (const id of pending) {
    for (const edge of available) {
      const next = edge.from === id ? edge.to : edge.to === id ? edge.from : "";
      if (!next || previous.has(next)) continue;
      previous.set(next,{id,edge});
      pending.push(next);
    }
    if (previous.has(to)) {
      const path = [];
      for (let next=to; next!==from;) {
        const step = previous.get(next);
        path.unshift({from:step.id,to:next,edge:step.edge});
        next=step.id;
      }
      return path;
    }
  }
  return [];
}

function selectedPath(node) {
  if (state.trail) {
    const steps = trails[state.trail].steps;
    return steps.slice(1).map((step,index) => ({
      from:steps[index].node, to:step.node, edge:links[step.link],
    }));
  }
  if (state.layer !== "hierarchy") {
    const semantic = shortestRoute(state.origin, node.id, false);
    if (semantic.length || state.layer === "semantic") return semantic;
  }
  return shortestRoute(state.origin, node.id, true);
}

function pathPanel(node) {
  const from = state.origin ? nodes[state.origin] : null;
  const path = selectedPath(node);
  return element("section",{class:"graph-path"},
    element("h3",{},"Путь между узлами"),
    !from ? element("a",{href:route({origin:node.id,edge:""})},"Начать путь отсюда") : [
      element("div",{class:"guide-actions"}, element("span",{},"Начало: " + from.title),
        element("a",{href:route({origin:"",edge:""})},"Очистить")),
      path.length ? element("ol",{},path.map(({from,to,edge}) => element("li",{},
        navLink(nodes[from]), edge.id ? element("a", {href:route({edge:edge.id})},
          (edge.from === from ? " → " : " ← ") + linkNames[edge.type] + (edge.from === from ? " → " : " ← ")) : " ↔ ветка ↔ ",
        navLink(nodes[to])))) : element("p",{},from === node ?
        "Выберите другой узел на графе." : "В выбранном слое пути между этими узлами нет."),
    ]);
}

function network(focus, nearby, relationMode, global) {
  const overview = focus === root;
  const trail = global ? trails[state.trail] : null;
  const branchControls = global && !trail;
  const trailRoles = new Map((trail?.steps || []).map(step => [step.node,step.role]));
  const parent = focus.parent ? nodes[focus.parent] : null;
  const entries = new Map();
  const branchButtons = new Map();
  const edgeLabels = new Map();
  const canvas = element("canvas", {class: "graph-lines", "aria-hidden": "true"});
  const stage = element("div", {class: "network-stage"});
  const viewport = element("div", {class: "graph-board", "aria-label": "Интерактивный граф",
    "data-scene":trail ? "trail" : global ? "network" : "branch"}, canvas, stage);
  const addNode = (node, level) => {
    const style = areaStyles[node.id];
    const label = trailRoles.get(node.id) || style?.[0] || (node === root ? "Исследование" : node.title);
    const attributes = {
      class: "graph-node" + (level === "focus" ? " graph-focus" : ""),
      "data-entity": node.id, "data-level": level, "aria-label": node.title, title: node.title,
      "data-trail-step": trailRoles.has(node.id) ? "true" : null,
      "data-hub": style ? "true" : null,
      hidden: "",
      style: "--node-accent:" + palette(node),
    };
    const symbol = element("span", {class: "graph-symbol", "aria-hidden": "true"});
    const caption = element("span", {class: "graph-caption"}, label);
    if (trailRoles.has(node.id)) {
      const step = trail.steps.findIndex(item=>item.node === node.id);
      symbol.textContent = String(step+1);
    }
    const pin = node === focus
      ? element("div", {...attributes, "aria-current": "true", role:"button", tabindex:"0",
          onclick:openSelected, onkeydown:event=>{
            if (event.key === "Enter" || event.key === " ") {
              event.preventDefault();
              openSelected();
            }
          }}, symbol, caption)
      : element("a", {...attributes, href: toNode(node)}, symbol, caption);
    entries.set(node.id, pin);
    stage.append(pin);
    if (branchControls && getChildren(node.id).length) {
      const button = element("button", {type:"button", class:"graph-branch-control", hidden:"",
        "data-branch-control":node.id, "aria-expanded":"false", onclick:() => {
          const open = button.getAttribute("aria-expanded") === "true";
          const branches = {...state.branches,[node.id]:!open};
          if (!open) for (const ancestor of ancestorPath(node).slice(0,-1)) {
            if (branches[ancestor.id] === false) branches[ancestor.id] = true;
          }
          pendingBranch = open ? "" : node.id;
          location.hash = route({branches});
        }});
      branchButtons.set(node.id,button);
      stage.append(button);
    }
  };
  function openSelected() {
    if (state.edge) {
      location.hash = route({edge:""});
      return;
    }
    const inspector = byId("graph-inspector");
    if (inspector) inspector.open = true;
    const panel = document.querySelector(".detail");
    panel?.scrollIntoView({block:"nearest"});
  }
  if (global) {
    addNode(root, focus === root ? "focus" : "area");
    areas.forEach(node => addNode(node, node === focus ? "focus" : "area"));
    allNodes.filter(node => !entries.has(node.id)).forEach(node =>
      addNode(node, node === focus ? "focus" : trailRoles.has(node.id) ? "neighbor" :
        node.parent === root.id ? "area" : "preview"));
  } else {
    addNode(focus, "focus");
    for (const node of nearby) {
      addNode(node, overview ? "area" : "neighbor");
    }
    if (!nearby.length && parent) addNode(parent, "neighbor");
  }

  const semantics = edges.filter(edge => entries.has(edge.from) && entries.has(edge.to) &&
    (!global || trail || state.layer !== "hierarchy"));
  const selectedEdge = links[state.edge];
  const path = global ? selectedPath(focus) : [];
  const pathEdges = new Set(path.map(step=>step.edge));
  const highlight = new Set([focus.id, ...(state.origin ? [state.origin] : []),
    ...path.flatMap(step=>[step.from,step.to]), ...(selectedEdge ? [selectedEdge.from, selectedEdge.to] : [])]);
  if (focus !== root || selectedEdge) {
    if (!selectedEdge) {
      ancestorPath(focus).forEach(node => highlight.add(node.id));
      getChildren(focus.id).forEach(node => highlight.add(node.id));
      semantics.filter(edge => edge.from === focus.id || edge.to === focus.id)
        .forEach(edge => {highlight.add(edge.from);highlight.add(edge.to);});
    }
    if (global) for (const [id,pin] of entries) {
      if (!highlight.has(id)) pin.classList.add("graph-dim");
      else pin.classList.add("graph-related");
    }
  }
  for (const edge of semantics) {
    const label = element("a", {
      class: "graph-relation", href: route({edge: edge.id, graph: relationMode ? "links" : state.graph}),
      title: edge.summary, "aria-current": state.edge === edge.id ? "true" : null,
      "aria-label": linkNames[edge.type] + " · " + nodes[edge.from].title + " → " + nodes[edge.to].title,
      hidden: "",
    }, element("span", {class: "edge-dot", "aria-hidden": "true"}),
    element("span", {class: "edge-caption"}, linkNames[edge.type]));
    if (global && !pathEdges.has(edge) && edge.id !== state.edge && focus !== root && edge.from !== focus.id && edge.to !== focus.id)
      label.classList.add("graph-dim");
    edgeLabels.set(edge.id, label);
    stage.append(label);
  }
  const hierarchy = [...entries.keys()].flatMap(id => {
    const from = nodes[id].parent;
    return from && entries.has(from) && (!global || state.layer !== "semantic") ? [{from, to: id}] : [];
  });
  const isPath = edge => path.some(step=>step.edge.from===edge.from && step.edge.to===edge.to &&
    step.edge.id===edge.id);
  const sceneKey = global ? trail?.id || "network" : state.graph + ":" + focus.id;
  if (!manualPositions.has(sceneKey)) manualPositions.set(sceneKey,new Map());
  const offsets = manualPositions.get(sceneKey);
  const adjacency = new Map();
  for (const {from,to} of [...hierarchy,...semantics]) {
    if (!adjacency.has(from)) adjacency.set(from,new Set());
    if (!adjacency.has(to)) adjacency.set(to,new Set());
    adjacency.get(from).add(to);
    adjacency.get(to).add(from);
  }
  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let scale = global ? networkCamera.scale : 1;
  let x = 0;
  let y = 0;
  let pointer;
  let suppressClick = false;
  let hover = "";
  let pull = null;
  let frame = 0;
  let width = 0;
  let height = 0;
  let basePoints = new Map();
  let boxes = new Map();
  function fit(ids) {
    const rects = ids.map(id=>boxes.get(id)).filter(Boolean);
    if (!rects.length) return;
    const left = Math.min(...rects.map(r=>r[0])), right = Math.max(...rects.map(r=>r[2]));
    const top = Math.min(...rects.map(r=>r[1])), bottom = Math.max(...rects.map(r=>r[3]));
    scale = Math.max(.18, Math.min(scale,(width-24)/(right-left),(height-66)/(bottom-top)));
    x = width/2 - scale*(left+right)/2;
    y = (height-42)/2 - scale*(top+bottom)/2;
    transform();
    queuePaint();
  }
  const zoomLevel = element("output",{class:"graph-zoom-value","aria-label":"Текущий масштаб"});
  function transform() {
    stage.style.transform = `translate(${x}px, ${y}px) scale(${scale})`;
    viewport.classList.toggle("show-near-labels",scale >= 1.4);
    viewport.classList.toggle("show-detail-labels",scale >= 2.05);
    zoomLevel.textContent = Math.round(scale * 100) + "%";
    if (global && width && height)
      Object.assign(networkCamera, {scale,x:x/width,y:y/height});
  }
  function zoom(factor, atX = width / 2, atY = height / 2) {
    const next = Math.max(.18, Math.min(3, scale * factor));
    const ratio = next / scale;
    x = atX * (1 - ratio) + x * ratio;
    y = atY * (1 - ratio) + y * ratio;
    scale = next;
    transform();
    queuePaint();
  }
  function reset() {
    scale = 1;
    x = 0;
    y = 0;
    transform();
  }
  const controls = element("div", {class: "graph-tools", "aria-label": "Масштаб графа"},
    element("button", {"aria-label": "Уменьшить", title: "Уменьшить", onclick: () => zoom(1 / 1.2)}, "−"),
    zoomLevel,
    element("button", {"aria-label": "Приблизить", title: "Приблизить", onclick: () => zoom(1.2)}, "+"),
    element("button", {type:"button",class:"screen-toggle",onclick:toggleGraphScreen,
      title:state.graphScreen?"Выйти из полноэкранного режима (Esc)":"На весь экран (F)",
      "aria-label":state.graphScreen?"Выйти из полноэкранного режима":"На весь экран"},
      state.graphScreen?"⤡":"⤢"),
    branchControls ? element("button", {title:"Вместить все видимые узлы","aria-label":"Вместить граф",
      onclick:()=>{scale=1;fit([...boxes.keys()]);}}, "⛶") : null,
    element("button", {"aria-label": "Вернуть исходный вид", title: "Сбросить масштаб и положение узлов", onclick: () => {
      offsets.clear();
      if (branchControls) manualAnchors.clear();
      pull = null;
      reset();
      width = 0;
      measure();
    }}, "↺"));
  viewport.append(controls);
  transform();
  viewport.addEventListener("wheel", event => {
    if ((!event.ctrlKey && !event.metaKey) || pointer) return;
    event.preventDefault();
    const rect = viewport.getBoundingClientRect();
    zoom(Math.exp(-event.deltaY * .007),event.clientX-rect.left,event.clientY-rect.top);
  },{passive:false});
  viewport.addEventListener("pointerdown", event => {
    suppressClick = false;
    if (event.button !== 0 || pointer || event.target.closest(".graph-tools,.graph-relation,.graph-branch-control")) return;
    const node = event.target.closest(".graph-node")?.dataset.entity;
    if (event.pointerType === "touch" && !node && !state.graphScreen) return;
    pointer = {id:event.pointerId,node,startX:event.clientX,startY:event.clientY,
      camera:[x,y],offset:offsets.get(node) || [0,0],moved:false};
  });
  viewport.addEventListener("pointermove", event => {
    if (!pointer || event.pointerId !== pointer.id) return;
    const dx = event.clientX-pointer.startX;
    const dy = event.clientY-pointer.startY;
    if (!pointer.moved) {
      if (Math.hypot(dx,dy) < 5) return;
      pointer.moved = true;
      viewport.setPointerCapture(event.pointerId);
      viewport.classList.add(pointer.node ? "is-moving-node" : "is-panning");
    }
    if (!pointer.node) {
      x = pointer.camera[0] + dx;
      y = pointer.camera[1] + dy;
      transform();
      queuePaint();
      return;
    }
    const [baseX,baseY] = basePoints.get(pointer.node);
    const nextX = pointer.offset[0]+dx/(width*scale);
    const nextY = pointer.offset[1]+dy/(height*scale);
    offsets.set(pointer.node,[nextX,nextY]);
    if (branchControls) {
      // The next layout anchors manually placed nodes at their absolute position.
      const id = pointer.node;
      const rect = boxes.get(id);
      const [oldX,oldY] = manualAnchors.get(id) || [baseX,baseY];
      const px = baseX+nextX, py = baseY+nextY;
      boxes.set(id,rect.map((v,i)=>v+(i%2 ? (py-oldY)*height : (px-oldX)*width)));
      manualAnchors.set(id,[px,py]);
    }
    const linked = adjacency.get(pointer.node);
    if (!reduceMotion && linked) pull = {linked,dx:nextX-pointer.offset[0],dy:nextY-pointer.offset[1]};
    queuePaint();
  });
  function release(event) {
    if (!pointer || event.pointerId !== pointer.id) return;
    suppressClick = pointer.moved;
    pointer = null;
    viewport.classList.remove("is-panning","is-moving-node");
    if (pull) {
      pull.released = performance.now();
      queuePaint();
    }
  }
  for (const type of ["pointerup","pointercancel","lostpointercapture"])
    viewport.addEventListener(type,release);
  viewport.addEventListener("pointerleave", () => {
    if (pointer && !pointer.moved) pointer = null;
    setHover("");
  });
  viewport.addEventListener("click", event => {
    if (!suppressClick || event.detail === 0) return;
    event.preventDefault();
    event.stopPropagation();
    suppressClick = false;
  },true);
  stage.addEventListener("pointerover",event => {
    if (!pointer) setHover(graphItemId(event.target));
  });
  stage.addEventListener("focusin",event => setHover(graphItemId(event.target)));
  stage.addEventListener("focusout",()=>setHover(""));
  function setHover(id) {
    if (hover === id) return;
    hover = id;
    queuePaint();
  }
  function graphItemId(target) {
    return target.closest(".graph-node")?.dataset.entity || target.closest(".graph-branch-control")?.dataset.branchControl || "";
  }
  function queuePaint() {
    if (!frame) frame = requestAnimationFrame(repaint);
  }
  function repaint(time = performance.now()) {
    frame = 0;
    if (!stage.isConnected || !width || !height) return;
    const progress = pull?.released ? Math.min(1,(time-pull.released)/300) : 0;
    const ease = .17 * (1-progress)**3;
    const points = new Map([...basePoints].map(([id,[px,py]])=>{
      const [ox,oy] = offsets.get(id) || [0,0];
      const amount = pull?.linked.has(id) ? ease : 0;
      return [id,[px+ox + amount * (pull?.dx || 0),py+oy + amount * (pull?.dy || 0)]];
    }));
    for (const [id,pin] of entries) {
      const point = points.get(id);
      pin.hidden = !point;
      if (point) placeNetworkItem(pin,point);
    }
    for (const [id,button] of branchButtons) {
      const point = points.get(id);
      button.hidden = !point;
      if (point) placeNetworkItem(button,point);
    }
    const edgePoints = new Map(semantics.map(edge => [edge.id,edgeGeometry(edge,points)]));
    for (const [id,label] of edgeLabels) {
      const geometry = edgePoints.get(id);
      label.hidden = !geometry;
      if (geometry) placeNetworkItem(label,geometry.midpoint);
    }
    drawNetwork(canvas,width,height,entries,points,hierarchy,semantics,edgePoints,
      global && (focus !== root || selectedEdge || path.length) ? highlight : null,isPath,hover,
      global && !trail,{scale,x,y});
    if (progress === 1) pull = null;
    if (pull?.released) queuePaint();
  }
  function measure() {
    const nextWidth = viewport.clientWidth;
    const nextHeight = viewport.clientHeight;
    if (!nextWidth || !nextHeight || (width === nextWidth && height === nextHeight)) return;
    if (width) {
      x *= nextWidth / width;
      y *= nextHeight / height;
    } else if (global) {
      x = networkCamera.x * nextWidth;
      y = networkCamera.y * nextHeight;
    }
    width = nextWidth;
    height = nextHeight;
    const compact = width < 510;
    viewport.classList.toggle("compact", compact);
    if (branchControls) {
      const {visible,opened} = projectBranches(focus,path,selectedEdge);
      offsets.clear();
      for (const [id,pin] of entries) {
        pin.hidden = !visible.has(id);
        const parentId = nodes[id].parent;
        pin.toggleAttribute("data-branch-child", parentId !== root.id && Boolean(parentId));
        pin.toggleAttribute("data-on-path",highlight.has(id));
      }
      ({points:basePoints,boxes} = spreadBranchLabels(clusterLayout(compact),visible,width,height,entries,branchButtons));
      for (const [id,button] of branchButtons) {
        const open = opened.has(id);
        const label = (open ? "Свернуть ветку: " : "Раскрыть ветку: ") + nodes[id].title;
        button.setAttribute("aria-expanded",String(open));
        button.setAttribute("aria-label",label);
        button.title = label + " · " + getChildren(id).length;
        button.textContent = open ? "−" : "+";
      }
    } else {
      basePoints = global ? projectPoints(focus,compact,semantics,path,trail) : networkPoints(focus,nearby,compact,overview);
    }
    viewport.classList.toggle("dense-network",branchControls && basePoints.size > Math.max(12,width*height/8500));
    const newFocus = !previous || previous.entity !== focus.id || previous.graphScreen !== state.graphScreen ||
      previous.trail !== state.trail || previous.graph !== state.graph || previous.view !== state.view;
    const openedId = branchControls && (pendingBranch ||
      Object.keys(state.branches).reverse().find(id=>state.branches[id] && !previous?.branches?.[id] && id!==root.id));
    if (branchControls) pendingBranch = "";
    if (openedId && boxes.has(openedId)) {
      scale=Math.max(scale,1);
      fit([openedId,...getChildren(openedId).map(n=>n.id)]);
    } else if (branchControls && (newFocus || !previous?.expanded) && state.expanded) {
      scale=1;
      fit([...boxes.keys()]);
    } else if (branchControls && newFocus && focus === root) {
      scale=1;
      fit([...boxes.keys()]);
    } else if (global && newFocus && focus !== root && basePoints.has(focus.id)) {
      const [px,py] = basePoints.get(focus.id);
      const [ox,oy] = offsets.get(focus.id) || [0,0];
      if (!insideViewport([px+ox,py+oy],width,height)) {
        x = width * (.5 - (px+ox) * scale);
        y = height * (.48 - (py+oy) * scale);
      }
    }
    transform();
    repaint();
  }
  graphObserver = new ResizeObserver(measure);
  graphObserver.observe(viewport);
  measureGraph = measure;
  const legend = element("div", {class: "graph-legend"},
    element("span", {}, element("i", {class: "legend-branch"}), "Ветка"),
    element("span", {}, element("i", {class: "legend-relation"}), "Смысловая связь"),
    branchControls ? element("span", {class:"branch-legend"},"+/− ветка · точка или подпись открывает узел · ромб объясняет связь") : null,
    parent ? element("span", {class: "graph-up"}, navLink(parent, "↑ " + parent.title)) : null);
  return element("div", {class: "network"}, viewport, legend,
    element("p",{class:"graph-hint"},"Перетащите точку или полотно. ⌘/Ctrl + прокрутка — масштаб."));

  function insideViewport([px,py],width,height) {
    const sx = px * width * scale + x;
    const sy = py * height * scale + y;
    return sx > 24 && sx < width - 24 && sy > 24 && sy < height - 24;
  }
}

function projectBranches(focus, path, selectedEdge) {
  // A selected node or link remains reachable through its ancestors even inside a collapsed branch.
  const anchors = [focus.id, state.origin, ...path.flatMap(step=>[step.from,step.to]),
    selectedEdge?.from, selectedEdge?.to].filter(Boolean);
  const required = new Set(anchors.flatMap(id=>ancestorPath(nodes[id]).map(node=>node.id)));
  const visible = new Set([root.id]);
  const opened = new Set();
  function visit(id, blocked) {
    const open = !blocked && (state.branches[id] ?? (id === root.id || (id === focus.id && getChildren(id).length <= 5) || state.expanded));
    if (open) opened.add(id);
    for (const child of getChildren(id)) {
      if (!open && !required.has(child.id)) continue;
      visible.add(child.id);
      visit(child.id, blocked || state.branches[id] === false);
    }
  }
  visit(root.id, false);
  return {visible,opened};
}

function spreadBranchLabels(layout, visible, width, height, entries, buttons) {
  const points = new Map(), boxes = new Map();
  // Reserve pinned positions before placing parents and then their children.
  const rank = id => manualAnchors.has(id) ? -1 : ancestorPath(nodes[id]).length;
  const priority = [...visible].sort((a,b)=>rank(a)-rank(b));
  const unit = parseFloat(getComputedStyle(document.documentElement).fontSize);
  const W = Math.max(width, 640), H = Math.max(height, 500);
  for (const id of priority) {
    const node = nodes[id], label = entries.get(id).querySelector(".graph-caption");
    const half = Math.max(19,label.offsetWidth/2+10);
    const right = buttons.has(id) ? Math.max(half,2.4*unit) : half;
    const bottom = label.offsetHeight+unit+8;
    const rect = (x,y)=>[x-half,y-2*unit,x+right,y+bottom];
    const free = ([l,t,r,b])=>{
      for(const [x1,y1,x2,y2] of boxes.values())
        if (l<x2 && r>x1 && t<y2 && b>y1) return false;
      return true;
    };
    const [sx,sy]=layout.get(id) || layout.get(root.id);
    const anchor=manualAnchors.get(id);
    const parent=points.get(node.parent);
    const hub=node===root || node.parent===root.id;
    const origin=hub || !parent ? [sx*W,sy*H] : [parent[0]*width,parent[1]*height];
    let best=anchor ? [anchor[0]*width,anchor[1]*height] : origin;
    if (!anchor && !free(rect(...best))) {
      // Expand rings beyond the viewport. Prefer the outward side of each branch.
      const angle=Math.atan2(origin[1]-H*.43,origin[0]-W*.51);
      const siblings = getChildren(node.parent).filter(n=>visible.has(n.id));
      const directions = siblings.filter(n=>points.has(n.id)).map(n=>{
        const [px,py]=points.get(n.id);
        return Math.atan2(py*height-origin[1],px*width-origin[0]);
      });
      const spacing = Math.min(.95, 4.5/siblings.length);
      let score=Infinity;
      for(let radius=32;radius<score;radius+=16) {
        const count=Math.ceil(2*Math.PI*radius/24);
        for(let i=0;i<count;i++) {
          const turn=2*Math.PI*i/count;
          const x=origin[0]+Math.cos(angle+turn)*radius;
          const y=origin[1]+Math.sin(angle+turn)*radius;
          const crowding = directions.reduce((sum,direction)=>{
            const gap = Math.acos(Math.cos(angle+turn-direction));
            return sum + Math.max(0,1-gap/spacing);
          },0);
          const cost=radius*(1+.34*(1-Math.cos(turn))) + 140*crowding;
          if(cost<score && free(rect(x,y))) {best=[x,y];score=cost;}
        }
      }
    }
    points.set(id,[best[0]/width,best[1]/height]);
    boxes.set(id,rect(...best));
  }
  return {points,boxes};
}

function projectPoints(focus, compact, semantics, path, trail) {
  if (trail) {
    // Keep the route stable across selections. Place it in reading order, reserving the normal
    // positions outside this mode for open exploration of the full graph.
    const sequence = new Map(trail.steps.map((step,index) => [
      step.node, compact
        ? [index % 2 ? .71 : .29,.13 + index * .69 / (trail.steps.length - 1)]
        : [.12 + index * .76 / (trail.steps.length - 1),index % 2 ? .57 : .39],
    ]));
    if (!state.expanded && sequence.has(focus.id)) return sequence;
    if (state.expanded) {
      const ids = new Set(sequence.keys());
      const neighbors = new Set([...ids, focus.id]);
      for (const edge of semantics) {
        if (ids.has(edge.from)) neighbors.add(edge.to);
        if (ids.has(edge.to)) neighbors.add(edge.from);
      }
      getChildren(focus.id).forEach(node=>neighbors.add(node.id));
      return placeCatalog(sequence,neighbors);
    }
  }
  const visible = new Set([root.id,...areas.map(area=>area.id)]);
  visible.add("concept.answer");
  allNodes.filter(node => {
    const depth = ancestorPath(node).length;
    return depth <= (compact ? 3 : 4) && node.type !== "decision" && node.type !== "case";
  }).forEach(node=>visible.add(node.id));
  if (focus !== root) {
    ancestorPath(focus).forEach(node=>visible.add(node.id));
    getChildren(focus.id).forEach(node=>visible.add(node.id));
    semantics.filter(edge=>edge.from===focus.id || edge.to===focus.id).forEach(edge=>{
      visible.add(edge.from);
      visible.add(edge.to);
    });
  }
  if (state.expanded) allNodes.forEach(node=>visible.add(node.id));
  if (state.origin) visible.add(state.origin);
  path.forEach(step=>{visible.add(step.from);visible.add(step.to);});
  const edge = links[state.edge];
  if (edge) {visible.add(edge.from);visible.add(edge.to);}
  return new Map([...clusterLayout(compact)].filter(([id])=>visible.has(id)));
}

function clusterLayout(compact) {
  const points = new Map([[root.id,[.51,.43]]]);
  for (const [id,[, , center]] of Object.entries(areaStyles)) points.set(id,center);
  const groups = new Map();
  for (const node of allNodes) {
    if (points.has(node.id)) continue;
    const group = graphGroup(node);
    if (!groups.has(group)) groups.set(group,[]);
    groups.get(group).push(node);
  }
  // Each branch has a stable center. A spiral separates siblings, then light
  // attraction to parents and repulsion settle their local positions.
  for (const [group,members] of groups) {
    const center = points.get(group) || points.get(root.id);
    const spacing = compact ? .036 : .033;
    const radius = Math.min(compact ? .12 : .15, .082 + members.length * .004);
    const fixed = new Set([group,root.id]);
    const positions = new Map([[group,center]]);
    members.forEach((node,index)=>{
      const angle = index * 2.399963 + center[0] * 6;
      const distance = radius * Math.sqrt((index + 1) / members.length);
      positions.set(node.id,[center[0] + Math.cos(angle) * distance,center[1] + Math.sin(angle) * distance]);
    });
    const seeds = new Map(positions);
    for (let iteration=0; iteration<22; iteration++) {
      for (const node of members) {
        const [x,y] = positions.get(node.id);
        const [sx,sy] = seeds.get(node.id);
        const [px,py] = positions.get(node.parent) || center;
        let dx = (sx-x)*.12 + (px-x)*.035;
        let dy = (sy-y)*.12 + (py-y)*.035;
        for (const [other,[ox,oy]] of positions) {
          if (other === node.id) continue;
          const distance = Math.hypot(x-ox,y-oy);
          if (distance <= 0 || distance >= spacing) continue;
          const push = (spacing-distance)*.33/distance;
          dx += (x-ox)*push;
          dy += (y-oy)*push;
        }
        positions.set(node.id,[x+dx,y+dy]);
      }
    }
    for (const [id,point] of positions) if (!fixed.has(id)) points.set(id,point);
  }
  return points;
}

function placeCatalog(points, visible) {
  // Lay out the whole catalog first so showing more nodes does not move the existing ones.
  const used = [...points.values()];
  const slots = Array.from({length:17 * 12},(_,i)=>[(i%17+1)/18,(Math.floor(i/17)+1)/13]);
  for (const node of allNodes) {
    if (points.has(node.id)) continue;
    const [cx,cy] = points.get(ancestorPath(node)[1]?.id) || [.5,.48];
    let best;
    let bestScore = -Infinity;
    for (const [px,py] of slots) {
      const distance=(px-cx)**2+(py-cy)**2;
      const separation=Math.min(...used.map(([x,y])=>(x-px)**2+(y-py)**2));
      if (separation === 0) continue;
      const score=Math.min(separation,.008)*7-distance*.28;
      if (score > bestScore) {best = [px,py];bestScore = score;}
    }
    if (best) {points.set(node.id,best);used.push(best);}
  }
  return new Map([...points].filter(([id])=>visible.has(id)));
}

function placeNetworkItem(item, [x, y]) {
  item.style.left = (x * 100) + "%";
  item.style.top = (y * 100) + "%";
}

function networkPoints(focus, nearby, compact, overview) {
  const points = new Map([[focus.id, [.5, .48]]]);
  const radiusY = compact ? .33 : .34;
  nearby.forEach((node, index) => {
    const angle = (-105 + index * 360 / nearby.length) * Math.PI / 180;
    const orbit = nearby.length === 1 ? [.77, .34] :
      [.5 + Math.cos(angle) * .34, .48 + Math.sin(angle) * radiusY];
    points.set(node.id,overview ? areaStyles[node.id]?.[2] || orbit : orbit);
  });
  if (!nearby.length && focus.parent) points.set(focus.parent, [.23, .27]);
  return points;
}

function edgeGeometry(edge, points) {
  const from = points.get(edge.from);
  const to = points.get(edge.to);
  if (!from || !to) return null;
  const midpoint = [(from[0] + to[0]) / 2, (from[1] + to[1]) / 2];
  return {from, to, midpoint};
}

function drawNetwork(canvas, width, height, entries, points, hierarchy, semantics, edgePoints, highlight, isPath, hover, showClusters, camera) {
  const pixelRatio = window.devicePixelRatio || 1;
  const pixelsWide = Math.round(width * pixelRatio);
  const pixelsHigh = Math.round(height * pixelRatio);
  if (canvas.width !== pixelsWide || canvas.height !== pixelsHigh) {
    canvas.width = pixelsWide;
    canvas.height = pixelsHigh;
  }
  const ctx = canvas.getContext("2d");
  // Keep the canvas at the viewport size so glows can extend past the bounds of the panned graph.
  ctx.resetTransform();
  ctx.clearRect(0,0,pixelsWide,pixelsHigh);
  ctx.setTransform(camera.scale * pixelRatio,0,0,camera.scale * pixelRatio,
    camera.x * pixelRatio,camera.y * pixelRatio);
  const px = ([x, y]) => [x * width, y * height];
  if (showClusters) {
    for (const [id,[,color]] of Object.entries(areaStyles)) {
      if (!points.has(id)) continue;
      const [x,y] = px(points.get(id));
      const radius = Math.min(width * .23,height * .3);
      const haze = ctx.createRadialGradient(x,y,0,x,y,radius);
      haze.addColorStop(0,color + "27");
      haze.addColorStop(.42,color + "17");
      haze.addColorStop(1,color + "00");
      ctx.fillStyle = haze;
      ctx.fillRect(x-radius,y-radius,radius*2,radius*2);
    }
  }
  const radii = new Map([...entries].map(([id, pin]) =>
    [id, pin.querySelector(".graph-symbol").offsetWidth / 2]));
  function line(edge, geometry, semantic) {
    if (!geometry) return;
    const [ax, ay] = px(geometry.from);
    const [bx, by] = px(geometry.to);
    const length = Math.hypot(bx - ax, by - ay);
    if (length < 2) return;
    const ux = (bx - ax) / length;
    const uy = (by - ay) / length;
    const startInset = radii.get(edge.from);
    const endInset = radii.get(edge.to) + (semantic ? 2 : 0);
    if (length <= startInset + endInset + 1) return;
    const x1 = ax + ux * startInset;
    const y1 = ay + uy * startInset;
    const x2 = bx - ux * endInset;
    const y2 = by - uy * endInset;
    const selected = edge.id === state.edge || isPath(edge);
    const hot = hover && (edge.from === hover || edge.to === hover);
    const related = !highlight || (highlight.has(edge.from) && highlight.has(edge.to));
    const gradient = ctx.createLinearGradient(x1,y1,x2,y2);
    gradient.addColorStop(0,palette(nodes[edge.from]));
    gradient.addColorStop(1,palette(nodes[edge.to]));
    ctx.lineWidth = selected ? 1.45 : hot ? 1.15 : .75;
    ctx.strokeStyle = selected ? "#dec697" : gradient;
    ctx.globalAlpha = selected ? .95 : hot ? .9 : related ? semantic ? .45 : .56 : .21;
    ctx.setLineDash(semantic ? [3, 3] : []);
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();
    if (semantic && (selected || hot || related)) {
      ctx.setLineDash([]);
      ctx.beginPath();
      ctx.moveTo(x2 - ux * 5 + uy * 2, y2 - uy * 5 - ux * 2);
      ctx.lineTo(x2, y2);
      ctx.lineTo(x2 - ux * 5 - uy * 2, y2 - uy * 5 + ux * 2);
      ctx.stroke();
    }
  }
  for (const edge of hierarchy) line(edge, edgeGeometry(edge, points), false);
  for (const edge of semantics) line(edge, edgePoints.get(edge.id), true);
  ctx.globalAlpha = 1;
}
