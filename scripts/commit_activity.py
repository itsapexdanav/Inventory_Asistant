import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
GIT = ["git", "-c", f"safe.directory={ROOT.as_posix()}"]
activity, message, evidence, *paths = sys.argv[1:]
result = subprocess.run(GIT + ["diff", "--check"], cwd=ROOT, capture_output=True, text=True)
if result.returncode:
    raise SystemExit(result.stdout + result.stderr)
with (ROOT / "DEVELOPMENT_LOG.md").open("a", encoding="utf-8") as f:
    f.write(
        f"\n## {datetime.now(ZoneInfo('Asia/Kolkata')).isoformat(timespec='seconds')} — {activity} — completed\n- Task/commit: {message}\n- Implementation/files: {', '.join(paths)}\n- Verification: {evidence}\n- Next: following numbered activity; external live verification remains pending until credentials.\n"
    )
with (ROOT / "PROJECT_PLAN.md").open("a", encoding="utf-8") as f:
    f.write(f"\n- Verified {activity}: {message}. Evidence: {evidence}\n")
subprocess.run(GIT + ["status", "--short"], cwd=ROOT, check=True)
subprocess.run(GIT + ["diff", "--stat"], cwd=ROOT, check=True)
subprocess.run(
    GIT + ["add", "--", *paths, "DEVELOPMENT_LOG.md", "PROJECT_PLAN.md"], cwd=ROOT, check=True
)
subprocess.run(GIT + ["diff", "--cached", "--check"], cwd=ROOT, check=True)
subprocess.run(GIT + ["commit", "-m", message], cwd=ROOT, check=True)
subprocess.run(GIT + ["log", "-1", "--oneline"], cwd=ROOT, check=True)
