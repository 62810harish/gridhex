"""Small offline vocabulary and ranker shared by the CLI and the HTML build."""
import json
from pathlib import Path
import re

# Synonyms describe concepts, independent of the caller's sentence structure.
GROUPS = """
review reviews reviewer reviewing audit inspect critique pr
fix fixes repair resolve resolver broken failure failing errors
test tests testing unittest unittesting
build building compile compilation compiler
postgres postgresql pgsql
typescript ts tsx
javascript js jsx
python py
go golang
react reactjs
kubernetes k8s
docker dockerfile
vue vuejs
security harden hardening secure
accessibility accessible a11y wcag
performance speed optimize optimise optimization slow faster latency
animation animations animate animating rigging rig
shot shots scene scenes
edit edits editing montage
video videos movie movies film films footage
subtitle subtitles captions caption captioning
voice narration dialogue vocal vocals voiceover
volume loudness levels lufs
deploy deployment deploying
query queries
slide slides slideshow deck
research sources citations evidence
database databases db
migration migrations migrate
plan planning planner
exception exceptions exceptionhandling
handle handler handling handled
camera cameras
stabilize stabilise stabilization stabilisation shaky shake jitter
claim claims
researcher researchers
cost costs spending pricing budget
design designing
verification verify
debug debugging
"""
STOP = set("""a an about after app application before start am are as at and be by did does do for from get give had has have help hey
how i if in into is it its just let like make me my need new of on or our out please should so some
than that the their them then there these they this to use using want was we what when where which why
will with you your can could would should tell show create done under up down big s not no but""".split())

# Concept fields give the same weight to related production vocabulary across jobs.
CUES = {
    "skill/blender-motion-state-inspection": """character animation elbow hands hand wrist finger fingers
    book grip grasp card prop object collision penetrate clipping clips intersects intersect through body
    neck collar head sleeve shoulder pivot skeleton joint bone ik fk pose contact mesh deformation
    foot feet drift slip slips sliding skates skating planted ankle heel toe legs gait walk cycle bvh
    blender blend keyframe keyframes armature""",
    "skill/video-editing": """audio music sfx noise dialogue volume ducking sync timing fade crop trim cut
    cuts subtitle watermark intro hook outro ending denoise export mp4 timeline reel montage grading
    dissolve ffmpeg footage edit screen record camera stabilize gimbal handheld lens colorgrade transition transitions track motiontracking aspect ratio logo channel mix silence freeze soundtrack""",
    "skill/short-video-distribution": """reels shorts vertical clip clips instagram tiktok social posting
    distribute crosspost youtube reach retention schedule distribution channel upload""",
    "skill/frontend-design-direction": """prototype mockup landing homepage page banner site website
    layout hero studio launch web creative visual typography direction page redesign""",
    "skill/design-system": "tokens palette design component reusable controls color typography styles",
    "skill/frontend-slides": "slides keynote pitch speaker presentation html web powerpoint ppt",
    "skill/frontend-a11y": "keyboard navigation focus aria screen reader contrast tab",
    "skill/accessibility": "keyboard navigation focus screen reader contrast tab disability",
    "skill/deployment-patterns": "ci cd pipeline deploy rollout rollback production build workflows",
    "agent/build-error-resolver": "ci pipeline ci/cd workflow fix build failure compiler logs compilation",
    "skill/database-migrations": "tables schema column change rollback versioning migrate roll back",
    "agent/database-reviewer": "sql query performance join joins indexes index explain tables query plan",
    "skill/postgres-patterns": "postgres explain join joins sql query index performance db",
    "skill/mysql-patterns": "mysql explain join joins sql query index performance",
    "skill/django-security": "django permissions authentication hardening csrf sessions",
    "skill/git-workflow": "git branching rebase commit conflict merging branch github",
    "skill/react-performance": "react render renders rerender rerenders rendering memo performance",
    "skill/python-testing": "python pytest unittests unit fixtures mocks test",
    "skill/e2e-testing": "e2e playwright browser end selenium scenarios",
    "skill/tdd-workflow": "tdd unit red green refactor regression development driven",
    "skill/orch-fix-defect": "debug bug issue defect regression reproduce failing troubleshoot",
    "skill/orch-refine-code": "refactor duplication duplicate redundant functions clean simplify",
    "agent/refactor-cleaner": "dead unused duplicate duplicates remove functions dependency cleanup",
    "agent/planner": "plan feature implementation stages dependencies estimate scope milestones",
    "skill/deep-research": "research primary papers cite citations compare claim literature fact evidence documentary verification reporting journalism factcheck reference",
    "skill/error-handling": "exception error throw catch failures fallback handle failures recovery retry timeout",
    "skill/content-engine": "script explainer storytelling audience content hook publish",
    "skill/cost-tracking": "spend token tokens llm usage cost estimate report",
    "skill/docker-patterns": "docker images layers size services containers compose multistage",
    "skill/kubernetes-patterns": "kubernetes pods resources limits cluster service ingress",
    "skill/remotion-video-creation": "remotion react movie video composition motion",
    "skill/manim-video": "manim formula formulas maths math animate equations",
}
# Explicit shortcuts carried over from v1. Longer queries use per-term scoring.
SHORTCUTS = {
    "review": "agent/code-reviewer", "tester": "agent/e2e-runner", "test": "agent/e2e-runner",
    "optimizer": "agent/harness-optimizer", "fix": "agent/build-error-resolver",
    "blender": "skill/blender-motion-state-inspection", "animation": "skill/blender-motion-state-inspection",
    "editing": "skill/video-editing", "shorts": "skill/short-video-distribution",
    "reels": "skill/short-video-distribution", "debug": "skill/orch-fix-defect",
    "debugging": "skill/orch-fix-defect", "tdd": "skill/tdd-workflow", "test driven": "skill/tdd-workflow",
    "test driven development": "skill/tdd-workflow", "architecture": "agent/architect",
    "testing": "skill/verification-loop", "research": "skill/deep-research", "plan": "command/plan",
    "storyboard": "skill/video-editing", "animation contact": "skill/blender-motion-state-inspection",
    "contact": "skill/blender-motion-state-inspection",
}
NORM = {}
for group in GROUPS.lower().splitlines():
    words = group.split()
    if words:
        NORM.update(dict.fromkeys(words, words[0]))


def tokens(s):
    return re.findall(r"[^\W_]+", s.lower())


def normalized(words):
    return list(dict.fromkeys(NORM.get(t, t) for t in words if t not in STOP))


def index(guides, headings):
    docs = {}
    frequency = {}
    for d in guides:
        key = d["id"]
        weights = {}
        fields = [(headings.get(key, ""), 1), (" ".join(d["topics"]), 2),
                  (d["summary"], 4), (CUES.get(key, ""), 10), (d["name"], 14)]
        for field, value in fields:
            for token in normalized(tokens(field)):
                weights[token] = value
        for t in weights:
            frequency[t] = frequency.get(t, 0) + 1
        docs[key] = weights
    for weights in docs.values():
        for t, value in weights.items():
            # Rare signals outrank generic words, without allowing a stray heading to win.
            weights[t] = value * (4 if frequency[t] < 8 else 3 if frequency[t] < 35 else 2)
    return {"norm": NORM, "stop": sorted(STOP), "shortcuts": SHORTCUTS, "docs": docs}


def load_index(guides):
    extra = Path(__file__).with_name("sections.json")
    return index(guides, json.loads(extra.read_text(encoding="utf8")) if extra.exists() else {})


def rank(guides, info, query, kind=None):
    raw = tokens(re.sub(r"\bpull[ -]+requests?\b", "pr", query, flags=re.I))
    terms = normalized(raw)[:32]
    plain = " ".join(raw)
    rows = []
    for pos, d in enumerate(guides):
        if kind and d["kind"] != kind:
            continue
        key = d["id"]
        weights = info["docs"][key]
        matches = [t for t in terms if t in weights]
        exact_id = query.strip().lower() == key or query.strip().lower() == d["path"].lower()
        exact_name = bool(raw) and raw == tokens(d["name"])
        shortcut = info["shortcuts"].get(plain) == key
        if query.strip() and not (matches or exact_name or exact_id or shortcut):
            continue
        score = sum(weights[t] for t in matches) + 10 * sum(weights[t] >= 20 for t in matches) ** 2 + 2 * len(matches)
        score += 10000 * exact_id + 6000 * shortcut + 4000 * exact_name
        rows.append((score, pos, d, matches))
    return sorted(rows, key=lambda r: (-r[0], r[1]))
