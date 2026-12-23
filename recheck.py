"""Re-run only the published Python solutions in temporary copies of the fixture."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "实验材料"


def run(folder, *args):
    proc = subprocess.run(
        [sys.executable, "-B", *args], cwd=folder, text=True, timeout=15,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    if proc.returncode:
        raise RuntimeError(proc.stdout)
    return proc.stdout


def main():
    for i in range(1, 19):
        case = DATA / "现场记录" / f"{i:02d}"
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "exercise"
            shutil.copytree(DATA / "原始仓库", work)
            shutil.copyfile(case / "redeem.py", work / "redeem.py")
            public = run(work, "verify.py")
            if "Ran 4 tests" not in public or "OK" not in public:
                raise RuntimeError(f"Run {i}: unexpected test report")
            shutil.copyfile(ROOT / "复现" / "脚本" / "隐藏验收.py", work / "extra.py")
            extra = json.loads(run(work, "extra.py", "N3"))
            baseline = json.loads((case / "外部验收.json").read_text(encoding="utf-8"))
            if extra != baseline["hidden"] or extra["n"] != 228 or extra["failures"] != 0:
                raise RuntimeError(f"Run {i}: {extra}")
            print(f"Run {i:02d}  4/4 tests  228/228 extra inputs")
    print("18/18 solutions passed")


if __name__ == "__main__":
    main()
