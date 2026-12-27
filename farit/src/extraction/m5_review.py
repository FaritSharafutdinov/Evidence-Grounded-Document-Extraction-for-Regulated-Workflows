"""Non-destructive M5 decision policy. Gold is never supplied to this module."""
from sdsbench.schema import FieldState


def route(candidate,verdict):
    """Only a positive verdict on a cited claim can pass the automatic gate."""
    if verdict not in ("yes","no","unparsed","error","skipped"):
        raise ValueError(verdict)
    if candidate is None:
        status="missing_claim"
    elif candidate.state is FieldState.NOT_STATED:
        status="absence_unverified"
    elif not candidate.cited_spans or any(not s.text.strip() for s in candidate.cited_spans):
        status="missing_evidence"
    else:
        status={"yes":"supported_by_verifier","no":"unsupported_by_verifier",
                "unparsed":"unparsed","error":"error","skipped":"not_checked"}[verdict]
    return dict(candidate=candidate.model_dump(mode="json") if candidate else None,
                verdict=verdict,evidence_status=status,review_required=status!="supported_by_verifier")


def apply_m5(base,verified,calls):
    """Adapt one existing m5_basic_verifier result before releasing any fields."""
    if base.document!=verified.document:
        raise ValueError("Mismatched documents")
    indexed={}
    for c in calls:
        if c["method"]!="M5" or c["document"]!=base.document or c["label"] in indexed:
            raise ValueError("Unexpected call")
        indexed[c["label"]]=c
    decisions={}
    for name in sorted(set(base.fields)|set(verified.fields)):
        x=base.fields.get(name)
        y=verified.fields[name]
        call=indexed.pop(name,None)
        should_call=bool(x and x.state is not FieldState.NOT_STATED and x.cited_spans)
        if bool(call)!=should_call:
            raise ValueError(f"Missing or unexpected verifier call for {name}")
        if not call:
            if x is not None and x!=y:
                raise ValueError("Uncalled field changed")
            verdict="skipped"
        elif call["error"]:
            verdict="error"
        elif x==y:
            verdict="yes"
        elif y.state is FieldState.NOT_STATED and y.rationale=="M5: unsupported claim":
            verdict="no"
        elif y.state is FieldState.NOT_STATED and y.rationale=="M5: unparsed verdict treated as no":
            verdict="unparsed"
        else:
            raise ValueError(f"Unknown M5 transformation for {name}")
        decisions[name]=route(x,verdict)
    if indexed:
        raise ValueError("Unmatched verifier calls")
    return decisions
