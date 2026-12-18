"""
Player video minimal, fara chenar. Fereastra ia exact forma clipului.
Motor: libVLC (toate formatele video/audio si toate subtitrarile: SRT, ASS/SSA,
VTT, SUB/IDX, SMI, TTML, PGS, DVB, subtitrari incorporate in MKV/MP4 etc.)

Utilizare:  pythonw player.pyw [fisier]   (sau dublu-clic pe player.pyw)
  Dublu-clic ............ ecran complet
  Trage cu mouse-ul ..... muta fereastra
  Clic-dreapta .......... meniu (deschide, subtitrare, piste, inchide)
  Spatiu ................ play / pauza
  Sageti stanga/dreapta . -/+ 10 s
  Rotita ................ volum      Ctrl+rotita ... marime fereastra
  O / S / V / A ......... deschide video / incarca subtitrare / pista subtitrare / pista audio
  R ..................... repetare   Esc ........... iesire din ecran complet / inchide
"""
import ctypes
import ctypes.wintypes as wt
import math
import os
import sys
import tkinter as tk
from tkinter import filedialog

from PIL import Image, ImageChops, ImageDraw, ImageFont

# --- gaseste libVLC: intai cel inclus langa program, apoi un VLC instalat --------
_here = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
for _d in (os.path.join(_here, "vlc"), getattr(sys, "_MEIPASS", _here) + r"\vlc",
           r"C:\Program Files\VideoLAN\VLC", r"C:\Program Files (x86)\VideoLAN\VLC"):
    if os.path.isfile(os.path.join(_d, "libvlc.dll")):
        os.add_dll_directory(_d)
        os.environ["PATH"] = _d + os.pathsep + os.environ.get("PATH", "")
        os.environ["PYTHON_VLC_LIB_PATH"] = os.path.join(_d, "libvlc.dll")
        os.environ["PYTHON_VLC_MODULE_PATH"] = os.path.join(_d, "plugins")
        os.environ["VLC_PLUGIN_PATH"] = os.path.join(_d, "plugins")
        break
import vlc  # noqa: E402

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

VIDEO_EXT = ("*.mkv *.mp4 *.avi *.mov *.wmv *.flv *.webm *.m4v *.mpg *.mpeg *.ts *.m2ts "
             "*.mts *.vob *.3gp *.ogv *.rm *.rmvb *.asf *.divx *.f4v *.mxf")
AUDIO_EXT = ("*.mp3 *.flac *.wav *.aac *.m4a *.ogg *.opus *.wma *.ac3 *.dts *.ape *.alac "
             "*.aiff *.mka *.mid")
SUB_EXT = "*.srt *.ass *.ssa *.vtt *.sub *.idx *.smi *.sami *.ttml *.dfxp *.txt *.usf *.sup *.mpl *.jss *.rt *.pjs"

HIDE_AFTER_MS = 2200
WHITE = (255, 255, 255)
ACCENT = (110, 190, 255)
SS = 4  # supersampling pentru margini netede


# =============================================================================
# Fereastra stratificata (transparenta per-pixel) pentru controale
# =============================================================================
class _BLEND(ctypes.Structure):
    _fields_ = [("op", ctypes.c_byte), ("flags", ctypes.c_byte),
                ("alpha", ctypes.c_ubyte), ("fmt", ctypes.c_byte)]


class _BMIH(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG),
                ("biYPelsPerMeter", wt.LONG), ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]


_u32, _g32 = ctypes.windll.user32, ctypes.windll.gdi32
_g32.CreateDIBSection.restype = wt.HBITMAP
_g32.CreateDIBSection.argtypes = [wt.HDC, ctypes.c_void_p, wt.UINT, ctypes.POINTER(ctypes.c_void_p), wt.HANDLE, wt.DWORD]
_g32.CreateCompatibleDC.restype = wt.HDC
_g32.CreateCompatibleDC.argtypes = [wt.HDC]
_g32.SelectObject.restype = wt.HGDIOBJ
_g32.SelectObject.argtypes = [wt.HDC, wt.HGDIOBJ]
_g32.DeleteObject.argtypes = [wt.HGDIOBJ]
_g32.DeleteDC.argtypes = [wt.HDC]
_u32.GetDC.restype = wt.HDC
_u32.GetDC.argtypes = [wt.HWND]
_u32.ReleaseDC.argtypes = [wt.HWND, wt.HDC]
_u32.UpdateLayeredWindow.argtypes = [wt.HWND, wt.HDC, ctypes.c_void_p, ctypes.c_void_p, wt.HDC,
                                     ctypes.c_void_p, wt.COLORREF, ctypes.c_void_p, wt.DWORD]
_u32.GetAncestor.restype = wt.HWND
_u32.GetAncestor.argtypes = [wt.HWND, wt.UINT]
_u32.GetWindowLongW.argtypes = [wt.HWND, ctypes.c_int]
_u32.SetWindowLongW.argtypes = [wt.HWND, ctypes.c_int, wt.LONG]
_u32.GetParent.restype = wt.HWND
_u32.GetParent.argtypes = [wt.HWND]


def push_layered(hwnd, img, x, y, alpha):
    """Afiseaza o imagine RGBA pe o fereastra WS_EX_LAYERED."""
    w, h = img.size
    r, g, b, a = img.split()
    r, g, b = (ImageChops.multiply(c, a) for c in (r, g, b))  # alfa premultiplicat
    data = Image.merge("RGBA", (r, g, b, a)).tobytes("raw", "BGRA")
    screen = _u32.GetDC(None)
    mem = _g32.CreateCompatibleDC(screen)
    bmi = _BMIH(ctypes.sizeof(_BMIH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    bits = ctypes.c_void_p()
    hbmp = _g32.CreateDIBSection(mem, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
    ctypes.memmove(bits, data, len(data))
    old = _g32.SelectObject(mem, hbmp)
    _u32.UpdateLayeredWindow(hwnd, screen, ctypes.byref(wt.POINT(x, y)), ctypes.byref(wt.SIZE(w, h)),
                             mem, ctypes.byref(wt.POINT(0, 0)), 0,
                             ctypes.byref(_BLEND(0, 0, int(alpha), 1)), 2)
    _g32.SelectObject(mem, old)
    _g32.DeleteObject(hbmp)
    _g32.DeleteDC(mem)
    _u32.ReleaseDC(None, screen)


_WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)


class _WNDCLASSEXW(ctypes.Structure):
    _fields_ = [("cbSize", wt.UINT), ("style", wt.UINT), ("lpfnWndProc", _WNDPROC),
                ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HINSTANCE),
                ("hIcon", wt.HICON), ("hCursor", wt.HANDLE), ("hbrBackground", wt.HBRUSH),
                ("lpszMenuName", wt.LPCWSTR), ("lpszClassName", wt.LPCWSTR), ("hIconSm", wt.HICON)]


_u32.DefWindowProcW.restype = ctypes.c_ssize_t
_u32.DefWindowProcW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
_u32.CreateWindowExW.restype = wt.HWND
_u32.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int,
                                 ctypes.c_int, ctypes.c_int, wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID]
_u32.LoadCursorW.restype = wt.HANDLE
_u32.LoadCursorW.argtypes = [wt.HINSTANCE, ctypes.c_void_p]
_u32.SetCursor.argtypes = [wt.HANDLE]
_u32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
_u32.SetCapture.argtypes = [wt.HWND]
_u32.DestroyWindow.argtypes = [wt.HWND]
_u32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.UINT]


class _Ev:
    def __init__(self, x, y, left_down=False):
        pt = wt.POINT()
        _u32.GetCursorPos(ctypes.byref(pt))
        self.x, self.y, self.x_root, self.y_root, self.left_down = x, y, pt.x, pt.y, left_down


class OverlayWindow:
    """Fereastra popup Win32 stratificata (transparenta per-pixel), detinuta de fereastra player-ului.
    Mesajele ei sunt livrate de bucla de evenimente Tk (acelasi fir)."""
    _registered = False

    def __init__(self, player):
        self.p = player
        self.hwnd = None
        self.queue = []
        self._proc = _WNDPROC(self._wndproc)       # pastram referinta, altfel e colectata
        self.cur_arrow = _u32.LoadCursorW(None, 32512)
        self.cur_hand = _u32.LoadCursorW(None, 32649)
        hinst = ctypes.windll.kernel32.GetModuleHandleW(None)
        self.cls = "GrizzlyPlayerOverlay"
        wc = _WNDCLASSEXW(ctypes.sizeof(_WNDCLASSEXW), 0, self._proc, 0, 0, hinst,
                          None, self.cur_arrow, None, None, self.cls, None)
        ctypes.windll.user32.RegisterClassExW(ctypes.byref(wc))
        self.hinst = hinst

    def _ensure(self):
        owner = self.p.root_hwnd()
        if self.hwnd and self.owner == owner:
            return
        if self.hwnd:
            _u32.DestroyWindow(self.hwnd)
        # WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE ; WS_POPUP
        self.hwnd = _u32.CreateWindowExW(0x80000 | 0x80 | 0x08000000, self.cls, "", 0x80000000,
                                         0, 0, 1, 1, owner, None, self.hinst, None)
        self.owner = owner

    def show(self):
        self._ensure()
        self.p._render()
        _u32.ShowWindow(self.hwnd, 4)               # SW_SHOWNOACTIVATE

    def hide(self):
        if self.hwnd:
            _u32.ShowWindow(self.hwnd, 0)

    def destroy(self):
        if self.hwnd:
            _u32.DestroyWindow(self.hwnd)
            self.hwnd = None

    def pump(self):
        """Ruleaza din bucla Tk: proceseaza evenimentele primite de fereastra."""
        q, self.queue = self.queue, []
        moves = [e for k, e in q if k == "move"]
        for kind, e in q:
            if kind == "move":
                if e is not moves[-1]:
                    continue                        # pastram doar ultima miscare
                self.p._ov_motion(e)
            elif kind == "down":
                self.p._ov_press(e)
            elif kind == "up":
                self.p._ov_release(e)
            elif kind == "menu":
                self.p._menu(e)

    def _wndproc(self, hwnd, msg, wp, lp):
        # Atentie: aici NU apelam Tk (tkinter nu suporta reintrarea); doar punem in coada.
        try:
            x = ctypes.c_short(lp & 0xFFFF).value
            y = ctypes.c_short((lp >> 16) & 0xFFFF).value
            if msg == 0x0200:                       # WM_MOUSEMOVE
                self.queue.append(("move", _Ev(x, y, bool(wp & 1))))
                return 0
            if msg == 0x0201:                       # WM_LBUTTONDOWN
                _u32.SetCapture(hwnd)
                self.queue.append(("down", _Ev(x, y, True)))
                return 0
            if msg == 0x0202:                       # WM_LBUTTONUP
                _u32.ReleaseCapture()
                self.queue.append(("up", _Ev(x, y)))
                return 0
            if msg == 0x0205:                       # WM_RBUTTONUP
                self.queue.append(("menu", _Ev(x, y)))
                return 0
            if msg == 0x0020:                       # WM_SETCURSOR
                _u32.SetCursor(self.cur_hand if self.p.hover else self.cur_arrow)
                return 1
            if msg == 0x0021:                       # WM_MOUSEACTIVATE -> nu fura focusul
                return 3
        except Exception:
            pass
        return _u32.DefWindowProcW(hwnd, msg, wp, lp)


# =============================================================================
# Iconite vectoriale, desenate cu antialiasing
# =============================================================================
def _arrow_head(d, cx, cy, r, ang_deg, direction, size, fill):
    """Varf de sageata pe un cerc, la unghiul dat, orientat in sensul miscarii."""
    a = math.radians(ang_deg)
    px, py = cx + r * math.cos(a), cy + r * math.sin(a)
    tx, ty = -math.sin(a) * direction, math.cos(a) * direction      # tangenta
    nx, ny = math.cos(a), math.sin(a)                               # normala
    tip = (px + tx * size, py + ty * size)
    d.polygon([tip, (px + nx * size * 0.75, py + ny * size * 0.75),
               (px - nx * size * 0.75, py - ny * size * 0.75)], fill=fill)


def make_icon(kind, px, color, font_path):
    S = px * SS
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = color + (255,)
    lw = max(2, round(S * 0.085))
    if kind == "play":
        pts = [(S * .30, S * .18), (S * .30, S * .82), (S * .84, S * .50)]
        d.polygon(pts, fill=c)
        d.line(pts + [pts[0]], fill=c, width=round(S * .10), joint="curve")
        for p in pts:
            rr = S * .05
            d.ellipse((p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr), fill=c)
    elif kind == "pause":
        r = S * .06
        d.rounded_rectangle((S * .24, S * .18, S * .41, S * .82), r, fill=c)
        d.rounded_rectangle((S * .59, S * .18, S * .76, S * .82), r, fill=c)
    elif kind == "stop":
        d.rounded_rectangle((S * .22, S * .22, S * .78, S * .78), S * .09, fill=c)
    elif kind == "back":
        cx = cy = S / 2
        r = S * .36
        d.arc((cx - r, cy - r, cx + r, cy + r), start=-40, end=225, fill=c, width=lw)
        _arrow_head(d, cx, cy, r, 228, -1, S * .15, c)
        f = ImageFont.truetype(font_path, round(S * .30))
        d.text((cx, cy + S * .02), "10", font=f, fill=c, anchor="mm")
    elif kind == "repeat":
        x0, x1, y0, y1 = S * .16, S * .84, S * .30, S * .70
        d.rounded_rectangle((x0, y0, x1, y1), S * .16, outline=c, width=lw)
        # golurile unde stau sagetile
        d.rectangle((S * .40, y0 - lw, S * .52, y0 + lw), fill=(0, 0, 0, 0))
        d.rectangle((S * .48, y1 - lw, S * .60, y1 + lw), fill=(0, 0, 0, 0))
        h = S * .13
        yt, yb = y0 + lw / 2 - 1, y1 - lw / 2
        d.polygon([(S * .56, yt), (S * .42, yt - h), (S * .42, yt + h)], fill=c)
        d.polygon([(S * .44, yb), (S * .58, yb - h), (S * .58, yb + h)], fill=c)
    return im.resize((px, px), Image.LANCZOS)


# =============================================================================
class Player:
    def __init__(self, path=None):
        self.root = tk.Tk()
        self.root.title("Grizzly Player")
        self.root.configure(bg="black")
        self.root.overrideredirect(True)            # fara chenar / bara de titlu
        self.k = self.root.winfo_fpixels("1i") / 96.0   # scalare DPI
        self.root.geometry(f"{int(960 * self.k)}x{int(540 * self.k)}+200+150")

        self.video = tk.Frame(self.root, bg="black", highlightthickness=0, bd=0)
        self.video.pack(fill="both", expand=True)

        self.vlc = vlc.Instance("--no-video-title-show", "--quiet",
                                "--sub-autodetect-fuzzy=3", "--subsdec-encoding=UTF-8")
        self.mp = self.vlc.media_player_new()
        self.mp.video_set_mouse_input(False)       # mouse-ul ajunge la fereastra noastra
        self.mp.video_set_key_input(False)
        self.root.update_idletasks()
        self.mp.set_hwnd(self.video.winfo_id())

        self.repeat = False
        self.fullscreen = False
        self.saved_geom = None
        self.fit_key = None
        self.audio_only = False
        self.play_ticks = 0
        self.last_motion = 0
        self.last_ptr = None
        self.drag = None
        self.seeking = False
        self.hover = None
        self.seek_preview = None

        self._build_overlay()
        self._bind()
        self._fix_taskbar()
        self.root.after(100, self._tick)

        if path:
            self.open(path)

    # ---------------------------------------------------------------- overlay
    def _build_overlay(self):
        k = self.k
        self.OH = int(110 * k)                       # inaltimea zonei de control
        fonts = r"C:\Windows\Fonts"
        self.font_path = os.path.join(fonts, "segoeuisb.ttf")
        if not os.path.isfile(self.font_path):
            self.font_path = os.path.join(fonts, "segoeui.ttf")
        self.time_font = ImageFont.truetype(os.path.join(fonts, "segoeui.ttf"), max(10, int(12 * k)))

        sz = {"back": 24, "play": 28, "pause": 28, "stop": 22, "repeat": 24}
        self.icons = {}
        for name, s in sz.items():
            px = int(s * k)
            self.icons[name] = {
                "n": make_icon(name, px, WHITE, self.font_path),
                "a": make_icon(name, px, ACCENT, self.font_path),
            }

        # fereastra controalelor e o fereastra Win32 proprie (nu Tk), stratificata
        self.ov = OverlayWindow(self)
        self.ov_w = 1
        self.root.after(15, self._pump)
        self.ov_visible = False
        self.ov_alpha = 0.0
        self.ov_target = 0.0
        self.fading = False

    def _pump(self):
        try:
            self.ov.pump()
        finally:
            self.root.after(15, self._pump)

    def root_hwnd(self):
        return _u32.GetAncestor(self.root.winfo_id(), 2)

    def _layout(self, w):
        """Pozitiile elementelor in fereastra de control."""
        k, H = self.k, self.OH
        pad = int(18 * k)
        row_y = H - int(28 * k)
        bar_y = H - int(58 * k)
        gap = int(46 * k)
        names = ["back", "play", "stop", "repeat"]
        cx0 = w // 2 - int(gap * 1.5)
        btns = {n: (cx0 + i * gap, row_y) for i, n in enumerate(names)}
        return {"pad": pad, "bar_y": bar_y, "btns": btns, "hit_r": int(20 * k)}

    def _hit(self, x, y):
        L = self._layout(self.ov_w)
        for n, (cx, cy) in L["btns"].items():
            if (x - cx) ** 2 + (y - cy) ** 2 <= L["hit_r"] ** 2:
                return n
        if abs(y - L["bar_y"]) <= int(9 * self.k) and L["pad"] - 6 <= x <= self.ov_w - L["pad"] + 6:
            return "bar"
        return None

    def _render(self):
        if not self.ov_visible or not self.ov.hwnd:
            return
        k, H = self.k, self.OH
        x, y = self.root.winfo_rootx(), self.root.winfo_rooty()
        w, h = self.root.winfo_width(), self.root.winfo_height()
        H = min(H, h)
        self.ov_w = w
        self.ov_pos = (x, y + h - H, w, H)

        # gradient discret: transparent sus, umbra fina jos
        col = Image.linear_gradient("L").resize((1, H))
        col = col.point(lambda v: int(175 * (v / 255) ** 1.8))
        img = Image.new("RGBA", (w, H), (0, 0, 0, 0))
        img.putalpha(col.resize((w, H)))
        L = self._layout(w)

        # bara de progres
        ln = self.mp.get_length()
        pos = self.seek_preview if self.seek_preview is not None else (self.mp.get_position() if ln > 0 else 0)
        pos = max(0.0, min(1.0, pos or 0))
        x0, x1 = L["pad"], w - L["pad"]
        hot = self.hover == "bar" or self.seeking
        th = (5 if hot else 3) * k
        bh = int(20 * k)
        bar = Image.new("RGBA", ((x1 - x0 + 2 * bh) * SS, bh * SS), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bar)
        cy = bh * SS / 2
        bx0, bx1 = bh * SS, (x1 - x0 + bh) * SS
        r = th * SS / 2
        bd.rounded_rectangle((bx0, cy - r, bx1, cy + r), r, fill=(255, 255, 255, 70))
        px = bx0 + (bx1 - bx0) * pos
        if px > bx0:
            bd.rounded_rectangle((bx0, cy - r, max(px, bx0 + 2 * r), cy + r), r, fill=ACCENT + (255,) if hot else (255, 255, 255, 235))
        if hot:
            kr = 7 * k * SS
            bd.ellipse((px - kr, cy - kr, px + kr, cy + kr), fill=(255, 255, 255, 255))
        bar = bar.resize((x1 - x0 + 2 * bh, bh), Image.LANCZOS)
        img.alpha_composite(bar, (x0 - bh, L["bar_y"] - bh // 2))

        # butoane
        d = ImageDraw.Draw(img)
        for n, (cx, cy2) in L["btns"].items():
            name = n
            if n == "play" and self.mp.is_playing():
                name = "pause"
            hov = self.hover == n
            if hov:
                rr = L["hit_r"]
                halo = Image.new("RGBA", (rr * 2 * SS, rr * 2 * SS), (0, 0, 0, 0))
                ImageDraw.Draw(halo).ellipse((0, 0, rr * 2 * SS - 1, rr * 2 * SS - 1), fill=(255, 255, 255, 34))
                halo = halo.resize((rr * 2, rr * 2), Image.LANCZOS)
                img.alpha_composite(halo, (cx - rr, cy2 - rr))
            active = n == "repeat" and self.repeat
            ic = self.icons[name]["a" if active else "n"]
            if not hov and not active:
                ic = ic.copy()
                ic.putalpha(ic.getchannel("A").point(lambda v: int(v * 0.82)))
            img.alpha_composite(ic, (cx - ic.width // 2, cy2 - ic.height // 2))
            if active:
                dr = 2 * k
                dy = cy2 + int(17 * k)
                d.ellipse((cx - dr, dy - dr, cx + dr, dy + dr), fill=ACCENT + (255,))

        # timp
        if ln > 0:
            t = self.seek_preview * ln if self.seek_preview is not None else self.mp.get_time()
            txt = f"{self._fmt(t)}  /  {self._fmt(ln)}"
            d.text((w - L["pad"], L["btns"]["play"][1]), txt, font=self.time_font,
                   fill=(255, 255, 255, 190), anchor="rm")

        push_layered(self.ov.hwnd, img, x, y + h - H, self.ov_alpha * 255)

    def show_overlay(self):
        self.root.configure(cursor="")
        if not self.ov_visible:
            self.ov_visible = True
            self.ov.show()
        self._fade_to(1.0)

    def hide_overlay(self):
        self._fade_to(0.0)
        if self._pointer_inside():
            self.root.configure(cursor="none")

    def _fade_to(self, target):
        self.ov_target = target
        if not self.fading and self.ov_alpha != target:
            self.fading = True
            self._fade_step()

    def _fade_step(self):
        step = 0.16 if self.ov_target > self.ov_alpha else 0.09
        if self.ov_target > self.ov_alpha:
            self.ov_alpha = min(self.ov_target, self.ov_alpha + step)
        else:
            self.ov_alpha = max(self.ov_target, self.ov_alpha - step)
        if self.ov_alpha <= 0:
            self.ov.hide()
            self.ov_visible = False
            self.hover = None
        else:
            self._render()
        if self.ov_alpha != self.ov_target:
            self.root.after(16, self._fade_step)
        else:
            self.fading = False

    # ---- evenimente pe controale
    def _set_hover(self, h):
        if h != self.hover:
            self.hover = h
            self._render()

    def _ov_motion(self, e):
        self._activity()
        self._set_hover(self._hit(e.x, e.y))
        if e.left_down:
            self._ov_drag(e)

    def _bar_pos(self, x):
        L = self._layout(self.ov_w)
        return max(0.0, min(1.0, (x - L["pad"]) / max(1, self.ov_w - 2 * L["pad"])))

    def _ov_press(self, e):
        h = self._hit(e.x, e.y)
        self._activity()
        if h == "back":
            self.skip(-10)
        elif h == "play":
            self.toggle()
        elif h == "stop":
            self.stop()
        elif h == "repeat":
            self.toggle_repeat()
        elif h == "bar":
            self.seeking = True
            self.seek_preview = self._bar_pos(e.x)
        else:
            self._drag_start(e)
        self.root.after(60, self._render)

    def _ov_drag(self, e):
        if self.seeking:
            self.seek_preview = self._bar_pos(e.x)
            self._render()
        else:
            self._drag_move(e)

    def _ov_release(self, e):
        if self.seeking:
            if self.mp.is_seekable():
                self.mp.set_position(self._bar_pos(e.x))
            self.seeking = False
            self.root.after(150, self._clear_preview)
        self.drag = None

    def _clear_preview(self):
        self.seek_preview = None
        self._render()

    # ---------------------------------------------------------------- bindings
    def _bind(self):
        r = self.root
        for w in (r, self.video):
            w.bind("<ButtonPress-1>", self._drag_start)
            w.bind("<B1-Motion>", self._drag_move)
            w.bind("<Double-Button-1>", lambda e: self.toggle_fullscreen())
            w.bind("<Button-3>", self._menu)
            w.bind("<Motion>", self._activity)
        r.bind_all("<MouseWheel>", self._wheel)
        r.bind_all("<space>", lambda e: self.toggle())
        r.bind_all("<Left>", lambda e: self.skip(-10))
        r.bind_all("<Right>", lambda e: self.skip(10))
        r.bind_all("<Up>", lambda e: self.volume(+5))
        r.bind_all("<Down>", lambda e: self.volume(-5))
        r.bind_all("<Escape>", lambda e: self.toggle_fullscreen() if self.fullscreen else self.quit())
        r.bind_all("<f>", lambda e: self.toggle_fullscreen())
        r.bind_all("<o>", lambda e: self.ask_open())
        r.bind_all("<s>", lambda e: self.ask_subtitle())
        r.bind_all("<v>", lambda e: self.cycle_track("spu"))
        r.bind_all("<a>", lambda e: self.cycle_track("audio"))
        r.bind_all("<r>", lambda e: self.toggle_repeat())
        r.bind_all("<m>", lambda e: self.mp.audio_toggle_mute())
        r.bind("<Configure>", lambda e: self._render())

    def _fix_taskbar(self):
        """overrideredirect ascunde fereastra din bara de activitati; o readucem."""
        try:
            hwnd = _u32.GetParent(self.root.winfo_id())
            st = _u32.GetWindowLongW(hwnd, -20)
            st = (st & ~0x80) | 0x40000          # fara TOOLWINDOW, cu APPWINDOW
            _u32.SetWindowLongW(hwnd, -20, st)
            self.root.withdraw()
            self.root.after(10, self.root.deiconify)
        except Exception:
            pass

    # ---------------------------------------------------------------- media
    def open(self, path):
        m = self.vlc.media_new(path)
        self.mp.set_media(m)
        self.fit_key = None
        self.audio_only = False
        self.play_ticks = 0
        self.mp.video_set_aspect_ratio(None)
        self.root.title(os.path.basename(path))
        self.mp.play()
        self.show_overlay()
        self.last_motion = self._now()

    def ask_open(self):
        p = filedialog.askopenfilename(parent=self.root, title="Deschide fisier", filetypes=[
            ("Video si audio", VIDEO_EXT + " " + AUDIO_EXT),
            ("Video", VIDEO_EXT), ("Audio", AUDIO_EXT), ("Toate fisierele", "*.*")])
        if p:
            self.open(p)

    def ask_subtitle(self):
        if not self.mp.get_media():
            return
        p = filedialog.askopenfilename(parent=self.root, title="Incarca subtitrare",
                                       filetypes=[("Subtitrari", SUB_EXT), ("Toate fisierele", "*.*")])
        if p:
            uri = "file:///" + os.path.abspath(p).replace("\\", "/")
            self.mp.add_slave(vlc.MediaSlaveType.subtitle, uri, True)

    def tracks(self, kind):
        d = self.mp.video_get_spu_description() if kind == "spu" else self.mp.audio_get_track_description()
        return [(i, (n.decode("utf-8", "replace") if isinstance(n, bytes) else n)) for i, n in (d or [])]

    def cycle_track(self, kind):
        t = self.tracks(kind)
        if not t:
            return
        cur = self.mp.video_get_spu() if kind == "spu" else self.mp.audio_get_track()
        ids = [i for i, _ in t]
        nxt = ids[(ids.index(cur) + 1) % len(ids)] if cur in ids else ids[0]
        self.set_track(kind, nxt)

    def set_track(self, kind, tid):
        (self.mp.video_set_spu if kind == "spu" else self.mp.audio_set_track)(tid)

    def toggle(self):
        if not self.mp.get_media():
            return self.ask_open()
        st = self.mp.get_state()
        if st in (vlc.State.Ended, vlc.State.Stopped):
            self.mp.stop()
            self.mp.play()
        else:
            self.mp.pause()

    def stop(self):
        self.mp.stop()

    def skip(self, sec):
        if self.mp.is_seekable():
            self.mp.set_time(max(0, self.mp.get_time() + int(sec * 1000)))

    def volume(self, d):
        self.mp.audio_set_volume(max(0, min(200, self.mp.audio_get_volume() + d)))

    def toggle_repeat(self):
        self.repeat = not self.repeat
        self._render()

    # ---------------------------------------------------------------- forma clipului
    def display_shape(self):
        """Proportia reala de afisare: rezolutie x SAR (pixeli nepatrati), cu rotatie."""
        vw, vh = self.mp.video_get_size(0)
        if not vw or not vh:
            return None
        sar, transposed = 1.0, False
        try:
            for t in self.mp.get_media().tracks_get() or []:
                if t.type == vlc.TrackType.video and t.video:
                    v = t.video.contents
                    if v.sar_num and v.sar_den:
                        sar = v.sar_num / v.sar_den
                    # orientari 4..7 = rotit 90/270; daca VLC raporteaza inca dimensiunile
                    # nerotite, le inversam noi
                    if int(v.orientation) >= 4 and (v.width, v.height) == (vw, vh):
                        transposed = True
                    break
        except Exception:
            pass
        dw, dh = vw * sar, vh
        if transposed:
            dw, dh = dh, dw
        return vw, vh, sar, transposed, dw, dh

    def fit_to_video(self, target_w=None):
        s = self.display_shape()
        if not s:
            return False
        dw, dh = s[4], s[5]
        r = self.root
        sw, sh = r.winfo_screenwidth(), r.winfo_screenheight()
        if target_w is None:            # marimea naturala, dar incape pe ecran
            w = min(dw, sw * 0.85)
            h = w * dh / dw
            if h > sh * 0.85:
                h = sh * 0.85
                w = h * dw / dh
        else:
            w = target_w
            h = w * dh / dw
            if h > sh:
                h = sh
                w = h * dw / dh
        w, h = max(160, round(w)), max(90, round(h))
        h = max(90, round(w * dh / dw))
        cx = r.winfo_x() + r.winfo_width() // 2
        cy = r.winfo_y() + r.winfo_height() // 2
        x = max(0, min(sw - w, cx - w // 2))
        y = max(0, min(sh - h, cy - h // 2))
        r.geometry(f"{w}x{h}+{x}+{y}")
        # imaginea umple exact fereastra: niciun pixel de margine neagra
        self.mp.video_set_aspect_ratio(f"{w}:{h}")
        self.fit_key = s[:4]
        return True

    # ---------------------------------------------------------------- window
    def toggle_fullscreen(self):
        r = self.root
        if not self.fullscreen:
            self.saved_geom = r.geometry()
            self.mp.video_set_aspect_ratio(None)
            r.geometry(f"{r.winfo_screenwidth()}x{r.winfo_screenheight()}+0+0")
            self.fullscreen = True
        else:
            r.geometry(self.saved_geom)
            self.fullscreen = False
            r.update_idletasks()
            if not self.audio_only:
                self.fit_to_video(r.winfo_width())
        self._render()

    def _drag_start(self, e):
        self.drag = (e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y())

    def _drag_move(self, e):
        if self.drag and not self.fullscreen:
            self.root.geometry(f"+{e.x_root - self.drag[0]}+{e.y_root - self.drag[1]}")
            self._render()

    def _wheel(self, e):
        if e.state & 0x4:   # Ctrl -> marime fereastra, pastrand forma clipului
            if not self.fullscreen and not self.audio_only:
                w = int(self.root.winfo_width() * (1.1 if e.delta > 0 else 0.9))
                self.fit_to_video(max(200, w))
        else:
            self.volume(5 if e.delta > 0 else -5)
        self._activity()

    def _menu(self, e):
        m = tk.Menu(self.root, tearoff=0)
        self._menu_vars = []
        m.add_command(label="Deschide fisier...   O", command=self.ask_open)
        m.add_command(label="Incarca subtitrare...   S", command=self.ask_subtitle)
        for kind, label in (("spu", "Subtitrare"), ("audio", "Pista audio")):
            sub = tk.Menu(m, tearoff=0)
            cur = self.mp.video_get_spu() if kind == "spu" else self.mp.audio_get_track()
            var = tk.IntVar(value=cur)
            self._menu_vars.append(var)
            for tid, name in self.tracks(kind):
                sub.add_radiobutton(label=name, value=tid, variable=var,
                                    command=lambda k=kind, t=tid: self.set_track(k, t))
            m.add_cascade(label=label, menu=sub)
        m.add_separator()
        rv = tk.BooleanVar(value=self.repeat)
        self._menu_vars.append(rv)
        m.add_checkbutton(label="Repetare   R", command=self.toggle_repeat, variable=rv)
        m.add_command(label="Ecran complet   F / dublu-clic", command=self.toggle_fullscreen)
        m.add_separator()
        m.add_command(label="Inchide   Esc", command=self.quit)
        m.tk_popup(e.x_root, e.y_root)

    # ---------------------------------------------------------------- loop
    @staticmethod
    def _now():
        return ctypes.windll.kernel32.GetTickCount64()

    def _pointer_inside(self):
        px, py = self.root.winfo_pointerxy()
        x, y = self.root.winfo_rootx(), self.root.winfo_rooty()
        return x <= px < x + self.root.winfo_width() and y <= py < y + self.root.winfo_height()

    def _activity(self, e=None):
        self.last_motion = self._now()
        self.show_overlay()

    @staticmethod
    def _fmt(ms):
        s = max(0, int(ms)) // 1000
        h, m, s = s // 3600, s % 3600 // 60, s % 60
        return f"{h}:{m:02}:{s:02}" if h else f"{m}:{s:02}"

    def _tick(self):
        try:
            # hover: controalele apar cand mouse-ul se misca deasupra clipului
            ptr = self.root.winfo_pointerxy()
            inside = self._pointer_inside()
            if inside and ptr != self.last_ptr:
                self._activity()
            self.last_ptr = ptr
            idle = self._now() - self.last_motion > HIDE_AFTER_MS
            if self.ov_visible and self.ov_target > 0 and (not inside or idle) and not self.seeking:
                self.hide_overlay()
            if not inside:
                self.root.configure(cursor="")
            if self.hover and not self.seeking and getattr(self, "ov_pos", None):
                ox, oy, ow, oh = self.ov_pos
                if not (ox <= ptr[0] < ox + ow and oy <= ptr[1] < oy + oh):
                    self._set_hover(None)       # mouse-ul a iesit din zona controalelor

            st = self.mp.get_state()
            if st == vlc.State.Playing and not self.fullscreen:
                self.play_ticks += 1
                s = self.display_shape()
                if s and s[:4] != self.fit_key:
                    # clip nou sau rezolutia s-a schimbat: refa forma ferestrei
                    keep = self.root.winfo_width() if self.fit_key else None
                    self.fit_to_video(keep)
                elif not s and self.play_ticks > 8 and self.mp.video_get_track_count() == 0 \
                        and not self.audio_only:
                    self.audio_only = True      # doar audio: o bara compacta
                    self.root.geometry(f"{int(460 * self.k)}x{int(110 * self.k)}")
            if st == vlc.State.Ended and self.repeat:
                self.mp.stop()
                self.mp.play()

            if self.ov_visible and not self.fading:
                self._render()
        finally:
            self.root.after(200, self._tick)

    def quit(self):
        self.mp.stop()
        self.mp.release()
        self.vlc.release()
        self.ov.destroy()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    Player(sys.argv[1] if len(sys.argv) > 1 else None).run()
