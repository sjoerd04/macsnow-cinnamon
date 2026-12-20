import sys, random, math, subprocess, threading, time
from PyQt6.QtWidgets import (
    QApplication, QWidget, QSystemTrayIcon, QMenu,
    QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QSlider, QPushButton, QLineEdit
)
from PyQt6.QtCore import Qt, QTimer, QPointF, QRectF
from PyQt6.QtGui import QPainter, QColor, QPen, QPixmap, QIcon, QAction, QPainterPath, QFont, QRegion

MAX_VLOER = 60.0
MAX_VENSTER = 24.0

def scan_x11_windows(own_id, floor_y):
    wins = []
    try:
        stack = subprocess.check_output(["xprop", "-root", "_NET_CLIENT_LIST_STACKING"], text=True, timeout=0.3)
        order = [int(x.strip(), 16) for x in stack.split("#")[1].split(",") if x.strip()]
        rank = {wid: i for i, wid in enumerate(reversed(order))}
        out = subprocess.check_output(["wmctrl", "-lG"], text=True, timeout=0.3)
        items = []
        for line in out.splitlines():
            parts = line.split(None, 7)
            if len(parts) < 8: continue
            wid = int(parts[0], 16)
            if wid == own_id or int(parts[1]) < 0: continue
            st = subprocess.check_output(["xprop", "-id", hex(wid), "_NET_WM_STATE"], text=True, timeout=0.2)
            if "_NET_WM_STATE_HIDDEN" in st: continue
            wx, wy, ww, wh = int(parts[2]), int(parts[3]), int(parts[4]), int(parts[5])
            wy = max(0, wy - 84)
            ok = not (ww < 120 or wh < 70 or wy < 12 or wy > floor_y - 30 or "_NET_WM_STATE_MAXIMIZED_VERT" in st)
            items.append((rank.get(wid, 999), {"id": wid, "x": wx, "y": wy, "w": ww, "h": wh, "ok": ok}))
        items.sort(key=lambda t: t[0])
        wins = [t[1] for t in items]
    except Exception:
        pass
    return wins

def make_plow_sprite(label_text=""):
    pm = QPixmap(185, 85); pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.translate(15, 83); p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(235, 130, 10, 255)); p.drawRoundedRect(8, -50, 56, 30, 4, 4)
    if label_text.strip():
        txt = label_text.strip()[:10].upper()
        p.setBrush(QColor(215, 28, 42, 255)); p.drawRoundedRect(12, -45, 48, 20, 4, 4)
        fsize = 9 if len(txt) <= 5 else (7 if len(txt) <= 8 else 6)
        p.setFont(QFont("Sans", fsize, QFont.Weight.Black))
        p.setPen(QColor(255, 255, 255, 255)); p.drawText(QRectF(12, -45, 48, 20), Qt.AlignmentFlag.AlignCenter, txt)
        p.setPen(Qt.PenStyle.NoPen)
    else:
        p.setBrush(QColor(255, 175, 30, 255)); p.drawRoundedRect(12, -46, 48, 8, 2, 2)
    p.setBrush(QColor(250, 165, 20, 255)); p.drawRoundedRect(64, -60, 40, 40, 6, 6)
    p.setBrush(QColor(185, 230, 255, 240)); p.drawRoundedRect(77, -54, 21, 18, 3, 3)
    p.setBrush(QColor(40, 45, 55, 255)); p.drawRoundedRect(6, -20, 100, 9, 2, 2)
    for lx in (72, 88):
        p.setBrush(QColor(255, 120, 0, 255)); p.drawRoundedRect(lx, -68, 7, 7, 2, 2)
    for wx in (26, 86):
        p.setBrush(QColor(32, 35, 40, 255)); p.drawEllipse(QPointF(wx, -11), 11, 11)
        p.setBrush(QColor(195, 205, 215, 255)); p.drawEllipse(QPointF(wx, -11), 5.5, 5.5)
    bl = QPainterPath(); bl.moveTo(108, -26); bl.lineTo(126, -42); bl.lineTo(142, 0); bl.lineTo(124, 0); bl.closeSubpath()
    p.setBrush(QColor(225, 50, 22, 255)); p.drawPath(bl); p.end(); return pm

def draw_shape_sprite(shape, sz, al):
    dim = int(sz * 2 + 8); pm = QPixmap(dim, dim); pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.translate(dim / 2.0, dim / 2.0)
    if shape == "snow":
        pen = QPen(QColor(255, 255, 255, al), max(1.0, sz * 0.17)); pen.setCapStyle(Qt.PenCapStyle.RoundCap); p.setPen(pen)
        for _ in range(6):
            p.rotate(60); p.drawLine(QPointF(0, 0), QPointF(0, -sz))
            by, bl = -sz * 0.58, sz * 0.34
            p.drawLine(QPointF(0, by), QPointF(-bl * 0.75, by - bl * 0.65)); p.drawLine(QPointF(0, by), QPointF(bl * 0.75, by - bl * 0.65))
    elif shape == "heart":
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(255, 115, 160, al)); s = sz * 0.85; hp = QPainterPath(); hp.moveTo(0, s * 0.85)
        hp.cubicTo(-s * 1.1, s * 0.1, -s * 1.1, -s * 0.8, -s * 0.45, -s * 0.8); hp.cubicTo(-s * 0.15, -s * 0.8, 0, -s * 0.5, 0, -s * 0.5)
        hp.cubicTo(0, -s * 0.5, s * 0.15, -s * 0.8, s * 0.45, -s * 0.8); hp.cubicTo(s * 1.1, -s * 0.8, s * 1.1, s * 0.1, 0, s * 0.85); p.drawPath(hp)
    elif shape == "star":
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(255, 225, 75, al)); sp = QPainterPath()
        for i in range(10):
            ang = math.radians(i * 36 - 90); rad = sz if i % 2 == 0 else sz * 0.42
            pt = QPointF(math.cos(ang) * rad, math.sin(ang) * rad); sp.moveTo(pt) if i == 0 else sp.lineTo(pt)
        sp.closeSubpath(); p.drawPath(sp)
    elif shape == "blossom":
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(255, 185, 215, al))
        for _ in range(5): p.rotate(72); p.drawEllipse(QPointF(0, -sz * 0.52), sz * 0.34, sz * 0.5)
        p.setBrush(QColor(255, 220, 110, al)); p.drawEllipse(QPointF(0, 0), sz * 0.22, sz * 0.22)
    p.end(); return pm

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
        self.setStyleSheet("QWidget{background:#161d2e;color:#f4f7ff;font-family:Sans;font-size:13px;} QComboBox,QLineEdit{background:#232d45;border:1px solid #3a4a70;border-radius:6px;padding:6px;color:#fff;} QPushButton{background:#283552;border:none;border-radius:7px;padding:8px;font-weight:bold;} QPushButton:hover{background:#36476d;}")
        lay = QVBoxLayout(self); lay.setSpacing(9)
        t = QLabel("❄️ MacSnow Instellingen")
        t.setStyleSheet("font-size:16px;font-weight:bold;color:#7cc4ff;")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter); lay.addWidget(t)
        lay.addWidget(QLabel("Naam op de sneeuwschuiver:"))
        self.txt_name = QLineEdit(); self.txt_name.setMaxLength(10); self.txt_name.setPlaceholderText("Bijv. SJOERD of MAMA...")
        self.txt_name.textChanged.connect(lambda s: setattr(self.snow, "plow_pm", make_plow_sprite(s)))
        lay.addWidget(self.txt_name)
        lay.addWidget(QLabel("Kies het vormpje:"))
        self.cb_shape = QComboBox()
        self.cb_shape.addItems(["❄️ Sneeuwkristallen", "❤️ Hartjes", "⭐ Gouden Sterretjes", "🌸 Kersenbloesem", "🎉 Feestmix (Alles)"])
        self.cb_shape.currentIndexChanged.connect(lambda i: self.snow.set_mode(["snow", "heart", "star", "blossom", "mix"][i]))
        lay.addWidget(self.cb_shape)
        self.lbl_spd = QLabel("Valsnelheid: 100%"); lay.addWidget(self.lbl_spd)
        self.sl_spd = QSlider(Qt.Orientation.Horizontal); self.sl_spd.setRange(3, 25); self.sl_spd.setValue(10)
        self.sl_spd.valueChanged.connect(self.on_speed); lay.addWidget(self.sl_spd)
        self.lbl_sz = QLabel("Grootte van de vlokjes: 100%"); lay.addWidget(self.lbl_sz)
        self.sl_sz = QSlider(Qt.Orientation.Horizontal); self.sl_sz.setRange(60, 180); self.sl_sz.setValue(100)
        self.sl_sz.valueChanged.connect(self.on_size); lay.addWidget(self.sl_sz)
        row = QHBoxLayout()
        btn_clear = QPushButton("🧹 Sneeuw weg"); btn_clear.clicked.connect(self.snow.clear_snow)
        btn_hide = QPushButton("🙈 Verberg"); btn_hide.clicked.connect(self.hide)
        row.addWidget(btn_clear); row.addWidget(btn_hide); lay.addLayout(row)
        btn_quit = QPushButton("✖ MacSnow afsluiten")
        btn_quit.setStyleSheet("background:#4a2530;color:#ffb3c1;")
        btn_quit.clicked.connect(QApplication.quit); lay.addWidget(btn_quit)

    def on_speed(self, v):
        self.snow.speed_mult = v / 10.0; self.lbl_spd.setText(f"Valsnelheid: {int(v * 10)}%")

    def on_size(self, v):
        self.lbl_sz.setText(f"Grootte van de vlokjes: {v}%"); self.snow.bank = build_sprite_bank(v / 100.0)

    def closeEvent(self, event):
        event.ignore(); self.hide()
class MacSnowCinnamon(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool | Qt.WindowType.WindowTransparentForInput)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground); self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        sc = QApplication.primaryScreen(); full, avail = sc.geometry(), sc.availableGeometry()
        self.setGeometry(full); self.w, self.h = full.width(), full.height()
        self.floor_y = avail.bottom() + 1 if avail.bottom() < full.bottom() - 5 else self.h - 40
        self.speed_mult = 1.0; self.bank = build_sprite_bank(1.0); self.plow_pm = make_plow_sprite("")
        self.step = 6; self.cols = (self.w // self.step) + 2; self.pile = [0.0] * self.cols
        self.puffs, self.win_data, self.active_windows, self.raw_wins = [], {}, [], []
        self.tick, self.plow_active, self.plow_x, self.beacon = 0, False, -160.0, 0.0
        self.flakes = [{"x": random.uniform(0, self.w), "y": random.uniform(-self.h, self.floor_y), "sh": "snow", "sp": i % 4, "sy": 0.9 + (i % 4) * 0.45, "dr": random.uniform(-0.3, 0.3), "sw": random.uniform(0, 6.28)} for i in range(130)]
        self.ctrl = ControlWindow(self)
        self.tray = QSystemTrayIcon(QIcon(self.bank["snow"][3]), self); menu = QMenu()
        a1 = QAction("Instellingen openen", self); a1.triggered.connect(self.ctrl.show)
        a2 = QAction("Afsluiten", self); a2.triggered.connect(QApplication.quit)
        menu.addAction(a1); menu.addAction(a2); self.tray.setContextMenu(menu); self.tray.show()
        self.show(); self.ctrl.show()
        self.own_id = int(self.winId())
        threading.Thread(target=self._worker, daemon=True).start()
        self.timer = QTimer(self); self.timer.timeout.connect(self.on_tick); self.timer.start(16)

    def _worker(self):
        while True:
            self.raw_wins = scan_x11_windows(self.own_id, self.floor_y)
            time.sleep(0.3)

    def set_mode(self, mode):
        all_sh = ("snow", "heart", "star", "blossom")
        for i, f in enumerate(self.flakes): f["sh"] = all_sh[i % 4] if mode == "mix" else mode

    def clear_snow(self):
        self.pile = [0.0] * self.cols
        for wd in self.win_data.values(): wd["pile"] = [0.0] * len(wd["pile"])

    def puff(self, x, y, boost=1.0):
        for _ in range(2):
            ang = random.uniform(-2.67, -0.47); spd = random.uniform(0.6, 1.5) * boost
            self.puffs.append({"x": x, "y": y - 1, "vx": math.cos(ang)*spd, "vy": math.sin(ang)*spd, "r": random.uniform(1.1, 2.2), "l": 1.0})

    def covered(self, px, py, idx):
        for i in range(idx):
            w = self.active_windows[i]; m = MAX_VENSTER + 25 if w["ok"] else 10
            if w["x"] - 4 <= px <= w["x"] + w["w"] + 4 and w["y"] - m <= py <= w["y"] + w["h"]: return True
        return False

    def on_tick(self):
        self.tick += 1; self.beacon += 0.25
        if self.tick % 18 == 0:
            raw = list(self.raw_wins); vis, seen = [], set()
            for w in raw:
                if not w["ok"]: vis.append(w); continue
                wid = w["id"]; seen.add(wid); cols = (w["w"] // self.step) + 1
                if wid not in self.win_data or len(self.win_data[wid]["pile"]) != cols:
                    self.win_data[wid] = {"pile": [0.0] * cols, "plow": False, "px": -90.0, "lx": w["x"], "ly": w["y"]}
                else: self.win_data[wid]["lx"], self.win_data[wid]["ly"] = w["x"], w["y"]
                w["d"] = self.win_data[wid]; vis.append(w)
            for oid in list(self.win_data.keys()):
                if oid not in seen:
                    wd = self.win_data[oid]
                    for i in range(0, len(wd["pile"]), 3):
                        if wd["pile"][i] > 2.0: self.puff(wd["lx"] + i * self.step, wd["ly"] - wd["pile"][i] * 0.5, 1.3)
                    del self.win_data[oid]
            self.active_windows = vis
        if not self.plow_active and max(self.pile) >= MAX_VLOER: self.plow_active, self.plow_x = True, -160.0
        if self.plow_active:
            self.plow_x += 4.5
            for i in range(self.cols):
                if self.plow_x + 25 <= i * self.step <= self.plow_x + 140 and self.pile[i] > 0.0:
                    if self.pile[i] > 3.0 and random.random() < 0.5: self.puff(self.plow_x + 138, self.floor_y - random.uniform(4, min(35.0, self.pile[i])), 1.5)
                    self.pile[i] = 0.0
            if self.plow_x > self.w + 180: self.plow_active = False
        for idx, w in enumerate(self.active_windows):
            if not w["ok"]: continue
            wd = w["d"]; wp = wd["pile"]; wc = len(wp)
            for i in range(wc):
                if self.covered(w["x"] + i * self.step, w["y"], idx): wp[i] = 0.0
            if not wd["plow"] and max(wp) >= MAX_VENSTER: wd["plow"], wd["px"] = True, -80.0
            if wd["plow"]:
                wd["px"] += 3.2
                for i in range(wc):
                    if wd["px"] + 20 <= i * self.step <= wd["px"] + 78 and wp[i] > 0.0:
                        if wp[i] > 2.0 and random.random() < 0.4 and not self.covered(w["x"] + wd["px"] + 78, w["y"], idx):
                            self.puff(w["x"] + wd["px"] + 78, w["y"] - random.uniform(2, min(18.0, wp[i])), 1.2)
                        wp[i] = 0.0
                if wd["px"] > w["w"] + 80: wd["plow"] = False
            wd["pile"] = [wp[0]] + [(wp[i-1]+2*wp[i]+wp[i+1])/4.0 for i in range(1, wc-1)] + [wp[-1]] if wc > 2 else wp
        for f in self.flakes:
            py = f["y"]; f["y"] += f["sy"] * self.speed_mult; f["sw"] += 0.02; f["x"] = (f["x"] + math.sin(f["sw"]) * 0.35 + f["dr"]) % self.w
            landed = False
            for idx, w in enumerate(self.active_windows):
                if not w["ok"]: continue
                if w["x"] <= f["x"] <= w["x"] + w["w"]:
                    wc = max(0, min(len(w["d"]["pile"]) - 1, int((f["x"] - w["x"]) // self.step)))
                    ts = w["y"] - w["d"]["pile"][wc]
                    if py <= ts + 4 and f["y"] >= ts and not self.covered(f["x"], w["y"], idx):
                        self.puff(f["x"], ts, 0.8)
                        if w["d"]["pile"][wc] < MAX_VENSTER + 3:
                            for o in range(-3, 4):
                                if 0 <= wc + o < len(w["d"]["pile"]): w["d"]["pile"][wc + o] += 2.2 * math.exp(-(o**2)/4.0)
                        landed = True; break
            if landed: f["y"], f["x"] = random.uniform(-20, -5), random.uniform(0, self.w); continue
            col = max(0, min(self.cols - 1, int(f["x"] // self.step)))
            gy = self.floor_y - self.pile[col]
            if f["y"] >= gy:
                self.puff(f["x"], gy, 1.0)
                if self.pile[col] < MAX_VLOER + 5:
                    for o in range(-4, 5):
                        if 0 <= col + o < self.cols: self.pile[col + o] += 3.0 * math.exp(-(o**2)/5.0)
                f["y"], f["x"] = random.uniform(-20, -5), random.uniform(0, self.w)
        self.puffs = [dict(p, x=p["x"]+p["vx"], y=p["y"]+p["vy"], vy=p["vy"]+0.12, l=p["l"]-0.045) for p in self.puffs if p["l"] > 0.05]
        for _ in range(2):
            self.pile = [self.pile[0]] + [(self.pile[i-1]+2*self.pile[i]+self.pile[i+1])/4.0 for i in range(1, self.cols-1)] + [self.pile[-1]]
        self.update()
    def draw_plow(self, p, px, py, sc=1.0):
        p.save(); p.translate(px, py); p.scale(sc, sc); p.drawPixmap(-15, -83, self.plow_pm); p.setPen(Qt.PenStyle.NoPen)
        for lx, ph in ((75, 0.0), (91, 3.14)):
            gl = int(90 + 165 * (0.5 + 0.5 * math.sin(self.beacon * 1.4 + ph)))
            p.setBrush(QColor(255, 195, 45, gl // 2)); p.drawEllipse(QPointF(lx, -64.5), 18, 18)
        p.restore()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        for idx in range(len(self.active_windows) - 1, -1, -1):
            w = self.active_windows[idx]
            if not w["ok"]: continue
            wd = w["d"]; wp = wd["pile"]; wx, wy, ww = w["x"], w["y"], w["w"]
            p.save(); reg = QRegion(0, 0, self.w, self.h)
            for h_idx in range(idx):
                hw = self.active_windows[h_idx]; m = MAX_VENSTER + 25 if hw["ok"] else 10
                reg = reg.subtracted(QRegion(int(hw["x"]), int(hw["y"] - m), int(hw["w"]), int(hw["h"] + m)))
            if reg.isEmpty(): p.restore(); continue
            p.setClipRegion(reg); path = QPainterPath(); path.moveTo(wx, wy)
            for i, hv in enumerate(wp): path.lineTo(min(wx + ww, wx + i * self.step), wy - hv)
            path.lineTo(wx + ww, wy); path.closeSubpath(); p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(245, 250, 255, 245)); p.drawPath(path)
            if wd["plow"]:
                p.save(); p.setClipRect(wx - 20, wy - 60, ww + 40, 65); self.draw_plow(p, wx + wd["px"], wy, 0.58); p.restore()
            p.restore()
        fpath = QPainterPath(); fpath.moveTo(0, self.floor_y); fpath.lineTo(0, self.floor_y - self.pile[0])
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
