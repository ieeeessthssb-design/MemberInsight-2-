"""Runs notebook 04's code cells and dumps every printed metric to a text file.

Used to generate docs/scoring_analysis.md with the real numbers.
"""
import contextlib
import io
import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
nb = json.loads((ROOT / "notebooks" / "04_engagement_analysis.ipynb").read_text(encoding="utf-8"))

ns: dict = {}
out_lines: list[str] = []

for i, cell in enumerate(nb["cells"]):
    if cell["cell_type"] != "code":
        continue
    src = "".join(cell["source"])
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(src, f"cell_{i}", "exec"), ns)
        text = buf.getvalue().strip()
        if text:
            out_lines.append(f"### cell {i}\n{text}\n")
    except Exception as e:  # noqa: BLE001
        out_lines.append(f"### cell {i}\nFAILED: {type(e).__name__}: {e}\n")
        break

(ROOT / "scripts" / "notebook04_metrics.txt").write_text("\n".join(out_lines), encoding="utf-8")
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
print("\n".join(out_lines))
