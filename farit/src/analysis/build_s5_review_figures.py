"""Render dev PDF excerpts and measured boxes for the human S5 review.

Run from repository root. Source PDFs and results are read-only inputs.
These are diagnostic figures, not new annotations or evaluated predictions.
"""
from pathlib import Path
import hashlib
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
import pymupdf

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'farit/results/s5_manual_review_figures'
DATA = ROOT / 'farit/results/bbox_inspector_goldv13.json'
GOLD = '#b42318'
PRED = '#175cd3'


def screenshot(document, page, crop):
    assert document in {'sds_01', 'sds_03', 'sds_07', 'sds_09',
                        'sds_10', 'sds_11', 'sds_12', 'sds_14', 'sds_16', 'sds_20'}
    with pymupdf.open(ROOT / 'documents' / f'{document}.pdf') as pdf:
        source = pdf[page - 1]
        width, height = source.rect.width, source.rect.height
        clip = pymupdf.Rect(crop[0]*width, crop[1]*height,
                            crop[2]*width, crop[3]*height)
        pix = source.get_pixmap(matrix=pymupdf.Matrix(2.5, 2.5), clip=clip, alpha=False)
        pixels = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    return pixels


def panel(ax, document, page, crop, boxes=()):
    pixels = screenshot(document, page, crop)
    with pymupdf.open(ROOT / 'documents' / f'{document}.pdf') as pdf:
        physical_aspect = pdf[page-1].rect.height / pdf[page-1].rect.width
    ax.imshow(pixels, extent=(crop[0], crop[2], crop[3], crop[1]), aspect=physical_aspect)
    for bbox, color, label in boxes:
        x0, y0, x1, y1 = bbox
        ax.add_patch(Rectangle((x0, y0), x1-x0, y1-y0, fill=False,
                              edgecolor=color, linewidth=1.8,
                              linestyle='--' if label == 'P' else '-'))
    ax.set_xlim(crop[0], crop[2]); ax.set_ylim(crop[3], crop[1])
    ax.axis('off')


def main():
    assert pymupdf.VersionBind == '1.28.2'
    OUT.mkdir(parents=True, exist_ok=True)
    d = json.loads(DATA.read_text())
    rows = {r['id']: r for r in d['rows']}
    configs = [(8,'sds_07','chemical_formula'),(13,'sds_12','molecular_weight'),
               (14,'sds_14','substance_or_mixture'),(15,'sds_16','chemical_formula'),
               (20,'sds_03','product_name'),(22,'sds_07','flash_point'),
               (23,'sds_14','product_cas_number')]
    fig, axes = plt.subplots(7, 1, figsize=(12, 11), dpi=150)
    fig.patch.set_facecolor('white')
    fig.suptitle('Один текст, разные границы рамки · M4 / OCR', fontsize=17, x=.04, ha='left')
    fig.text(.04,.94,'G — gold: красная сплошная     P — prediction: синяя пунктирная',fontsize=11)
    for ax,(case,doc,field) in zip(axes,configs):
        row=rows[f'M4|ocr|{doc}.pdf|{field}']
        pair=max((p for p in row['pairs'] if p['same_page']),key=lambda p:p['native']['iou'])
        g=d['fields'][row['field_id']]['targets'][pair['target_id']]
        p=row['citations'][pair['citation_id']]
        b=g['bbox']; box=p['bbox']
        crop_width=max(.70,b[2]-b[0]+.05)
        left=max(0,min(1-crop_width,(b[0]+b[2]-crop_width)/2))
        crop=(left,max(0,b[1]-.012),left+crop_width,min(1,b[3]+.012))
        panel(ax,doc,g['page'],crop,[(b,GOLD,'G'),(box,PRED,'P')])
        field_label={'chemical_formula':'формула','molecular_weight':'молекулярная масса',
                     'substance_or_mixture':'вещество / смесь','product_name':'название продукта',
                     'flash_point':'температура вспышки','product_cas_number':'CAS продукта'}[field]
        ax.set_title(f'№{case} · {doc} / {field_label} · стр. {g["page"]} · coverage {pair["native"]["coverage"]:.1%}',
                     loc='left',fontsize=10,pad=7)
    fig.subplots_adjust(left=.04,right=.97,top=.89,bottom=.025,hspace=.95)
    fig.savefig(OUT/'seven-boxes.png',facecolor='white');plt.close(fig)

    # Normalized source-page crops preserve actual words and table structure.
    details=[
      ('case-9-reagents','sds_09',3,(.15,.155,.87,.60),'№9 · sds_09 · стр. 3 · состав отдельных реагентов'),
      ('case-10-article','sds_10',1,(.10,.48,.91,.70),'№10 · sds_10 · стр. 1 · ARTICLE относится к CIP Composites'),
      ('case-12-short-evidence','sds_11',2,(.10,.33,.92,.61),'№12 · sds_11 · стр. 2 · G1 и короткая цитата P1'),
      ('case-18-origin','sds_20',3,(.05,.675,.94,.825),'№18 · sds_20 · стр. 3 · текущий gold: происхождение и состав'),
      ('case-18-table','sds_20',4,(.045,.095,.92,.245),'№18 · sds_20 · стр. 4 · including: компонент входит в 100%'),
      ('case-18-spill','sds_20',5,(.04,.49,.93,.665),'№18 · sds_20 · стр. 5 · инструкция по устранению утечки'),
      ('case-19-two-paths','sds_01',1,(.055,.565,.94,.705),'№19 · sds_01 · стр. 1 · gold и альтернативное основание M4'),
    ]
    manifest=[]
    for name,doc,page,crop,title in details:
        with pymupdf.open(ROOT/'documents'/f'{doc}.pdf') as pdf:
            ratio=(crop[3]-crop[1])*pdf[page-1].rect.height/((crop[2]-crop[0])*pdf[page-1].rect.width)
        height=max(3,12*ratio)
        fig,ax=plt.subplots(figsize=(12,height),dpi=150)
        boxes=[]
        if name in {'case-12-short-evidence','case-19-two-paths'}:
            field='molecular_weight' if doc=='sds_11' else 'product_cas_number'
            row=rows[f'M4|native|{doc}.pdf|{field}']
            g=d['fields'][row['field_id']]['targets'][0]
            boxes=[(g['bbox'],GOLD,'G'),(row['citations'][0]['bbox'],PRED,'P')]
        panel(ax,doc,page,crop,boxes)
        ax.set_title(title,loc='left',fontsize=13,pad=12)
        fig.subplots_adjust(left=.02,right=.98,bottom=.02,top=.82 if height<4 else .90)
        fig.savefig(OUT/f'{name}.png',facecolor='white');plt.close(fig)
        path=ROOT/'documents'/f'{doc}.pdf'
        manifest.append({'image':name+'.png','document':str(path.relative_to(ROOT)),
                         'page':page,'crop_normalized':crop,'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    (OUT/'manifest.json').write_text(json.dumps({'pymupdf':pymupdf.VersionBind,
        'data_sha256':hashlib.sha256(DATA.read_bytes()).hexdigest(),
        'overview_cases':[c[0] for c in configs], 'excerpts':manifest},ensure_ascii=False,indent=2)+'\n')
    print('Rendered 8 diagnostic figures; dev only; PDFs/gold/predictions unchanged.')


if __name__ == '__main__':
    main()
