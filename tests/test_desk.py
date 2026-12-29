"""GridHex Desk regression checks. No online requests, microphone, or personal files."""
from pathlib import Path
import os
import json
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from desktop import core


class Routing(unittest.TestCase):
    def test_local_commands(self):
        for phrase, key in [
            ("Please check my latest reel", "latest"), ("Find Both Hands","find"),
            ("Open YouTube Studio","studio"), ("open my project folder", "folder"),
            ("Read screenshot","ocr"), ("Open blender", "blender"),
            ("inspect the rig","scene"), ("audit staged changes","audit"),
            ("check my setup","doctor"), ("How do I fix a sliding foot?", "guide"),
            ("Check my clip", "review"), ("review a 16:9 export","review"),
            ("launch Instagram", "instagram"), ("search for Waterfall","find")
        ]:
            with self.subTest(phrase=phrase):
                self.assertEqual(core.route(phrase),key)

    def test_no_external_or_destructive_intents(self):
        for t in ["post video to Instagram","please publish the clip","delete folder",
                  "schedule my reel","install blender","Open Instagram and upload my video"]:
            self.assertEqual(core.route(t),"unsupported")
        self.assertEqual(core.route("open arbitrary.exe & echo text"),"guide")

    def test_aspects(self):
        self.assertEqual(core.ratio("check my 16 x 9 reel"),"16:9")
        self.assertEqual(core.ratio("portrait video"),"9:16")
        self.assertIsNone(core.ratio("video"))
        self.assertEqual(core.ratio("check 4:5"),"4:5")

    def test_project_memory_forget_and_broken_state(self):
        with TemporaryDirectory() as tmp:
            home = Path(tmp)
            self.assertEqual(core.load_state(home),("",""))
            core.save_state(home, "తెలుగు", home)
            self.assertEqual(core.load_state(home),(str(home),"తెలుగు"))
            core.save_state(home, "x"*5000, home)
            self.assertEqual(len(core.load_state(home)[1]),4000)
            (home/"workspace.json").write_text('{',encoding="utf8")
            self.assertEqual(core.load_state(home),("",""))
            core.save_state(None, "", home)
            self.assertFalse((home/"workspace.json").exists())

    def test_find_limit_and_private_folders(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/".git").mkdir()
            (root/".git"/"Secret.mp4").touch()
            (root/"Film").mkdir()
            clip = root/"Film/Both Hands.mov"
            clip.touch()
            (root/"Film/Not a movie.txt").touch()
            (root/"Both Hands.blend").touch()
            self.assertEqual(core.inventory(root, "find videos").matches,(clip,))
            self.assertEqual(core.inventory(root, newest=True).matches,(clip,))
            self.assertEqual(len(core.inventory(root, "find both hands").matches),2)
            self.assertIn("Partial",core.inventory(root,cap=1).text)
            with self.assertRaises(ValueError):
                core.inventory(root.anchor)

    def test_no_executable_input(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/"run.exe"
            p.touch()
            with self.assertRaises(ValueError):
                core.review([p],base=Path(tmp))
            self.assertEqual(len(list(p.parent.iterdir())),1)

    def test_no_accidental_team_or_files(self):
        requests = []
        def fake(args, **kwargs):
            cwd = Path(kwargs["cwd"])
            requests.append((args, kwargs["data"], tuple(f.name for f in cwd.iterdir())))
            Path(args[args.index("--output-last-message")+1]).write_text("ok",encoding="utf8")
        with patch.object(core,"codex_path",return_value="stub"), patch.object(core,"process",fake):
            self.assertEqual(core.ask("A question").text,"ok")
            self.assertEqual(len(requests),1)
            args, body, files = requests[0]
            self.assertEqual(files,())
            self.assertNotIn("--image",args)
            self.assertIn("read-only",args)
            self.assertIn("--ignore-user-config",args)
            self.assertIn("--no-subagents",args)
            self.assertIn("--ephemeral",args)
            self.assertNotIn("A question",args)
            self.assertIn(b"A question",body)
            self.assertFalse(Path(args[-2]).exists())
            core.ask("A question",b"test fixture")
            self.assertEqual(requests[1][2],("selection.png",))
            self.assertFalse(Path(requests[1][0][-2]).exists())

    def test_separate_reviews_and_partial_failure(self):
        def mock_answer(exe, role, text, image):
            if role=="Director":
                raise ValueError("no response")
            return role
        with patch.object(core,"codex_path",return_value="mock"),patch.object(core,"ask_one",side_effect=mock_answer) as spy:
            res = core.ask("rate this shot",team=True)
            self.assertEqual(spy.call_count,3)
            self.assertIn("2 of 3",res.title)
            self.assertIn("no response",res.text)
            self.assertIn("Delivery reviewer",res.text)

    def test_measurement_bounds(self):
        for start, end, ref in [(20,1,None),(1,1001,None),(1,1,"hand")]:
            with self.assertRaises(ValueError):
                core.track("test.blend",start,end,"hand",ref,.01)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"needs media tools")
    def test_real_review_and_sample_privacy(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/"రాత్రి night & rain.mp4"
            subprocess.run(["ffmpeg","-v","error","-nostdin","-f","lavfi","-i",
                            "testsrc2=d=1.3:s=320x160:r=25","-c:v","mpeg4",str(p)],timeout=30,check=True)
            original = p.read_bytes()
            first = core.review([p],"9:16",p.parent)
            self.assertIn("1 failed",first.title)
            self.assertIn("Missing audio",first.text)
            self.assertIn("2:1",first.text)
            self.assertEqual(len(first.samples),3)
            second = core.review([p],"2:1",p.parent,previews=False,audio=False)
            self.assertEqual(second.samples,())
            self.assertTrue(first.report.is_file())
            self.assertNotEqual(first.report,second.report)
            self.assertNotIn('base64,',second.report.read_text(encoding="utf8"))
            self.assertEqual(p.read_bytes(),original)


try:
    if os.name!="nt" and not os.environ.get("DISPLAY"):
        os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
    from desktop import app as ui, dialogs
    from PySide6.QtGui import QPainter, QFont
except ImportError:
    ui = None


@unittest.skipIf(ui is None,"install requirements-desktop.txt for desktop checks")
class Desktop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = ui.application()

    def setUp(self):
        from desktop.projects import Shelf
        store = TemporaryDirectory()
        self.addCleanup(store.cleanup)
        self.desk = ui.Desk(Shelf(store.name))
        self.desk.setAttribute(ui.Qt.WA_DontShowOnScreen)
        self.desk.show()
        self.qt.processEvents()

    def tearDown(self):
        self.desk.close()
        self.desk.deleteLater()
        self.qt.processEvents()

    def test_render_and_attachments(self):
        d = self.desk
        self.assertFalse(d.grab().isNull())
        img = ui.QImage(50,50,ui.QImage.Format_RGB32)
        img.fill(ui.Qt.white)
        d.attach_image(img)
        self.assertTrue(d.image.startswith(b"\x89PNG"))
        self.assertFalse(d.chip.isHidden())
        d.remove_selection()
        self.assertIsNone(d.image)
        self.assertTrue(d.chip.isHidden())

    def test_consent_default_no_notes_no_results_no_images(self):
        d = self.desk
        img = ui.QImage(30,30,ui.QImage.Format_RGB32)
        img.fill(ui.Qt.black)
        data = ui.png(img)
        s = dialogs.Send(d, "Help?", "sensitive result", "private notes", data)
        self.assertEqual(s.options(),("Help?", None, False))
        s.add_note.setChecked(True)
        s.add_image.setChecked(True)
        self.assertIn("private notes",s.options()[0])
        self.assertNotIn("sensitive result",s.options()[0])
        self.assertEqual(s.options()[1],data)
        s.prompt.clear()
        self.assertFalse(s.start.isEnabled())

    def test_windows_speech_command_requires_review(self):
        d = self.desk
        with patch.object(core, "windows", return_value="Open Instagram"),patch.object(d,"open_target") as launch:
            d.listen()
            self.wait()
            launch.assert_not_called()
            self.assertEqual(d.input.toPlainText(),"Open Instagram")
            d.submit()
            launch.assert_called_once_with("instagram")

    def wait(self):
        deadline = time.monotonic()+20
        while self.desk.job and time.monotonic()<deadline:
            self.qt.processEvents()
            time.sleep(.015)
        self.assertIsNone(self.desk.job)

    def test_scene_picker(self):
        d = dialogs.Motion(self.desk,dict(start=3,end=120,meshes=["Card","Hand"],rigs={"Rig":["Palm"]}))
        self.assertEqual(d.options()[:3],(3,26,"Rig"))
        d.bone.setCurrentIndex(1)
        self.assertEqual(d.options()[5],"Palm")
        d.mode.setCurrentIndex(1)
        self.assertEqual(d.options()[2:4],("Card","Hand"))
        self.assertTrue(d.options()[-1])

    def test_guide_through_real_interface(self):
        self.desk.input.setPlainText("How do I fix grip drift in Blender?")
        self.desk.submit()
        self.wait()
        self.assertIn("blender-motion-state-inspection",self.desk.last_text)

    @unittest.skipUnless(os.name=="nt" and os.environ.get("GRIDHEX_TEST_OCR")=="1","opt-in Windows OCR check")
    def test_local_ocr(self):
        img = ui.QImage(840,220,ui.QImage.Format_RGB32)
        img.fill(ui.Qt.white)
        p = QPainter(img)
        p.setFont(QFont("Arial",58,700))
        p.drawText(50,140,"GRIDHEX 307")
        p.end()
        self.assertIn("GRIDHEX 307",core.ocr(ui.png(img)).text.upper())


if __name__=="__main__":
    unittest.main()
