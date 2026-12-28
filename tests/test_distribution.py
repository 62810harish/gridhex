"""Offline checks for the portable distribution. No user media or credentials required."""
from collections import Counter
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "gridhex-ecc"
SEARCH = SKILL / "scripts/ecc.py"
EXPORT = SKILL / "scripts/check_export.py"
CATALOG = json.loads((SKILL / "references/catalog.json").read_text(encoding="utf8"))


def run(*args, code=0, env=None):
    invocation = subprocess.run([sys.executable, *args], capture_output=True,
                                encoding="utf8", timeout=90, env=env)
    if invocation.returncode != code:
        raise AssertionError((args, invocation.returncode, invocation.stderr[:450], invocation.stdout[:450]))
    return invocation


class Distribution(unittest.TestCase):
    def test_catalog(self):
        items = CATALOG["guides"]
        self.assertEqual(len(items), 622)
        self.assertEqual(Counter(g["kind"] for g in items), {"agent": 72, "command": 99, "rule": 122, "skill": 329})
        for field in ("path", "id"):
            self.assertEqual(len({g[field] for g in items}), 622)
        self.assertTrue(all(g["summary"].strip() for g in items))

    def test_chatgpt_and_html_sync(self):
        page = (ROOT / "GridHex ECC Library.html").read_text(encoding="utf8")
        data = json.JSONDecoder().raw_decode(page.split("const info=", 1)[1])[0]
        self.assertEqual(data, CATALOG)
        text = (ROOT / "GridHex ECC for ChatGPT.txt").read_text(encoding="utf8")
        records = [json.loads(s) for s in text.splitlines() if s.startswith('{"id":')]
        self.assertEqual(len(records), 622)
        for row, guide in zip(records, CATALOG["guides"]):
            self.assertEqual((row["id"], row["path"], row["synopsis"], row["topics"]),
                             (guide["id"], guide["path"], guide["summary"], guide["topics"][:3]))
        self.assertIn(CATALOG["url"], text)
        self.assertIn("Copyright (c) 2026 Affaan Mustafa", text)

    def test_targeted_search(self):
        examples = {'blender motion':'skill/blender-motion-state-inspection',
                    'reels':'skill/short-video-distribution',
                    'tdd':'skill/tdd-workflow',
                    'test driven':'skill/tdd-workflow',
                    'debug':'skill/orch-fix-defect',
                    'video editing':'skill/video-editing',
                    'architecture':'agent/architect',
                    'short video':'skill/short-video-distribution',
                    'planner':'agent/planner',
                    'review':'agent/code-reviewer',
                    'python testing':'skill/python-testing',
                    'verification loop':'skill/verification-loop',
                    'research':'skill/deep-research',
                    'harness optimizer':'agent/harness-optimizer',
                    'code review':'command/code-review'}
        for query, expected in examples.items():
            with self.subTest(query=query):
                self.assertEqual(run(SEARCH, query, "--limit", "1").stdout.split()[0], expected)

    def test_invalid_limits(self):
        run(SEARCH, "test", "--limit", "0", code=2)
        run(SEARCH, "test", "--lines", "161", code=2)

    def test_no_index_and_bad_archive(self):
        with tempfile.TemporaryDirectory() as temp:
            db = Path(temp) / "new.sqlite"
            result = run(SEARCH, "--db", db, "--all", "review", code=2)
            self.assertIn("optional index", result.stderr)
            result = run(ROOT / "tools/build_index.py", SEARCH, "--output", db, code=2)
            self.assertIn("SHA-256", result.stderr)
            self.assertFalse(db.exists())

    def test_read_only_index(self):
        with tempfile.TemporaryDirectory() as temp:
            db = Path(temp) / "sample.sqlite"
            client = sqlite3.connect(db)
            with client:
                client.execute("CREATE TABLE snapshot(revision TEXT)")
                client.execute("INSERT INTO snapshot VALUES(?)", (CATALOG["revision"],))
                client.execute("CREATE VIRTUAL TABLE docs USING fts5(path, body)")
                guide = CATALOG["guides"][0]
                client.execute("INSERT INTO docs VALUES(?,?)", (guide["path"], "Intro\nSample text\nEnd"))
            client.close()
            env = dict(os.environ, GRIDHEX_ECC_DB=str(db))
            source = db.read_bytes()
            self.assertIn("Sample text", run(SEARCH, "--read", guide["id"], "--start", "2", "--lines", "1", env=env).stdout)
            self.assertIn(guide["path"], run(SEARCH, "--all", "sample", env=env).stdout)
            run(SEARCH, "--read", "../../private.txt", code=2, env=env)
            self.assertEqual(source, db.read_bytes())
            run(ROOT / "tools/build_index.py", SEARCH, "--output", db, code=2)
            self.assertEqual(source, db.read_bytes())

    def test_wrong_revision(self):
        with tempfile.TemporaryDirectory() as temp:
            db = Path(temp) / "wrong.sqlite"
            client = sqlite3.connect(db)
            client.execute("CREATE TABLE snapshot(revision TEXT)")
            client.close()
            self.assertIn("revision", run(SEARCH, "--db", db, "--read", "LICENSE", code=2).stderr)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg and FFprobe needed")
class Media(unittest.TestCase):
    def test_synthetic_video(self):
        with tempfile.TemporaryDirectory() as temp:
            video = Path(temp) / "fixture.mp4"
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                            "color=c=black:s=180x320:r=24:d=1", "-c:v", "mpeg4", str(video)],
                           check=True, timeout=30)
            before = video.read_bytes()
            ok = json.loads(run(EXPORT, video, "--ratio", "9:16", "--seconds", "1", "--full").stdout)
            self.assertEqual(ok["decode"], "passed")
            self.assertEqual(ok["failed_checks"], [])
            bad = json.loads(run(EXPORT, video, "--ratio", "16:9", "--seconds", "2", "--audio", code=2).stdout)
            self.assertEqual(len(bad["failed_checks"]), 3)
            run(EXPORT, video, "--ratio", "1:0", code=2)
            run(EXPORT, video, "--seconds", "nan", code=2)
            run(EXPORT, video, "--tolerance", "inf", code=2)
            self.assertEqual(video.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
