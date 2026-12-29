"""GridHex Desk for Windows. All input and attachments are user initiated."""
import base64
from pathlib import Path
import subprocess
import sys

from PySide6.QtCore import Qt, QUrl, QThread, Signal, QBuffer, QIODevice, QTimer
from PySide6.QtGui import (QPainter, QDesktopServices, QIcon, QImage, QImageReader, QKeySequence, QShortcut,
                           QPixmap, QPalette, QColor)
from PySide6.QtWidgets import (QApplication, QWidget, QFileDialog, QMessageBox, QPlainTextEdit,
                               QListWidget, QSizePolicy, QStyleFactory)
from . import core, dialogs, workspace
from .style import STYLE, Wave, box, button, label, frame, logo, draw_svg


def mark():
    source = (core.ROOT/"desktop/GridHex.svg").read_text(encoding="utf8").split('<g id="GridHex"')[0]
    data = (source.replace("0 0 696 130","-6 0 130 130")+"</svg>").encode()
    return QIcon(draw_svg(data,128,128))


def application():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("GridHex Desk")
    app.setStyle(QStyleFactory.create("Fusion"))
    palette = app.palette()
    palette.setColor(QPalette.PlaceholderText, QColor("#9ba2af"))
    palette.setColor(QPalette.Window, QColor("#14161b"))
    palette.setColor(QPalette.Base, QColor("#202329"))
    palette.setColor(QPalette.Text, QColor("#fafafa"))
    palette.setColor(QPalette.WindowText, QColor("#fafafa"))
    palette.setColor(QPalette.Highlight, QColor("#994b2a"))
    app.setPalette(palette)
    app.setStyleSheet(STYLE)
    app.setWindowIcon(mark())
    return app


def png(image):
    if image.isNull():
        raise ValueError("No usable image. Take a snip with Win + Shift + S, then paste it here.")
    if max(image.width(),image.height())>3800:
        image = image.scaled(3800,3800,Qt.KeepAspectRatio,Qt.SmoothTransformation)
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    if not image.save(buf,"PNG"):
        raise ValueError("Could not prepare the image.")
    return bytes(buf.data())


def filmstrip(samples):
    """Create a labeled review image from one clip's already-approved previews."""
    frames = [(stamp,QImage.fromData(base64.b64decode(encoded))) for stamp,encoded in samples]
    width = max(184,max(f.width() for _,f in frames)+6)
    height = max(f.height() for _,f in frames)
    sheet = QImage(width*len(samples),height+38,QImage.Format_RGB32)
    sheet.fill(QColor("#111317"))
    painter = QPainter(sheet)
    try:
        painter.setPen(QColor("#f7f8fc"))
        font = painter.font()
        font.setPixelSize(19)
        painter.setFont(font)
        for i,(stamp,frame) in enumerate(frames):
            if frame.isNull():
                return None
            painter.drawImage(i*width+(width-frame.width())//2,(height-frame.height())//2,frame)
            painter.drawText(i*width+(width-76)//2,height+25,f"{stamp} s")
    finally:
        painter.end()
    return png(sheet)


class Worker(QThread):
    update = Signal(str)

    def __init__(self, fn, parent, progress=False):
        super().__init__(parent)
        self.fn = fn
        self.progress = progress
        self.result = None
        self.error = None

    def run(self):
        try:
            self.result = self.fn(self.update.emit) if self.progress else self.fn()
        except Exception as exc:
            self.error = str(exc) or type(exc).__name__


class Composer(QPlainTextEdit):
    attach = Signal(object)
    submitted = Signal()

    def insertFromMimeData(self, data):
        if data.hasImage() or data.hasUrls():
            self.attach.emit(data)
        elif data.hasText():
            self.insertPlainText(data.text())

    def keyPressEvent(self,event):
        if event.key() in (Qt.Key_Return,Qt.Key_Enter) and not event.modifiers():
            self.submitted.emit()
        else:
            super().keyPressEvent(event)


class Desk(workspace.Workspace, QWidget):
    def __init__(self, shelf=None):
        super().__init__()
        self.setObjectName("desk")
        self.setWindowTitle("GridHex Desk   ·   ECC 4")
        self.setAcceptDrops(True)
        self.job = self.scene = self.report = self.image = None
        self.sheet = None
        self.paths = []
        self.matches = ()
        self.last_text = ""
        self.init_workspace(shelf)
        self.watched_report = None
        self.resize(1040,735)
        self.setMinimumSize(880, 645)
        outer = box(self,0,0,True)
        side = frame("side")
        side.setFixedWidth(221)
        outer.addWidget(side)
        rail = box(side,16,1)
        rail.addSpacing(8)
        rail.addWidget(logo())
        rail.addSpacing(16)
        rail.addWidget(label("WORKSPACE","section"))
        rail.addSpacing(5)
        self.project = button("",self.choose_folder,"folder","nav")
        rail.addWidget(self.project)
        rail.addWidget(button("Saved projects",self.saved_projects,"book","nav"))
        rail.addWidget(button("Project settings",self.notes,"notes","nav"))
        self.monitor = button("Watch exports", self.toggle_watch, "pulse", "nav")
        rail.addWidget(self.monitor)
        rail.addWidget(button("Review folder",lambda:self.open_target("reports"),"film","nav"))
        rail.addWidget(button("Forget project",self.forget,"close","nav"))
        rail.addSpacing(13)
        rail.addWidget(label("APPS","section"))
        rail.addSpacing(5)
        for key, cap, glyph in [("blender","Blender","cube"), ("studio","YouTube Studio","yt"),
                                ("instagram","Instagram","ig"), ("github","GridHex GitHub","git")]:
            rail.addWidget(button(cap,lambda k=key:self.open_target(k),glyph,"nav"))
        rail.addStretch()
        rail.addWidget(button("Check staged files",lambda:self.act("audit"),"git","nav"))
        rail.addWidget(button("Workflow library",lambda:self.open_target("library"),"book","nav"))
        rail.addWidget(button("Check tools",lambda:self.act("doctor"),"pulse","nav"))
        rail.addSpacing(5)
        rail.addWidget(label("  ECC    /    04","section"))
        self.refresh_project()

        body = box(None,30,14)
        outer.addLayout(body,1)
        heading = box(horizontal=True)
        title = box(space=3)
        title.addWidget(label("DESKTOP ASSISTANT","orange"))
        title.addWidget(label("What are we working on?","heading"))
        heading.addLayout(title)
        heading.addStretch()
        heading.addWidget(Wave(),1)
        body.addLayout(heading)

        panel = frame("bar")
        editor = box(panel,15,6)
        self.input = Composer()
        self.input.setObjectName("composer")
        self.input.setPlaceholderText("Try “Make both copies” or “Check my latest reel”")
        self.input.setAccessibleName("Request")
        self.input.setFixedHeight(56)
        self.input.submitted.connect(self.submit)
        self.input.attach.connect(self.from_mime)
        editor.addWidget(self.input)
        self.chip = button("",self.remove_selection,"close","nav")
        self.chip.hide()
        editor.addWidget(self.chip)
        controls = box(horizontal=True,space=7)
        self.add = button("Attach",self.choose,"plus",tip="Choose a video, Blender scene or image")
        self.paste = button("Paste snip",self.paste_image,"camera",tip="Take a snip with Win + Shift + S, then paste")
        self.mic = button("",self.listen,"mic",tip="Dictate once with Windows Speech. Review before running.")
        self.ai = button("Ask Codex",self.ask,"star",tip="Review exactly what to send")
        self.go = button("Run locally",self.submit,"send","primary","Run the local request  ·  Enter")
        for b in (self.add,self.paste,self.mic):
            controls.addWidget(b)
        controls.addStretch()
        for b in (self.ai,self.go):
            controls.addWidget(b)
        editor.addLayout(controls)
        body.addWidget(panel)
        row = box(horizontal=True,space=10)
        self.tiles = []
        for key, title, glyph in [("review","Check export","film"),("deliver","Make copies","copy"),
                                  ("scene","Inspect 3D","cube"),("ocr","Read image","camera"),("find","Find files","lens")]:
            tile = button(title, lambda k=key:self.act(k),glyph,"tile")
            row.addWidget(tile,1)
            self.tiles.append(tile)
        body.addLayout(row)

        out = frame("out")
        res = box(out,17,8)
        header = box(horizontal=True)
        self.status = label("Ready","sub")
        self.status.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Preferred)
        header.addWidget(self.status,1)
        self.copy = button("Copy",self.copy_text,"copy")
        self.copy.hide()
        header.addWidget(self.copy)
        self.marker_input = self.linked_scene = None
        self.markers = button("Timeline",self.make_timeline,"film",tip="Create a new Blender sequence with review markers")
        self.markers.hide()
        header.addWidget(self.markers)
        self.follow = button("",self.follow_result)
        self.follow.hide()
        header.addWidget(self.follow)
        res.addLayout(header)
        line = box(horizontal=True,space=12)
        self.preview = label("")
        self.preview.setAlignment(Qt.AlignTop)
        self.preview.setCursor(Qt.PointingHandCursor)
        self.preview.mousePressEvent = lambda ev: dialogs.enlarge(self, self.image or self.sheet)
        self.preview.hide()
        line.addWidget(self.preview)
        self.output = QPlainTextEdit()
        self.output.setAccessibleName("Result")
        self.output.setObjectName("readout")
        self.output.setReadOnly(True)
        self.output.setMinimumHeight(42)
        self.output.setPlainText("Drop in a video to check it or make vertical and widescreen copies. Your original stays intact.\n\n"
                                 "For help with another app, press Win + Shift + S, select an area and paste it here. "
                                 "Read the text locally or ask Codex to review the image.")
        line.addWidget(self.output,1)
        res.addLayout(line,1)
        self.listing = QListWidget()
        self.listing.setMinimumHeight(53)
        self.listing.itemActivated.connect(lambda *_:self.choose_match())
        self.listing.hide()
        res.addWidget(self.listing,2)
        body.addWidget(out,1)
        footer = box(horizontal=True)
        self.state = label("●   Local tools","on")
        footer.addWidget(self.state)
        self.watch_result = button("Last check",lambda:self.open_target("watched"),kind="nav")
        self.watch_result.hide()
        footer.addWidget(self.watch_result)
        footer.addStretch()
        self.pin = button("Keep on top",self.pin_window,kind="nav")
        self.pin.setCheckable(True)
        footer.addWidget(self.pin)
        footer.addStretch()
        footer.addWidget(label("Enter to run     /     Shift + Enter for a new line","muted"))
        body.addLayout(footer)
        if self.profile:
            self.show_result(core.Result("Resumed "+self.folder.name,
                "\n".join([str(self.folder),self.note,*self.hints()])))
        if self.storage_error:
            self.error(self.storage_error)
        self.input.setFocus()
        self.keys = []
        for seq, callback in [("Ctrl+O",self.choose), ("Ctrl+L",self.input.setFocus),
                              ("Ctrl+Shift+V",self.paste_image),("Ctrl+Return",self.ask)]:
            key = QShortcut(QKeySequence(seq),self)
            key.activated.connect(callback)
            self.keys.append(key)

    def pin_window(self):
        enabled = self.pin.isChecked()
        self.setWindowFlag(Qt.WindowStaysOnTopHint,enabled)
        self.show()
        self.pin.setText("Unpin" if enabled else "Keep on top")

    def open_target(self,key):
        try:
            if key in core.SITES:
                dest = QUrl(core.SITES[key])
            elif key=="blender":
                scripts = str(core.SCRIPTS)
                if scripts not in sys.path:
                    sys.path.insert(0,scripts)
                from studio import get_blender
                exe = get_blender()
                if not exe:
                    raise ValueError("Blender was not found.")
                args = [exe,"--disable-autoexec"]
                if len(self.paths)==1 and self.paths[0].suffix.lower()==".blend":
                    if not self.trust(self.paths[0]):
                        return
                    args.append(str(self.paths[0]))
                subprocess.Popen(args, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                return
            else:
                if key=="folder":
                    if not self.ensure_folder():
                        return
                    path = self.folder
                elif key=="reports":
                    core.REVIEWS.mkdir(exist_ok=True)
                    path = core.REVIEWS
                elif key=="library":
                    path = core.ROOT/"GridHex ECC Library.html"
                elif key=="watched" and self.watched_report:
                    path = self.watched_report
                elif key=="report" and self.report:
                    path = self.report
                elif key=="match" and self.matches:
                    path = self.matches[max(0,self.listing.currentRow())].parent
                else:
                    return
                if not path.exists():
                    raise ValueError("Folder or report no longer exists.")
                dest = QUrl.fromLocalFile(str(path))
            if not QDesktopServices.openUrl(dest):
                raise ValueError("The default application could not open this item.")
        except (OSError,ValueError) as e:
            self.error(e)

    def remove_selection(self):
        self.clear()
        self.show_result(core.Result("Selection cleared", "Drop in a new file or enter your request."))

    def clear(self):
        self.sheet = None
        self.paths = []
        self.image = None
        self.chip.hide()
        self.preview.clear()
        self.preview.hide()

    def choose(self, kind=None):
        filters = {"scene":"Scene (*.blend)", "review":"Video (*.mp4 *.mov *.mkv *.m4v *.webm *.avi)",
                   "ocr":"Image (*.jpg *.jpeg *.png *.bmp *.webp)"}
        pattern = filters.get(kind,"Project files (*.mp4 *.mov *.mkv *.m4v *.webm *.avi *.blend *.jpg *.jpeg *.png *.bmp *.webp)")
        paths,_ = QFileDialog.getOpenFileNames(self,"Attach local files",str(self.folder or Path.home()),pattern)
        return bool(paths) and self.attach([Path(p) for p in paths])

    def attach(self,paths):
        if self.job or not paths:
            return False
        try:
            paths = list(dict.fromkeys(p.resolve(strict=True) for p in paths))
            if any(not p.is_file() for p in paths):
                raise ValueError("Select files. Use Choose folder to set the project.")
            if len(paths)>80:
                raise ValueError("Choose up to 80 clips per review.")
            if len(paths)==1 and paths[0].suffix.lower() in core.STILLS:
                r = QImageReader(str(paths[0]))
                r.setAutoTransform(True)
                return self.attach_image(r.read(),paths[0].name)
            if not (all(p.suffix.lower() in core.MOVIES for p in paths) or
                    len(paths)==1 and paths[0].suffix.lower()==".blend"):
                raise ValueError("Attach a single scene or image, or a group of videos. Other assets can be shown in Explorer.")
            self.clear()
            self.paths = paths
            self.indicate(paths[0].name if len(paths)==1 else f"{len(paths)} videos")
            return True
        except (OSError,ValueError) as e:
            self.error(e)
            return False

    def indicate(self,text):
        self.show_result(core.Result("Selection ready",
            "Choose Read image for local text recognition. For a visual review, choose Ask Codex and include the image."
            if self.image else "Press Enter with an empty request to inspect this selection."))
        self.chip.setText("  "+self.chip.fontMetrics().elidedText(text,Qt.ElideMiddle,430)+"     ·     Remove")
        self.chip.setToolTip(text)
        self.chip.show()

    def attach_image(self,image,cap="Pasted image"):
        try:
            data = png(image)
            self.clear()
            self.image = data
            self.indicate(cap)
            self.preview.setToolTip("Click to enlarge the selected image.")
            self.preview.setPixmap(QPixmap.fromImage(image).scaled(170,125,Qt.KeepAspectRatio,Qt.SmoothTransformation))
            self.preview.show()
            return True
        except ValueError as e:
            self.error(e)
            return False

    def paste_image(self):
        if not self.job:
            self.attach_image(QApplication.clipboard().image())

    def from_mime(self,data):
        if self.job:
            return
        if data.hasUrls():
            paths = [Path(u.toLocalFile()) for u in data.urls() if u.isLocalFile()]
            if paths:
                self.attach(paths)
            else:
                self.input.insertPlainText(data.text())
        elif data.hasImage():
            self.attach_image(QImage(data.imageData()))

    def dragEnterEvent(self,event):
        if not self.job and (event.mimeData().hasUrls() or event.mimeData().hasImage()):
            event.acceptProposedAction()

    def dropEvent(self,event):
        self.from_mime(event.mimeData())
        event.acceptProposedAction()


    def submit(self):
        if self.job:
            return
        text = self.input.toPlainText().strip()
        if text:
            self.act(core.route(text))
        elif self.image:
            self.act("ocr")
        elif self.paths:
            self.act("scene" if self.paths[0].suffix.lower()==".blend" else "review")
        else:
            self.show_result(core.Result("Try a local command",
                "Check my latest reel\nFind Both Hands\nRead screenshot\nOpen YouTube Studio\nCheck staged files\nHow do I fix a sliding hand?"))

    def act(self,key):
        if self.job:
            return
        text = self.input.toPlainText().strip()
        if key=="unsupported":
            self.show_result(core.Result("No action taken","Desk can check your files or open an app. Publishing, deletion and arbitrary commands are not available here."))
        elif key=="projects":
            self.saved_projects()
        elif key=="watch":
            if not self.watcher:
                self.toggle_watch()
        elif key=="stop":
            self.stop_watch()
        elif key=="deliver":
            self.deliver(text)
        elif key=="doctor":
            self.begin("Checking local tools",core.doctor)
        elif key=="guide":
            self.begin("Looking up a workflow",lambda:core.guide(text))
        elif key=="audit" and self.ensure_folder():
            self.begin("Checking staged changes",lambda:core.audit(self.folder))
        elif key in ("find","latest") and self.ensure_folder():
            query = text if core.route(text)=="find" or core.route(text)=="guide" else ""
            self.begin("Finding project files",lambda:core.inventory(self.folder,query,newest=key=="latest"),
                       self.newest if key=="latest" else None)
        elif key=="ocr":
            if not self.image and not self.choose("ocr"):
                return
            self.begin("Reading with Windows OCR",lambda:core.ocr(self.image))
        elif key=="review":
            if not (self.paths and self.paths[0].suffix.lower() in core.MOVIES) and not self.choose("review"):
                return
            paths = self.paths[:]
            profile = self.profile if self.profile and all(p.is_relative_to(self.folder) for p in paths) else None
            dlg = dialogs.Review(self,paths,core.ratio(text),profile,self.hints() if profile else [])
            if dlg.exec():
                opts = dlg.options()
                self.begin("Checking video and sound",lambda:workspace.local_review(paths,opts,self.shelf,profile))
        elif key=="scene":
            if not (len(self.paths)==1 and self.paths[0].suffix.lower()==".blend") and not self.choose("scene"):
                return
            path = self.paths[0]
            if self.trust(path):
                self.begin("Inspecting the Blender scene",lambda:core.inspect_scene(path))
        else:
            self.open_target(key)

    def trust(self,path):
        return QMessageBox.question(self,"Trusted Blender file?",
            f"Open this scene with Blender automatic scripts disabled?\n\n{path}\n\nOnly continue for a scene you trust.",
            QMessageBox.Yes|QMessageBox.Cancel,QMessageBox.Cancel)==QMessageBox.Yes

    def newest(self,result):
        self.show_result(result)
        if self.attach(list(result.matches)):
            self.act("review")

    def choose_match(self):
        if self.job or not self.matches:
            return
        p = self.matches[max(0,self.listing.currentRow())]
        if p.suffix.lower() not in core.MOVIES|core.STILLS|{".blend"}:
            return self.open_target("match")
        if self.attach([p]):
            self.input.clear()
            self.show_result(core.Result("Ready to inspect",str(p)+"\n\nPress Enter to check the selection."))

    def listen(self):
        def put_words(text):
            self.input.setPlainText(text)
            self.input.setFocus()
            self.state.setText("●   Check the words, then press Enter")
        self.begin("Listening for one phrase",lambda:core.windows("voice"),put_words)

    def ask(self):
        if self.job:
            return
        note = self.note if self.folder and all(p.is_relative_to(self.folder) for p in self.paths) else ""
        dlg = dialogs.Send(self,self.input.toPlainText().strip(),self.last_text,note,self.image or self.sheet)
        if dlg.exec():
            opts = dlg.options()
            self.begin("Waiting for Codex",lambda:core.ask(*opts))

    def begin(self,title,work,callback=None,progress=False):
        if self.job:
            return
        self.state.setText("●   "+title+"…")
        self.busy(True)
        self.job = Worker(work,self,progress)
        self.job.update.connect(self.job_progress)
        self.job.finished.connect(lambda:self.done(callback))
        self.job.start()

    def job_progress(self,message):
        self.state.setText("●   "+message)

    def busy(self,value):
        for obj in [self.input,self.ai,self.go,self.mic,self.add,self.paste,self.chip,
                    self.monitor,self.follow,self.markers,self.listing,*self.tiles]:
            obj.setEnabled(not value)

    def done(self,callback):
        prev = self.job
        self.job = None
        self.busy(False)
        self.state.setText("●   Watching exports" if self.watcher else "●   Local tools")
        if prev.error:
            self.error(prev.error)
        else:
            (callback or self.show_result)(prev.result)
        prev.deleteLater()

    def show_result(self,result):
        self.report, self.scene, self.matches = result.report, result.scene, result.matches
        self.marker_input, self.linked_scene = result.timeline_input, result.linked_scene
        self.markers.setVisible(bool(self.marker_input or self.linked_scene))
        self.markers.setText("  Open scene" if self.linked_scene else "  Timeline")
        self.markers.setToolTip("Open verified review scene in Blender" if self.linked_scene else "Create a new linked Blender sequence with review markers")
        if result.report:
            self.sheet = filmstrip(result.samples) if result.samples else None
            if self.sheet:
                self.preview.setPixmap(QPixmap.fromImage(QImage.fromData(self.sheet)).scaled(
                    186,100,Qt.KeepAspectRatio,Qt.SmoothTransformation))
                self.preview.setToolTip("Click to enlarge sampled frames.")

        self.status.setText(self.status.fontMetrics().elidedText(result.title,Qt.ElideMiddle,max(248,self.width()-620)))
        self.status.setToolTip(result.title)
        self.output.setPlainText(result.text)
        self.last_text = result.title+"\n"+result.text
        self.copy.show()
        self.listing.clear()
        self.listing.setVisible(bool(self.matches))
        self.preview.setVisible(bool(self.image or self.sheet) and not self.matches)
        if self.matches:
            self.listing.addItems([str(p.relative_to(self.folder)) for p in self.matches])
            self.listing.setCurrentRow(0)
        self.follow.setVisible(bool(self.report or self.scene or self.matches))
        self.follow.setText("Open report ↗" if self.report else "Measure motion" if self.scene else "Use selection")

    def make_timeline(self):
        if self.job:
            return
        if self.linked_scene:
            from studio import get_blender
            try:
                exe = get_blender()
                if not exe or not self.linked_scene.is_file():
                    return self.error("Blender or the saved scene is unavailable.")
                subprocess.Popen([exe,"--disable-autoexec",str(self.linked_scene)],
                                 creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            except OSError as exc:
                self.error(exc)
        elif self.marker_input:
            from .delivery import timeline
            source = self.marker_input
            report = self.report
            def completed(pair):
                dest,info = pair
                cues = "\n".join(f"Frame {frame}   ·   {name}" for frame,name in info["markers"][:30])
                self.show_result(core.Result("Timeline verified", f"{dest}\n\n{cues}\n\nKeep the original movie in place. The Blender file links to it.",
                                             report=report, linked_scene=dest))
            self.begin("Building a Blender timeline", lambda:timeline(*source), completed)

    def follow_result(self):
        if self.report:
            self.open_target("report")
        elif self.scene:
            path,info = self.scene
            dlg = dialogs.Motion(self, info)
            if dlg.exec():
                opts = dlg.options()
                def completed(r):
                    self.show_result(core.Result(r.title,r.text,scene=(path,info)))
                self.begin("Measuring motion",lambda:core.track(path,*opts),completed)
        elif self.matches:
            self.choose_match()

    def copy_text(self):
        QApplication.clipboard().setText(self.last_text)
        self.copy.setText("Copied")
        QTimer.singleShot(1200,lambda:self.copy.setText("  Copy"))

    def error(self,msg):
        self.show_result(core.Result("Couldn’t finish",str(msg)))

    def closeEvent(self,event):
        if self.job:
            event.ignore()
            self.state.setText("●   Let the current task finish before closing")
        else:
            event.accept()


def main():
    app = application()
    desk = Desk()
    area = app.primaryScreen().availableGeometry()
    desk.resize(min(area.width()-24,1040),min(area.height()-50,735))
    if sys.argv[1:]:
        files = [Path(arg) for arg in sys.argv[1:]]
        if len(files)==1 and files[0].is_dir():
            desk.switch(files[0])
        else:
            desk.attach(files)
    desk.show()
    return app.exec()
