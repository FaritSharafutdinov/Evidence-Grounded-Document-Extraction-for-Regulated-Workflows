from types import SimpleNamespace
import pytest
from sdsbench.schema import EvidenceSpan,FieldPrediction
from farit.src.extraction.m5_review import apply_m5,route

@pytest.mark.parametrize("verdict",["no","yes","unparsed","error","skipped"])
def test_claim_preserved(verdict):
    claim=FieldPrediction(state="PRESENT",value="Test",evidence=EvidenceSpan(page=1,text="Test"))
    r=route(claim,verdict)
    assert r["review_required"]==(verdict!="yes")
    assert FieldPrediction.model_validate(r["candidate"])==claim


def test_abstain_without_support():
    for x in (None,FieldPrediction(state="NOT_STATED"),FieldPrediction(state="PRESENT",value="X")):
        assert route(x,"yes")["review_required"]


def test_replay_guard():
    x=FieldPrediction(state="PRESENT",value="X",evidence=EvidenceSpan(page=1,text="X"))
    a=SimpleNamespace(document="test",fields={"product_name":x})
    b=SimpleNamespace(document="test",fields={"product_name":FieldPrediction(state="NOT_STATED",rationale="M5: unsupported claim")})
    call=dict(method="M5",document="test",label="product_name",error=None)
    assert apply_m5(a,b,[call])["product_name"]["candidate"]["value"]=="X"
    for calls in ([],[call,call]):
        with pytest.raises(ValueError):
            apply_m5(a,b,calls)


def test_blank_quote_kept_for_review():
    empty=EvidenceSpan(page=1,text="   ")
    direct=FieldPrediction(state="PRESENT",value="Z",evidence=empty)
    derived=FieldPrediction(state="NOT_APPLICABLE",derivation="DERIVED",
                            rule="identifier_undefined_for_form",premises=[EvidenceSpan(page=1,text="mixture"),empty])
    for candidate in (direct,derived):
        assert route(candidate,"yes")["review_required"]
        assert route(candidate,"yes")["evidence_status"]=="missing_evidence"
