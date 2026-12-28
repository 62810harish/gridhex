"""Small vector controls shared by the desktop and its dialogs."""
from PySide6.QtCore import Qt, QSize, QByteArray, QRectF, QPointF
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QPen, QLinearGradient, QPainterPath
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QLabel, QPushButton, QFrame, QVBoxLayout, QHBoxLayout, QWidget
from .core import ROOT

INK, AMBER, FADE = "#f8f7f4", "#ff8253", "#acb1bd"
STYLE = """
* {font: 14px 'Segoe UI'; color:#f8f7f4;}
QWidget#desk,QDialog,QMessageBox {background:#111317;}
QFrame#side {background:#191b20; border-right:1px solid #303238;}
QFrame#bar {background:#202329;border:1px solid #484a51; border-radius:16px;}
QFrame#out {background:#191b20;border:1px solid #30343b; border-radius:14px;}
QLabel {background:transparent;}
QLabel#section {color:#9298a6; font-size:11px; font-weight:700; letter-spacing:1.6px;}
QLabel#muted {color:#a8afbd;font-size:13px;}
QLabel#heading {font-size:30px; font-weight:650; letter-spacing:-1px;}
QLabel#sub {font-size:17px; font-weight:650;}
QLabel#on {color:#86e2bd; font-size:12px; font-weight:600;}
QLabel#orange {color:#ff9267; font-weight:600; font-size:12px;}
QPushButton {background:#2b2e35; color:#f3f4f6; padding:8px 12px; border:1px solid transparent;
             border-radius:8px; font-weight:550;}
QPushButton:hover,QPushButton#nav:hover,QPushButton#tile:hover {background:#363a44; border-color:#555962;}
QPushButton:pressed {background:#424550;}
QPushButton:focus {border-color:#ff8253;}
QPushButton#nav {text-align:left; background:transparent;padding:8px 9px;color:#d3d7df;}
QPushButton#tile {background:#1d2026; border:1px solid #32363d; padding:11px 4px;}
QPushButton#primary {background:#ff7744; color:#170f0b; padding:9px 19px; font-weight:700;}
QPushButton#primary:hover {background:#ff976e;}
QPushButton:disabled,QPushButton#primary:disabled {background:#282b31;color:#878a92;}
QPlainTextEdit,QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox,QListWidget {
    background:#202329; padding:8px; border:1px solid #41444c; border-radius:8px;
    selection-background-color:#904122; selection-color:white;}
QPlainTextEdit#composer {border:none; background:transparent; font-size:17px; padding:0;}
QPlainTextEdit#readout {border:none; background:transparent; padding:0;color:#cfd4df;}
QListWidget::item {padding:5px;}
QCheckBox {spacing:8px; padding:3px;}
QCheckBox::indicator {width:15px;height:15px;}
QToolTip {background:#262a30;color:#fff;padding:5px;border:1px solid #4b515b;}
QScrollBar:vertical {background:#191b20;width:9px;border:0;}
QScrollBar::handle:vertical {background:#4a505c;min-height:30px;border-radius:4px;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0;}
"""
PATHS = {
    "folder":"M2 7V5Q2 4 4 4H9L11 7H20Q22 7 22 9V18Q22 20 20 20H4Q2 20 2 18V7ZM2 10H22",
    "camera":"M3 6H7L9 3H15L17 6H21V20H3ZM16 13A4 4 0 1 1 8 13A4 4 0 1 1 16 13",
    "film":"M3 4H21V20H3ZM3 8H21M3 16H21M8 4V8M16 4V8M8 16V20M16 16V20",
    "cube":"M12 2L21 7V17L12 22L3 17V7ZM3 7L12 12L21 7M12 12V22M8 4.5L17 9.5",
    "lens":"M17 10A7 7 0 1 1 3 10A7 7 0 1 1 17 10M15 15L21 21",
    "mic":"M9 5A3 3 0 0 1 15 5V12A3 3 0 0 1 9 12ZM5 11A7 7 0 0 0 19 11M12 18V22M9 22H15",
    "plus":"M5 12H19M12 5V19",
    "notes":"M5 3H19V21H5ZM9 8H15M9 12H15M9 16H12",
    "link":"M6 18L19 5M8 5H19V16",
    "git":"M8 6A2 2 0 1 1 4 6A2 2 0 1 1 8 6M8 18A2 2 0 1 1 4 18A2 2 0 1 1 8 18M6 8V16M8 17Q18 17 18 10M20 7A2 2 0 1 1 16 7A2 2 0 1 1 20 7",
    "book":"M12 6Q7 3 2 5V19Q7 17 12 20Q17 17 22 19V5Q17 3 12 6V20",
    "pulse":"M2 12H7L10 4L14 20L17 12H22",
    "star":"M12 2Q12 11 22 12Q12 13 12 22Q11 13 2 12Q11 11 12 2Z",
    "copy":"M8 8H20V21H8ZM4 16V3H15",
    "send":"M4 12H20M14 6L20 12L14 18",
    "yt":"M2 7Q2 4 6 4H18Q22 4 22 7V17Q22 20 18 20H6Q2 20 2 17ZM10 9L15 12L10 15Z",
    "ig":"M8 3H16Q21 3 21 8V16Q21 21 16 21H8Q3 21 3 16V8Q3 3 8 3M16 12A4 4 0 1 1 8 12A4 4 0 1 1 16 12M17 7H17.2",
    "close":"M5 5L19 19M5 19L19 5",
}


def draw_svg(data, w, h):
    p = QPixmap(w*2, h*2)
    p.fill(Qt.transparent)
    painter = QPainter(p)
    QSvgRenderer(QByteArray(data)).render(painter, QRectF(0, 0, w*2, h*2))
    painter.end()
    p.setDevicePixelRatio(2)
    return p


def logo():
    lab = QLabel()
    lab.setPixmap(draw_svg((ROOT/"desktop/GridHex.svg").read_bytes(), 136, 25))
    return lab


def icon(name, color=AMBER, size=18):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{PATHS[name]}" fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    return QIcon(draw_svg(svg.encode(), size, size))


def button(text, fn, glyph="", kind="", tip=""):
    b = QPushButton(("  " if glyph and text else "")+text)
    b.setObjectName(kind)
    b.setAutoDefault(False)
    b.setCursor(Qt.PointingHandCursor)
    if glyph:
        b.setIcon(icon(glyph, "#27130c" if kind=="primary" else AMBER if kind=="tile" else "#c5cbd5"))
        b.setIconSize(QSize(18,18))
    if tip:
        b.setToolTip(tip)
    b.setAccessibleName(text or tip)
    b.clicked.connect(lambda checked=False: fn())
    return b


def label(text, kind="", wrap=False):
    lab = QLabel()
    lab.setTextFormat(Qt.PlainText)
    lab.setText(text)
    lab.setObjectName(kind)
    lab.setWordWrap(wrap)
    return lab


def box(parent=None, pad=0, space=8, horizontal=False):
    cls = QHBoxLayout if horizontal else QVBoxLayout
    layout = cls(parent) if parent else cls()
    layout.setContentsMargins(pad,pad,pad,pad)
    layout.setSpacing(space)
    return layout


def frame(name):
    panel = QFrame()
    panel.setObjectName(name)
    return panel


class Wave(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumWidth(100)
        self.setMaximumWidth(260)
        self.setFixedHeight(74)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = self.width()
        grad = QLinearGradient(QPointF(0,0),QPointF(w,0))
        for pos, col in [(0,"#00ff8650"),(.33,"#8ce86437"),(.72,"#ffff9866"),(1,"#00ff8253")]:
            grad.setColorAt(pos,QColor(col))
        p.setPen(QPen(grad,1.1))
        for i in range(14):
            path = QPainterPath(QPointF(0,24+i*2))
            path.cubicTo(.31*w,90-i*4,.61*w,-32+i*6,w,44-i*1.3)
            p.drawPath(path)
        p.end()
