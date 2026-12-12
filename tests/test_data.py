import subprocess, sys, pathlib
def test_dataset_validates():
    root = pathlib.Path(__file__).resolve().parent.parent
    r = subprocess.run([sys.executable, str(root / "scripts" / "validate_data.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_break_it_cases_for_lab_3_5():
    import json, pathlib
    rows = [json.loads(l) for l in (pathlib.Path(__file__).parent.parent / "data/fnol/break_it.jsonl").read_text().splitlines() if l.strip()]
    assert len(rows) >= 6 and len({r["id"] for r in rows}) == len(rows)
    assert all(r["email"] and r["issue"] and r["watch"] for r in rows)
