"""Executes every code cell of notebook 04 sequentially (validation harness).

Prints per-cell status and a preview of stdout. Exits non-zero on first failure.
"""
import contextlib
import io
import json
import sys
import time
from pathlib import Path

nb_path = Path(__file__).parent.parent / "notebooks" / "04_engagement_analysis.ipynb"
nb = json.loads(nb_path.read_text(encoding="utf-8"))
ns: dict = {}

failed = False
for i, cell in enumerate(nb["cells"]):
    if cell["cell_type"] != "code":
        continue
    src = "".join(cell["source"])
    buf = io.StringIO()
    t0 = time.time()
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(src, f"cell_{i}", "exec"), ns)
        out = buf.getvalue().strip().splitlines()
        preview = out[0][:72] if out else ""
        print(f"cell {i}: OK   ({time.time() - t0:.1f}s) {preview}", flush=True)
    except Exception as e:  # noqa: BLE001
        print(f"cell {i}: FAILED — {type(e).__name__}: {e}", flush=True)
        failed = True
        break

sys.exit(1 if failed else 0)
