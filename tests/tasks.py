"""Supplementary 30-query task sample. No model inference or external services."""
from pathlib import Path
import argparse, json, subprocess, sys
CASES = [["the hand goes through the book when she picks it up","skill/blender-motion-state-inspection"],
         ["my character's neck clips into the collar","skill/blender-motion-state-inspection"],
         ["cut music under the dialogue and even out voice levels","skill/video-editing"],
         ["how do I distribute vertical clips on Instagram","skill/short-video-distribution","skill/social-publisher"],
         ["add English captions to my footage","skill/video-editing"],
         ["a launch page for my design studio","skill/frontend-design-direction","skill/frontend-patterns"],
         ["my blender animation has feet skating across the floor","skill/blender-motion-state-inspection"],
         ["animate formulas with Manim","skill/manim-video"],
         ["export a movie using React and Remotion","skill/remotion-video-creation"],
         ["clean up duplicate unused functions","agent/refactor-cleaner","command/refactor-clean","skill/orch-refine-code"],
         ["audit a Python pull request","agent/python-reviewer","command/python-review"],
         ["unit tests in Go","skill/golang-testing","command/go-test"],
         ["React component tests","skill/react-testing","command/react-test"],
         ["keyboard focus for a screen reader","skill/frontend-a11y","skill/accessibility","agent/a11y-architect"],
         ["convert pitch deck to a web slideshow","skill/frontend-slides"],
         ["speed up Postgres joins","skill/postgres-patterns","agent/database-reviewer"],
         ["how do I roll back a schema change","skill/database-migrations"],
         ["check my Kotlin coroutines","skill/kotlin-coroutines-flows","agent/kotlin-reviewer"],
         ["track down a Rust compilation failure","agent/rust-build-resolver","command/rust-build"],
         ["why is my Dockerfile so large","skill/docker-patterns"],
         ["set resource limits in Kubernetes","skill/kubernetes-patterns"],
         ["improve a Redis cache","skill/redis-patterns"],
         ["write e2e tests with playwright","skill/e2e-testing","agent/e2e-runner"],
         ["make a reusable color palette and controls","skill/design-system","skill/frontend-design-direction"],
         ["estimate LLM token costs","skill/cost-tracking","skill/cost-aware-llm-pipeline","agent/token-budget-advisor","command/cost-report"],
         ["find primary sources for an explainer","skill/deep-research","skill/research-ops"],
         ["add unit tests for a python package","skill/python-testing"],
         ["why does the Vue app not build","agent/vue-reviewer","command/vue-review","agent/build-error-resolver"],
         ["plan a feature before I start writing code","agent/planner","command/plan","skill/orch-add-feature"],
         ["create a regression test for a reported bug","skill/tdd-workflow","skill/orch-fix-defect","agent/tdd-guide"]]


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
