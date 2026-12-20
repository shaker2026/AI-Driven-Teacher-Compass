"""Run the supplied regression scripts against the archived production files."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
for name in ("syntax", "vocabulary", "writing"):
    with tempfile.TemporaryDirectory(prefix=f"teacher_compass_{name}_") as td:
        work = Path(td)
        test = f"validate_{name}_revision.py"
        shutil.copyfile(root / f"{name}_revision" / test, work / test)
        shutil.copyfile(root / "modules" / f"{name}_analyzer.py",
                        work / f"{name}_analyzer.py")
        shutil.copyfile(root / "multi_student_diagnostic_research.py",
                        work / "multi_student_diagnostic_research.py")
        cmd = [sys.executable, str(work / test)]
        if name == "syntax":
            cmd += ["--baseline", str(root / "tests/baselines/syntax_analyzer_original.py")]
        subprocess.run(cmd, cwd=work, check=True)
