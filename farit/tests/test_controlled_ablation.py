from farit.src.analysis import controlled_ablation as c
from farit.src.analysis.score_controlled import rotation


def test_intervention_plan():
    names=c.old.docs()
    jobs=list(c.plan(names))
    assert len(set(jobs))==len(jobs)==236
    assert {n for n,l,a in jobs}==set(names)
    assert sum(a in ("CASB","CASC") for n,l,a in jobs)==80
    assert sum(a=="REPEAT" for n,l,a in jobs)==4


def test_rotations_change_one_literal():
    f=c.formats()
    for field,(a,b,d) in c.MARKERS.items():
        for arm,value in zip("BC",(b,d)):
            assert f[c.PREFIX[field]+arm].replace(value,a)==f["P2"]
    assert f["P4"].replace('"SUBSTANCE"','"MIXTURE"')==f["P0"]
    assert f["P5"].replace('"NOT_STATED"','"NOT_APPLICABLE"')==f["P0"]


def test_echo_location():
    field=c.old.IDS[0]
    rows=[dict(messages=[{"content":value},{"content":"dev input"}],
               text=text) for value,text in zip(c.MARKERS[field],[
                   '{"product_cas_number":{"value":"00000-00-0"}}',
                   '{"supplier_name":{"value":"73918-26-4"}}',
                   '{"product_cas_number":{"value":"58264-37-9"']) ]
    out=rotation(field,rows)
    assert all(r["anywhere"] for r in out)
    assert [r["own"] for r in out]==[True,False,False]
    assert out[1]["other_fields"]==["supplier_name"]
    assert not out[2]["complete"]
