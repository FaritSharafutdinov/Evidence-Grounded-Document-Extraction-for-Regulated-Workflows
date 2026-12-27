from farit.src.analysis.document_edits import CASES,LAYERS,original,variants,plan
from farit.src.analysis.score_edits import number
from farit.src.analysis.crossed_cas import jobs


def test_independent_edits():
    assert len(list(plan()))==70
    assert len(list(jobs()))==15
    for name,(m,v,c,x,_,_) in CASES.items():
        for layer in LAYERS:
            user=original(name,layer,"P0")["messages"][1]["content"]
            e=variants(name,layer,user)
            assert e["both"].replace(v,m)==e["position"]
            assert e["value"].replace(v,m)==user
            assert sorted(user.splitlines())==sorted(e["position"].splitlines())
            assert m not in e["removed"] and v not in e["removed"]
            assert m in e["unrelated"] and sum(a!=b for a,b in zip(user,e["unrelated"]))==1
            if "cas" in e:
                assert e["cas"].replace(x,c)==user


def test_mass_readout():
    assert number("60.08 g/mol")=="60.08"
    assert number("39.95 g/mole")=="39.95"
    assert number("1020")!="102"
    assert number("102 or 137") is None


def test_table_transpose():
    from farit.src.analysis.layout_probe import jobs as table_jobs
    batch=list(table_jobs())
    assert len(batch)==24
    for _,_,_,_,row,msg,_ in batch:
        assert row["messages"][0]==msg[0]
        before=row["messages"][1]["content"].split("=== PAGE ")
        after=msg[1]["content"].split("=== PAGE ")
        assert len(before)==len(after)
        assert sum(a!=b for a,b in zip(before,after))==1
        assert all(sorted(a.split())==sorted(b.split()) for a,b in zip(before,after))
