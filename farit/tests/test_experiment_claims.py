from farit.src.analysis import experiment_claims as audit


def test_replay_failure_blocks_audit(monkeypatch):
    def fail(*args):
        raise ValueError("archive missing")

    monkeypatch.setattr(audit, "replay", fail)
    results = list(audit.experiment_claims())
    assert len(results) == 7
    assert all(r["status"] == "ERROR" for r in results)


def test_wrong_marker_count_blocks_audit(monkeypatch):
    monkeypatch.setattr(audit, "TASKS", {21: "verify.py"})
    monkeypatch.setattr(audit, "replay", lambda *args: "marker totals 26 11 2 13")
    assert next(audit.experiment_claims())["status"] == "MISMATCH"


def test_missing_probe_input_blocks_all_dependent_checks(monkeypatch):
    def fail(*args):
        raise ValueError("missing probe")

    monkeypatch.setattr(audit, "replay", fail)
    results = list(audit.probe_claims())
    assert len(results) == 5
    assert all(r["status"] == "ERROR" for r in results)


def test_wrong_owner_claim_is_flagged(monkeypatch):
    monkeypatch.setattr(audit, "replay", lambda *args: audit.json.dumps(
        {str(i): ["invented owner result"] for i in range(23, 28)}))
    assert next(audit.probe_claims())["status"] == "MISMATCH"
