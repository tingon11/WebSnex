"""Cattura di una finestra (anche fuori schermo) con PrintWindow + PW_RENDERFULLCONTENT."""
import ctypes
from ctypes import wintypes
from PIL import Image

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
try:
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
except Exception:
    pass

def virtual_screen():
    SM_XV, SM_YV, SM_CXV, SM_CYV = 76, 77, 78, 79
    x, y = user32.GetSystemMetrics(SM_XV), user32.GetSystemMetrics(SM_YV)
    return x, y, x + user32.GetSystemMetrics(SM_CXV), y + user32.GetSystemMetrics(SM_CYV)

def rect(hwnd):
    r = wintypes.RECT()
    # bordi visibili (senza ombra DWM)
    DWMWA_EXTENDED_FRAME_BOUNDS = 9
    if ctypes.windll.dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS, ctypes.byref(r), ctypes.sizeof(r)) != 0:
        user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom

def grab(hwnd):
    wr = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(wr))
    w, h = wr.right - wr.left, wr.bottom - wr.top
    hdc = user32.GetWindowDC(hwnd)
    mdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    gdi32.SelectObject(mdc, bmp)
    ok = user32.PrintWindow(hwnd, mdc, 2)
    class BITMAPINFOHEADER(ctypes.Structure):
        _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                    ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                    ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                    ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]
    bi = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), 0)
    gdi32.DeleteObject(bmp); gdi32.DeleteDC(mdc); user32.ReleaseDC(hwnd, hdc)
    img = Image.frombuffer("RGB", (w, h), buf, "raw", "BGRX", 0, 1)
    # ritaglio ai bordi visibili
    l, t, r, b = rect(hwnd)
    img = img.crop((l - wr.left, t - wr.top, r - wr.left, b - wr.top))
    return img, (l, t), ok

def top_hwnd(widget):
    """HWND di primo livello di una finestra Tk."""
    try:
        return int(widget.wm_frame(), 16)
    except Exception:
        return user32.GetAncestor(widget.winfo_id(), 2)

def move(hwnd, x, y, w=None, h=None):
    SWP_NOSIZE, SWP_NOZORDER, SWP_NOACTIVATE = 1, 4, 0x10
    flags = SWP_NOZORDER | SWP_NOACTIVATE | (SWP_NOSIZE if w is None else 0)
    user32.SetWindowPos(hwnd, 0, x, y, w or 0, h or 0, flags)

def windows_of_pid(pid, owned=False):
    out = []
    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(h, _l):
        p = wintypes.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and user32.IsWindowVisible(h) and (owned or user32.GetWindow(h, 4) == 0):
            out.append(h)
        return True
    user32.EnumWindows(cb, 0)
    return out

class _WP(ctypes.Structure):
    _fields_ = [("length", wintypes.UINT), ("flags", wintypes.UINT), ("showCmd", wintypes.UINT),
                ("ptMin", wintypes.POINT), ("ptMax", wintypes.POINT), ("rc", wintypes.RECT)]

def class_name(hwnd):
    b = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, b, 256)
    return b.value

def park(hwnd, x, y):
    """Finestra restaurata (non iconizzata) alle coordinate x, y, senza attivarla."""
    wp = _WP(); wp.length = ctypes.sizeof(_WP)
    user32.GetWindowPlacement(hwnd, ctypes.byref(wp))
    w, h = wp.rc.right - wp.rc.left, wp.rc.bottom - wp.rc.top
    wp.rc.left, wp.rc.top, wp.rc.right, wp.rc.bottom = x, y, x + w, y + h
    wp.showCmd = 4                                   # SW_SHOWNOACTIVATE
    wp.flags = 0
    user32.SetWindowPlacement(hwnd, ctypes.byref(wp))
    move(hwnd, x, y)

GWL_EXSTYLE = -20
WS_EX_LAYERED, WS_EX_TRANSPARENT, WS_EX_NOACTIVATE = 0x80000, 0x20, 0x08000000


def is_ghost(hwnd):
    return bool(user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & WS_EX_LAYERED)


def make_ghost(hwnd):
    """Finestra di fatto invisibile (alfa 1/255), trasparente ai clic e mai attivata."""
    ex = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE)
    user32.SetLayeredWindowAttributes(hwnd, 0, 1, 2)
