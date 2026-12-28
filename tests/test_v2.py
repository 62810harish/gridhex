"""Regression checks for offline lookup, batch review and Git inspection."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_distribution import ROOT, SKILL, SEARCH, CATALOG, run
import relevance
import tasks
import followup

HERE = SKILL / "scripts"
sys.path.insert(0, str(HERE))
from search_core import load_index, rank
from studio import alerts

STUDIO = HERE / "studio.py"
ITEMS = CATALOG["guides"]
INDEX = load_index(ITEMS)


class SearchV2(unittest.TestCase):
    def test_ui_artifact_in_sync(self):
        text = (ROOT / "GridHex ECC Library.html").read_text(encoding="utf8")
        engine = json.JSONDecoder().raw_decode(text.split("const engine=", 1)[1])[0]
        self.assertEqual(engine, INDEX)
        words = json.loads((HERE / "sections.json").read_text(encoding="utf8"))
        self.assertEqual(set(words), set(INDEX["docs"]))
        self.assertFalse(set(INDEX["shortcuts"].values()) - set(INDEX["docs"]))

    def test_task_targets(self):
        samples = [[(q,*targets) for q,targets in relevance.CASES.items()], tasks.CASES, followup.CASES]
        for group, target in zip(samples, [12,30,20]):
            hits = sum(any(row[2]["id"] in expected for row in rank(ITEMS,INDEX,q)[:3])
                       for q,*expected in group)
            self.assertGreaterEqual(hits, target)

    def test_machine_readable_and_fallback(self):
        data = json.loads(run(SEARCH, "my wrist goes through the sleeve", "--json", "--limit","1").stdout)
        self.assertEqual(data[0]["id"], "skill/blender-motion-state-inspection")
        self.assertIn("wrist", data[0]["matched"])
        self.assertEqual(json.loads(run(SEARCH,"zzqvxynonsense","--json").stdout), [])
        self.assertIn("No relevant guide", run(STUDIO, "brief", "zzqvxynonsense", code=2).stderr)
        self.assertIn("agent/typescript-reviewer", run(STUDIO, "brief", "review TS code").stdout)

    def test_id_filter_and_raw_paths(self):
        for d in ITEMS[::31]:
            for value in [d["id"],d["path"]]:
                self.assertEqual(rank(ITEMS,INDEX,value)[0][2]["id"],d["id"])
        hits = rank(ITEMS,INDEX,"review","agent")
        self.assertTrue(hits)
        self.assertTrue(all(row[2]["kind"]=="agent" for row in hits))

    def test_doctor(self):
        self.assertEqual(json.loads(run(STUDIO, "doctor").stdout)["catalog_records"],622)

    def test_interval_parser(self):
        lines = """[silencedetect @ 123] silence_start: 0
[blackdetect @ 123] black_start:0.5 black_end:0.9 black_duration:0.4
[freezedetect @ 123] lavfi.freezedetect.freeze_start: 0.7
[silencedetect @ 123] silence_end: 1.001 | silence_duration: 1.001
metadata silence_start: 1.1"""
        events = alerts(lines, 1)
        self.assertEqual([(e["kind"],e["start"],e["end"]) for e in events],
                         [("silence",0,1),("black",.5,.9),("freeze",.7,1)])

    def test_output_safety(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            run(STUDIO, "review", p, "--out", p/"new",code=2)
            self.assertFalse((p/"new").exists())
            run(STUDIO, "review", p, "--seconds","nan", "--out", p/"new",code=2)
            self.assertFalse((p/"new").exists())


@unittest.skipUnless(shutil.which("git"), "Git needed")
class StagedReview(unittest.TestCase):
    def test_staged_not_working_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            def git(*args):
                subprocess.run(["git","-C",p,*args],check=True, capture_output=True)
            git("init","-q")
            (p/"error.py").write_text("if :", encoding="utf8")
            (p/"a.json").write_text("{", encoding="utf8")
            (p/"b.md").write_text("<<<<<<< branch",encoding="utf8")
            git("add","--","error.py","a.json","b.md")
            (p/"error.py").write_text("raise RuntimeError()", encoding="utf8")
            doc = json.loads(run(STUDIO,"audit",p,code=2).stdout)
            self.assertEqual(sum(bool(r["findings"]) for r in doc["files"]),3)
            (p/"a.json").write_text("{}",encoding="utf8")
            (p/"b.md").write_text("clean",encoding="utf8")
            git("add","--","error.py","a.json","b.md")
            self.assertEqual(len(json.loads(run(STUDIO,"audit",p).stdout)["files"]),3)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg needed")
class BatchReview(unittest.TestCase):
    def test_failed_and_review_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            path = p/"Cut & copy.mp4"
            command = ["ffmpeg","-nostdin","-v","error","-f","lavfi","-i",
                       "color=c=black:s=160x90:r=24:d=1.5","-f","lavfi","-i",
                       "anullsrc=r=48000:cl=mono","-t","1.5","-c:a","aac","-c:v","mpeg4",path]
            subprocess.run(command, check=True, timeout=30)
            checksum = hashlib.sha256(path.read_bytes()).digest()
            run(STUDIO,"review",p,path,"--out",p/"out","--ratio","16:9")
            result = json.loads((p/"out/review.json").read_text(encoding="utf8"))
            self.assertEqual(len(result["files"]),1)
            row = result["files"][0]
            self.assertEqual(row["state"],"review")
            self.assertEqual(set(e["kind"] for e in row["events"]),{"silence","freeze","black"})
            html = (p/"out/index.html").read_text(encoding="utf8")
            self.assertIn("Cut &amp; copy.mp4",html)
            self.assertEqual(html.count("data:image/jpeg;base64,"),3)
            run(STUDIO,"review",p,"--out",p/"out",code=2)
            self.assertEqual(html,(p/"out/index.html").read_text(encoding="utf8"))
            run(STUDIO,"review",p,"--out",p/"strict","--strict","--no-frames",code=2)
            self.assertNotIn("base64",(p/"strict/index.html").read_text(encoding="utf8"))
            (p/"000bad.mp4").write_bytes(b"not a movie")
            run(STUDIO,"review",p,"--out",p/"bad","--ratio","9:16","--audio","--no-frames",code=2)
            bad = json.loads((p/"bad/review.json").read_text(encoding="utf8"))["files"]
            self.assertEqual([r["state"] for r in bad],["fail","fail"])
            self.assertIn("Silent audio", bad[1]["failed_checks"])
            self.assertEqual(checksum,hashlib.sha256(path.read_bytes()).digest())


class LauncherTest(unittest.TestCase):
    def test_launcher_builds_report(self):
        import queue
        import runpy
        ui = runpy.run_path(str(ROOT / "GridHex Studio.py"))
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            clip = d/"truncated.mp4"
            clip.write_bytes(b"broken")
            with self.assertRaises(ValueError):
                ui["command"]([clip],d/"report","Any","inf",True,False)
            cmd = ui["command"]([clip],d/"report","9:16","10",True,False)
            self.assertIn("--no-frames",cmd)
            self.assertIn("--audio",cmd)
            self.assertIn("--seconds",cmd)
            if shutil.which("ffmpeg") and shutil.which("ffprobe"):
                messages=queue.Queue()
                ui["work"](cmd,d/"report",messages)
                self.assertTrue((d/"report/index.html").is_file())
                self.assertEqual(messages.get_nowait()[0],"status")
                while not messages.empty():
                    last = messages.get_nowait()
                self.assertEqual(last,("complete",(d/"report",[0,0,1])))


if __name__ == "__main__":
    unittest.main()
