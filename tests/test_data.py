import subprocess, sys, pathlib
def test_dataset_validates():
    root = pathlib.Path(__file__).resolve().parent.parent
    r = subprocess.run([sys.executable, str(root / "scripts" / "validate_data.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout
