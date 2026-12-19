import sys, random, math, subprocess
from PyQt6.QtWidgets import (
    QApplication, QWidget, QSystemTrayIcon, QMenu,
    QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QSlider, QPushButton
)
from PyQt6.QtCore import Qt, QTimer, QPointF
from PyQt6.QtGui import QPainter, QColor, QPen, QPixmap, QIcon, QAction, QPainterPath

MAX_VLOER = 60.0
MAX_VENSTER = 24.0

def get_open_windows(own_ids, floor_y):
    wins = []
    try:
        out = subprocess.check_output(["wmctrl", "-lG"], text=True)
        for line in out.splitlines():
            parts = line.split(None, 7)
            if len(parts) < 8:
                continue
            wid = int(parts[0], 16)
            if wid in own_ids:
                continue
            desk, wx, wy, ww, wh = int(parts[1]), int(parts[2]), int(parts[3]), int(parts[4]), int(parts[5])
            if desk < 0:
                continue
            ok = not (ww < 140 or wh < 90 or wy < 15 or wy > floor_y - 30)
            wins.append({"id": wid, "x": wx, "y": wy, "w": ww, "h": wh, "ok": ok})
    except Exception:
        pass
    return wins
def draw_shape_sprite(shape, sz, al):
    dim = int(sz * 2 + 8)
    pm = QPixmap(dim, dim)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    c = dim / 2.0
    p.translate(c, c)
    if shape == "snow":
        pen = QPen(QColor(255, 255, 255, al), max(1.0, sz * 0.17))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        for _ in range(6):
            p.rotate(60)
            p.drawLine(QPointF(0, 0), QPointF(0, -sz))
            by, bl = -sz * 0.58, sz * 0.34
            p.drawLine(QPointF(0, by), QPointF(-bl * 0.75, by - bl * 0.65))
            p.drawLine(QPointF(0, by), QPointF(bl * 0.75, by - bl * 0.65))
    elif shape == "heart":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 115, 160, al))
        s = sz * 0.85
        hp = QPainterPath()
        hp.moveTo(0, s * 0.85)
        hp.cubicTo(-s * 1.1, s * 0.1, -s * 1.1, -s * 0.8, -s * 0.45, -s * 0.8)
        hp.cubicTo(-s * 0.15, -s * 0.8, 0, -s * 0.5, 0, -s * 0.5)
        hp.cubicTo(0, -s * 0.5, s * 0.15, -s * 0.8, s * 0.45, -s * 0.8)
        hp.cubicTo(s * 1.1, -s * 0.8, s * 1.1, s * 0.1, 0, s * 0.85)
        p.drawPath(hp)
    elif shape == "star":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 225, 75, al))
        sp = QPainterPath()
        for i in range(10):
            ang = math.radians(i * 36 - 90)
            rad = sz if i % 2 == 0 else sz * 0.42
            pt = QPointF(math.cos(ang) * rad, math.sin(ang) * rad)
            sp.moveTo(pt) if i == 0 else sp.lineTo(pt)
        sp.closeSubpath()
        p.drawPath(sp)
    elif shape == "blossom":
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 185, 215, al))
        for _ in range(5):
            p.rotate(72)
            p.drawEllipse(QPointF(0, -sz * 0.52), sz * 0.34, sz * 0.5)
        p.setBrush(QColor(255, 220, 110, al))
        p.drawEllipse(QPointF(0, 0), sz * 0.22, sz * 0.22)
    p.end()
    return pm

def build_sprite_bank(scale_mult=1.0):
    sizes = [(s * scale_mult, al) for s, al in ((3.2, 190), (4.3, 210), (5.4, 230), (6.5, 250))]
    return {sh: [draw_shape_sprite(sh, s, al) for s, al in sizes] for sh in ("snow", "heart", "star", "blossom")}
class ControlWindow(QWidget):
    def __init__(self, snow_win):
        super().__init__()
        self.snow = snow_win
        self.setWindowTitle("MacSnow Instellingen")
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint)
        self.setFixedWidth(300)
        self.setStyleSheet("QWidget{background:#161d2e;color:#f4f7ff;font-family:Sans;font-size:13px;} QComboBox{background:#232d45;border:1px solid #3a4a70;border-radius:6px;padding:6px;} QPushButton{background:#283552;border:none;border-radius:7px;padding:8px;font-weight:bold;} QPushButton:hover{background:#36476d;}")
        lay = QVBoxLayout(self)
        lay.setSpacing(10)
        t = QLabel("❄️ MacSnow Instellingen")
        t.setStyleSheet("font-size:16px;font-weight:bold;color:#7cc4ff;")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(t)
        lay.addWidget(QLabel("Kies het vormpje:"))
        self.cb_shape = QComboBox()
        self.cb_shape.addItems(["❄️ Sneeuwkristallen", "❤️ Hartjes", "⭐ Gouden Sterretjes", "🌸 Kersenbloesem", "🎉 Feestmix (Alles)"])
        self.cb_shape.currentIndexChanged.connect(lambda i: self.snow.set_mode(["snow", "heart", "star", "blossom", "mix"][i]))
        lay.addWidget(self.cb_shape)
        self.lbl_spd = QLabel("Valsnelheid: 100%")
        lay.addWidget(self.lbl_spd)
        self.sl_spd = QSlider(Qt.Orientation.Horizontal)
        self.sl_spd.setRange(3, 25); self.sl_spd.setValue(10)
        self.sl_spd.valueChanged.connect(self.on_speed)
        lay.addWidget(self.sl_spd)
        self.lbl_sz = QLabel("Grootte van de vlokjes: 100%")
        lay.addWidget(self.lbl_sz)
        self.sl_sz = QSlider(Qt.Orientation.Horizontal)
        self.sl_sz.setRange(60, 180); self.sl_sz.setValue(100)
        self.sl_sz.valueChanged.connect(self.on_size)
        lay.addWidget(self.sl_sz)
        row = QHBoxLayout()
        btn_clear = QPushButton("🧹 Sneeuw weg")
        btn_clear.clicked.connect(self.snow.clear_snow)
        btn_hide = QPushButton("🙈 Verberg")
        btn_hide.clicked.connect(self.hide)
        row.addWidget(btn_clear); row.addWidget(btn_hide)
        lay.addLayout(row)
        btn_quit = QPushButton("✖ MacSnow afsluiten")
        btn_quit.setStyleSheet("background:#4a2530;color:#ffb3c1;")
        btn_quit.clicked.connect(QApplication.quit)
        lay.addWidget(btn_quit)

    def on_speed(self, v):
        self.snow.speed_mult = v / 10.0
        self.lbl_spd.setText(f"Valsnelheid: {int(v * 10)}%")

    def on_size(self, v):
        self.lbl_sz.setText(f"Grootte van de vlokjes: {v}%")
        self.snow.bank = build_sprite_bank(v / 100.0)

    def closeEvent(self, event):
        event.ignore(); self.hide()
        for i in range(1, self.cols - 1):
            mx = (i * self.step + (i + 1) * self.step) / 2.0
            my = self.floor_y - (self.pile[i] + self.pile[i + 1]) / 2.0
            fpath.quadTo(i * self.step, self.floor_y - self.pile[i], mx, my)
        fpath.lineTo(self.w, self.floor_y - self.pile[-1]); fpath.lineTo(self.w, self.floor_y); fpath.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(245, 250, 255, 245)); p.drawPath(fpath)
        if self.plow_active: self.draw_plow(p, self.plow_x, self.floor_y, 1.0)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        for pf in self.puffs:
            p.setBrush(QColor(255, 255, 255, int(pf["l"] * 190))); p.drawEllipse(QPointF(pf["x"], pf["y"]), pf["r"], pf["r"])
        for f in self.flakes:
            pm = self.bank[f["sh"]][f["sp"]]
            p.drawPixmap(int(f["x"] - pm.width() // 2), int(f["y"] - pm.height() // 2), pm)

if __name__ == "__main__":
    app = QApplication(sys.argv); win = MacSnowCinnamon(); sys.exit(app.exec())
