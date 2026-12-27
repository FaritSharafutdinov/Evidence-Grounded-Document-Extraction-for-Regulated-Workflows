"""Source illustrations for the controlled bbox experiment."""
import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parents[3]/"farit/data/matplotlib-cache"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image

ROOT=Path(__file__).resolve().parents[3]
DATA=ROOT/"farit/results/bbox_negative_controls_20261105.json"
OUT=ROOT/"farit/results/bbox_controls_figures_20261105"


def panel(ax,document,page,native,ocr,prediction,title):
    image=Image.open(ROOT/f"farit/data/bbox_inspector_goldv13/pages/{Path(document).stem}/page-{page:03}.jpg")
    width,height=image.size
    ax.imshow(image,extent=(0,1,1,0))
    for box,color,label in [(native,"#dc4a35","Native gold"),(ocr,"#16834f","OCR gold"),(prediction,"#2468cc","Citation box")]:
        ax.add_patch(Rectangle((box[0],box[1]),box[2]-box[0],box[3]-box[1],
                               fill=False,edgecolor=color,linewidth=1.8,label=label))
    ax.set_xlim(max(0,ocr[0]-.025),min(1,ocr[2]+.025))
    ax.set_ylim(min(1,ocr[3]+.025),max(0,ocr[1]-.025))
    ax.set_aspect(height/width)
    ax.set_title(title,fontsize=10,loc="left",pad=12)
    ax.set_xticks([]);ax.set_yticks([])
    for spine in ax.spines.values():spine.set_visible(False)


def main():
    data=json.loads(DATA.read_text());OUT.mkdir(exist_ok=True)
    region_id=next(k for k,r in data["regions"].items() if r["document"]=="sds_07.pdf" and r["page"]==4 and "Flash point" in r["text"])
    region=data["regions"][region_id]
    fig,axes=plt.subplots(1,3,figsize=(15,2.8))
    for ax,kind,title in zip(axes,["reference","clip_left_token","clip_right_token"],[
        "Complete quoted fragment",
        "Left-edge word excluded",
        "Right-edge word excluded",
    ]):
        case=next(c for c in data["geometry_controls"] if c["region_id"]==region_id and c["kind"]==kind)
        panel(ax,region["document"],region["page"],region["native_box"],region["projection"]["anchor"]["bbox"],case["box"],
              title+f'\nOCR coverage {case["metrics"]["ocr"]["coverage"]:.1%}, token guard '+("pass" if case["criteria"]["ocr_token_guard"] else "fail"))
    handles,labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,loc="lower center",ncol=3,frameon=False)
    fig.suptitle("sds_07 / flash_point / page 4 — controlled clipping on the same source region",fontsize=13)
    fig.tight_layout(rect=(0,.1,1,.89))
    fig.savefig(OUT/"flash-point-controls.png",dpi=160)
    plt.close(fig)

    row=next(r for r in data["rows"] if r["document"]=="sds_12.pdf" and r["field"]=="supplier_name")
    target=row["groups"][0]["targets"][0]
    inspector=json.loads((ROOT/"farit/results/bbox_inspector_goldv13.json").read_text())
    citation=next(r for r in inspector["rows"] if r["id"]=="M4|ocr|sds_12.pdf|supplier_name")["citations"][0]
    fig,ax=plt.subplots(figsize=(9,3.5))
    panel(ax,row["document"],1,target["native_box"],target["projection"]["anchor"]["bbox"],citation["bbox"],
          "sds_12 / supplier_name / page 1\nM4 quotes the supplier heading and name, omitting the section number 1.3")
    handles,labels=ax.get_legend_handles_labels()
    fig.legend(handles,labels,loc="lower center",ncol=3,frameon=False)
    fig.tight_layout(rect=(0,.12,1,1))
    fig.savefig(OUT/"supplier-section-number.png",dpi=160)
    plt.close(fig)


if __name__=="__main__":
    main()
