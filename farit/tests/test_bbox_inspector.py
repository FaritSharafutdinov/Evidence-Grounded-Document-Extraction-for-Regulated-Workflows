"""Boundary tests for diagnostic geometry; inherited evaluator stays unchanged."""
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/analysis'))
from build_bbox_inspector import box_metrics,compare_pair,build_field
from sdsbench.annotations import FieldAnnotation,ResolvedEvidence,Derivation
from sdsbench.ontology import FieldState


def target(page=1,box=None):
    return {'page':page,'text':'Mixture identification:','bbox':box or [.1,.1,.5,.2],
            'ocr_page':page,'ocr_bbox':[.1,.12,.5,.18]}


def test_coverage_area_ratio_and_iou_are_distinct():
    x=box_metrics([0,0,2,1],[1,0,3,1])
    assert x['coverage']==.5
    assert x['area_ratio']==1
    assert x['iou']==pytest.approx(1/3)


def test_different_pages_have_no_geometric_or_span_comparison():
    x=compare_pair({'page':2,'text':'Mixture identification:','bbox':[.1,.1,.5,.2]},target())
    assert x=={'same_page':False,'native':None,'ocr_reference':None,'span':None}


def test_missing_box_is_not_zero_overlap():
    x=compare_pair({'page':1,'text':'Mixture identification:','bbox':None},target())
    assert x['native'] is None and x['ocr_reference'] is None
    assert x['span']['coverage']==1


def test_zero_area_reference_is_not_scored():
    assert box_metrics([.1,.1,.4,.2],[.2,.1,.2,.2]) is None


def test_layer_reference_can_match_while_native_box_does_not():
    t=target();x=compare_pair({'page':1,'text':t['text'],'bbox':t['ocr_bbox']},t)
    assert x['ocr_reference']['iou']==1
    assert x['ocr_reference']['coverage']==1
    assert x['native']['coverage']<.8


def test_direct_alternatives_stay_one_required_role():
    spans=[ResolvedEvidence(page=p,text='Product: Example',char_start=0,char_end=16,bbox=[.1,.1,.5,.2],occurrences_on_page=1) for p in (1,2)]
    f=FieldAnnotation(state=FieldState.PRESENT,derivation=Derivation.EXPLICIT,value='Example',resolved_evidence=spans)
    result=build_field('dev-example.pdf','product_name',f)
    assert result['n_targets']==2 and result['n_pages']==2
    assert len(result['groups'])==1 and result['groups'][0]['minimum']==1
    assert result['groups'][0]['target_ids']==[0,1]


def test_absent_has_no_fake_target_group():
    f=FieldAnnotation(state=FieldState.NOT_STATED,derivation=Derivation.ABSENT)
    result=build_field('dev-example.pdf','product_name',f)
    assert result['targets']==[] and result['groups']==[]
    assert result['registry_described'] is None
