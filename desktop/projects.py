"""Per-project settings and evidence from past reviews. No prompt or image retention."""
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import sqlite3
import time

from . import core

RATIOS = ("Any", "9:16", "16:9", "1:1", "4:5")
HINTS = {
    "black": "Check fades and black frames, particularly the last shot.",
    "silence": "Listen to pauses and check the last spoken word.",
    "freeze": "Play through the holds and check for frozen pictures.",
    "aspect": "Check the export canvas against this project’s target.",
    "audio": "Verify audio routing and play back the final mix.",
    "length": "Check the in and out points before exporting.",
    "level": "Measure the mix again before delivery.",
    "error": "Check that the render finished and the file decodes.",
}


@dataclass(frozen=True)
class Project:
    folder: Path
    note: str = ""
    aspect: str = "Any"
    seconds: float = 0.0
    audio: bool = True
    previews: bool = True

    def options(self):
        return dict(aspect=None if self.aspect == "Any" else self.aspect,
                    seconds=self.seconds or None, audio=self.audio, previews=self.previews)


def identity(folder):
    return os.path.normcase(os.path.abspath(os.fspath(folder)))


def tags(rows):
    flags = set()
    for row in rows:
        flags.update(e["kind"] for e in row.get("events", ()) if e["kind"] in HINTS)
        for message in row.get("failed_checks", []) + row.get("review", []):
            msg = message.lower()
            if "aspect" in msg:
                flags.add("aspect")
            elif "duration" in msg:
                flags.add("length")
            elif "audio" in msg or "silence" in msg:
                flags.add("audio")
            elif "peak" in msg or "loudness" in msg:
                flags.add("level")
            else:
                flags.add("error")
    return sorted(flags)


class Shelf:
    """One short transaction per operation. The same database can serve multiple windows."""
    def __init__(self, home=None):
        self.home = Path(home or core.HOME)
        self.home.mkdir(parents=True, exist_ok=True)
        self.path = self.home / "projects-v4.sqlite"
        with self.db() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS projects(
                    id TEXT PRIMARY KEY, folder TEXT NOT NULL, note TEXT NOT NULL,
                    aspect TEXT NOT NULL, seconds REAL NOT NULL, audio INTEGER NOT NULL,
                    previews INTEGER NOT NULL, used INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS checks(
                    id INTEGER PRIMARY KEY, project TEXT NOT NULL REFERENCES projects(id)
                    ON DELETE CASCADE, flags TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS by_project ON checks(project, id);
                CREATE TABLE IF NOT EXISTS settings(name TEXT PRIMARY KEY, value TEXT);
            """)
            db.execute("BEGIN IMMEDIATE")
            if db.execute("INSERT OR IGNORE INTO settings VALUES('imported','1')").rowcount:
                folder, note = core.load_state(self.home)
                if folder:
                    self._save(db, Project(Path(folder), note))

    @contextmanager
    def db(self):
        con = sqlite3.connect(self.path, timeout=4)
        try:
            con.execute("PRAGMA foreign_keys=ON")
            con.execute("PRAGMA secure_delete=ON")
            with con:
                yield con
        finally:
            con.close()

    def _save(self, db, project):
        if (project.aspect not in RATIOS or not project.folder.is_absolute()
                or not math.isfinite(project.seconds) or not 0 <= project.seconds <= 36000
                or len(project.note) > 4000):
            raise ValueError("Check the project folder, ratio, duration and notes.")
        key = identity(project.folder)
        db.execute("""INSERT INTO projects VALUES(?,?,?,?,?,?,?,?)
            ON CONFLICT(id) DO UPDATE SET folder=excluded.folder, note=excluded.note,
            aspect=excluded.aspect, seconds=excluded.seconds, audio=excluded.audio,
            previews=excluded.previews, used=excluded.used""",
            (key, str(project.folder), project.note, project.aspect, project.seconds,
             project.audio, project.previews, time.time_ns()))
        db.execute("INSERT OR REPLACE INTO settings VALUES('active',?)", (key,))

    def save(self, project):
        with self.db() as db:
            self._save(db, project)

    def all(self):
        with self.db() as db:
            return [Project(Path(f), n, a, t, bool(audio), bool(previews))
                    for f,n,a,t,audio,previews in db.execute(
                        "SELECT folder,note,aspect,seconds,audio,previews FROM projects ORDER BY used DESC")]

    def get(self, folder=None, *, select=False):
        with self.db() as db:
            if folder is None:
                row = db.execute("SELECT value FROM settings WHERE name='active'").fetchone()
                if not row:
                    return None
                key = row[0]
            else:
                key = identity(folder)
            row = db.execute("SELECT folder,note,aspect,seconds,audio,previews FROM projects WHERE id=?",
                             (key,)).fetchone()
            if not row:
                return None
            if select:
                db.execute("UPDATE projects SET used=? WHERE id=?", (time.time_ns(), key))
                db.execute("INSERT OR REPLACE INTO settings VALUES('active',?)", (key,))
            return Project(Path(row[0]), *row[1:4], bool(row[4]), bool(row[5]))

    def forget(self, folder):
        with self.db() as db:
            key = identity(folder)
            db.execute("DELETE FROM projects WHERE id=?", (key,))
            db.execute("DELETE FROM settings WHERE name='active' AND value=?", (key,))

    def record(self, project, rows):
        if project is None:
            return
        key = identity(project.folder)
        with self.db() as db:
            db.execute("""INSERT INTO checks(project,flags)
                       SELECT id,? FROM projects WHERE id=?""", (json.dumps(tags(rows)), key))
            db.execute("""DELETE FROM checks WHERE project=? AND id NOT IN
                       (SELECT id FROM checks WHERE project=? ORDER BY id DESC LIMIT 20)""",(key,key))

    def reminders(self, folder):
        with self.db() as db:
            history = db.execute("SELECT flags FROM checks WHERE project=? ORDER BY id DESC LIMIT 10",
                                 (identity(folder),)).fetchall()
        counts = Counter(k for (data,) in history for k in json.loads(data))
        return [f"{n} of {len(history)} reviews   ·   {HINTS[k]}" for k,n in counts.most_common(3)
                if n >= 2 and k in HINTS]


class Watch:
    """Poll only immediate, non-linked movie files. Ignore files present on the first scan."""
    def __init__(self, folder, settle=15):
        self.folder = Path(folder)
        if not self.folder.is_dir() or not self.folder.name:
            raise ValueError("Choose a single project folder to monitor.")
        self.settle = settle
        self.initialized = False
        self.seen = {}
        self.pending = {}

    @staticmethod
    def signature(p):
        st = p.stat()
        return (st.st_size, st.st_mtime_ns)

    def poll(self, now=None):
        now = time.monotonic() if now is None else now
        current = {}
        with os.scandir(self.folder) as entries:
            for index, entry in enumerate(entries):
                if index >= 5000:
                    raise ValueError("Use an export folder with at most 5,000 entries.")
                p = Path(entry.path)
                if p.suffix.lower() not in core.MOVIES or p.name.startswith((".", "~")):
                    continue
                try:
                    if entry.is_file(follow_symlinks=False) and not entry.is_symlink():
                        current[p] = self.signature(p)
                except FileNotFoundError:
                    continue
        if self.initialized:
            for p, sig in current.items():
                if self.seen.get(p) != sig:
                    self.pending[p] = now
        self.initialized = True
        self.seen = current
        self.pending = {p: t for p,t in self.pending.items() if p in current}
        for p, since in self.pending.items():
            if current[p][0] and now - since >= self.settle:
                return p, current[p]
        return None

    def acknowledge(self, p, sig):
        if self.seen.get(p) == sig:
            self.pending.pop(p, None)
