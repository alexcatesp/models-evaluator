from subbench.aggregate import control_gap


def rec(task, passed, twin=None):
    return {"task_id": task, "passed": passed, "twin": twin}


def test_control_gap_pairs_each_control_task_with_its_public_twin():
    public = [rec("fix-006", True), rec("fix-006", True), rec("aud-005", True), rec("aud-005", False)]
    control = [rec("fix-c01", False, "fix-006"), rec("aud-c01", True, "aud-005"), rec("x-c01", True, "absent")]
    gap = control_gap(public, control)
    assert gap["control_pairs"] == 2
    assert gap["control_gap"] == ((0 - 1.0) + (1 - 0.5)) / 2


def test_control_gap_without_pairs():
    assert control_gap([rec("a", True)], []) == {"control_gap": None, "control_pairs": 0}


def test_catalog_modelfiles_exist_and_match():
    from subbench import ROOT
    from subbench.backends import load_catalog

    for entry in load_catalog().values():
        if mf := entry.get("modelfile"):
            text = (ROOT / mf).read_text(encoding="utf-8")
            assert f"ollama create {entry['model']} " in text, entry["id"]
