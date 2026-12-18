"""
Grizzly Player - player video minimal, fara chenar. Fereastra ia exact forma clipului.
Motor: libVLC (toate formatele video/audio si toate subtitrarile: SRT, ASS/SSA,
VTT, SUB/IDX, SMI, TTML, PGS, DVB, subtitrari incorporate in MKV/MP4 etc.)

Utilizare:  pythonw player.pyw [fisiere...]   (sau dublu-clic pe player.pyw)
  Dublu-clic ............ ecran complet
  Trage cu mouse-ul ..... muta fereastra;  trage de margini/colturi = redimensionare proportionala
  Trage fisiere pe player  adauga la coada (subtitrarile se incarca direct)
  Clic-dreapta .......... meniu (deschide, coada, subtitrare, piste, inchide)
  Spatiu ................ play / pauza
  Sageti stanga/dreapta . -/+ 10 s       N / P ........ clipul urmator / anterior
  Rotita ................ volum           Ctrl+rotita .. marime fereastra
  O / S / V / A ......... deschide / incarca subtitrare / pista subtitrare / pista audio
  R ..................... repetare        L ............ arata / ascunde coada
  Esc ................... iesire din ecran complet / inchide
"""
import ctypes
import ctypes.wintypes as wt
import io
import math
import os
import sys
import time
import tkinter as tk
from tkinter import filedialog

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps, ImageTk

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


def resource(*parts):
    for base in (getattr(sys, "_MEIPASS", None), _here):
        if base and os.path.isfile(os.path.join(base, *parts)):
            return os.path.join(base, *parts)
    return None


VIDEO_EXT = ("*.mkv *.mp4 *.avi *.mov *.wmv *.flv *.webm *.m4v *.mpg *.mpeg *.ts *.m2ts "
             "*.mts *.vob *.3gp *.ogv *.rm *.rmvb *.asf *.divx *.f4v *.mxf")
AUDIO_EXT = ("*.mp3 *.flac *.wav *.aac *.m4a *.ogg *.opus *.wma *.ac3 *.dts *.ape *.alac "
             "*.aiff *.mka *.mid")
SUB_EXT = "*.srt *.ass *.ssa *.vtt *.sub *.idx *.smi *.sami *.ttml *.dfxp *.usf *.sup *.mpl *.jss *.rt *.pjs"
_exts = lambda s: {e[1:].lower() for e in s.split()}  # noqa: E731
MEDIA_SET = _exts(VIDEO_EXT) | _exts(AUDIO_EXT)
SUB_SET = _exts(SUB_EXT)
LIST_SET = {".m3u", ".m3u8"}

HIDE_AFTER_MS = 2200
WHITE = (255, 255, 255)
ACCENT = (110, 190, 255)
SS = 4  # supersampling pentru margini netede

# =============================================================================
# Win32
# =============================================================================
_u32, _g32 = ctypes.windll.user32, ctypes.windll.gdi32
_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
_sh32, _ole = ctypes.windll.shell32, ctypes.windll.ole32


class _BLEND(ctypes.Structure):
    _fields_ = [("op", ctypes.c_byte), ("flags", ctypes.c_byte),
                ("alpha", ctypes.c_ubyte), ("fmt", ctypes.c_byte)]


class _BMIH(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG),
                ("biYPelsPerMeter", wt.LONG), ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]


class _COPYDATA(ctypes.Structure):
    _fields_ = [("dwData", ctypes.c_size_t), ("cbData", wt.DWORD), ("lpData", ctypes.c_void_p)]


class _ICONINFO(ctypes.Structure):
    _fields_ = [("fIcon", wt.BOOL), ("xHotspot", wt.DWORD), ("yHotspot", wt.DWORD),
                ("hbmMask", wt.HBITMAP), ("hbmColor", wt.HBITMAP)]


class _THUMBBUTTON(ctypes.Structure):
    _fields_ = [("dwMask", wt.DWORD), ("iId", wt.UINT), ("iBitmap", wt.UINT), ("hIcon", wt.HICON),
                ("szTip", ctypes.c_wchar * 260), ("dwFlags", wt.DWORD)]


class _GUID(ctypes.Structure):
    _fields_ = [("d1", ctypes.c_ulong), ("d2", ctypes.c_ushort), ("d3", ctypes.c_ushort),
                ("d4", ctypes.c_ubyte * 8)]


_WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)


class _WNDCLASSEXW(ctypes.Structure):
    _fields_ = [("cbSize", wt.UINT), ("style", wt.UINT), ("lpfnWndProc", _WNDPROC),
                ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HINSTANCE),
                ("hIcon", wt.HICON), ("hCursor", wt.HANDLE), ("hbrBackground", wt.HBRUSH),
                ("lpszMenuName", wt.LPCWSTR), ("lpszClassName", wt.LPCWSTR), ("hIconSm", wt.HICON)]


def _sig(f, res, *args):
    f.restype, f.argtypes = res, list(args)


_sig(_g32.CreateDIBSection, wt.HBITMAP, wt.HDC, ctypes.c_void_p, wt.UINT, ctypes.POINTER(ctypes.c_void_p), wt.HANDLE, wt.DWORD)
_sig(_g32.CreateCompatibleDC, wt.HDC, wt.HDC)
_sig(_g32.SelectObject, wt.HGDIOBJ, wt.HDC, wt.HGDIOBJ)
_sig(_g32.DeleteObject, wt.BOOL, wt.HGDIOBJ)
_sig(_g32.DeleteDC, wt.BOOL, wt.HDC)
_sig(_g32.CreateBitmap, wt.HBITMAP, ctypes.c_int, ctypes.c_int, wt.UINT, wt.UINT, ctypes.c_void_p)
_sig(_u32.GetDC, wt.HDC, wt.HWND)
_sig(_u32.ReleaseDC, ctypes.c_int, wt.HWND, wt.HDC)
_sig(_u32.UpdateLayeredWindow, wt.BOOL, wt.HWND, wt.HDC, ctypes.c_void_p, ctypes.c_void_p, wt.HDC,
     ctypes.c_void_p, wt.COLORREF, ctypes.c_void_p, wt.DWORD)
_sig(_u32.GetAncestor, wt.HWND, wt.HWND, wt.UINT)
_sig(_u32.GetParent, wt.HWND, wt.HWND)
_sig(_u32.GetWindowLongW, wt.LONG, wt.HWND, ctypes.c_int)
_sig(_u32.SetWindowLongW, wt.LONG, wt.HWND, ctypes.c_int, wt.LONG)
_sig(_u32.SetWindowLongPtrW, ctypes.c_void_p, wt.HWND, ctypes.c_int, ctypes.c_void_p)
_sig(_u32.CallWindowProcW, ctypes.c_ssize_t, ctypes.c_void_p, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
_sig(_u32.DefWindowProcW, ctypes.c_ssize_t, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)
_sig(_u32.CreateWindowExW, wt.HWND, wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int,
     ctypes.c_int, ctypes.c_int, wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID)
_sig(_u32.FindWindowExW, wt.HWND, wt.HWND, wt.HWND, wt.LPCWSTR, wt.LPCWSTR)
_sig(_u32.SendMessageTimeoutW, wt.LPARAM, wt.HWND, wt.UINT, wt.WPARAM, ctypes.c_void_p, wt.UINT, wt.UINT,
     ctypes.POINTER(ctypes.c_size_t))
_sig(_u32.LoadCursorW, wt.HANDLE, wt.HINSTANCE, ctypes.c_void_p)
_sig(_u32.SetCursor, wt.HANDLE, wt.HANDLE)
_sig(_u32.ShowWindow, wt.BOOL, wt.HWND, ctypes.c_int)
_sig(_u32.SetCapture, wt.HWND, wt.HWND)
_sig(_u32.DestroyWindow, wt.BOOL, wt.HWND)
_sig(_u32.CreateIconIndirect, wt.HICON, ctypes.POINTER(_ICONINFO))
_sig(_u32.RegisterWindowMessageW, wt.UINT, wt.LPCWSTR)
_sig(_sh32.DragQueryFileW, wt.UINT, ctypes.c_void_p, wt.UINT, wt.LPWSTR, wt.UINT)
_sig(_sh32.DragFinish, None, ctypes.c_void_p)
_sig(_sh32.DragAcceptFiles, None, wt.HWND, wt.BOOL)
_sig(_k32.CreateMutexW, wt.HANDLE, ctypes.c_void_p, wt.BOOL, wt.LPCWSTR)

_CLASS = "GrizzlyPlayerWnd"
_IPC_TITLE = "GrizzlyPlayerIPC"
_CURSOR_IDS = {"arrow": 32512, "hand": 32649, "nwse": 32642, "nesw": 32643, "we": 32644, "ns": 32645}
_CURSORS = {}
_windows = {}          # hwnd -> LayeredWindow
_ipc_inbox = []        # liste de fisiere primite de la alte instante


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
    ok = _u32.UpdateLayeredWindow(hwnd, screen, ctypes.byref(wt.POINT(x, y)), ctypes.byref(wt.SIZE(w, h)),
                                  mem, ctypes.byref(wt.POINT(0, 0)), 0,
                                  ctypes.byref(_BLEND(0, 0, int(alpha), 1)), 2)
    _g32.SelectObject(mem, old)
    _g32.DeleteObject(hbmp)
    _g32.DeleteDC(mem)
    _u32.ReleaseDC(None, screen)
    return ok


def hicon_from_image(img):
    w, h = img.size
    data = img.convert("RGBA").tobytes("raw", "BGRA")
    bmi = _BMIH(ctypes.sizeof(_BMIH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    bits = ctypes.c_void_p()
    screen = _u32.GetDC(None)
    color = _g32.CreateDIBSection(screen, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
    _u32.ReleaseDC(None, screen)
    ctypes.memmove(bits, data, len(data))
    mask = _g32.CreateBitmap(w, h, 1, 1, None)
    hicon = _u32.CreateIconIndirect(ctypes.byref(_ICONINFO(True, 0, 0, mask, color)))
    _g32.DeleteObject(mask)
    _g32.DeleteObject(color)
    return hicon


def _hdrop_files(hdrop):
    n = _sh32.DragQueryFileW(hdrop, 0xFFFFFFFF, None, 0)
    out = []
    for i in range(n):
        ln = _sh32.DragQueryFileW(hdrop, i, None, 0)
        buf = ctypes.create_unicode_buffer(ln + 1)
        _sh32.DragQueryFileW(hdrop, i, buf, ln + 1)
        out.append(buf.value)
    _sh32.DragFinish(hdrop)
    return out


def _class_proc(hwnd, msg, wp, lp):
    w = _windows.get(hwnd)
    if w is not None:
        try:
            r = w.wndproc(hwnd, msg, wp, lp)
            if r is not None:
                return r
        except Exception:
            pass
    return _u32.DefWindowProcW(hwnd, msg, wp, lp)


_class_proc_c = _WNDPROC(_class_proc)
_hinst = ctypes.windll.kernel32.GetModuleHandleW(None)


def _register_class():
    if _CURSORS:
        return
    for k, v in _CURSOR_IDS.items():
        _CURSORS[k] = _u32.LoadCursorW(None, v)
    wc = _WNDCLASSEXW(ctypes.sizeof(_WNDCLASSEXW), 0x8, _class_proc_c, 0, 0, _hinst,   # CS_DBLCLKS
                      None, _CURSORS["arrow"], None, None, _CLASS, None)
    _u32.RegisterClassExW(ctypes.byref(wc))


class _Ev:
    def __init__(self, x, y, left_down=False):
        pt = wt.POINT()
        _u32.GetCursorPos(ctypes.byref(pt))
        self.x, self.y, self.x_root, self.y_root, self.left_down = x, y, pt.x, pt.y, left_down


class LayeredWindow:
    """Popup Win32 stratificat (transparenta per-pixel), detinut de fereastra player-ului.
    Mesajele sunt doar puse in coada; le proceseaza bucla Tk (tkinter nu suporta reintrarea)."""

    def __init__(self, owner_fn, handlers):
        _register_class()
        self.owner_fn, self.h = owner_fn, handlers
        self.hwnd = self.owner = None
        self.queue = []
        self.shown = False
        self.cursor = "arrow"

    def ensure(self):
        owner = self.owner_fn()
        if self.hwnd and self.owner == owner:
            return
        self.destroy()
        # WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE | WS_EX_ACCEPTFILES ; WS_POPUP
        self.hwnd = _u32.CreateWindowExW(0x80000 | 0x80 | 0x08000000 | 0x10, _CLASS, "", 0x80000000,
                                         0, 0, 1, 1, owner, None, _hinst, None)
        self.owner = owner
        _windows[self.hwnd] = self

    def push(self, img, x, y, alpha):
        self.ensure()
        push_layered(self.hwnd, img, x, y, alpha)
        if not self.shown:
            _u32.ShowWindow(self.hwnd, 4)            # SW_SHOWNOACTIVATE
            self.shown = True

    def hide(self):
        if self.hwnd and self.shown:
            _u32.ShowWindow(self.hwnd, 0)
        self.shown = False

    def destroy(self):
        if self.hwnd:
            _windows.pop(self.hwnd, None)
            _u32.DestroyWindow(self.hwnd)
            self.hwnd = None
            self.shown = False

    def pump(self):
        q, self.queue = self.queue, []
        last_move = None
        for kind, e in q:
            if kind == "move":
                last_move = e
        for kind, e in q:
            if kind == "move" and e is not last_move:
                continue
            fn = self.h.get(kind)
            if fn:
                fn(e)

    def wndproc(self, hwnd, msg, wp, lp):
        x = ctypes.c_short(lp & 0xFFFF).value
        y = ctypes.c_short((lp >> 16) & 0xFFFF).value
        if msg == 0x0200:                            # WM_MOUSEMOVE
            self.queue.append(("move", _Ev(x, y, bool(wp & 1))))
            return 0
        if msg == 0x0201:                            # WM_LBUTTONDOWN
            _u32.SetCapture(hwnd)
            self.queue.append(("down", _Ev(x, y, True)))
            return 0
        if msg == 0x0203:                            # WM_LBUTTONDBLCLK
            _u32.SetCapture(hwnd)
            self.queue.append(("dbl", _Ev(x, y, True)))
            return 0
        if msg == 0x0202:                            # WM_LBUTTONUP
            _u32.ReleaseCapture()
            self.queue.append(("up", _Ev(x, y)))
            return 0
        if msg == 0x0205:                            # WM_RBUTTONUP
            self.queue.append(("menu", _Ev(x, y)))
            return 0
        if msg == 0x0233:                            # WM_DROPFILES
            self.queue.append(("drop", _hdrop_files(wp)))
            return 0
        if msg == 0x0020:                            # WM_SETCURSOR
            _u32.SetCursor(_CURSORS.get(self.cursor, _CURSORS["arrow"]))
            return 1
        if msg == 0x0021:                            # WM_MOUSEACTIVATE -> nu fura focusul
            return 3
        return None


class IpcWindow:
    """Fereastra invizibila prin care alte instante ne trimit fisiere (WM_COPYDATA)."""

    def __init__(self):
        _register_class()
        self.hwnd = _u32.CreateWindowExW(0, _CLASS, _IPC_TITLE, 0, 0, 0, 0, 0, wt.HWND(-3), None, _hinst, None)
        _windows[self.hwnd] = self

    def wndproc(self, hwnd, msg, wp, lp):
        if msg == 0x004A:                            # WM_COPYDATA
            cds = ctypes.cast(lp, ctypes.POINTER(_COPYDATA)).contents
            if cds.dwData == 0x47525A31 and cds.lpData:
                txt = ctypes.wstring_at(cds.lpData, cds.cbData // 2)
                _ipc_inbox.append([p for p in txt.split("\0") if p])
            return 1
        return None


def send_to_running(paths, wait_s=8.0):
    """Trimite fisierele unei instante deja pornite. True daca a reusit."""
    end = time.time() + wait_s
    while time.time() < end:
        hwnd = _u32.FindWindowExW(wt.HWND(-3), None, _CLASS, _IPC_TITLE)
        if hwnd:
            buf = ctypes.create_unicode_buffer("\0".join(paths))
            cds = _COPYDATA(0x47525A31, ctypes.sizeof(buf), ctypes.cast(buf, ctypes.c_void_p))
            res = ctypes.c_size_t()
            return bool(_u32.SendMessageTimeoutW(hwnd, 0x004A, 0, ctypes.byref(cds), 0x2, 8000, ctypes.byref(res)))
        time.sleep(0.05)
    return False


class TkHook:
    """Subclasare a ferestrei Tk de top: primeste fisiere trase (drag & drop) si
    clicurile pe butoanele din miniatura barei de activitati."""

    def __init__(self, hwnd):
        self.hwnd = hwnd
        self.queue = []
        self.tb_msg = _u32.RegisterWindowMessageW("TaskbarButtonCreated")
        self._proc = _WNDPROC(self._wndproc)
        self.orig = _u32.SetWindowLongPtrW(hwnd, -4, ctypes.cast(self._proc, ctypes.c_void_p))
        _sh32.DragAcceptFiles(hwnd, True)

    def _wndproc(self, hwnd, msg, wp, lp):
        try:
            if msg == 0x0233:                        # WM_DROPFILES
                self.queue.append(("drop", _hdrop_files(wp)))
                return 0
            if msg == 0x0111 and (wp >> 16) & 0xFFFF == 0x1800:   # WM_COMMAND / THBN_CLICKED
                self.queue.append(("thumb", wp & 0xFFFF))
                return 0
            if msg == self.tb_msg:
                self.queue.append(("tbcreated", None))
        except Exception:
            pass
        return _u32.CallWindowProcW(self.orig, hwnd, msg, wp, lp)


def _com(obj, idx, argtypes, *args):
    vt = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    return ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *argtypes)(vt[idx])(obj, *args)


class TaskbarThumbs:
    """Butoane anterior / play-pauza / urmator sub miniatura din bara de activitati."""

    def __init__(self, hwnd, icons):
        self.hwnd, self.icons = hwnd, icons
        self.obj = None
        self.added = False
        self.state = None
        try:
            _ole.CoInitializeEx(None, 2)
            clsid, iid = _GUID(), _GUID()
            _ole.CLSIDFromString("{56FDF344-FD6D-11d0-958A-006097C9A090}", ctypes.byref(clsid))
            _ole.IIDFromString("{ea1afb91-9e28-4b86-90e9-9e9f8a5eefaf}", ctypes.byref(iid))
            obj = ctypes.c_void_p()
            if _ole.CoCreateInstance(ctypes.byref(clsid), None, 1, ctypes.byref(iid), ctypes.byref(obj)) == 0:
                self.obj = obj.value
                _com(self.obj, 3, [])                # HrInit
        except Exception:
            self.obj = None

    def _buttons(self, playing, multi):
        arr = (_THUMBBUTTON * 3)()
        spec = [(1, "prev", "Anterior", not multi), (2, "pause" if playing else "play",
                "Pauza" if playing else "Play", False), (3, "next", "Urmator", not multi)]
        for b, (i, ic, tip, hidden) in zip(arr, spec):
            b.dwMask = 0x2 | 0x4 | 0x8               # ICON | TOOLTIP | FLAGS
            b.iId, b.hIcon, b.szTip, b.dwFlags = i, self.icons[ic], tip, 0x8 if hidden else 0
        return arr

    def update(self, playing, multi, force=False):
        if not self.obj:
            return
        st = (playing, multi)
        if st == self.state and self.added and not force:
            return
        arr = self._buttons(playing, multi)
        args = [wt.HWND, wt.UINT, ctypes.POINTER(_THUMBBUTTON)]
        if not self.added or force:
            hr = _com(self.obj, 15, args, self.hwnd, 3, arr)    # ThumbBarAddButtons
            if hr != 0:                                         # deja adaugate -> actualizam
                hr = _com(self.obj, 16, args, self.hwnd, 3, arr)
            self.added = hr == 0
        else:
            _com(self.obj, 16, args, self.hwnd, 3, arr)         # ThumbBarUpdateButtons
        self.state = st


# =============================================================================
# Coperta albumului (incorporata in fisier sau din folder)
# =============================================================================
def _be(b):
    return int.from_bytes(b, "big")


def _syncsafe(b):
    return (b[0] << 21) | (b[1] << 14) | (b[2] << 7) | b[3]


def _id3_cover(f):
    hdr = f.read(10)
    if len(hdr) < 10 or hdr[:3] != b"ID3":
        return None
    ver, flags = hdr[3], hdr[5]
    data = f.read(_syncsafe(hdr[6:10]))
    if flags & 0x80 and ver < 4:
        data = data.replace(b"\xff\x00", b"\xff")
    pos = 0
    if flags & 0x40 and ver >= 3:
        pos = _be(data[:4]) + 4 if ver == 3 else _syncsafe(data[:4])
    best = None
    hl = 6 if ver == 2 else 10
    while pos + hl <= len(data):
        if ver == 2:
            fid, size, fflags = data[pos:pos + 3], _be(data[pos + 3:pos + 6]), b"\0\0"
        else:
            fid = data[pos:pos + 4]
            size = _syncsafe(data[pos + 4:pos + 8]) if ver == 4 else _be(data[pos + 4:pos + 8])
            fflags = data[pos + 8:pos + 10]
        if not fid.strip(b"\0") or size <= 0:
            break
        body = data[pos + hl:pos + hl + size]
        pos += hl + size
        if fid not in (b"APIC", b"PIC") or len(body) < 6:
            continue
        if ver == 4:
            if fflags[1] & 0x02:
                body = body.replace(b"\xff\x00", b"\xff")
            if fflags[1] & 0x01:
                body = body[4:]
        enc = body[0]
        if fid == b"PIC":
            ptype, rest = body[4], body[5:]
        else:
            i = body.index(b"\0", 1)
            ptype, rest = body[i + 1], body[i + 2:]
        if enc in (1, 2):
            j = 0
            while j + 1 < len(rest) and rest[j:j + 2] != b"\0\0":
                j += 2
            img = rest[j + 2:]
        else:
            img = rest[rest.index(b"\0") + 1:]
        if best is None or ptype == 3:
            best = img
        if ptype == 3:
            break
    return best


def _flac_cover(f):
    if f.read(4) != b"fLaC":
        return None
    while True:
        h = f.read(4)
        if len(h) < 4:
            return None
        last, typ, ln = h[0] & 0x80, h[0] & 0x7F, _be(h[1:4])
        if typ == 6:
            b = f.read(ln)
            p = 8 + _be(b[4:8])
            p += 4 + _be(b[p:p + 4]) + 16
            return b[p + 4:p + 4 + _be(b[p:p + 4])]
        f.seek(ln, 1)
        if last:
            return None


def _mp4_find(f, start, end, chain):
    pos = start
    while pos + 8 <= end:
        f.seek(pos)
        h = f.read(8)
        if len(h) < 8:
            return None
        size, typ, hl = _be(h[:4]), h[4:8], 8
        if size == 1:
            size, hl = _be(f.read(8)), 16
        elif size == 0:
            size = end - pos
        if size < hl:
            return None
        if typ == chain[0]:
            body = pos + hl + (4 if typ == b"meta" else 0)
            if len(chain) == 1:
                f.seek(body)
                return f.read(min(size - (body - pos), 30 << 20))
            r = _mp4_find(f, body, pos + size, chain[1:])
            if r is not None:
                return r
        pos += size
    return None


def find_cover(path):
    """Imaginea de coperta (PIL) a unui fisier audio sau None."""
    ext = os.path.splitext(path)[1].lower()
    try:
        with open(path, "rb") as f:
            data = None
            if ext in (".flac",):
                data = _flac_cover(f)
            elif ext in (".m4a", ".mp4", ".m4b", ".aac", ".alac"):
                data = _mp4_find(f, 0, os.path.getsize(path), [b"moov", b"udta", b"meta", b"ilst", b"covr", b"data"])
                data = data[8:] if data else None
            if data is None:
                f.seek(0)
                data = _id3_cover(f)
            if data:
                return Image.open(io.BytesIO(data)).convert("RGB")
    except Exception:
        pass
    folder = os.path.dirname(path)
    try:
        names = {n.lower(): n for n in os.listdir(folder)}
        for base in ("cover", "folder", "front", "album", "albumart", "albumartlarge"):
            for e in (".jpg", ".jpeg", ".png", ".webp"):
                if base + e in names:
                    return Image.open(os.path.join(folder, names[base + e])).convert("RGB")
    except Exception:
        pass
    return None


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


def _soft_triangle(d, pts, c, S):
    d.polygon(pts, fill=c)
    d.line(pts + [pts[0]], fill=c, width=round(S * .10), joint="curve")
    for p in pts:
        rr = S * .05
        d.ellipse((p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr), fill=c)


def make_icon(kind, px, color, font_path):
    if kind == "next":
        return ImageOps.mirror(make_icon("prev", px, color, font_path))
    S = px * SS
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = color + (255,)
    lw = max(2, round(S * 0.085))
    if kind == "play":
        _soft_triangle(d, [(S * .30, S * .18), (S * .30, S * .82), (S * .84, S * .50)], c, S)
    elif kind == "pause":
        r = S * .06
        d.rounded_rectangle((S * .24, S * .18, S * .41, S * .82), r, fill=c)
        d.rounded_rectangle((S * .59, S * .18, S * .76, S * .82), r, fill=c)
    elif kind == "stop":
        d.rounded_rectangle((S * .22, S * .22, S * .78, S * .78), S * .09, fill=c)
    elif kind == "prev":
        d.rounded_rectangle((S * .18, S * .22, S * .29, S * .78), S * .05, fill=c)
        _soft_triangle(d, [(S * .80, S * .24), (S * .80, S * .76), (S * .38, S * .50)], c, S)
    elif kind == "list":
        for i, yy in enumerate((.30, .50, .70)):
            d.rounded_rectangle((S * .38, S * yy - lw / 2, S * .84, S * yy + lw / 2), lw / 2, fill=c)
            rr = S * .065
            d.ellipse((S * .22 - rr, S * yy - rr, S * .22 + rr, S * yy + rr), fill=c)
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


TK_CURSOR = {"l": "size_we", "r": "size_we", "t": "size_ns", "b": "size_ns",
             "tl": "size_nw_se", "br": "size_nw_se", "tr": "size_ne_sw", "bl": "size_ne_sw"}
W_CURSOR = {"l": "we", "r": "we", "t": "ns", "b": "ns", "tl": "nwse", "br": "nwse", "tr": "nesw", "bl": "nesw"}


# =============================================================================
class Player:
    def __init__(self, paths=()):
        self.root = tk.Tk()
        self.root.title("Grizzly Player")
        self.root.configure(bg="black")
        self.root.overrideredirect(True)            # fara chenar / bara de titlu
        self.k = self.root.winfo_fpixels("1i") / 96.0   # scalare DPI
        self.root.geometry(f"{int(960 * self.k)}x{int(540 * self.k)}+200+150")

        self.video = tk.Frame(self.root, bg="black", highlightthickness=0, bd=0)
        self.video.pack(fill="both", expand=True)
        self.art = tk.Label(self.root, bg="black", bd=0, highlightthickness=0)
        self.art_src = None
        self.art_photo = None
        self.art_size = None

        self.vlc = vlc.Instance("--no-video-title-show", "--quiet",
                                "--sub-autodetect-fuzzy=3", "--subsdec-encoding=UTF-8")
        self.mp = self.vlc.media_player_new()
        self.mp.video_set_mouse_input(False)       # mouse-ul ajunge la fereastra noastra
        self.mp.video_set_key_input(False)
        self.root.update_idletasks()
        self.mp.set_hwnd(self.video.winfo_id())

        self.queue = []                 # coada de redare (cai de fisiere)
        self.cur = -1
        self.repeat = 0                 # 0 oprit, 1 clipul curent, 2 toata coada
        self.show_list = True
        self.list_scroll = 0
        self.list_hover = None
        self.started_at = 0
        self.keep_area = None
        self.fullscreen = False
        self.saved_geom = None
        self.fit_key = None
        self.ratio = 16 / 9
        self.audio_only = False
        self.play_ticks = 0
        self.last_motion = 0
        self.last_ptr = None
        self.drag = None
        self.resizing = None
        self.seeking = False
        self.hover = None
        self.seek_preview = None
        self.tk_cursor = None
        self.ctl_rect = self.list_rect = None

        self.ipc = IpcWindow()
        self._build_overlay()
        self._bind()
        self.root.update_idletasks()
        self.hook = TkHook(self.root_hwnd())
        self.thumbs = TaskbarThumbs(self.root_hwnd(), self.thumb_icons)
        self._fix_taskbar()
        self.root.after(100, self._tick)
        self.root.after(1500, lambda: self.thumbs.update(False, len(self.queue) > 1))

        if paths:
            self.add(paths, play_now=True)

    # ---------------------------------------------------------------- overlay
    def _build_overlay(self):
        k = self.k
        self.OH = int(110 * k)                       # inaltimea zonei de control
        fonts = r"C:\Windows\Fonts"
        self.font_path = os.path.join(fonts, "segoeuisb.ttf")
        if not os.path.isfile(self.font_path):
            self.font_path = os.path.join(fonts, "segoeui.ttf")
        reg = os.path.join(fonts, "segoeui.ttf")
        self.time_font = ImageFont.truetype(reg, max(10, int(12 * k)))
        self.small_font = ImageFont.truetype(reg, max(9, int(11 * k)))
        self.list_font = ImageFont.truetype(reg, max(10, int(13 * k)))
        self.head_font = ImageFont.truetype(self.font_path, max(10, int(12 * k)))
        self.badge_font = ImageFont.truetype(self.font_path, max(8, int(10 * k)))

        sz = {"back": 24, "play": 28, "pause": 28, "stop": 22, "repeat": 24,
              "prev": 20, "next": 20, "list": 22}
        self.icons = {}
        for name, s in sz.items():
            px = int(s * k)
            self.icons[name] = {
                "n": make_icon(name, px, WHITE, self.font_path),
                "a": make_icon(name, px, ACCENT, self.font_path),
            }
        tpx = _u32.GetSystemMetrics(49) or 16        # SM_CXSMICON
        self.thumb_icons = {n: hicon_from_image(make_icon(n, tpx, WHITE, self.font_path))
                            for n in ("prev", "play", "pause", "next")}

        # controalele si coada sunt ferestre Win32 proprii (nu Tk), stratificate
        self.ov = LayeredWindow(self.root_hwnd, {
            "move": self._ov_motion, "down": self._ov_press, "up": self._ov_release,
            "dbl": self._ov_dbl, "menu": self._menu, "drop": self.add})
        self.pl = LayeredWindow(self.root_hwnd, {
            "move": self._pl_motion, "down": self._pl_press, "up": self._ov_release,
            "dbl": self._pl_press, "menu": self._menu, "drop": self.add})
        self.ov_w = 1
        self.fx = {"ctl": [0.0, 0.0], "list": [0.0, 0.0]}     # [alfa, tinta]
        self.fading = False
        self.root.after(15, self._pump)

    def _pump(self):
        try:
            self.ov.pump()
            self.pl.pump()
            q, self.hook.queue = self.hook.queue, []
            for kind, v in q:
                if kind == "drop":
                    self.add(v)
                elif kind == "thumb":
                    {1: self.prev, 2: self.toggle, 3: self.next}.get(v, lambda: None)()
                elif kind == "tbcreated":
                    self.root.after(50, lambda: self.thumbs.update(self.mp.is_playing(), len(self.queue) > 1, True))
            while _ipc_inbox:
                self.add(_ipc_inbox.pop(0))
        finally:
            self.root.after(15, self._pump)

    def root_hwnd(self):
        return _u32.GetAncestor(self.root.winfo_id(), 2)

    def _win_rect(self):
        r = self.root
        return r.winfo_rootx(), r.winfo_rooty(), r.winfo_width(), r.winfo_height()

    def compact(self):
        """Fereastra mica sau doar audio: controalele raman mereu vizibile."""
        if self.fullscreen:
            return False
        w, h = self.root.winfo_width(), self.root.winfo_height()
        return self.audio_only or w < 480 * self.k or h < 270 * self.k

    def _buttons(self, w):
        multi = len(self.queue) > 1
        names = ["prev", "back", "play", "stop", "next", "repeat", "list"] if multi \
            else ["back", "play", "stop", "repeat"]
        gap, pad = int(44 * self.k), int(16 * self.k)
        for drop in ("list", "stop", "back", "repeat", "prev", "next"):
            if len(names) * gap + 2 * pad <= w:
                break
            if drop in names:
                names.remove(drop)
        return names, gap

    def _layout(self, w, H=None):
        """Pozitiile elementelor in fereastra de control."""
        k = self.k
        H = H or self.OH
        pad = int(18 * k)
        row_y = H - int(28 * k)
        bar_y = H - int(58 * k)
        if H < 100 * k:
            row_y, bar_y = H - int(24 * k), H - int(50 * k)
        names, gap = self._buttons(w)
        cx0 = w / 2 - gap * (len(names) - 1) / 2
        btns = {n: (int(cx0 + i * gap), row_y) for i, n in enumerate(names)}
        tw = self.time_font.getlength("0:00:00  /  0:00:00")
        side_time = w >= len(names) * gap + 2 * (tw + 2 * pad)
        return {"pad": pad, "bar_y": bar_y, "btns": btns, "hit_r": min(int(20 * k), gap // 2),
                "side_time": side_time, "row_y": row_y}

    def _hit(self, x, y):
        L = self._layout(self.ov_w, self.ctl_rect[3] if self.ctl_rect else None)
        for n, (cx, cy) in L["btns"].items():
            if (x - cx) ** 2 + (y - cy) ** 2 <= L["hit_r"] ** 2:
                return n
        if abs(y - L["bar_y"]) <= int(9 * self.k) and L["pad"] - 6 <= x <= self.ov_w - L["pad"] + 6:
            return "bar"
        return None

    def _render(self):
        alpha = self.fx["ctl"][0]
        if alpha <= 0:
            return
        k = self.k
        x, y, w, h = self._win_rect()
        H = min(self.OH, h)
        self.ov_w = w
        self.ctl_rect = (x, y + h - H, w, H)

        # gradient discret: transparent sus, umbra fina jos
        strength = 200 if self.audio_only else 175
        col = Image.linear_gradient("L").resize((1, H))
        col = col.point(lambda v: int(strength * (v / 255) ** 1.8))
        img = Image.new("RGBA", (w, H), (0, 0, 0, 0))
        img.putalpha(col.resize((w, H)))
        L = self._layout(w, H)

        # bara de progres
        ln = self.mp.get_length()
        pos = self.seek_preview if self.seek_preview is not None else (self.mp.get_position() if ln > 0 else 0)
        pos = max(0.0, min(1.0, pos or 0))
        x0, x1 = L["pad"], w - L["pad"]
        hot = self.hover == "bar" or self.seeking
        th = (5 if hot else 3) * k
        bh = int(20 * k)
        if x1 > x0:
            bar = Image.new("RGBA", ((x1 - x0 + 2 * bh) * SS, bh * SS), (0, 0, 0, 0))
            bd = ImageDraw.Draw(bar)
            cy = bh * SS / 2
            bx0, bx1 = bh * SS, (x1 - x0 + bh) * SS
            r = th * SS / 2
            bd.rounded_rectangle((bx0, cy - r, bx1, cy + r), r, fill=(255, 255, 255, 70))
            px = bx0 + (bx1 - bx0) * pos
            if px > bx0:
                bd.rounded_rectangle((bx0, cy - r, max(px, bx0 + 2 * r), cy + r), r,
                                     fill=ACCENT + (255,) if hot else (255, 255, 255, 235))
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
            active = (n == "repeat" and self.repeat) or (n == "list" and self.show_list)
            ic = self.icons[name]["a" if active else "n"]
            if not hov and not active:
                ic = ic.copy()
                ic.putalpha(ic.getchannel("A").point(lambda v: int(v * 0.82)))
            img.alpha_composite(ic, (cx - ic.width // 2, cy2 - ic.height // 2))
            if n == "repeat" and self.repeat:
                dr = 2 * k
                dy = cy2 + int(17 * k)
                d.ellipse((cx - dr, dy - dr, cx + dr, dy + dr), fill=ACCENT + (255,))
                if self.repeat == 1 and len(self.queue) > 1:
                    d.text((cx + int(11 * k), cy2 - int(8 * k)), "1", font=self.badge_font,
                           fill=ACCENT + (255,), anchor="mm")

        # timp
        if ln > 0:
            t = self.seek_preview * ln if self.seek_preview is not None else self.mp.get_time()
            if L["side_time"]:
                d.text((w - L["pad"], L["row_y"]), f"{self._fmt(t)}  /  {self._fmt(ln)}",
                       font=self.time_font, fill=(255, 255, 255, 190), anchor="rm")
            else:
                ty = L["bar_y"] - int(10 * k)
                d.text((L["pad"], ty), self._fmt(t), font=self.small_font, fill=(255, 255, 255, 200), anchor="ls")
                d.text((w - L["pad"], ty), self._fmt(ln), font=self.small_font, fill=(255, 255, 255, 170), anchor="rs")

        self.ov.push(img, x, y + h - H, alpha * 255)

    # ---- coada (playlist)
    def _list_geom(self):
        k = self.k
        n = len(self.queue)
        rh, head, padv = int(30 * k), int(36 * k), int(8 * k)
        x, y, w, h = self._win_rect()
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        pw = int(min(340 * k, max(230 * k, w * 0.36)))
        full = head + n * rh + padv
        avail = h - self.OH - int(20 * k)
        if not self.fullscreen and (w - pw < 300 * k or avail < head + 3 * rh + padv):
            # fereastra e mica: coada apare langa ea, nu peste clip
            ph = min(full, int(420 * k), sh)
            gap = int(8 * k)
            px = x + w + gap if x + w + gap + pw <= sw else max(0, x - gap - pw)
            py = max(0, min(y, sh - ph))
        else:
            px, py = x + w - pw - int(14 * k), y + int(14 * k)
            ph = min(full, avail)
        rows = max(1, (ph - head - padv) // rh)
        ph = head + rows * rh + padv
        return px, py, pw, ph, rh, head, rows

    def _list_row(self, ex, ey):
        if not self.list_rect:
            return None, False
        px, py, pw, ph, rh, head, rows = self._lg
        if ey < head or ey >= head + rows * rh or not (0 <= ex < pw):
            return None, False
        i = self.list_scroll + (ey - head) // rh
        if i >= len(self.queue):
            return None, False
        return i, ex >= pw - int(34 * self.k)

    def _render_list(self):
        alpha = self.fx["list"][0]
        if alpha <= 0 or len(self.queue) < 2:
            self.pl.hide()
            self.list_rect = None
            return
        k = self.k
        self._lg = px, py, pw, ph, rh, head, rows = self._list_geom()
        n = len(self.queue)
        self.list_scroll = max(0, min(self.list_scroll, n - rows))
        self.list_rect = (px, py, pw, ph)

        s = 3
        bg = Image.new("RGBA", (pw * s, ph * s), (0, 0, 0, 0))
        ImageDraw.Draw(bg).rounded_rectangle((0, 0, pw * s - 1, ph * s - 1), int(12 * k * s),
                                             fill=(14, 15, 19, 238), outline=(255, 255, 255, 30), width=s)
        img = bg.resize((pw, ph), Image.LANCZOS)
        d = ImageDraw.Draw(img)
        pad = int(14 * k)
        d.text((pad, head // 2 + int(2 * k)), "Coada", font=self.head_font, fill=(255, 255, 255, 215), anchor="lm")
        d.text((pw - pad, head // 2 + int(2 * k)), f"{self.cur + 1} / {n}", font=self.small_font,
               fill=(255, 255, 255, 120), anchor="rm")
        hov_i, hov_x = self.list_hover or (None, False)
        for r in range(rows):
            i = self.list_scroll + r
            if i >= n:
                break
            ry = head + r * rh
            cyr = ry + rh // 2
            if i == hov_i:
                d.rounded_rectangle((int(6 * k), ry + 1, pw - int(6 * k), ry + rh - 2), int(7 * k),
                                    fill=(255, 255, 255, 20))
            current = i == self.cur
            colr = ACCENT + (255,) if current else (255, 255, 255, 205)
            if current:
                if self.mp.is_playing():                 # mic egalizator animat
                    t = time.time()
                    for b in range(3):
                        bh = (0.35 + 0.65 * abs(math.sin(t * 3.1 + b * 1.7))) * 11 * k
                        bx = pad + b * int(4 * k)
                        d.rounded_rectangle((bx, cyr + 6 * k - bh, bx + int(2.4 * k), cyr + 6 * k), 1, fill=colr)
                else:
                    d.polygon([(pad, cyr - 5 * k), (pad, cyr + 5 * k), (pad + 9 * k, cyr)], fill=colr)
            else:
                d.text((pad + int(5 * k), cyr), str(i + 1), font=self.small_font,
                       fill=(255, 255, 255, 90), anchor="mm")
            tx = pad + int(22 * k)
            maxw = pw - tx - (int(38 * k) if i == hov_i else pad)
            d.text((tx, cyr), self._ellipsis(self._title(self.queue[i]), maxw), font=self.list_font,
                   fill=colr, anchor="lm")
            if i == hov_i:                                # x pentru scoatere din coada
                cxx, rr = pw - int(20 * k), 4.5 * k
                c = (255, 255, 255, 235 if hov_x else 140)
                lw = max(1, int(1.6 * k))
                d.line((cxx - rr, cyr - rr, cxx + rr, cyr + rr), fill=c, width=lw)
                d.line((cxx - rr, cyr + rr, cxx + rr, cyr - rr), fill=c, width=lw)
        if n > rows:                                      # indicator de derulare
            th = max(int(18 * k), int((rows * rh) * rows / n))
            ty = head + int((rows * rh - th) * self.list_scroll / max(1, n - rows))
            d.rounded_rectangle((pw - int(5 * k), ty, pw - int(2 * k), ty + th), int(2 * k), fill=(255, 255, 255, 60))
        self.pl.push(img, px, py, alpha * 255)

    @staticmethod
    def _title(p):
        return os.path.splitext(os.path.basename(p))[0]

    def _ellipsis(self, s, maxw):
        f = self.list_font
        if f.getlength(s) <= maxw:
            return s
        while s and f.getlength(s + "…") > maxw:
            s = s[:-1]
        return s + "…"

    def _scroll_to_current(self):
        rows = self._list_geom()[6]
        if self.cur < self.list_scroll:
            self.list_scroll = self.cur
        elif self.cur >= self.list_scroll + rows:
            self.list_scroll = self.cur - rows + 1

    def _pl_motion(self, e):
        self._activity()
        h = self._list_row(e.x, e.y)
        if h != (self.list_hover or (None, False)):
            self.list_hover = h if h[0] is not None else None
            self._render_list()
        self.pl.cursor = "hand" if self.list_hover else "arrow"

    def _pl_press(self, e):
        i, on_x = self._list_row(e.x, e.y)
        if i is None:
            return
        if on_x:
            self.remove(i)
        elif i != self.cur:
            self.play_index(i)
        else:
            self.toggle()
        self.list_hover = None
        self.root.after(60, self._render_all)

    # ---- aparitie / disparitie
    def _render_all(self):
        self._render()
        self._render_list()

    def show_overlay(self):
        self._update_ui(force_show=True)

    def _set_target(self, ch, t):
        self.fx[ch][1] = t
        if not self.fading and self.fx[ch][0] != t:
            self.fading = True
            self._fade_step()

    def _fade_step(self):
        busy = False
        for ch, v in self.fx.items():
            a, t = v
            if a == t:
                continue
            a = min(t, a + 0.16) if t > a else max(t, a - 0.09)
            v[0] = a
            if a <= 0:
                if ch == "ctl":
                    self.ov.hide()
                    self.hover = None
                    self.ctl_rect = None
                else:
                    self.pl.hide()
                    self.list_hover = None
                    self.list_rect = None
            else:
                (self._render if ch == "ctl" else self._render_list)()
            busy = busy or a != t
        if busy:
            self.root.after(16, self._fade_step)
        else:
            self.fading = False

    @staticmethod
    def _in(rect, p):
        return rect is not None and rect[0] <= p[0] < rect[0] + rect[2] and rect[1] <= p[1] < rect[1] + rect[3]

    def _update_ui(self, force_show=False):
        ptr = self.root.winfo_pointerxy()
        inside = self._in(self._win_rect(), ptr)
        on_pop = self._in(self.ctl_rect, ptr) or self._in(self.list_rect, ptr)
        idle = self._now() - self.last_motion > HIDE_AFTER_MS
        busy = self.seeking or self.resizing or self.drag
        hot = force_show or busy or on_pop or (inside and not idle)
        self._set_target("ctl", 1.0 if hot or self.compact() else 0.0)
        self._set_target("list", 1.0 if hot and self.show_list and len(self.queue) > 1 else 0.0)
        if inside and not hot and not self.compact():
            self._set_cursor("none")
        elif self.tk_cursor == "none":
            self._set_cursor("")

    def _set_cursor(self, c):
        if c != self.tk_cursor:
            self.tk_cursor = c
            for w in (self.root, self.video, self.art):
                w.configure(cursor=c)

    # ---- evenimente pe controale
    def _set_hover(self, h):
        if h != self.hover:
            self.hover = h
            self._render()

    def _ov_motion(self, e):
        self._activity()
        if self.resizing:
            self._resize_to(e.x_root, e.y_root)
            return
        if e.left_down and (self.seeking or self.drag):
            self._ov_drag(e)
            return
        h = self._hit(e.x, e.y)
        self._set_hover(h)
        edge = "" if h else self._edge_at(e.x_root, e.y_root)
        self.ov.cursor = W_CURSOR[edge] if edge else ("hand" if h else "arrow")

    def _bar_pos(self, x):
        L = self._layout(self.ov_w)
        return max(0.0, min(1.0, (x - L["pad"]) / max(1, self.ov_w - 2 * L["pad"])))

    def _ov_press(self, e):
        h = self._hit(e.x, e.y)
        self._activity()
        if not h and self._edge_at(e.x_root, e.y_root):
            return self._resize_start(e)
        action = {"back": lambda: self.skip(-10), "play": self.toggle, "stop": self.stop,
                  "repeat": self.toggle_repeat, "prev": self.prev, "next": self.next,
                  "list": self.toggle_list}.get(h)
        if action:
            action()
        elif h == "bar":
            self.seeking = True
            self.seek_preview = self._bar_pos(e.x)
        else:
            self._drag_start(e)
        self.root.after(60, self._render)

    def _ov_dbl(self, e):
        if self._hit(e.x, e.y):
            self._ov_press(e)
        elif not self._edge_at(e.x_root, e.y_root):
            self.toggle_fullscreen()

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
        self._release()

    def _clear_preview(self):
        self.seek_preview = None
        self._render()

    # ---------------------------------------------------------------- bindings
    def _bind(self):
        r = self.root
        for w in (r, self.video, self.art):
            w.bind("<ButtonPress-1>", self._press)
            w.bind("<B1-Motion>", self._b1_motion)
            w.bind("<ButtonRelease-1>", lambda e: self._release())
            w.bind("<Double-Button-1>", lambda e: None if self._edge_at(e.x_root, e.y_root) else self.toggle_fullscreen())
            w.bind("<Button-3>", self._menu)
            w.bind("<Motion>", self._on_motion)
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
        r.bind_all("<n>", lambda e: self.next())
        r.bind_all("<p>", lambda e: self.prev())
        r.bind_all("<l>", lambda e: self.toggle_list())
        r.bind("<Configure>", self._on_configure)
        self.art.bind("<Configure>", lambda e: self._render_art())

    def _on_configure(self, e=None):
        if self.fx["ctl"][0] > 0:
            self._render()
        if self.fx["list"][0] > 0:
            self._render_list()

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

    # ---------------------------------------------------------------- coada
    @staticmethod
    def _expand(paths):
        out = []
        for p in paths:
            p = os.path.abspath(p)
            ext = os.path.splitext(p)[1].lower()
            if os.path.isdir(p):
                for dp, dn, fn in os.walk(p):
                    dn.sort(key=str.lower)
                    out += [os.path.join(dp, f) for f in sorted(fn, key=str.lower)
                            if os.path.splitext(f)[1].lower() in MEDIA_SET]
            elif ext in LIST_SET:
                try:
                    base = os.path.dirname(p)
                    with open(p, encoding="utf-8-sig", errors="replace") as f:
                        for line in f:
                            line = line.strip()
                            if line and not line.startswith("#"):
                                q = line if os.path.isabs(line) or "://" in line else os.path.join(base, line)
                                out.append(q)
                except OSError:
                    pass
            elif os.path.isfile(p):
                out.append(p)
        return out

    def add(self, paths, play_now=False):
        """Adauga fisiere la coada. Daca nu ruleaza nimic, porneste primul fisier nou."""
        files = self._expand(paths)
        subs = [f for f in files if os.path.splitext(f)[1].lower() in SUB_SET]
        media = [f for f in files if f not in subs]
        if subs and self.mp.get_media():
            for s in subs:
                self.add_subtitle(s)
        if not media:
            return
        start = len(self.queue)
        self.queue += media
        st = self.mp.get_state()
        idle = self.cur < 0 or st in (vlc.State.Stopped, vlc.State.Ended, vlc.State.Error,
                                      vlc.State.NothingSpecial)
        if play_now or idle:
            self.play_index(start)
        else:
            self.show_overlay()
            self.last_motion = self._now()
        self._render_all()

    def play_index(self, i):
        if not (0 <= i < len(self.queue)):
            return
        if self.fit_key and not self.audio_only and not self.fullscreen:
            self.keep_area = self.root.winfo_width() * self.root.winfo_height()
        self.cur = i
        path = self.queue[i]
        self.mp.set_media(self.vlc.media_new(path))
        self.fit_key = None
        self.play_ticks = 0
        self._hide_art()
        self.mp.video_set_aspect_ratio(None)
        self.root.title(self._title(path) + " - Grizzly Player")
        self.mp.play()
        self.started_at = self._now()
        self._scroll_to_current()
        self.last_motion = self._now()
        self.show_overlay()
        self._render_all()

    def remove(self, i):
        if not (0 <= i < len(self.queue)):
            return
        del self.queue[i]
        if i < self.cur:
            self.cur -= 1
        elif i == self.cur:
            if self.queue:
                self.play_index(min(i, len(self.queue) - 1))
            else:
                self.cur = -1
                self.mp.stop()
        self._update_ui()
        self._render_all()

    def next(self):
        if self.cur + 1 < len(self.queue):
            self.play_index(self.cur + 1)
        elif self.repeat == 2 and self.queue:
            self.play_index(0)

    def prev(self):
        if self.mp.get_time() > 3000 or len(self.queue) < 2:
            if self.mp.is_seekable():
                self.mp.set_time(0)
        elif self.cur > 0:
            self.play_index(self.cur - 1)
        elif self.repeat == 2:
            self.play_index(len(self.queue) - 1)

    def toggle_list(self):
        self.show_list = not self.show_list
        self._update_ui(force_show=True)
        self._render_all()

    # ---------------------------------------------------------------- media
    def ask_open(self):
        ps = filedialog.askopenfilenames(parent=self.root, title="Deschide fisiere", filetypes=[
            ("Video si audio", VIDEO_EXT + " " + AUDIO_EXT + " *.m3u *.m3u8"),
            ("Video", VIDEO_EXT), ("Audio", AUDIO_EXT), ("Toate fisierele", "*.*")])
        if ps:
            self.queue, self.cur = [], -1
            self.add(ps, play_now=True)

    def ask_enqueue(self):
        ps = filedialog.askopenfilenames(parent=self.root, title="Adauga la coada", filetypes=[
            ("Video si audio", VIDEO_EXT + " " + AUDIO_EXT + " *.m3u *.m3u8"), ("Toate fisierele", "*.*")])
        if ps:
            self.add(ps)

    def clear_queue(self):
        if self.cur >= 0:
            self.queue, self.cur = [self.queue[self.cur]], 0
        else:
            self.queue = []
        self._update_ui()
        self._render_all()

    def ask_subtitle(self):
        if not self.mp.get_media():
            return
        p = filedialog.askopenfilename(parent=self.root, title="Incarca subtitrare",
                                       filetypes=[("Subtitrari", SUB_EXT), ("Toate fisierele", "*.*")])
        if p:
            self.add_subtitle(p)

    def add_subtitle(self, p):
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
        if st in (vlc.State.Ended, vlc.State.Stopped, vlc.State.Error):
            if 0 <= self.cur < len(self.queue):
                self.play_index(self.cur)
            else:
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
        if len(self.queue) > 1:
            self.repeat = {0: 2, 2: 1, 1: 0}[self.repeat]     # oprit -> toata coada -> clipul curent
        else:
            self.repeat = 0 if self.repeat else 1
        self._render()

    def _on_end(self):
        if self.repeat == 1 or (self.repeat and len(self.queue) < 2):
            self.play_index(self.cur)
        elif self.cur + 1 < len(self.queue):
            self.play_index(self.cur + 1)
        elif self.repeat == 2:
            self.play_index(0)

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

    def _min_w(self):
        return max(200 * self.k, 100 * self.k * self.ratio)

    def fit_shape(self, dw, dh, target_w=None, area=None, natural=None):
        """Potriveste fereastra pe proportia dw:dh (centrata pe pozitia curenta)."""
        r = self.root
        R = dw / dh
        self.ratio = R
        sw, sh = r.winfo_screenwidth(), r.winfo_screenheight()
        if area:
            w = math.sqrt(area * R)
        elif target_w:
            w = target_w
        else:                            # marimea naturala, dar incape pe ecran
            w = natural or dw
            w = min(w, sw * 0.85, sh * 0.85 * R)
        w = max(self._min_w(), min(w, sw, sh * R))
        w = round(w)
        h = round(w / R)
        cx = r.winfo_x() + r.winfo_width() // 2
        cy = r.winfo_y() + r.winfo_height() // 2
        x = max(0, min(sw - w, cx - w // 2))
        y = max(0, min(sh - h, cy - h // 2))
        self._set_geom(x, y, w, h)

    def fit_to_video(self, target_w=None, area=None):
        s = self.display_shape()
        if not s:
            return False
        self.fit_key = s[:4]
        self.fit_shape(s[4], s[5], target_w, area)
        return True

    def _set_geom(self, x, y, w, h):
        self.root.geometry(f"{w}x{h}+{x}+{y}")
        if self.fit_key and not self.audio_only:
            # imaginea umple exact fereastra: niciun pixel de margine neagra
            self.mp.video_set_aspect_ratio(f"{w}:{h}")

    # ---- redimensionare din margini, pastrand proportiile
    def _edge_at(self, px, py):
        if self.fullscreen:
            return ""
        x, y, w, h = self._win_rect()
        if not (x <= px < x + w and y <= py < y + h):
            return ""
        m, c = int(7 * self.k) + 1, int(18 * self.k)
        lft, rgt = px - x < m, x + w - 1 - px < m
        top, bot = py - y < m, y + h - 1 - py < m
        if lft or rgt:
            top, bot = top or py - y < c, bot or y + h - 1 - py < c
        if top or bot:
            lft, rgt = lft or px - x < c, rgt or x + w - 1 - px < c
        return ("t" if top else "b" if bot else "") + ("l" if lft else "r" if rgt else "")

    def _resize_start(self, e):
        edge = self._edge_at(e.x_root, e.y_root)
        if not edge:
            return False
        x, y, w, h = self.root.winfo_x(), self.root.winfo_y(), self.root.winfo_width(), self.root.winfo_height()
        self.resizing = (edge, e.x_root, e.y_root, x, y, w, h)
        return True

    def _resize_to(self, px, py):
        edge, sx, sy, x0, y0, w0, h0 = self.resizing
        R = self.ratio
        cw = w0 + (px - sx) if "r" in edge else w0 - (px - sx) if "l" in edge else None
        ch = h0 + (py - sy) if "b" in edge else h0 - (py - sy) if "t" in edge else None
        if cw is not None and ch is not None:      # colt: urmeaza axa trasa mai mult
            w = cw if abs(cw - w0) >= abs(ch * R - w0) else ch * R
        else:
            w = cw if cw is not None else ch * R
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        w = round(max(self._min_w(), min(w, sw, sh * R)))
        h = round(w / R)
        x = x0 + w0 - w if "l" in edge else x0 if "r" in edge else x0 + (w0 - w) // 2
        y = y0 + h0 - h if "t" in edge else y0 if "b" in edge else y0 + (h0 - h) // 2
        self._set_geom(x, y, w, h)

    # ---- doar audio: coperta sau ursul
    def _show_art(self):
        img = None
        if 0 <= self.cur < len(self.queue):
            img = find_cover(self.queue[self.cur])
        if img is None:
            try:
                url = self.mp.get_media().get_meta(vlc.Meta.ArtworkURL) or ""
                if url.startswith("file:///"):
                    from urllib.parse import unquote
                    img = Image.open(unquote(url[8:])).convert("RGB")
            except Exception:
                img = None
        if img is None:
            bear = resource("assets", "bear.png")
            img = Image.open(bear).convert("RGB") if bear else Image.new("RGB", (400, 400), (20, 20, 24))
        self.art_src = img
        self.art_size = None
        self.art.place(x=0, y=0, relwidth=1, relheight=1)
        self.art.lift()
        if not self.fullscreen:
            side = 320 * self.k
            iw, ih = img.size
            self.fit_shape(iw, ih, natural=side * min(1.0, iw / ih) if iw >= ih else side * iw / ih)
        self._render_art()

    def _hide_art(self):
        self.audio_only = False
        self.art_src = None
        self.art.place_forget()

    def _render_art(self):
        if self.art_src is None:
            return
        w, h = self.art.winfo_width(), self.art.winfo_height()
        if w < 2 or h < 2 or (w, h) == self.art_size:
            return
        self.art_size = (w, h)
        src = self.art_src
        scale = min(w / src.width, h / src.height)
        im = src.resize((max(1, round(src.width * scale)), max(1, round(src.height * scale))), Image.LANCZOS)
        if im.size != (w, h):
            canvas = Image.new("RGB", (w, h), (0, 0, 0))
            canvas.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
            im = canvas
        self.art_photo = ImageTk.PhotoImage(im)
        self.art.configure(image=self.art_photo)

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
            if self.fit_key and not self.audio_only:
                self.mp.video_set_aspect_ratio(f"{r.winfo_width()}:{r.winfo_height()}")
        self._update_ui()
        self._render_all()

    def _press(self, e):
        if not self._resize_start(e):
            self._drag_start(e)

    def _b1_motion(self, e):
        if self.resizing:
            self._resize_to(e.x_root, e.y_root)
        else:
            self._drag_move(e)

    def _release(self):
        self.drag = None
        self.resizing = None

    def _drag_start(self, e):
        self.drag = (e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y())

    def _drag_move(self, e):
        if self.drag and not self.fullscreen:
            self.root.geometry(f"+{e.x_root - self.drag[0]}+{e.y_root - self.drag[1]}")
            self._render_all()

    def _wheel(self, e):
        if self._in(self.list_rect, self.root.winfo_pointerxy()):
            self.list_scroll -= 1 if e.delta > 0 else -1
            self._render_list()
        elif e.state & 0x4:   # Ctrl -> marime fereastra, pastrand forma clipului
            if not self.fullscreen:
                w = self.root.winfo_width() * (1.1 if e.delta > 0 else 0.9)
                self.fit_shape(self.ratio, 1, target_w=w)
        else:
            self.volume(5 if e.delta > 0 else -5)
        self._activity()

    def _menu(self, e):
        m = tk.Menu(self.root, tearoff=0)
        self._menu_vars = []
        m.add_command(label="Deschide fisiere...   O", command=self.ask_open)
        m.add_command(label="Adauga la coada...", command=self.ask_enqueue)
        if len(self.queue) > 1:
            lv = tk.BooleanVar(value=self.show_list)
            self._menu_vars.append(lv)
            m.add_checkbutton(label="Arata coada   L", variable=lv, command=self.toggle_list)
            m.add_command(label="Urmatorul   N", command=self.next)
            m.add_command(label="Anteriorul   P", command=self.prev)
            m.add_command(label="Goleste coada", command=self.clear_queue)
        m.add_separator()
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
        rv = tk.IntVar(value=self.repeat)
        self._menu_vars.append(rv)
        rep = tk.Menu(m, tearoff=0)
        for val, lab in ((0, "Oprita"), (1, "Clipul curent"), (2, "Toata coada")):
            rep.add_radiobutton(label=lab, value=val, variable=rv, command=lambda v=val: self._set_repeat(v))
        m.add_cascade(label="Repetare   R", menu=rep)
        m.add_command(label="Ecran complet   F / dublu-clic", command=self.toggle_fullscreen)
        m.add_separator()
        m.add_command(label="Inchide   Esc", command=self.quit)
        m.tk_popup(e.x_root, e.y_root)

    def _set_repeat(self, v):
        self.repeat = v
        self._render()

    # ---------------------------------------------------------------- loop
    @staticmethod
    def _now():
        return ctypes.windll.kernel32.GetTickCount64()

    def _pointer_inside(self):
        return self._in(self._win_rect(), self.root.winfo_pointerxy())

    def _on_motion(self, e):
        self._activity()
        if not self.drag and not self.resizing:
            edge = self._edge_at(e.x_root, e.y_root)
            if self.tk_cursor != "none" or edge:
                self._set_cursor(TK_CURSOR.get(edge, ""))

    def _activity(self, e=None):
        self.last_motion = self._now()
        self._update_ui()

    @staticmethod
    def _fmt(ms):
        s = max(0, int(ms)) // 1000
        h, m, s = s // 3600, s % 3600 // 60, s % 60
        return f"{h}:{m:02}:{s:02}" if h else f"{m}:{s:02}"

    def _tick(self):
        try:
            ptr = self.root.winfo_pointerxy()
            if self._pointer_inside() and ptr != self.last_ptr:
                self.last_motion = self._now()
            self.last_ptr = ptr
            self._update_ui()
            if self.hover and not self.seeking and not self._in(self.ctl_rect, ptr):
                self._set_hover(None)       # mouse-ul a iesit din zona controalelor
            if self.list_hover and not self._in(self.list_rect, ptr):
                self.list_hover = None

            st = self.mp.get_state()
            if st == vlc.State.Playing:
                self.play_ticks += 1
                s = self.display_shape()
                if s and s[:4] != self.fit_key and not self.fullscreen:
                    # clip nou sau rezolutia s-a schimbat: refa forma ferestrei
                    if self.fit_key:
                        self.fit_to_video(target_w=self.root.winfo_width())
                    else:
                        self.fit_to_video(area=self.keep_area)
                        self.keep_area = None
                elif not s and not self.audio_only and self.play_ticks > 2 \
                        and self.mp.video_get_track_count() == 0:
                    self.audio_only = True      # doar audio: coperta sau ursul, cu controale
                    self._show_art()
            if st in (vlc.State.Ended, vlc.State.Error) and self._now() - self.started_at > 800:
                self.started_at = self._now()
                if st == vlc.State.Ended:
                    self._on_end()
                elif self.cur + 1 < len(self.queue):
                    self.play_index(self.cur + 1)

            self.thumbs.update(self.mp.is_playing(), len(self.queue) > 1)
            if not self.fading:
                if self.fx["ctl"][0] > 0:
                    self._render()
                if self.fx["list"][0] > 0:
                    self._render_list()
        finally:
            self.root.after(200, self._tick)

    def quit(self):
        self.mp.stop()
        self.mp.release()
        self.vlc.release()
        self.ov.destroy()
        self.pl.destroy()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


def main():
    paths = [os.path.abspath(a) for a in sys.argv[1:] if os.path.exists(a)]
    global _mutex
    _mutex = _k32.CreateMutexW(None, False, "Local\\GrizzlyPlayer.Single")
    already = ctypes.get_last_error() == 183            # ERROR_ALREADY_EXISTS
    if paths and already and send_to_running(paths):
        return                                          # fisierele au ajuns la coada player-ului deschis
    Player(paths).run()


if __name__ == "__main__":
    main()
