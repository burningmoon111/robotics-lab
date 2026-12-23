import os
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
if len(sys.argv) < 2 or sys.argv[1] not in ("route", "planning", "wall", "signs"):
    raise SystemExit("Usage: python run.py {route,planning,wall,signs} [options]")
task = sys.argv[1]
args = sys.argv[2:]
if task == "signs" and "--data" in args and args.index("--data") + 1 < len(args):
    i = args.index("--data") + 1
    args[i] = str(Path(args[i]).resolve())
out = root / "outputs" / task
out.mkdir(exist_ok=True, parents=True)
env = dict(os.environ, PYTHONPATH=str(root), MPLBACKEND="Agg")
subprocess.run(
    [sys.executable, "-m", "lab." + task, *args], env=env, cwd=out, check=True
)
print(out)
