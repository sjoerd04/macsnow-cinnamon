import gi, random, math, cairo
from Xlib import display as xdisplay, X
from Xlib.ext import shape
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib

BALK_HOOGTE = 40
MAX_VLOER = 65.0
MAX_VENSTER = 25.0

class SnowOverlay(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_decorated(False)
        self.set_app_paintable(True)
        self.set_keep_above(True)
        self.set_accept_focus(False)
        self.set_focus_on_map(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_type_hint(Gdk.WindowTypeHint.DOCK)
        self.stick()
        vis = self.get_screen().get_rgba_visual()
        if vis: self.set_visual(vis)
        geom = Gdk.Display.get_default().get_primary_monitor().get_geometry()
        self.w, self.h = geom.width, geom.height
        self.move(geom.x, geom.y)
        self.resize(self.w, self.h)
        self.floor_y = self.h - BALK_HOOGTE
        self.step = 6
        self.cols = (self.w // self.step) + 2
        self.pile = [2.0] * self.cols
        self.puffs = []
        self.xdisp = xdisplay.Display()
        self.xroot = self.xdisp.screen().root
        self.A_LIST = self.xdisp.intern_atom("_NET_CLIENT_LIST_STACKING")
        self.A_STATE = self.xdisp.intern_atom("_NET_WM_STATE")
        self.A_HIDDEN = self.xdisp.intern_atom("_NET_WM_STATE_HIDDEN")
        self.A_EXT = self.xdisp.intern_atom("_NET_FRAME_EXTENTS")
        self.own_xid = None
        self.win_data = {}
        self.active_windows = []
        self.tick = 0
        self.plow_active = False
        self.plow_x = -160.0
        self.beacon = 0.0
        self.flakes = []
        for _ in range(220):
            d = random.random()
            self.flakes.append({"x": random.uniform(0, self.w), "y": random.uniform(-self.h, self.floor_y), "r": 1.8 + d * 5.2, "sy": 0.9 + d * 2.2, "dr": random.uniform(-0.4, 0.4), "sw": random.uniform(0, 6.28), "rot": random.uniform(0, 6.28), "rspd": random.uniform(-0.025, 0.025), "al": 0.4 + d * 0.6})
        self.connect("draw", self.on_draw)
        self.connect("map-event", self.click_through)
        GLib.timeout_add(16, self.on_tick)
        self.show_all()

    def click_through(self, *a):
        gw = self.get_window()
        if not gw: return
        self.own_xid = gw.get_xid()
        xw = self.xdisp.create_resource_object("window", self.own_xid)
        xw.shape_rectangles(shape.SO.Set, shape.SK.Input, 0, 0, 0, [])
        self.xdisp.sync()

    def spawn_window_poof(self, wd):
        wx, wy, ww = wd["lx"], wd["ly"], wd["lw"]
        wp = wd["pile"]
        for i in range(0, len(wp), 3):
            if wp[i] > 2.0:
                self.puff(wx + i * self.step, wy - wp[i] * 0.5, min(5.0, 2.5 + wp[i] * 0.1), boost=1.35)
    def update_windows(self):
        try:
            prop = self.xroot.get_full_property(self.A_LIST, X.AnyPropertyType)
            if not prop: self.active_windows = []; return
            xids = prop.value
        except Exception: return
        vis, seen = [], set()
        for xid in reversed(xids):
            if xid == self.own_xid: continue
            try:
                w = self.xdisp.create_resource_object("window", xid)
                if w.get_attributes().map_state != X.IsViewable: continue
                st = w.get_full_property(self.A_STATE, X.AnyPropertyType)
                if st and self.A_HIDDEN in st.value: continue
                g = w.get_geometry()
                c = w.translate_coords(self.xroot, 0, 0)
                wx, wy, ww, wh = -c.x, -c.y, g.width, g.height
                ext = w.get_full_property(self.A_EXT, X.AnyPropertyType)
                if ext and len(ext.value) >= 4:
                    l, r, t, b = ext.value[:4]
                    wx -= l; wy -= t; ww += l + r; wh += t + b
                if ww < 120 or wh < 80 or wy < 25 or wy > self.floor_y - 30:
                    vis.append({"x": wx, "y": wy, "w": ww, "h": wh, "ok": False})
                    continue
                seen.add(xid)
                cols = (ww // self.step) + 1
                if xid not in self.win_data or len(self.win_data[xid]["pile"]) != cols:
                    self.win_data[xid] = {"pile": [1.5] * cols, "plow": False, "px": -90.0, "lx": wx, "ly": wy, "lw": ww}
                else:
                    self.win_data[xid]["lx"], self.win_data[xid]["ly"], self.win_data[xid]["lw"] = wx, wy, ww
                vis.append({"x": wx, "y": wy, "w": ww, "h": wh, "ok": True, "d": self.win_data[xid]})
            except Exception: continue
        for oid in list(self.win_data.keys()):
            if oid not in seen:
                self.spawn_window_poof(self.win_data[oid])
                del self.win_data[oid]
        self.active_windows = vis

    def covered(self, px, py, idx):
        for i in range(idx):
            w = self.active_windows[i]
            top_margin = MAX_VENSTER + 10 if w["ok"] else 0
            if w["x"] - 4 <= px <= w["x"] + w["w"] + 4 and w["y"] - top_margin <= py <= w["y"] + w["h"]:
                return True
        return False

    def puff(self, x, y, r, boost=1.0):
        for _ in range(3 if r < 3.5 else 5):
            ang = random.uniform(-2.67, -0.47)
            spd = random.uniform(0.6, 1.8) * (r / 3.0) * boost
            self.puffs.append({"x": x, "y": y - 1, "vx": math.cos(ang)*spd, "vy": math.sin(ang)*spd, "r": random.uniform(1.0, 2.4), "l": 1.0})

    def on_tick(self):
        self.tick += 1
        self.beacon += 0.25
        if self.tick % 18 == 0: self.update_windows()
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
            if self.plow_x > self.w + 180: self.plow_active = False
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
                if wd["px"] > w["w"] + 80: wd["plow"] = False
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
        self.queue_draw()
        return True
    def rrect(self, cr, x, y, w, h, r):
        cr.new_sub_path()
        cr.arc(x+w-r, y+r, r, -1.57, 0); cr.arc(x+w-r, y+h-r, r, 0, 1.57)
        cr.arc(x+r, y+h-r, r, 1.57, 3.14); cr.arc(x+r, y+r, r, 3.14, 4.71)
        cr.close_path()

    def draw_plow(self, cr, px, py, sc=1.0):
        cr.save(); cr.translate(px, py); cr.scale(sc, sc)
        cr.rectangle(8, -4, 118, 4); cr.set_source_rgba(0.05, 0.08, 0.12, 0.45); cr.fill()
        cr.rectangle(4, -22, 8, 8); cr.set_source_rgba(0.2, 0.22, 0.25, 1.0); cr.fill()
        cr.rectangle(4, -21, 3, 5); cr.set_source_rgba(0.85, 0.12, 0.12, 1.0); cr.fill()
        self.rrect(cr, 10, -48, 52, 28, 4)
        gb = cairo.LinearGradient(0, -48, 0, -20); gb.add_color_stop_rgba(0, 0.98, 0.58, 0.06, 0.98); gb.add_color_stop_rgba(1, 0.82, 0.40, 0.02, 0.98)
        cr.set_source(gb); cr.fill()
        cr.set_source_rgba(0.72, 0.34, 0.02, 0.65)
        for rx in (20, 32, 44, 54): cr.rectangle(rx, -46, 2.5, 24); cr.fill()
        for i, sx in enumerate(range(12, 58, 6)):
            cr.set_source_rgba(1, 1, 1, 0.9) if i % 2 == 0 else cr.set_source_rgba(0.88, 0.15, 0.1, 0.95)
            cr.rectangle(sx, -23, 6, 3); cr.fill()
        cr.move_to(14, -48); cr.curve_to(26, -54, 46, -54, 58, -48); cr.close_path(); cr.set_source_rgba(0.95, 0.98, 1.0, 0.9); cr.fill()
        cr.rectangle(57, -60, 3.5, 38); cr.set_source_rgba(0.35, 0.38, 0.42, 0.95); cr.fill()
        self.rrect(cr, 62, -58, 38, 38, 6)
        gc = cairo.LinearGradient(0, -58, 0, -20); gc.add_color_stop_rgba(0, 1.0, 0.68, 0.12, 0.98); gc.add_color_stop_rgba(1, 0.86, 0.46, 0.04, 0.98)
        cr.set_source(gc); cr.fill()
        cr.set_line_width(1.2); cr.set_source_rgba(0.55, 0.25, 0.02, 0.7); self.rrect(cr, 66, -53, 28, 31, 3); cr.stroke()
        cr.rectangle(69, -35, 5, 2); cr.set_source_rgba(0.18, 0.2, 0.22, 1.0); cr.fill()
        self.rrect(cr, 75, -52, 19, 17, 3)
        gw = cairo.LinearGradient(75, -52, 94, -35); gw.add_color_stop_rgba(0, 0.85, 0.95, 1.0, 0.92); gw.add_color_stop_rgba(1, 0.45, 0.68, 0.85, 0.88)
        cr.set_source(gw); cr.fill()
        cr.rectangle(93, -47, 3, 9); cr.set_source_rgba(0.18, 0.2, 0.22, 1.0); cr.fill()
        cr.rectangle(98, -34, 3, 12); cr.set_source_rgba(0.25, 0.28, 0.32, 1.0); cr.fill()
        cr.rectangle(10, -20, 94, 8); cr.set_source_rgba(0.18, 0.20, 0.24, 0.98); cr.fill()
        cr.rectangle(67, -61, 26, 3); cr.set_source_rgba(0.25, 0.27, 0.30, 1.0); cr.fill()
        gl1 = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(self.beacon * 1.4))
        gl2 = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(self.beacon * 1.4 + 3.14))
        for lx, gl in ((70, gl1), (86, gl2)):
            self.rrect(cr, lx, -67, 6, 6, 2); cr.set_source_rgba(1.0, 0.52, 0.0, 1.0); cr.fill()
            bg = cairo.RadialGradient(lx + 3, -64, 1, lx + 3, -64, 24)
            bg.add_color_stop_rgba(0, 1.0, 0.75, 0.15, 0.85 * gl); bg.add_color_stop_rgba(0.5, 1.0, 0.50, 0.0, 0.35 * gl); bg.add_color_stop_rgba(1, 1.0, 0.45, 0.0, 0.0)
            cr.set_source(bg); cr.arc(lx + 3, -64, 24, 0, 6.28); cr.fill()
        cr.arc(100, -25, 2.5, 0, 6.28); cr.set_source_rgba(1.0, 0.98, 0.75, 1.0); cr.fill()
        bm = cairo.LinearGradient(101, -25, 195, -10); bm.add_color_stop_rgba(0, 1.0, 0.98, 0.82, 0.45); bm.add_color_stop_rgba(1, 1.0, 0.98, 0.82, 0.0)
        cr.move_to(101, -28); cr.line_to(195, -46); cr.line_to(195, 0); cr.line_to(101, -21); cr.close_path(); cr.set_source(bm); cr.fill()
        for wx in (27, 84):
            cr.arc(wx, -12, 13.5, 3.14, 6.28); cr.set_source_rgba(0.12, 0.13, 0.15, 0.95); cr.fill()
            cr.arc(wx, -11, 11, 0, 6.28); cr.set_source_rgba(0.16, 0.17, 0.19, 1.0); cr.fill()
            cr.arc(wx, -11, 5.5, 0, 6.28); cr.set_source_rgba(0.75, 0.78, 0.82, 1.0); cr.fill()
            cr.arc(wx, -11, 2.2, 0, 6.28); cr.set_source_rgba(0.25, 0.28, 0.32, 1.0); cr.fill()
        cr.set_line_width(3.0); cr.set_source_rgba(0.3, 0.32, 0.36, 1.0); cr.move_to(100, -18); cr.line_to(118, -22); cr.stroke()
        cr.set_line_width(1.8); cr.set_source_rgba(1.0, 0.45, 0.0, 1.0); cr.move_to(122, -36); cr.line_to(121, -48); cr.stroke()
        cr.move_to(106, -24); cr.line_to(123, -38); cr.curve_to(133, -25, 135, -10, 138, 0); cr.line_to(122, 0); cr.line_to(106, -16); cr.close_path()
        gbl = cairo.LinearGradient(106, -38, 138, 0); gbl.add_color_stop_rgba(0, 0.92, 0.24, 0.12, 0.98); gbl.add_color_stop_rgba(1, 0.70, 0.14, 0.06, 0.98)
        cr.set_source(gbl); cr.fill()
        cr.rectangle(122, -3, 16, 3); cr.set_source_rgba(0.82, 0.85, 0.88, 1.0); cr.fill()
        cr.restore()

    def on_draw(self, w, cr):
        cr.set_operator(cairo.OPERATOR_CLEAR); cr.paint(); cr.set_operator(cairo.OPERATOR_OVER)
        for idx in range(len(self.active_windows) - 1, -1, -1):
            win = self.active_windows[idx]
            if not win["ok"]: continue
            wd = win["d"]; wp = wd["pile"]; wx, wy, ww = win["x"], win["y"], win["w"]
            cr.save()
            cr.move_to(wx, wy)
            for i, hv in enumerate(wp): cr.line_to(min(wx + ww, wx + i * self.step), wy - hv)
            cr.line_to(wx + ww, wy); cr.close_path()
            wg = cairo.LinearGradient(0, wy - 35, 0, wy); wg.add_color_stop_rgba(0, 1, 1, 1, 0.95); wg.add_color_stop_rgba(1, 0.88, 0.94, 1, 0.98)
            cr.set_source(wg); cr.fill()
            if wd["plow"]:
                cr.save(); cr.rectangle(wx - 20, wy - 60, ww + 40, 65); cr.clip()
                self.draw_plow(cr, wx + wd["px"], wy, 0.58); cr.restore()
            cr.set_operator(cairo.OPERATOR_CLEAR)
            for h_idx in range(idx):
                hw = self.active_windows[h_idx]
                margin = MAX_VENSTER + 40 if hw["ok"] else 0
                cr.rectangle(hw["x"], hw["y"] - margin, hw["w"], hw["h"] + margin); cr.fill()
            cr.restore()
        cr.move_to(0, self.floor_y)
        for i in range(self.cols): cr.line_to(i * self.step, self.floor_y - self.pile[i])
        cr.line_to(self.w, self.floor_y); cr.close_path()
        pg = cairo.LinearGradient(0, self.floor_y - 65, 0, self.floor_y); pg.add_color_stop_rgba(0, 1, 1, 1, 0.95); pg.add_color_stop_rgba(1, 0.85, 0.92, 1, 0.98)
        cr.set_source(pg); cr.fill()
        if self.plow_active: self.draw_plow(cr, self.plow_x, self.floor_y, 1.0)
        for p in self.puffs:
            cr.set_source_rgba(1.0, 1.0, 1.0, p["l"] * 0.75)
            cr.arc(p["x"], p["y"], p["r"], 0, 6.28); cr.fill()
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        for f in self.flakes:
            r = f["r"]
            if r < 3.0:
                cr.set_source_rgba(1.0, 1.0, 1.0, f["al"] * 0.8)
                cr.arc(f["x"], f["y"], r * 0.85, 0, 6.28); cr.fill()
            else:
                cr.save(); cr.translate(f["x"], f["y"]); cr.rotate(f["rot"])
                cr.set_source_rgba(1.0, 1.0, 1.0, f["al"]); cr.set_line_width(max(1.0, r * 0.18))
                for _ in range(6):
                    cr.rotate(1.04719755); cr.move_to(0, 0); cr.line_to(0, -r)
                    by, bl = -r * 0.58, r * 0.34
                    cr.move_to(0, by); cr.line_to(-bl * 0.75, by - bl * 0.65)
                    cr.move_to(0, by); cr.line_to(bl * 0.75, by - bl * 0.65)
                cr.stroke(); cr.restore()

SnowOverlay()
Gtk.main()
