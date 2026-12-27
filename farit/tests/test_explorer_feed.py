"""Offline regression tests for automatic indexing."""
import json
from pathlib import Path
import sys
import tempfile

import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src/research_explorer"))
import feed


@pytest.fixture
def workspace(monkeypatch):
    with tempfile.TemporaryDirectory(dir=feed.BASE/"data") as tmp:
        base=Path(tmp)
        monkeypatch.setattr(feed,"BASE",base)
        monkeypatch.setattr(feed,"INDEX",base/"updates.json")
        feed.atomic(feed.INDEX,dict(seen={},cards={}))
        (base/"steering").mkdir()
        path=base/"steering/2026-12-17-note.md"
        path.write_text("private name 12345 majority counterfactual")
        yield path


def test_index(workspace,monkeypatch):
    calls=[]
    def mock(config,title,prompt):
        calls.append(prompt)
        assert "private" not in prompt and "12345" not in prompt
        assert set(json.loads(prompt.splitlines()[-1])["topics"])=={"prior","patterns"}
        return dict(title="Ответ",question="Какая проверка?",review="Сверить",topics=["prior","patterns"]),dict(session="ses_mock",prompt=prompt,model=config["model"])
    monkeypatch.setattr(feed,"invoke",mock)
    assert feed.refresh(remote=True)==1
    assert feed.refresh(remote=True)==0
    workspace.write_text(workspace.read_text()+" изменено")
    assert feed.attach({}, {}, {}, [], {}, None)[1]
    assert feed.refresh(remote=True)==1
    assert len(calls)==1
    workspace.unlink()
    assert feed.refresh(remote=True)==0
    assert json.loads(feed.INDEX.read_text())==dict(cards={},seen={})


def test_invalid(workspace,monkeypatch):
    monkeypatch.setattr(feed,"invoke",lambda *a:({"title":"ошибка"},{}))
    with pytest.raises(ValueError):
        feed.refresh(remote=True)
    assert json.loads(feed.INDEX.read_text())["cards"]=={}
    assert feed.refresh()==1


def test_race(workspace,monkeypatch):
    def edit(*args):
        workspace.write_text("revised")
        return dict(title="Ответ",question="Какая проверка?",review="Сверить",topics=["prior","patterns"]),dict(session="ses_mock")
    monkeypatch.setattr(feed,"invoke",edit)
    with pytest.raises(ValueError,match="изменился"):
        feed.refresh(remote=True)
    assert json.loads(feed.INDEX.read_text())["cards"]=={}

def test_source_wins(workspace,monkeypatch):
    def forbidden(*args):
        pytest.fail("No model needed")
    monkeypatch.setattr(feed,"invoke",forbidden)
    workspace.write_text("> The main question is document vs prior.\n\n### Вопрос исследования\n\nДокумент или шаблон?\n\n### Как проверить\n\nИзменить значение.")
    stats={"model_calls":0,"sessions":[]}
    assert feed.refresh(remote=True,stats=stats)==1
    assert feed.refresh(remote=True,stats=stats)==0
    assert stats["model_calls"]==0
    nodes,history={},[]
    feed.attach(nodes,{}, {},history,{},lambda p:{})
    node=next(iter(nodes.values()))
    assert node["title"]=="Документ или шаблон?"
    assert node["technical"]=="Изменить значение."
    assert history[0]["trigger"]=="The main question is document vs prior."
    fallback=feed.feedback_card("majority verifier","")
    assert fallback["title"]=="Вопросы руководителя"
