"""Small descriptive relevance check. This does not measure an AI model."""
from pathlib import Path
import subprocess
import sys

CASES = {
    "character foot sliding": ["skill/blender-motion-state-inspection"],
    "pytest fixtures": ["skill/python-testing"],
    "prototype landing page": ["skill/frontend-design-direction", "skill/frontend-patterns"],
    "watermark crop": ["skill/video-editing"],
    "find slow SQL queries": ["skill/mysql-patterns", "agent/database-reviewer", "skill/postgres-patterns"],
    "fix broken CI": ["agent/build-error-resolver", "skill/deployment-patterns"],
    "review TS code": ["agent/typescript-reviewer"],
    "clip social distribution": ["skill/short-video-distribution"],
    "Django app hardening": ["skill/django-security"],
    "reduce React rerenders": ["skill/react-performance"],
    "Docker compose services": ["skill/docker-patterns"],
    "check keyboard accessibility": ["skill/accessibility", "skill/frontend-a11y"]
}

if __name__ == "__main__":
    cli = Path(__file__).resolve().parents[1] / "gridhex-ecc/scripts/ecc.py"
    hit_count = 0
    for query, accepted in CASES.items():
        out = subprocess.check_output([sys.executable, cli, query, "--limit", "3"], encoding="utf8")
        result = [line.split()[0] for line in out.splitlines() if " — " in line]
        hit = bool(set(accepted).intersection(result))
        hit_count += hit
        print("HIT " if hit else "MISS", query, "->", ", ".join(result) or "no matches")
    print(f"Top 3 target hits {hit_count}/{len(CASES)}")
