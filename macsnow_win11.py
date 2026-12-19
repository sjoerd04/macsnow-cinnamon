import sys, random, math, ctypes
from ctypes import wintypes
from PyQt6.QtWidgets import QApplication, QWidget
from PyQt6.QtCore import Qt, QTimer, QPointF
from PyQt6.QtGui import QPainter, QColor, QPen, QRadialGradient, QPainterPath

MAX_VLOER = 65.0
MAX_VENSTER = 25.0

user32 = ctypes.windll.user32
dwmapi = ctypes.windll.dwmapi
EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

def get_open_windows(own_hwnd, floor_y):
    wins = []
    def callback(hwnd, _):
        if hwnd == own_hwnd or not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
            return True
        cloaked = ctypes.c_int(0)
        dwmapi.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(cloaked), ctypes.sizeof(cloaked))
        if cloaked.value != 0:
            return True
        rect = wintypes.RECT()
        if dwmapi.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(rect), ctypes.sizeof(rect)) != 0:
            user32.GetWindowRect(hwnd, ctypes.byref(rect))
        wx, wy = rect.left, rect.top
        ww, wh = rect.right - rect.left, rect.bottom - rect.top
        ok = not (ww < 140 or wh < 90 or wy < 15 or wy > floor_y - 30)
        wins.append({"id": hwnd, "x": wx, "y": wy, "w": ww, "h": wh, "ok": ok})
        return True
    user32.EnumWindows(EnumWindowsProc(callback), 0)
    return wins

class MacSnowWin11(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool |
            Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)

        screen = QApplication.primaryScreen()
        full = screen.geometry()
        avail = screen.availableGeometry()
        self.setGeometry(full)
        self.w, self.h = full.width(), full.height()
        self.floor_y = avail.bottom() + 1 if avail.bottom() < full.bottom() else self.h - 48

        self.step = 6
        self.cols = (self.w // self.step) + 2
        self.pile = [2.0] * self.cols
        self.puffs = []
        self.win_data = {}
        self.active_windows = []
        self.tick = 0
        self.plow_active = False
        self.plow_x = -160.0
        self.beacon = 0.0

        self.flakes = []
        for _ in range(220):
            d = random.random()
            self.flakes.append({
                "x": random.uniform(0, self.w), "y": random.uniform(-self.h, self.floor_y),
                "r": 1.8 + d * 5.2, "sy": 0.9 + d * 2.2, "dr": random.uniform(-0.4, 0.4),
                "sw": random.uniform(0, 6.28), "rot": random.uniform(0, 6.28),
                "rspd": random.uniform(-0.025, 0.025), "al": 0.4 + d * 0.6
            })

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.on_tick)
        self.timer.start(16)
        self.show()

    def puff(self, x, y, r, boost=1.0):
        for _ in range(3 if r < 3.5 else 5):
            ang = random.uniform(-2.67, -0.47)
            spd = random.uniform(0.6, 1.8) * (r / 3.0) * boost
            self.puffs.append({
                "x": x, "y": y - 1, "vx": math.cos(ang) * spd,
                "vy": math.sin(ang) * spd, "r": random.uniform(1.0, 2.4), "l": 1.0
            })
    def update_windows(self):
        raw = get_open_windows(int(self.winId()), self.floor_y)
        vis, seen = [], set()
        for w in raw:
            if not w["ok"]:
                vis.append(w); continue
            wid = w["id"]
            seen.add(wid)
            cols = (w["w"] // self.step) + 1
            if wid not in self.win_data or len(self.win_data[wid]["pile"]) != cols:
                self.win_data[wid] = {"pile": [1.5] * cols, "plow": False, "px": -90.0, "lx": w["x"], "ly": w["y"], "lw": w["w"]}
            else:
                self.win_data[wid]["lx"], self.win_data[wid]["ly"], self.win_data[wid]["lw"] = w["x"], w["y"], w["w"]
            w["d"] = self.win_data[wid]
            vis.append(w)
        for oid in list(self.win_data.keys()):
            if oid not in seen:
                wd = self.win_data[oid]
                for i in range(0, len(wd["pile"]), 3):
                    if wd["pile"][i] > 2.0:
                        self.puff(wd["lx"] + i * self.step, wd["ly"] - wd["pile"][i] * 0.5, 4.0, 1.35)
                del self.win_data[oid]
        self.active_windows = vis

    def covered(self, px, py, idx):
        for i in range(idx):
            w = self.active_windows[i]
            m = MAX_VENSTER + 10 if w["ok"] else 0
            if w["x"] - 4 <= px <= w["x"] + w["w"] + 4 and w["y"] - m <= py <= w["y"] + w["h"]:
                return True
        return False

    def on_tick(self):
        self.tick += 1
        self.beacon += 0.25
        if self.tick % 18 == 0:
            self.update_windows()
        if not self.plow_active and max(self.pile) >= MAX_VLOER:
            self.plow_active = True; self.plow_x = -160.0
        if self.plow_active:
            self.plow_x += 5.5
            bf, bb = self.plow_x + 135, self.plow_x + 95
            for i in range(self.cols):
                cx = i * self.step
                if bb <= cx <= bf and self.pile[i] > 3.0:
                    if random.random() < 0.85:
                        self.puff(bf, self.floor_y - random.uniform(4, min(35.0, self.pile[i])), 4.8, 1.8)
                    self.pile[i] = 1.5
            if self.plow_x > self.w + 180:
                self.plow_active = False

        for idx, w in enumerate(self.active_windows):
            if not w["ok"]: continue
            wd = w["d"]; wp = wd["pile"]; wc = len(wp)
            for i in range(wc):
                if self.covered(w["x"] + i * self.step, w["y"], idx):
                    wp[i] = max(0.0, wp[i] - 2.5)
            if not wd["plow"] and max(wp) >= MAX_VENSTER:
                wd["plow"] = True; wd["px"] = -80.0
            if wd["plow"]:
                wd["px"] += 4.0
                bf, bb = wd["px"] + 75, wd["px"] + 50
                for i in range(wc):
                    cx = i * self.step
                    if bb <= cx <= bf and wp[i] > 2.0:
                        if random.random() < 0.75 and not self.covered(w["x"] + bf, w["y"], idx):
                            self.puff(w["x"] + bf, w["y"] - random.uniform(2, min(18.0, wp[i])), 3.2, 1.4)
                        wp[i] = 1.0
                if wd["px"] > w["w"] + 80:
                    wd["plow"] = False
            np = wp[:]
            for i in range(1, wc - 1): np[i] = (wp[i-1] + 2*wp[i] + wp[i+1]) / 4.0
            wd["pile"] = np
        for f in self.flakes:
            py = f["y"]; f["y"] += f["sy"]; f["sw"] += 0.02; f["rot"] += f["rspd"]; f["x"] += math.sin(f["sw"]) * 0.4 + f["dr"]
            if f["x"] > self.w: f["x"] = 0
            elif f["x"] < 0: f["x"] = self.w
            landed = False
            for idx, w in enumerate(self.active_windows):
                if not w["ok"]: continue
                if w["x"] <= f["x"] <= w["x"] + w["w"]:
                    wc = max(0, min(len(w["d"]["pile"]) - 1, int((f["x"] - w["x"]) // self.step)))
                    ts = w["y"] - w["d"]["pile"][wc]
                    if py <= ts + 4 and f["y"] >= ts and not self.covered(f["x"], w["y"], idx):
                        self.puff(f["x"], ts, f["r"] * 0.8)
                        if w["d"]["pile"][wc] < MAX_VENSTER + 3:
                            for o in range(-3, 4):
                                ci = wc + o
                                if 0 <= ci < len(w["d"]["pile"]): w["d"]["pile"][ci] += 1.8 * math.exp(-(o**2)/4.0)
                        landed = True; break
            if landed:
                f["y"] = random.uniform(-20, -5); f["x"] = random.uniform(0, self.w); continue
            col = max(0, min(self.cols - 1, int(f["x"] // self.step)))
            gy = self.floor_y - self.pile[col]
            if f["y"] >= gy:
                self.puff(f["x"], gy, f["r"])
                if self.pile[col] < MAX_VLOER + 5:
                    for o in range(-4, 5):
                        idx = col + o
                        if 0 <= idx < self.cols: self.pile[idx] += 2.4 * math.exp(-(o**2)/5.0)
                f["y"] = random.uniform(-20, -5); f["x"] = random.uniform(0, self.w)

        ap = []
        for p in self.puffs:
            p["x"] += p["vx"]; p["y"] += p["vy"]; p["vy"] += 0.12; p["l"] -= 0.045
            if p["l"] > 0: ap.append(p)
        self.puffs = ap
        np = self.pile[:]
        for i in range(1, self.cols - 1): np[i] = (self.pile[i-1] + 2*self.pile[i] + self.pile[i+1]) / 4.0
        self.pile = np
        self.update()

    def draw_plow(self, p, px, py, sc=1.0):
        p.save(); p.translate(px, py); p.scale(sc, sc); p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(15, 20, 30, 115)); p.drawRect(8, -4, 118, 4)
        p.setBrush(QColor(245, 145, 15, 250)); p.drawRoundedRect(10, -48, 52, 28, 4, 4)
        p.setBrush(QColor(250, 170, 25, 250)); p.drawRoundedRect(62, -58, 38, 38, 6, 6)
        p.setBrush(QColor(190, 230, 255, 230)); p.drawRoundedRect(75, -52, 19, 17, 3, 3)
        p.setBrush(QColor(45, 50, 60, 250)); p.drawRect(10, -20, 94, 8)
        gl1 = int(90 + 165 * (0.5 + 0.5 * math.sin(self.beacon * 1.4)))
        gl2 = int(90 + 165 * (0.5 + 0.5 * math.sin(self.beacon * 1.4 + 3.14)))
        for lx, gl in ((70, gl1), (86, gl2)):
            p.setBrush(QColor(255, 130, 0, 255)); p.drawRoundedRect(lx, -67, 6, 6, 2, 2)
            rg = QRadialGradient(lx + 3, -64, 24)
            rg.setColorAt(0, QColor(255, 190, 40, gl)); rg.setColorAt(1, QColor(255, 115, 0, 0))
            p.setBrush(rg); p.drawEllipse(QPointF(lx + 3, -64), 24, 24)
        for wx in (27, 84):
            p.setBrush(QColor(40, 44, 48, 255)); p.drawEllipse(QPointF(wx, -11), 11, 11)
            p.setBrush(QColor(190, 200, 210, 255)); p.drawEllipse(QPointF(wx, -11), 5.5, 5.5)
        blade = QPainterPath()
        blade.moveTo(106, -24); blade.lineTo(123, -38); blade.cubicTo(133, -25, 135, -10, 138, 0)
        blade.lineTo(122, 0); blade.lineTo(106, -16); blade.closeSubpath()
        p.setBrush(QColor(225, 55, 25, 250)); p.drawPath(blade)
        p.restore()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for idx in range(len(self.active_windows) - 1, -1, -1):
            w = self.active_windows[idx]
            if not w["ok"]: continue
            wd = w["d"]; wp = wd["pile"]; wx, wy, ww = w["x"], w["y"], w["w"]
            p.save()
            clip_path = QPainterPath()
            clip_path.addRect(0, 0, self.w, self.h)
            for h_idx in range(idx):
                hw = self.active_windows[h_idx]
                m = MAX_VENSTER + 40 if hw["ok"] else 0
                sub = QPainterPath()
                sub.addRect(hw["x"], hw["y"] - m, hw["w"], hw["h"] + m)
                clip_path = clip_path.subtracted(sub)
            p.setClipPath(clip_path)
            path = QPainterPath()
            path.moveTo(wx, wy)
            for i, hv in enumerate(wp): path.lineTo(min(wx + ww, wx + i * self.step), wy - hv)
            path.lineTo(wx + ww, wy); path.closeSubpath()
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(245, 250, 255, 245)); p.drawPath(path)
            if wd["plow"]:
                p.save(); p.setClipRect(wx - 20, wy - 60, ww + 40, 65)
                self.draw_plow(p, wx + wd["px"], wy, 0.58); p.restore()
            p.restore()

        fpath = QPainterPath()
        fpath.moveTo(0, self.floor_y)
        for i in range(self.cols): fpath.lineTo(i * self.step, self.floor_y - self.pile[i])
        fpath.lineTo(self.w, self.floor_y); fpath.closeSubpath()
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(245, 250, 255, 245)); p.drawPath(fpath)
        if self.plow_active: self.draw_plow(p, self.plow_x, self.floor_y, 1.0)
        for pf in self.puffs:
            p.setBrush(QColor(255, 255, 255, int(pf["l"] * 190)))
            p.drawEllipse(QPointF(pf["x"], pf["y"]), pf["r"], pf["r"])
        for f in self.flakes:
            r = f["r"]
            if r < 3.0:
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(255, 255, 255, int(f["al"] * 200)))
                p.drawEllipse(QPointF(f["x"], f["y"]), r * 0.85, r * 0.85)
            else:
                p.save(); p.translate(f["x"], f["y"]); p.rotate(math.degrees(f["rot"]))
                pen = QPen(QColor(255, 255, 255, int(f["al"] * 255)), max(1.0, r * 0.18))
                pen.setCapStyle(Qt.PenCapStyle.RoundCap); p.setPen(pen)
                for _ in range(6):
                    p.rotate(60); p.drawLine(QPointF(0, 0), QPointF(0, -r))
                    by, bl = -r * 0.58, r * 0.34
                    p.drawLine(QPointF(0, by), QPointF(-bl * 0.75, by - bl * 0.65))
                    p.drawLine(QPointF(0, by), QPointF(bl * 0.75, by - bl * 0.65))
                p.restore()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MacSnowWin11()
    sys.exit(app.exec())
