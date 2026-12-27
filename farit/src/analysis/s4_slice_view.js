/* Browser view plus pure filtering/aggregation exported for offline verification. */
(function () {
  'use strict';
  const KINDS = ['EXPLICIT','ONTOLOGY','COMPOSITION_IMPLIED','ABSENT'];
  const AXES = ['state','value','page','span','bbox','derivation','support'];
  function selectRows(rows, filters) {
    return rows.filter(r => Object.entries(filters).every(([k,v]) => v === '' || String(r[k]) === String(v)));
  }
  function summarize(rows) {
    const groups = new Map();
    for (const r of rows) {
      const key = [r.kind,r.method,r.layer].join('/');
      if (!groups.has(key)) groups.set(key, {kind:r.kind,method:r.method,layer:r.layer,n:0,documents:new Set(),answer_pass:0,answer_localization_pass:0,joint_pass:0,axes:Object.fromEntries(AXES.map(a => [a,{satisfied:0,violated:0,undecidable:0,'n/a':0}]))});
      const g = groups.get(key); g.n++; g.documents.add(r.document);
      for (const k of ['answer_pass','answer_localization_pass','joint_pass']) g[k] += Number(r[k]);
      for (const a of AXES) g.axes[a][r.axes[a]]++;
    }
    return Array.from(groups.values()).map(g => ({...g,n_documents:g.documents.size,documents:undefined})).sort((a,b) => KINDS.indexOf(a.kind)-KINDS.indexOf(b.kind) || a.method.localeCompare(b.method) || a.layer.localeCompare(b.layer));
  }
  function fraction(hits,n) { return n ? `${hits}/${n} (${(100*hits/n).toFixed(1)}%)` : '— (n=0)'; }
  if (typeof document === 'undefined') { module.exports={selectRows,summarize,fraction}; return; }
  const DATA = JSON.parse(document.getElementById('matrix-data').textContent);
  const fields = [
    ['layer','Текстовый слой',[['native','native'],['ocr','OCR']], 'native'],
    ['method','Метод',[...new Set(DATA.rows.map(r=>r.method))].map(v=>[v,v]),''],
    ['kind','Gold kind',KINDS.map(v=>[v,v]),''],
    ['field','Поле',[...new Set(DATA.rows.map(r=>r.field))].map(v=>[v,v]),''],
    ['document','Документ',[...new Set(DATA.rows.map(r=>r.document))].sort().map(v=>[v,v]),''],
    ['gold_state','Gold state',[...new Set(DATA.rows.map(r=>r.gold_state))].map(v=>[v,v]),''],
    ['targets_bucket','Число gold targets',[['0','Нет'],['1','Один'],['2+','Два и более']],''],
    ['pages_bucket','Число gold pages',[['0','Нет'],['1','Одна'],['2+','Две и более']],''],
    ['requirement','Registry requirement',[['no_evidence','Evidence не требуется'],['one_span','Один фрагмент достаточен'],['multiple_spans','Нужно несколько фрагментов'],['registry_unresolved','Предпосылки не описаны registry']],''],
    ['gold_ambiguous','Gold ambiguous',[['true','Флаг установлен'],['false','Флаг не установлен']],'']
  ];
  const filters = {}, controls = {};
  for (const [key,title,options,initial] of fields) {
    const label = document.createElement('label'); label.append(title);
    const select = document.createElement('select'); select.id=`filter-${key}`;
    for (const [value,text] of [['','Все'],...options]) { const option=document.createElement('option');option.value=value;option.textContent=text;select.append(option); }
    select.value=initial;filters[key]=initial;controls[key]=select;
    select.addEventListener('change',()=>{filters[key]=select.value;expanded=false;render();});
    label.append(select);document.getElementById('filters').append(label);
  }
  let expanded=false;
  function cell(row,value,numeric=false) { const td=document.createElement('td');td.textContent=value;if(numeric)td.className='num';row.append(td);return td; }
  function showAxes(g) {
    const body=document.getElementById('axes');body.replaceChildren();
    document.getElementById('axis-title').textContent=`Оси: ${g.kind}, ${g.method}, ${g.layer}, n=${g.n}`;
    for (const a of AXES) {const x=g.axes[a],tr=document.createElement('tr');cell(tr,a);cell(tr,fraction(x.satisfied,g.n-x['n/a']),true);cell(tr,x.violated,true);cell(tr,x.undecidable,true);cell(tr,x['n/a'],true);body.append(tr);}
    document.getElementById('axis-panel').hidden=false;
  }
  function render() {
    const rows=selectRows(DATA.rows,filters), groups=summarize(rows);
    const pairs=new Set(rows.map(r=>r.document+'/'+r.field));const docs=new Set(rows.map(r=>r.document));
    document.getElementById('selection').textContent=`Выбрано ${pairs.size} полей из ${docs.size} документов; ${rows.length} ответов method × layer.`;
    const summary=document.getElementById('summary');summary.replaceChildren();document.getElementById('axis-panel').hidden=true;
    if(!groups.length){const tr=document.createElement('tr');const td=cell(tr,'Нет полей для этого сочетания фильтров. Это не 0% успехов.');td.colSpan=9;summary.append(tr);}
    for (const g of groups) {
      const tr=document.createElement('tr');cell(tr,g.kind);cell(tr,g.method);cell(tr,g.layer);cell(tr,g.n,true);cell(tr,g.n_documents,true);
      for(const key of ['answer_pass','answer_localization_pass','joint_pass'])cell(tr,fraction(g[key],g.n),true);
      const td=cell(tr,''),button=document.createElement('button');button.type='button';button.textContent='Показать оси';button.addEventListener('click',()=>showAxes(g));td.append(button);summary.append(tr);
    }
    const shown=expanded?rows:rows.slice(0,100),instances=document.getElementById('instances');instances.replaceChildren();
    document.getElementById('instance-count').textContent=`Показаны ${shown.length} из ${rows.length} ответов. Раскройте evidence, чтобы увидеть цитаты, метки и служебные замечания.`;
    for(const r of shown){
      const tr=document.createElement('tr');cell(tr,`${r.document} / ${r.field}`);cell(tr,r.kind);cell(tr,`${r.method} / ${r.layer}`);
      cell(tr,`${r.gold_state}: ${r.gold_value??'∅'} → ${r.predicted_state??'нет ответа'}: ${r.predicted_value??'∅'}`);
      cell(tr,r.failed_axes.join(', ')||'Все применимые проверки пройдены');
      const td=cell(tr,''),details=document.createElement('details'),title=document.createElement('summary'),pre=document.createElement('pre');title.textContent='Открыть evidence';
      pre.textContent=`Gold rule: ${r.gold_rule??'—'}\nPrediction: ${r.predicted_derivation||'—'}; rule: ${r.predicted_rule??'—'}\n\nGold targets:\n${r.gold_targets.map(t=>`p${t.page}: ${t.text}`).join('\n\n')||'Нет'}\n\nPrediction p${r.predicted_page??'—'}:\n${r.predicted_evidence||'Нет цитаты'}\n\nSupport: ${r.axes.support}; ${r.support_note||'—'}\n\nGold note: ${r.gold_note||'—'}\nEvaluator note: ${r.note||'—'}\n\nAxes: ${JSON.stringify(r.axes)}`;
      details.append(title,pre);td.append(details);instances.append(tr);
    }
    document.getElementById('show-all').hidden=expanded||rows.length<=100;
  }
  document.getElementById('show-all').addEventListener('click',()=>{expanded=true;render();});
  document.getElementById('reset').addEventListener('click',()=>{for(const [key,,,initial]of fields){filters[key]=initial;controls[key].value=initial;}expanded=false;render();});
  render();
})();
