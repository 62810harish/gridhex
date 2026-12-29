"""Project panel and local export jobs, shared by the desktop launcher and Send To."""
from dataclasses import replace
import json
from pathlib import Path
import sqlite3
import re

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from . import dialogs, projects, core, delivery

STORAGE_ERRORS = (OSError, ValueError, sqlite3.Error)


def local_review(paths, opts, shelf, profile):
    result = core.review(paths, **opts)
    if profile is not None and shelf:
        try:
            data = json.loads(result.report.with_name("review.json").read_text(encoding="utf8"))
            shelf.record(profile, data["files"])
            hints = shelf.reminders(profile.folder)
            if hints:
                result = replace(result, text=result.text+"\n\nRecurring in this project\n"+"\n".join(hints))
        except STORAGE_ERRORS as exc:
            result = replace(result, text=result.text+f"\nHistory could not be saved. {exc}")
    return result


class Workspace:
    def init_workspace(self, shelf):
        self.watcher = self.shelf = self.folder = self.profile = None
        self.note = ""
        self.storage_error = ""
        self.timer = QTimer(self)
        self.timer.setInterval(5000)
        self.timer.timeout.connect(self.poll_watch)
        try:
            self.shelf = shelf or projects.Shelf()
            self.profile = self.shelf.get()
            if self.profile:
                self.folder, self.note = self.profile.folder, self.profile.note
        except STORAGE_ERRORS as exc:
            self.storage_error = str(exc)
            self.shelf = None

    def refresh_project(self):
        name = self.folder.name if self.folder else "Choose folder"
        self.project.setText("  "+self.project.fontMetrics().elidedText(name, Qt.ElideMiddle, 127))
        self.project.setToolTip(str(self.folder) if self.folder else "Choose a project folder")

    def switch(self, path):
        path = Path(path).absolute()
        if self.job:
            return False
        self.stop_watch()
        self.note = ""
        self.profile = None
        try:
            if self.shelf:
                self.profile = self.shelf.get(path,select=True)
        except STORAGE_ERRORS as e:
            self.error(e)
            return False
        self.folder = path
        self.clear()
        self.input.clear()
        self.refresh_project()
        lines = [str(path)]
        if self.profile:
            self.note = self.profile.note
            lines += [f"Review ratio   {self.profile.aspect}", self.note, *self.hints()]
        else:
            lines.append("Select Project settings to remember this folder and its targets.")
        if not path.is_dir():
            lines.append("Folder unavailable. Reconnect the drive to use this project.")
        self.show_result(core.Result("Project selected", "\n".join(line for line in lines if line)))
        return True

    def choose_folder(self):
        if self.job:
            return False
        raw = QFileDialog.getExistingDirectory(self,"Choose project",str(self.folder or Path.home()))
        return bool(raw) and self.switch(raw)

    def ensure_folder(self):
        return (self.folder and self.folder.is_dir()) or self.choose_folder()

    def saved_projects(self):
        if self.job:
            return
        if not self.shelf:
            return self.error(self.storage_error)
        try:
            choices = self.shelf.all()
        except STORAGE_ERRORS as e:
            return self.error(e)
        if not choices:
            self.show_result(core.Result("No saved projects yet", "Choose a folder and open Project settings. Each saved project keeps its own targets."))
            return
        dlg = dialogs.Projects(self,choices)
        if dlg.exec() and dlg.items.currentRow() >= 0:
            self.switch(choices[dlg.items.currentRow()].folder)

    def hints(self):
        try:
            return self.shelf.reminders(self.folder) if self.profile and self.shelf else []
        except STORAGE_ERRORS:
            return []

    def notes(self):
        if self.job or not self.ensure_folder():
            return False
        if not self.shelf:
            self.error(self.storage_error)
            return False
        dlg = dialogs.Notes(self,self.profile or projects.Project(self.folder))
        if not dlg.exec():
            return False
        try:
            profile = dlg.value()
            self.shelf.save(profile)
            self.stop_watch()
            self.profile, self.note = profile, profile.note
            lines = [str(self.folder), self.note, *self.hints()]
            self.show_result(core.Result("Saved on this PC","\n\n".join(filter(None,lines))))
            return True
        except STORAGE_ERRORS as e:
            self.error(e)
            return False

    def forget(self):
        if self.job or not self.folder:
            return
        if QMessageBox.question(self,"Forget project",
                f"Clear the V4 settings and review patterns for {self.folder.name}? Original files, reports and any V3 backup stay intact.",
                QMessageBox.Yes|QMessageBox.Cancel,QMessageBox.Cancel) != QMessageBox.Yes:
            return
        try:
            if self.shelf:
                self.shelf.forget(self.folder)
            else:
                raise ValueError(self.storage_error)
        except STORAGE_ERRORS as e:
            return self.error(e)
        self.stop_watch()
        self.note, self.folder, self.profile = "", None, None
        self.refresh_project()
        self.clear()
        self.input.clear()
        self.show_result(core.Result("Project forgotten","Other projects and files are unchanged."))

    def toggle_watch(self):
        if self.watcher:
            self.stop_watch()
            return
        if self.job or not self.ensure_folder():
            return
        if not self.profile and not self.notes():
            return
        if not dialogs.WatchFolder(self,self.profile).exec():
            return
        try:
            watcher = projects.Watch(self.folder)
            watcher.poll()
        except STORAGE_ERRORS as exc:
            self.error(exc)
            return
        self.watcher = watcher
        self.timer.start()
        self.monitor.setText("  Stop watching")
        self.state.setText("●   Watching exports")
        self.show_result(core.Result("Watching exports", str(self.folder)+
            "\nNew and changed movies are checked locally. Switching projects, changing settings or closing Desk stops the watch."))

    def stop_watch(self):
        self.timer.stop()
        self.watch_result.hide()
        self.watched_report = None
        self.watcher = None
        self.monitor.setText("  Watch exports")
        self.state.setText("●   Local tools")

    def poll_watch(self):
        if not self.watcher or self.job or QApplication.activeModalWidget():
            return
        try:
            ready = self.watcher.poll()
        except STORAGE_ERRORS as e:
            self.stop_watch()
            return self.error(e)
        if not ready:
            return
        item, sig = ready
        watcher, profile = self.watcher, self.profile
        watcher.acknowledge(item, sig)

        def check():
            if not item.is_file() or item.is_symlink() or projects.Watch.signature(item)!=sig:
                raise ValueError("Export is changing. Waiting for a stable copy.")
            result = core.review([item], **profile.options())
            if projects.Watch.signature(item)!=sig:
                raise ValueError("File changed during review. Waiting for the next stable version.")
            data = json.loads(result.report.with_name("review.json").read_text(encoding="utf8"))
            self.shelf.record(profile, data["files"])
            return result

        def finished(result):
            if self.watcher is not watcher:
                return
            self.watched_report = result.report
            self.watch_result.show()
            self.watch_result.setToolTip(result.title+"\n"+str(result.report))
            self.state.setText("●   Watching   ·   "+result.title.split("    /")[0])
            if not self.paths and not self.matches and not self.image and not self.input.toPlainText().strip():
                self.show_result(result)
        self.begin("Checking new export", check, finished)

    def deliver(self,text):
        if not (len(self.paths)==1 and self.paths[0].suffix.lower() in core.MOVIES):
            if not self.choose("review"):
                return
            if len(self.paths)!=1:
                return self.error("Select one video for delivery. Check export can review a batch.")
        path = self.paths[0]
        profile = self.profile if self.folder and path.is_relative_to(self.folder) else None
        preset = core.ratio(text) or (profile.aspect if profile and profile.aspect!="Any" else "9:16")
        if re.search(r"\bboth\b",text,re.I) or ("9:16" in text and "16:9" in text):
            preset = "Both"
        previews = profile.previews if profile else True
        dlg = dialogs.Delivery(self,path,preset,previews)
        if dlg.exec():
            opts = dlg.options()
            self.begin("Making copies",lambda update:delivery.deliver(path,*opts,progress=update),progress=True)
