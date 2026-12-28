"""Review selections and consent screens."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QDialog, QFormLayout, QSpinBox, QDoubleSpinBox, QComboBox,
    QPlainTextEdit, QCheckBox, QLabel)
from .style import button, label, box


def enlarge(parent, data):
    if not data:
        return
    preview = QDialog(parent)
    preview.setWindowTitle("GridHex Desk   /   Image preview")
    bounds = parent.screen().availableGeometry()
    pixmap = QPixmap()
    pixmap.loadFromData(data)
    view = QLabel()
    view.setPixmap(pixmap.scaled(bounds.width()-100,bounds.height()-120,
                                  Qt.KeepAspectRatio,Qt.SmoothTransformation))
    box(preview,10).addWidget(view)
    preview.exec()


class Dialog(QDialog):
    def __init__(self, parent, title):
        super().__init__(parent)
        self.setWindowTitle("GridHex Desk")
        self.setMinimumWidth(485)
        self.body = box(self, 24, 12)
        self.body.addWidget(label(title,"sub"))

    def actions(self, action):
        row = box(horizontal=True)
        row.addStretch()
        row.addWidget(button("Cancel", self.reject))
        self.start = button(action, self.accept, kind="primary")
        row.addWidget(self.start)
        self.body.addLayout(row)


def check(title, checked=False):
    obj = QCheckBox(title)
    obj.setChecked(checked)
    return obj


class Review(Dialog):
    def __init__(self, parent, paths, ratio):
        super().__init__(parent, "Review video" if len(paths)==1 else f"Review {len(paths)} videos")
        files = "\n".join(str(p) for p in paths)
        chosen = QPlainTextEdit()
        chosen.setPlainText(files)
        chosen.setReadOnly(True)
        chosen.setMaximumHeight(99)
        self.body.addWidget(chosen)
        form = QFormLayout()
        self.body.addLayout(form)
        self.aspect = QComboBox()
        self.aspect.addItems(["Any","9:16","16:9","1:1","4:5"])
        self.aspect.setCurrentText(ratio or "Any")
        self.duration = QDoubleSpinBox()
        self.duration.setRange(0, 36000)
        self.duration.setSpecialValueText("Any")
        self.duration.setSuffix(" seconds")
        form.addRow("Target ratio", self.aspect)
        form.addRow("Duration", self.duration)
        self.audio = check("Check for missing or silent audio", True)
        self.frames = check("Include preview frames in the local report", True)
        self.body.addWidget(self.audio)
        self.body.addWidget(self.frames)
        self.body.addWidget(label("Reports go to GridHex Reviews in your home folder. Your source videos stay intact.", "muted", True))
        self.actions("Run checks")

    def options(self):
        aspect = self.aspect.currentText()
        return dict(aspect=None if aspect=="Any" else aspect, seconds=self.duration.value() or None,
                    audio=self.audio.isChecked(), previews=self.frames.isChecked())


class Notes(Dialog):
    def __init__(self, parent, folder, notes):
        super().__init__(parent, "Remember this project")
        self.body.addWidget(label(str(folder),"muted",True))
        self.text = QPlainTextEdit()
        self.text.setPlainText(notes)
        self.text.setPlaceholderText("Example: English narration, 9:16, check the last line and leave room for the logo.")
        self.body.addWidget(self.text)
        self.body.addWidget(label("One folder and up to 4,000 characters are saved locally. A new saved project replaces the previous one. Keep secrets out of notes.", "muted", True))
        self.actions("Save locally")
        self.text.textChanged.connect(lambda: self.start.setEnabled(len(self.text.toPlainText()) <= 4000))


class Send(Dialog):
    def __init__(self, parent, request, result, note, image):
        super().__init__(parent, "Review before sending")
        self.resize(600,620)
        self.body.addWidget(label("Ask Codex using your account. This sends the text below and any image you select for online processing. Account usage limits apply.", "muted", True))
        self.prompt = QPlainTextEdit()
        self.prompt.setPlainText(request)
        self.prompt.setPlaceholderText("What should Codex explain or review?")
        self.body.addWidget(self.prompt,1)
        self.add_result = check("Include the displayed result")
        self.add_note = check("Include the saved project note")
        self.add_image = check("Include this image")
        self.team = check("Request three separate reviews (three Codex calls)")
        self.extra = QPlainTextEdit()
        self.extra.setReadOnly(True)
        self.extra.setMaximumHeight(110)
        self.note, self.result, self.image = note, result, image
        for widget, data in [(self.add_result,result), (self.add_note,note)]:
            if data:
                self.body.addWidget(widget)
                widget.toggled.connect(self.refresh)
        self.body.addWidget(self.extra)
        if image:
            row = box(horizontal=True)
            pic = QLabel()
            pix = QPixmap()
            pix.loadFromData(image)
            pic.setPixmap(pix.scaled(250,125,Qt.KeepAspectRatio,Qt.SmoothTransformation))
            pic.setToolTip("Click to enlarge the image before sending.")
            pic.setCursor(Qt.PointingHandCursor)
            pic.mousePressEvent = lambda event: enlarge(self,image)
            row.addWidget(pic)
            row.addWidget(self.add_image)
            row.addStretch()
            self.body.addLayout(row)
        self.body.addWidget(self.team)
        self.body.addWidget(label("Three reviewers cover direction, technical issues and delivery. Each request runs in a temporary folder with the Codex read-only setting. Answers appear here as text.", "muted", True))
        self.actions("Send to Codex")
        self.prompt.textChanged.connect(self.refresh)
        self.team.toggled.connect(self.refresh)
        self.refresh()

    def refresh(self):
        pieces = []
        if self.add_note.isChecked():
            pieces.append("Project note\n"+self.note)
        if self.add_result.isChecked():
            pieces.append("Result to assess\n"+self.result)
        self.extra.setPlainText("\n\n".join(pieces))
        self.extra.setVisible(bool(pieces))
        self.start.setEnabled(bool(self.prompt.toPlainText().strip()))
        self.start.setText("Send 3 requests" if self.team.isChecked() else "Send to Codex")

    def options(self):
        return ((self.prompt.toPlainText()+"\n\n"+self.extra.toPlainText()).strip(),
                self.image if self.add_image.isChecked() else None, self.team.isChecked())


class Motion(Dialog):
    def __init__(self, parent, info):
        super().__init__(parent, "Check movement")
        self.info = info
        form = QFormLayout()
        self.body.addLayout(form)
        self.mode, self.obj, self.ref, self.bone = [QComboBox() for _ in range(4)]
        self.mode.addItems(["Measure drift", "Check surface contact"])
        self.start_frame, self.end_frame = QSpinBox(), QSpinBox()
        for f in (self.start_frame, self.end_frame):
            f.setRange(info["start"],info["end"])
        self.start_frame.setValue(info["start"])
        self.end_frame.setValue(min(info["end"], info["start"]+23))
        self.tol = QDoubleSpinBox()
        self.tol.setDecimals(5)
        self.tol.setRange(0, 100000)
        self.tol.setSingleStep(.005)
        self.tol.setValue(.01)
        for cap, elem in [("Mode",self.mode),("Target",self.obj),("Bone",self.bone),
                          ("Reference",self.ref),("From",self.start_frame),("Through",self.end_frame),
                          ("Tolerance",self.tol)]:
            elem.setMaximumWidth(330)
            form.addRow(cap,elem)
        self.body.addWidget(label("Use a short interval when the hand or foot should stay still. For grip, pick the prop as reference. Choose two different meshes for contact.", "muted", True))
        self.actions("Measure")
        self.mode.currentIndexChanged.connect(self.targets)
        self.obj.currentIndexChanged.connect(self.bones)
        self.targets()

    def targets(self):
        contact = self.mode.currentIndex() == 1
        meshes = sorted(self.info["meshes"])
        self.obj.clear()
        self.obj.addItems(([] if contact else sorted(self.info["rigs"])) + meshes)
        self.ref.clear()
        if not contact:
            self.ref.addItem("World", None)
        for mesh in meshes:
            self.ref.addItem(mesh,mesh)
        if contact and len(meshes)>1:
            self.ref.setCurrentIndex(1)
        self.tol.setEnabled(not contact)
        self.start.setEnabled(len(meshes)>1 if contact else bool(self.obj.count()))
        self.bones()

    def bones(self):
        names = self.info["rigs"].get(self.obj.currentText(),[])
        self.bone.clear()
        self.bone.addItem("Object origin",None)
        for name in names:
            self.bone.addItem(name,name)
        self.bone.setEnabled(bool(names))

    def options(self):
        return (self.start_frame.value(), self.end_frame.value(), self.obj.currentText(),
                self.ref.currentData(), self.tol.value(), self.bone.currentData(), self.mode.currentIndex()==1)
