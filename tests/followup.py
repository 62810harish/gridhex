"""Supplementary 20-query follow-up sample. No model inference or external services."""
from pathlib import Path
import argparse, json, subprocess, sys
CASES = [["why is the wrist sliding when the character grips a prop","skill/blender-motion-state-inspection"],
         ["track camera shake in a handheld clip","skill/video-editing","skill/blender-motion-state-inspection"],
         ["my last line of narration ends too early","skill/video-editing"],
         ["where should I publish a vertical short","skill/short-video-distribution","skill/social-publisher"],
         ["how to verify a surprising claim for a documentary","skill/deep-research","skill/research-ops"],
         ["make a web presentation for our investors","skill/frontend-slides","skill/investor-materials"],
         ["is my Swift code safe to merge","agent/swift-reviewer","command/swift-review"],
         ["we need to reduce front end bundle size in React","skill/react-performance","agent/react-reviewer"],
         ["please check alternate text and color contrast","skill/accessibility","skill/frontend-a11y","agent/a11y-architect"],
         ["use Terraform to provision staging","skill/terraform-patterns"],
         ["write request validation in FastAPI","skill/fastapi-patterns","agent/fastapi-reviewer"],
         ["how do we handle task queues with Celery","skill/django-celery"],
         ["test doubles in Kotlin","skill/kotlin-testing"],
         ["how to remove an obsolete index in a database","skill/database-migrations","agent/database-reviewer","skill/postgres-patterns"],
         ["scale a service with k8s pods","skill/kubernetes-patterns"],
         ["pick a cleaner way to handle exceptions","skill/error-handling","agent/silent-failure-hunter"],
         ["I need a review of this Ruby patch","agent/ruby-reviewer","command/ruby-review"],
         ["how to benchmark changes to an llm pipeline","skill/benchmark","skill/benchmark-methodology","skill/eval-harness","skill/benchmark-optimization-loop"],
         ["I need a multiplayer scene in Godot","skill/godot-patterns","agent/gdscript-reviewer"],
         ["reduce the number of calls to an expensive model","skill/cost-aware-llm-pipeline","skill/prompt-caching-strategy","skill/content-hash-cache-pattern","agent/token-budget-advisor"]]


def run(root, verbose=True):
    script = root / "gridhex-ecc/scripts/ecc.py"
    top1 = top3 = 0
    for q, *targets in CASES:
        output = subprocess.check_output([sys.executable, script, q, "--limit", "3"], encoding="utf8")
        ids = [line.split()[0] for line in output.splitlines() if " — " in line]
        hit = bool(set(ids) & set(targets))
        top1 += int(bool(ids) and ids[0] in targets)
        top3 += int(hit)
        if verbose or not hit:
            print("OK" if hit else "MISS", q, "->", *ids)
    print(f"First {top1}/{len(CASES)} | Top three {top3}/{len(CASES)}")
    return top1, top3


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument("--brief", action="store_true")
    a = p.parse_args()
    run(a.root, not a.brief)
