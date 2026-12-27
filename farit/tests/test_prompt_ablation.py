import json
from farit.src.analysis import prompt_ablation as run
from farit.src.analysis import score_ablation as score


def test_examples_isolate_only_intended_fields():
    variants=run.formats()
    assert variants["P0"]==run.m._M1_FORMAT
    original=run.m.extract_json_object(variants["P0"])
    for arm,template in variants.items():
        field_map=run.m.extract_json_object(template)
        assert field_map.keys()==original.keys()
        if arm!="P0":
            changed={k for k in original if field_map[k]!=original[k]}
            assert changed==set(run.IDS)|{score.FORM}
        for name in run.IDS:
            assert field_map[name].keys()==original[name].keys()
        if arm=="P1":
            # P1 is a placeholder template. Instantiate variables before validating.
            for field in run.IDS:
                field_map[field].update(state="PRESENT",derivation="DIRECT",rule=None,value="test")
            field_map[score.FORM]["value"]="SUBSTANCE"
        run.m.llm.LlmOutput.model_validate(field_map)


def test_controlled_input_dev():
    doc=run.docs()[0]
    for layer in score.LAYERS:
        messages=run.requests(doc,layer)
        assert len({v[1]["content"] for v in messages.values()})==1
        assert all(x not in messages["P0"][1]["content"] for x in run.EXAMPLES)
        assert len({v[0]["content"] for v in messages.values()})==3


def test_failed_calls_count_as_failures():
    doc=next(d for d in score.annotations.load_gold(split="dev") if d.document==run.docs()[0])
    cfg=dict(document=doc.document,layer="native",arm="P1",split="dev",model=run.MODEL,revision=run.REV,thinking=False,temperature=0)
    row=dict(config=cfg,text="{",sha256=run.digest("{"),messages=run.requests(doc.document,"native")["P1"],
             input_tokens=100,output_tokens=1,seconds=1)
    call,fields=score.score(doc,"native","P1",row)
    assert not call["strict"] and not call["parsed"]
    assert len(fields)==7 and not any(x["sv"] or x["joint"] for x in fields)


def test_hub_body_fixes_schema_and_generation():
    from farit.src.analysis import ablation_hub as hub
    payloads=[hub.body(x) for x in run.requests(run.docs()[0],"native").values()]
    for req in payloads:
        assert req["response_format"]["json_schema"]["schema"]==run.m.llm.LlmOutput.model_json_schema()
        assert req["chat_template_kwargs"]["enable_thinking"] is False
        assert req["temperature"]==req["seed"]==0 and req["max_tokens"]==3000
        req.pop("messages")
    assert payloads[0]==payloads[1]==payloads[2]
