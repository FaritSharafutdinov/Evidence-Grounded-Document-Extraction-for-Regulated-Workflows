/* Pure, testable selection/review logic. No browser or network side effects. */
(function(root){
'use strict';
const VERDICTS=['pending','ok','issue','uncertain'];
const TAGS=['geometry_only','clipped_text','wrong_region','wrong_page','missing_box','citation_text','incomplete_premises','gold_scope','other'];
function filterRows(rows,fields,filters,reviews={}){
 return rows.filter(r=>{
  const f=fields[r.field_id];
  for(const key of ['method','layer','document','field','kind','gold_state'])if(filters[key]&&String(r[key])!==String(filters[key]))return false;
  if(filters.targets&&((f.n_targets<2?String(f.n_targets):'2+')!==filters.targets))return false;
  if(filters.ambiguous&&String(f.ambiguous)!==filters.ambiguous)return false;
  if(filters.registry&&String(f.registry_described)!==filters.registry)return false;
  if(filters.review&&(reviews[r.id]?.verdict||'pending')!==filters.review)return false;
  if(filters.tag&&!(reviews[r.id]?.tags||[]).includes(filters.tag))return false;
  switch(filters.mode||'all'){
   case 'bbox_failed':return r.bbox_failed;
   case 'bbox_only':return r.bbox_only;
   case 'geometry_candidate':return r.geometry_candidate;
   case 'missing_box':return r.bbox_applicable&&r.has_citations&&(!r.has_box||r.partial_missing_boxes);
   case 'no_citation':return r.bbox_applicable&&!r.has_citations;
   case 'page_failed':return !['satisfied','n/a'].includes(r.axes.page);
   case 'failed_joint':return !r.joint;
   case 'passed':return r.joint;
   default:return true;
  }
 });
}
function summary(rows,fields,reviews={}){
 const geometries=new Set();
 for(const r of rows){
  const p=r.citations.filter(c=>c.bbox).map(c=>[c.page,c.bbox]).sort((a,b)=>JSON.stringify(a).localeCompare(JSON.stringify(b)));
  const g=fields[r.field_id].targets.map(t=>[t.page,t.bbox]).sort((a,b)=>JSON.stringify(a).localeCompare(JSON.stringify(b)));
  if(p.length&&g.length)geometries.add(JSON.stringify([r.document,p,g]));
 }
 return {answers:rows.length,fields:new Set(rows.map(r=>r.field_id)).size,documents:new Set(rows.map(r=>r.document)).size,geometrySets:geometries.size,
  reviewed:rows.filter(r=>(reviews[r.id]?.verdict||'pending')!=='pending').length,
  verdicts:Object.fromEntries(VERDICTS.map(v=>[v,rows.filter(r=>(reviews[r.id]?.verdict||'pending')===v).length]))};
}
function choosePair(row,field){
 const ranked=row.pairs.filter(p=>p.same_page).sort((a,b)=>(b.native?.iou??-1)-(a.native?.iou??-1)||(b.span?.iou??-1)-(a.span?.iou??-1));
 const p=ranked[0];const citation=p?row.citations[p.citation_id]:row.citations[0];const target=p?field.targets[p.target_id]:field.targets[0];
 return {citationId:citation?.id??null,targetId:target?.id??null,page:citation?.page??target?.page??1};
}
function focusBox(row,field,page,citationId,targetId){
 const c=row.citations.find(c=>c.id===citationId),t=field.targets.find(t=>t.id===targetId);
 let boxes=[];
 if(c?.page===page&&c.bbox)boxes.push(c.bbox);
 if(t?.page===page&&t.bbox)boxes.push(t.bbox);
 if(!boxes.length)boxes=[...row.citations.filter(c=>c.page===page&&c.bbox).map(c=>c.bbox),...field.targets.filter(t=>t.page===page&&t.bbox).map(t=>t.bbox)];
 if(!boxes.length)return [0,0,1,1];
 const x0=Math.min(...boxes.map(b=>b[0])),y0=Math.min(...boxes.map(b=>b[1])),x1=Math.max(...boxes.map(b=>b[2])),y1=Math.max(...boxes.map(b=>b[3]));
 const width=Math.min(1,Math.max(.55,x1-x0+.05)),height=Math.min(1,Math.max(.09,y1-y0+.045));
 const left=Math.max(0,Math.min(1-width,(x0+x1-width)/2)),top=Math.max(0,Math.min(1-height,(y0+y1-height)/2));
 return [left,top,left+width,top+height];
}
function normalizeReview(value){
 if(!value||typeof value!=='object'||!VERDICTS.includes(value.verdict))throw Error('Неизвестный статус проверки.');
 if(!Array.isArray(value.tags)||value.tags.some(t=>!TAGS.includes(t)))throw Error('Неизвестная метка наблюдения.');
 if(typeof value.note!=='string'||value.note.length>10000)throw Error('Комментарий должен быть строкой до 10 000 символов.');
 return {verdict:value.verdict,tags:[...new Set(value.tags)].sort(),note:value.note,updatedAt:typeof value.updatedAt==='string'?value.updatedAt.slice(0,60):''};
}
function exportReviews(datasetId,reviews){
 return {format:'sds-bbox-reviews-v1',dataset_id:datasetId,exported_at:new Date().toISOString(),reviews:Object.fromEntries(Object.entries(reviews).map(([id,r])=>[id,normalizeReview(r)]))};
}
function importReviews(payload,datasetId,validIds,current){
 if(payload?.format!=='sds-bbox-reviews-v1')throw Error('Это не файл отметок bbox inspector.');
 if(payload.dataset_id!==datasetId)throw Error('Отметки относятся к другому снимку данных. Импорт отменён.');
 if(!payload.reviews||typeof payload.reviews!=='object'||Array.isArray(payload.reviews))throw Error('Неверный формат списка отметок.');
 const clean=Object.entries(payload.reviews).map(([id,r])=>{if(!validIds.has(id))throw Error('В файле есть неизвестный case ID. Импорт отменён.');return [id,normalizeReview(r)];});
 const merged={...current};let added=0,unchanged=0,conflicts=0;
 const content=r=>JSON.stringify([r.verdict,[...r.tags].sort(),r.note]);
 for(const [id,r]of clean){if(!merged[id]){merged[id]=r;added++;}else if(content(merged[id])===content(r)){unchanged++;}else{conflicts++;}}
 return {reviews:merged,added,unchanged,conflicts};
}
const api={VERDICTS,TAGS,filterRows,summary,choosePair,focusBox,normalizeReview,exportReviews,importReviews};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.BBoxCore=api;
})(typeof globalThis!=='undefined'?globalThis:this);
