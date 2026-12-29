"""Private, synthetic V4 regressions. Never use account calls, microphone or real projects."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from desktop import core, projects, delivery
from desktop.projects import Shelf, Project, Watch


class Fixture(unittest.TestCase):
    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.folder = Path(t.name)
        self.store = self.folder/"local"
        self.one = Project(self.folder/"Shorts", "Watch fingers", "9:16", 30, True, False)
        self.two = Project(self.folder/"Films", "Keep credits", "16:9", 0, False, True)
        for p in (self.one,self.two):
            p.folder.mkdir()


class Memory(Fixture):
    def test_separate_and_resume(self):
        lib = Shelf(self.store)
        lib.save(self.one)
        lib.save(self.two)
        self.assertEqual(Shelf(self.store).get(),self.two)
        self.assertEqual(lib.get(self.one.folder,select=True),self.one)
        self.assertEqual(Shelf(self.store).get(),self.one)
        self.assertEqual(lib.all(),[self.one,self.two])
        lib.forget(self.one.folder)
        self.assertIsNone(lib.get())
        self.assertEqual(lib.get(self.two.folder),self.two)

    def test_v3_is_imported_only_once(self):
        core.save_state(self.one.folder,"తెలుగు",self.store)
        old = self.store/"workspace.json"
        content = old.read_bytes()
        a = Shelf(self.store)
        self.assertEqual(a.get().note,"తెలుగు")
        a.forget(self.one.folder)
        self.assertFalse(Shelf(self.store).all())
        self.assertEqual(content,old.read_bytes())

    def test_bad_settings_rejected(self):
        lib = Shelf(self.store)
        for profile in (Project(self.folder,seconds=float("nan")),Project(self.folder,aspect="2:3"),
                        Project(self.folder,note="a"*4001),Project(Path("relative"))):
            with self.assertRaises(ValueError):
                lib.save(profile)
        self.assertFalse(lib.all())

    def test_patterns_are_scoped_bounded_and_age_out(self):
        lib = Shelf(self.store)
        lib.save(self.one)
        lib.save(self.two)
        row = {"file":"TOP_SECRET.mp4","events":[{"kind":"black"},{"kind":"black"}]}
        lib.record(self.one,[row,row])
        self.assertFalse(lib.reminders(self.one.folder))
        lib.record(self.one,[row])
        self.assertIn("2 of 2",lib.reminders(self.one.folder)[0])
        self.assertFalse(lib.reminders(self.two.folder))
        self.assertNotIn(b"TOP_SECRET",lib.path.read_bytes())
        for _ in range(22):
            lib.record(self.one,[{}])
        self.assertFalse(lib.reminders(self.one.folder))
        with lib.db() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM checks").fetchone()[0],20)
        lib.forget(self.one.folder)
        with lib.db() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM checks").fetchone()[0],0)

    def test_no_pending_jobs_on_old_or_deleted_files(self):
        p = self.one.folder/"old.mp4"
        p.write_bytes(b"older")
        w = Watch(self.one.folder)
        self.assertIsNone(w.poll(0))
        self.assertIsNone(w.poll(40))
        p.write_bytes(b"new")
        self.assertIsNone(w.poll(41))
        p.write_bytes(b"newest")
        self.assertIsNone(w.poll(54))
        self.assertIsNone(w.poll(60))
        hit = w.poll(70)
        self.assertEqual(hit[0],p)
        w.acknowledge(*hit)
        self.assertIsNone(w.poll(110))
        p.write_bytes(b"replace")
        self.assertIsNone(w.poll(111))
        p.unlink()
        self.assertIsNone(w.poll(131))
        self.assertEqual(w.pending,{})

    def test_watch_skips_temp_and_nested_files(self):
        w = Watch(self.one.folder)
        w.poll(0)
        for name in (".test.mp4","~tmp.mov","test.ps1","zero.mp4","test.mp4.partial"):
            (self.one.folder/name).write_bytes(b"" if name=="zero.mp4" else b"data")
        sub = self.one.folder/"child"
        sub.mkdir()
        (sub/"not-watched.mp4").write_bytes(b"movie")
        w.poll(1)
        self.assertIsNone(w.poll(80))

    def test_both_outputs_and_safe_commands(self):
        for phrase,key in [("make both copies","deliver"),("Convert to 9:16","deliver"),
                           ("check a short","review"),("watch exports","watch"),
                           ("open projects","projects"),("stop watching","stop"),
                           ("make a short and upload","unsupported")]:
            self.assertEqual(core.route(phrase),key)

    def test_review_never_triggers_encoding(self):
        for phrase, action in [("check my latest 9:16 export", "latest"),
                               ("review a widescreen export", "review"),
                               ("export both copies", "deliver")]:
            with self.subTest(phrase=phrase):
                self.assertEqual(core.route(phrase), action)

    def test_conservative_tail_detection(self):
        def row(black, silence):
            return dict(seconds=4.0,fps="25/1",events=[
                {"kind":"black","start":black[0],"end":black[1]},
                {"kind":"silence","start":silence[0],"end":silence[1]}])
        self.assertEqual(delivery.measure_tail(row((3,3.96),(2.8,4))),3)
        for pair in [((0,4),(0,4)),((3,3.5),(3,4)),((3,4),(3,3.8)),((1,4),(1,4)),((3.7,4),(3,4))]:
            self.assertIsNone(delivery.measure_tail(row(*pair)))

    def test_geometry_and_marker_rounding(self):
        self.assertIn("scale=1080:608",delivery.geometry("16:9","9:16"))
        self.assertIn("scale=608:1080",delivery.geometry("9:16","16:9"))
        self.assertIn("scale=1080:1080",delivery.geometry("1:1","1:1"))
        cues = delivery.marker_list({"fps":"25/1","events":[{"kind":"silence","start":3},
                                                           {"kind":"freeze","start":3.001}]})
        self.assertEqual(cues,[[76,"FREEZE + SILENCE  3.00s"]])


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"media dependencies required")
class Exports(Fixture):
    def movie(self):
        movie = self.folder/"original.mp4"
        core.process(["ffmpeg","-nostdin","-v","error","-n","-f","lavfi","-i",
                      "testsrc2=size=320x180:duration=4:rate=25","-f","lavfi","-i",
                      "sine=frequency=330:duration=3:sample_rate=48000",
                      "-vf","drawbox=enable='gte(t,3)':x=0:y=0:w=iw:h=ih:color=black:t=fill",
                      "-af","volume=-10dB,apad=pad_dur=1","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac",movie])
        return movie

    def test_new_files_ratio_audio_trim_and_recheck(self):
        p = self.movie()
        old = hashlib.sha256(p.read_bytes()).hexdigest()
        r = delivery.deliver(p,"Both",True,True,False,base=self.folder/"copies")
        self.assertEqual(r.title,"Copies verified",r.text)
        folder = r.report.parent
        self.assertEqual(len(list(folder.glob("*.mp4"))),2)
        checks = list(folder.glob("Check-*/*/review.json"))
        self.assertEqual(len(checks),2)
        for check in checks:
            row = json.loads(check.read_text(encoding="utf8"))["files"][0]
            self.assertEqual(row["state"],"pass")
            self.assertAlmostEqual(float(row["seconds"]),3,places=1)
            self.assertLess(abs(float(row["lufs_i"])+16),1)
            self.assertEqual(row["encoded_size"],list(delivery.SIZES[row["display_aspect"]]))
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),old)

    def test_defaults_keep_ending(self):
        p = self.movie()
        r = delivery.deliver(p,"1:1",base=self.folder/"copies")
        self.assertEqual(r.title,"Check 1:1")
        self.assertIn("4.0 s",r.text)
        self.assertTrue(r.samples)
        self.assertIn('controls',r.report.read_text(encoding="utf8"))

    def test_changed_source_denied_before_launch(self):
        p = self.movie()
        r = core.review([p],base=self.folder/"review")
        self.assertIsNotNone(r.timeline_input)
        p.write_bytes(b"replaced")
        with self.assertRaisesRegex(ValueError,"changed"):
            delivery.timeline(*r.timeline_input,base=self.folder/"copies")

    @unittest.skipUnless(os.environ.get("GRIDHEX_TEST_TIMELINE")=="1","optional Blender integration")
    def test_scene_saved_then_reopened(self):
        p = self.movie()
        r = core.review([p],base=self.folder/"review")
        dest,info = delivery.timeline(*r.timeline_input,base=self.folder/"copies")
        self.assertTrue(dest.is_file())
        self.assertEqual(info["strips"],2)
        self.assertEqual(info["frames"],100)
        self.assertEqual(info["markers"][0][0],76)


try:
    if os.name!="nt" and not os.environ.get("DISPLAY"):
        os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
    from desktop import app as ui, dialogs
except ImportError:
    ui = None


@unittest.skipIf(ui is None,"desktop environment required")
class Panel(Fixture):
    @classmethod
    def setUpClass(cls):
        cls.qt = ui.application()

    def setUp(self):
        super().setUp()
        self.shelf = Shelf(self.store)
        self.shelf.save(self.one)
        self.shelf.save(self.two)
        self.d = ui.Desk(self.shelf)
        self.d.setAttribute(ui.Qt.WA_DontShowOnScreen)
        self.d.show()
        self.qt.processEvents()

    def tearDown(self):
        self.d.close()
        self.d.deleteLater()
        self.qt.processEvents()

    def test_switch_clears_input_and_separates_profiles(self):
        self.assertEqual(self.d.note,self.two.note)
        self.d.input.setPlainText("Do not carry this to another project")
        self.d.switch(self.one.folder)
        self.assertEqual(self.d.input.toPlainText(),"")
        self.assertEqual(self.d.note,self.one.note)
        self.assertEqual(self.d.profile,self.one)
        dlg = dialogs.Review(self.d,[self.one.folder/"video.mp4"],None,self.d.profile)
        self.assertEqual(dlg.options(),self.one.options())
        dlg = dialogs.Review(self.d,[self.one.folder/"video.mp4"],"16:9",self.d.profile)
        self.assertEqual(dlg.options()["aspect"],"16:9")

    def test_no_level_or_trim_by_default(self):
        dlg = dialogs.Delivery(self.d,self.one.folder/"movie.mp4","Both",False)
        self.assertEqual(dlg.options(),("Both",False,False,False))
        with patch.object(dialogs.Delivery,"exec",return_value=0),patch.object(delivery,"deliver") as make:
            p = self.one.folder/"video.mp4"
            p.touch()
            self.d.attach([p])
            self.d.act("deliver")
            make.assert_not_called()

    def test_auto_check_stays_local_and_does_not_overwrite_composer(self):
        self.d.input.setPlainText("Continue writing")
        with patch.object(dialogs.WatchFolder,"exec",return_value=1):
            self.d.toggle_watch()
        self.d.watcher.settle = 0
        p = self.two.folder/"new.mp4"
        p.write_bytes(b"fixture")
        report = self.folder/"index.html"
        report.touch()
        report.with_name("review.json").write_text('{"files":[{"state":"pass"}]}',encoding="utf8")
        with patch.object(core,"ask") as online,patch.object(core,"review",return_value=core.Result("pass","",report=report)) as local:
            self.d.poll_watch()
            end = time.monotonic()+5
            while self.d.job and time.monotonic() < end:
                self.qt.processEvents()
                time.sleep(.005)
            self.assertIsNone(self.d.job)
            self.d.poll_watch()
            local.assert_called_once_with([p],**self.two.options())
            online.assert_not_called()
            self.assertEqual(self.d.input.toPlainText(),"Continue writing")
            self.assertEqual(self.d.watched_report,report)
        self.d.switch(self.one.folder)
        self.assertIsNone(self.d.watcher)
        self.assertIsNone(self.d.watched_report)
