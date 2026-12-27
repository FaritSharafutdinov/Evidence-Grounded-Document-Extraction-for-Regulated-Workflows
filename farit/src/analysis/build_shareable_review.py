"""Package two self-contained reports and an offline English development viewer.

No evaluation or inference; source documents, annotations and saved outputs are inputs.
"""
from pathlib import Path
import base64
import hashlib
import html
import json
import os
import re
import shutil
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'farit/results/share_20261030'
os.environ.setdefault('MPLCONFIGDIR', str(ROOT / 'farit/data/share_matplotlib_cache'))
sys.path.insert(0, str(Path(__file__).parent))
import build_s5_review_figures as render
import markdown
import matplotlib.pyplot as plt
import pymupdf

CSS = """
*{box-sizing:border-box}body{margin:0;background:#f2f4f7;color:#17212e;font:17px/1.65 system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:1080px;margin:32px auto;padding:42px 52px;background:white;border-radius:12px}
h1{font-size:32px;line-height:1.2;max-width:850px}h2{margin-top:44px;padding-top:18px;border-top:1px solid #d9e0e8;font-size:24px;line-height:1.3}h3{margin-top:34px;font-size:20px;line-height:1.4}
p,li{max-width:960px}a{color:#175cd3}table{border-collapse:collapse;width:100%;font-size:14px;line-height:1.5;margin:24px 0;display:block;overflow-x:auto}
th,td{padding:12px 14px;text-align:left;border-bottom:1px solid #d9e0e8;vertical-align:top}th{background:#f2f4f7}img{max-width:100%;height:auto;display:block;margin:22px auto;border:1px solid #e4e7ec}
code{font-size:.86em;overflow-wrap:anywhere}blockquote{border-left:4px solid #175cd3;margin:24px 0;padding:4px 20px;background:#f8fafc}
.overview,.scope-map{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:28px 0}.overview>div,.scope-map>div{background:#edf3fc;padding:20px;border-radius:8px}.overview strong,.scope-map strong{display:block;font-size:18px}.overview span,.scope-map span{display:block;margin-top:8px;font-size:14px}
@media(max-width:700px){main{margin:0;padding:24px 18px;border-radius:0}h1{font-size:27px}.overview,.scope-map{grid-template-columns:1fr}}
@media print{body{background:white;font-size:10pt}main{margin:0;padding:0;max-width:none}h1{font-size:22pt}h2{font-size:16pt}h3{font-size:13pt}table{font-size:8pt;display:table}img{max-height:210mm;object-fit:contain;break-inside:avoid}h2,h3{break-after:avoid}a{color:inherit}.overview,.scope-map{break-inside:avoid}}
"""


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_figures(data):
    assets=OUT/'assets';assets.mkdir(exist_ok=True)
    rows={r['id']:r for r in data['rows']}
    configs=[(8,'sds_07','chemical_formula'),(13,'sds_12','molecular_weight'),
             (14,'sds_14','substance_or_mixture'),(15,'sds_16','chemical_formula'),
             (20,'sds_03','product_name'),(22,'sds_07','flash_point'),(23,'sds_14','product_cas_number')]
    fig,axes=plt.subplots(7,1,figsize=(12,11),dpi=150)
    fig.suptitle('Same text, different box boundaries | M4 / OCR',fontsize=17,x=.04,ha='left')
    fig.text(.04,.94,'G: native gold (red, solid)     P: prediction (blue, dashed)',fontsize=11)
    for ax,(case,doc,field) in zip(axes,configs):
        r=rows[f'M4|ocr|{doc}.pdf|{field}']
        pair=max((p for p in r['pairs'] if p['same_page']),key=lambda p:p['native']['iou'])
        g=data['fields'][r['field_id']]['targets'][pair['target_id']]
        p=r['citations'][pair['citation_id']];b=g['bbox'];width=max(.7,b[2]-b[0]+.05)
        left=max(0,min(1-width,(b[0]+b[2]-width)/2))
        crop=(left,max(0,b[1]-.012),left+width,min(1,b[3]+.012))
        render.panel(ax,doc,g['page'],crop,[(b,render.GOLD,'G'),(p['bbox'],render.PRED,'P')])
        ax.set_title(f'Case {case} | {doc} / {field} | PDF p{g["page"]} | coverage {pair["native"]["coverage"]:.1%}',loc='left',fontsize=9,pad=7)
    fig.subplots_adjust(left=.04,right=.97,top=.89,bottom=.025,hspace=.95)
    fig.savefig(assets/'seven-boxes.png',facecolor='white');plt.close(fig)
    manifest=json.loads((ROOT/'farit/results/s5_manual_review_figures/manifest.json').read_text())
    for e in manifest['excerpts']:
        doc=Path(e['document']).stem;crop=e['crop_normalized'];page=e['page']
        with pymupdf.open(ROOT/e['document']) as pdf:
            ratio=(crop[3]-crop[1])*pdf[page-1].rect.height/((crop[2]-crop[0])*pdf[page-1].rect.width)
        fig,ax=plt.subplots(figsize=(12,max(2,12*ratio)),dpi=150)
        boxes=[]
        if e['image'] in ['case-12-short-evidence.png','case-19-two-paths.png']:
            field='molecular_weight' if doc=='sds_11' else 'product_cas_number'
            r=rows[f'M4|native|{doc}.pdf|{field}'];g=data['fields'][r['field_id']]['targets'][0]
            boxes=[(g['bbox'],render.GOLD,'G'),(r['citations'][0]['bbox'],render.PRED,'P')]
        render.panel(ax,doc,page,crop,boxes)
        fig.subplots_adjust(left=.015,right=.985,top=.985,bottom=.015)
        fig.savefig(assets/e['image'],facecolor='white');plt.close(fig)
    shutil.copy2(ROOT/'farit/results/ontology_review_20261029/sds18-cover.png',assets/'sds18-cover.png')
    shutil.copy2(ROOT/'farit/results/ontology_review_20261029/sds19-use-and-composition.png',assets/'sds19-use.png')
    with pymupdf.open(ROOT/'documents/sds_19.pdf') as pdf:
        p=pdf[0];hits=p.search_for('Section 3 - Composition')+p.search_for('3.1 Substances')+p.search_for('Standard 29 CFR 1910.1200 criteria.')
        assert len(hits)>=3
        clip=pymupdf.Rect(p.rect.width*.06,min(r.y0 for r in hits)-5,p.rect.width*.94,max(r.y1 for r in hits)+5)
        p.get_pixmap(matrix=pymupdf.Matrix(2,2),clip=clip).save(assets/'sds19-section3.png')


def report_html(source):
    body=markdown.markdown(source.read_text(),extensions=['tables','fenced_code'])
    def embedded(match):
        path=OUT/match.group(1)
        assert path.is_file() and path.resolve().is_relative_to(OUT.resolve())
        return 'src="data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode()+'"'
    body=re.sub(r'src="(assets/[^\"]+)"',embedded,body)
    title=source.read_text().splitlines()[0].lstrip('# ')
    return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+html.escape(title)+'</title><style>'+CSS+'</style><main>'+body+'</main></html>'


def english_inspector(data):
    source=ROOT/'farit/src/analysis/bbox_inspector'
    translations=json.loads((ROOT/'farit/src/analysis/bbox_inspector_english.json').read_text())
    def translate(text):
        for ru,en in sorted(translations.items(),key=lambda p:len(p[0]),reverse=True):text=text.replace(ru,en)
        leftovers=re.findall(r'[А-Яа-яЁё][А-Яа-яЁё ]*',text)
        if leftovers:raise ValueError('Untranslated UI: '+repr(sorted(set(leftovers))))
        return text
    template=translate((source/'index.html').read_text()).replace('lang="ru"','lang="en"')
    template=template.replace('__STYLES__',(source/'style.css').read_text())
    template=template.replace('__CORE__',translate((source/'core.js').read_text()))
    template=template.replace('__APP__',translate((source/'app.js').read_text()))
    portable=json.loads(json.dumps(data))
    directory=OUT/'bbox-inspector';directory.mkdir(exist_ok=True)
    for doc in portable['documents'].values():
        for page in doc['pages']:
            source_file=ROOT/page['repository_path']
            page['image']='pages/'+source_file.parent.name+'/'+source_file.name
            destination=directory/page['image'];destination.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(source_file,destination)
    (directory/'bbox_inspector_goldv13.json').write_text(json.dumps(portable,ensure_ascii=False,indent=2)+'\n')
    template=template.replace('__DATA__',json.dumps(portable,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c'))
    (directory/'index.html').write_text(template)
    return directory


def zip_tree(target,paths):
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for path in sorted(paths):
            relative=path.relative_to(OUT).as_posix()
            info=zipfile.ZipInfo('research-review/'+relative,date_time=(2026,10,30,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16
            z.writestr(info,path.read_bytes())


def main():
    assert pymupdf.VersionBind=='1.28.2'
    data=json.loads((ROOT/'farit/results/bbox_inspector_goldv13.json').read_text())
    assert data['configuration']['split']=='dev'
    assert set(data['documents'])=={f'sds_{i:02}.pdf' for i in range(1,21)}
    make_figures(data)
    for source in sorted(OUT.glob('0[12]_*.md')):source.with_suffix('.html').write_text(report_html(source))
    inspector=english_inspector(data)
    guide='''# BBox Inspector — offline review

1. Extract the complete ZIP before opening any files. Keep index.html next to the pages folder.
2. Open bbox-inspector/index.html in a desktop browser. The viewer has no external resources, model calls or backend requirement.
3. The default preset is M4 / OCR / bbox only. This covers the development set, not just the seven S5 cases. Select a document and field under More filters, or open a case link below.
4. Red G is native gold; blue P is prediction; dashed green O is the OCR-mapped reference. G1/G2 can be alternatives: read the role group and required minimum below the quotes.
5. Use Same instance / native to compare layers. Choose All outputs to inspect failures beyond bbox-only.
6. Reviews are local to your browser/address. They are not synchronized with the author. Export reviews as JSON to share comments; import rejects a different dataset and preserves existing reviews on conflicts.

The HTML embeds the saved dataset; the pages folder supplies the images. Sending index.html alone will omit the source pages. If a browser or document preview restricts local image access, try opening the extracted file directly in a desktop browser. For an HTTP fallback, run `python3 -m http.server 8000 --bind 127.0.0.1` from this extracted research-review directory and visit http://127.0.0.1:8000/bbox-inspector/index.html. Stop the server with Ctrl+C.

The two report HTML files are different: their images are embedded, so each report can be sent as one file. The Markdown sources need their assets folder.

## Suggested cases

'''
    from urllib.parse import quote
    for doc,field in [('sds_07','chemical_formula'),('sds_09','substance_or_mixture'),('sds_10','product_cas_number'),('sds_11','molecular_weight'),('sds_20','substance_or_mixture'),('sds_01','product_cas_number'),('sds_18','substance_or_mixture'),('sds_19','substance_or_mixture')]:
        key=f'M4|ocr|{doc}.pdf|{field}'
        guide+=f'- [{doc} / {field}](bbox-inspector/index.html#case={quote(key,safe="")})\n'
    guide+='\n## Reading limits\n\nThe inspector shows original gold v1.3 and strict scores. Annotation proposals in the reports have not been applied. Pair coverage/IoU do not replace the full instance assessment. OCR references share the text layer and are not independent manual gold. This selected development evidence does not establish population error rates.\n'
    (OUT/'README.md').write_text(guide)
    landing='<h1>Extraction review · 30 October 2026</h1><p><a href="01_evidence_localization_review.html">1. Evidence localization and unresolved extraction cases</a></p><p><a href="02_product_scope_and_annotation.html">2. Product scope and annotation policy</a></p>'
    (OUT/'START_HERE.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Extraction review</title><style>'+CSS+'</style><main>'+landing+markdown.markdown(guide,extensions=['fenced_code'])+'</main></html>')
    (inspector/'README.txt').write_text('Extract the whole archive. Open index.html in a desktop browser. Keep pages/ next to it. Reviews stay in your own browser; export JSON to share them. No Python or model runtime is needed for direct browser viewing.\n\nStart with M4 / OCR / bbox only; choose More filters for a document and field. Red G = native gold; blue P = prediction; dashed green O = mapped OCR reference. Same instance / native compares layers. Read the evidence role group to distinguish alternatives from required premises.\n\nIf the browser restricts local images, an optional fallback from this bbox-inspector folder is: python3 -m http.server 8000 --bind 127.0.0.1 . Then open http://127.0.0.1:8000/index.html and stop with Ctrl+C.\n\nThis viewer preserves original gold v1.3 and strict scores. Pair metrics are diagnostic, not replacement instance scores. OCR references share the text layer and are not independent manual gold. No author review comments are preloaded.\n')
    payload=[p for p in OUT.rglob('*') if p.is_file() and p.suffix!='.zip' and p.name!='CHECKSUMS.json']
    (OUT/'CHECKSUMS.json').write_text(json.dumps({p.relative_to(OUT).as_posix():sha(p) for p in sorted(payload)},indent=2)+'\n')
    zip_tree(OUT/'research_review_20261030.zip',payload+[OUT/'CHECKSUMS.json'])
    zip_tree(OUT/'bbox_inspector_20261030.zip',[p for p in inspector.rglob('*') if p.is_file()])
    print(json.dumps({'reports':2,'inspector_pages':sum(len(d['pages']) for d in data['documents'].values()),'dataset_id':data['configuration']['dataset_id'],'archives':{p.name:p.stat().st_size for p in OUT.glob('*.zip')}},indent=2))


if __name__=='__main__':main()
