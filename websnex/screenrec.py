# WebSnex — filmato della sessione.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Filmato dell'intera sessione: la finestra del browser forense, dall'apertura alla chiusura.

Ripresa. Ogni fotogramma e' la finestra di Firefox (barra degli indirizzi e schede comprese) resa da
Windows con PrintWindow(PW_RENDERFULLCONTENT): solo quella finestra, anche se coperta da altre, mai il
resto dello schermo. Se la scheda video restituisce fotogrammi neri si passa alla copia dello schermo
nell'area della finestra (BitBlt): allora una finestra sovrapposta finisce nel filmato, e il registro lo dice.

Codifica. Motion-JPEG in un contenitore AVI 1.0 scritto qui, in Python: ogni fotogramma e' un JPEG
compresso da Pillow (libjpeg-turbo, licenze BSD/IJG/zlib) e il file non dipende da ffmpeg, x264 o altri
codificatori GPL o brevettati. Un fotogramma uguale al precedente viene scritto come blocco vuoto (il
lettore ripete l'ultimo): finche' la pagina e' ferma il filmato cresce di pochi byte al secondo. Il ritmo e'
costante: se il PC resta indietro i posti mancanti diventano ripetizioni, cosi' la durata del filmato
coincide con il tempo reale. Sotto l'immagine una striscia riporta caso, sessione, ora locale al secondo e
titolo della finestra; il file dei fotogrammi (CSV) da' l'ora UTC al millisecondo di ogni immagine nuova.

Oltre PART_BYTES il filmato prosegue in un altro file (parte 02, 03...), ognuno con la sua impronta.
Si legge con VLC, MPC-HC, ffplay o Lettore multimediale di Windows.
"""
from __future__ import annotations

import csv
import io
import os
import struct
import sys
import threading
import time
from datetime import datetime, timezone

from .i18n import tr

PART_BYTES = 1_000_000_000          # AVI 1.0: oltre ~1 GB alcuni lettori non vanno, si apre una nuova parte
MIN_FPS, MAX_FPS = 1, 30
STRIP = 24                          # striscia informativa sotto l'immagine (pixel)
MAX_CANVAS = (2560, 1440)           # oltre, i fotogrammi si riducono in proporzione
JPEG_QUALITY = 72
WINDOW_CLASS = "MozillaWindowClass"
CHECK_WINDOWS_S = 1.0               # ogni quanto si cercano le finestre del browser
NAME = "filmato-sessione"


def encoder_label() -> str:
    return tr("Motion-JPEG (Pillow / libjpeg-turbo) in AVI 1.0, scritto da WebSnex")


def capture_label(method: str) -> str:
    return {"printwindow": tr("finestra del browser resa da Windows (PrintWindow, PW_RENDERFULLCONTENT)"),
            "schermo": tr("copia dello schermo nell'area della finestra (BitBlt): le finestre sovrapposte "
                          "compaiono")}.get(method, method)


def available() -> tuple[bool, str]:
    if sys.platform != "win32":
        return False, tr("il filmato della sessione è disponibile solo su Windows")
    try:
        import PIL  # noqa: F401
    except ImportError:
        return False, tr("manca Pillow (pip install pillow)")
    return True, ""


def parse_fps(value) -> int:
    try:
        fps = int(float(str(value).replace(",", ".").strip()))
    except ValueError:
        fps = 15
    return max(MIN_FPS, min(MAX_FPS, fps))


# ---------------------------------------------------------------------------- AVI Motion-JPEG
class AviWriter:
    """AVI 1.0 con un flusso video MJPG e indice idx1. write(None) = fotogramma ripetuto (blocco vuoto)."""

    MOVI_FOURCC_AT = 220            # posizione della parola 'movi' (intestazione a lunghezza fissa)

    def __init__(self, path: str, width: int, height: int, fps: int) -> None:
        self.path, self.w, self.h, self.fps = path, width, height, fps
        self.f = open(path, "wb")
        self.index: list[tuple[int, int]] = []          # (posizione rispetto a 'movi', dimensione)
        self.max_chunk = 0
        self.f.write(self._header(0, 0, 0))
        assert self.f.tell() == self.MOVI_FOURCC_AT + 4

    @property
    def frames(self) -> int:
        return len(self.index)

    def size(self) -> int:
        return self.f.tell() + 16 * len(self.index) + 8

    def _header(self, frames: int, riff_size: int, movi_size: int) -> bytes:
        usec = int(round(1_000_000 / self.fps))
        buf = max(self.max_chunk, 1 << 16)
        avih = struct.pack("<14I", usec, buf * self.fps, 0, 0x10, frames, 0, 1, buf, self.w, self.h, 0, 0, 0, 0)
        strh = struct.pack("<4s4sIHHIIIIIIiIhhhh", b"vids", b"MJPG", 0, 0, 0, 0, 1, self.fps, 0, frames, buf,
                           -1, 0, 0, 0, self.w, self.h)
        strf = struct.pack("<IiiHH4sIiiII", 40, self.w, self.h, 1, 24, b"MJPG", self.w * self.h * 3, 0, 0, 0, 0)
        strl = b"strl" + b"strh" + struct.pack("<I", len(strh)) + strh + b"strf" + struct.pack("<I", len(strf)) + strf
        hdrl = b"hdrl" + b"avih" + struct.pack("<I", len(avih)) + avih + b"LIST" + struct.pack("<I", len(strl)) + strl
        return (b"RIFF" + struct.pack("<I", riff_size) + b"AVI " + b"LIST" + struct.pack("<I", len(hdrl)) + hdrl
                + b"LIST" + struct.pack("<I", movi_size) + b"movi")

    def write(self, jpeg: bytes | None) -> None:
        data = jpeg or b""
        pos = self.f.tell()
        self.f.write(b"00dc" + struct.pack("<I", len(data)) + data + (b"\0" if len(data) % 2 else b""))
        self.index.append((pos - self.MOVI_FOURCC_AT, len(data)))
        self.max_chunk = max(self.max_chunk, len(data))

    def close(self) -> None:
        idx_at = self.f.tell()
        idx = bytearray(b"idx1" + struct.pack("<I", 16 * len(self.index)))
        for off, size in self.index:
            idx += b"00dc" + struct.pack("<III", 0x10, off, size)
        self.f.write(idx)
        end = self.f.tell()
        self.f.seek(0)
        self.f.write(self._header(len(self.index), end - 8, idx_at - self.MOVI_FOURCC_AT))
        self.f.close()


def frames_of(path: str) -> tuple[int, int, list[tuple[int, int, int]]]:
    """(fps, fotogrammi totali, [(numero, posizione, dimensione)] dei fotogrammi non vuoti) di un AVI MJPG."""
    out, fps, n = [], 0, 0
    with open(path, "rb") as f:
        head = f.read(12)
        if head[:4] != b"RIFF" or head[8:12] != b"AVI ":
            raise ValueError(tr("non è un file AVI"))
        end = os.path.getsize(path)
        while f.tell() + 8 <= end:
            cid, size = struct.unpack("<4sI", f.read(8))
            if cid == b"LIST":
                kind = f.read(4)
                if kind == b"hdrl":
                    data = f.read(size - 4)
                    at = data.find(b"strh")
                    if at >= 0:
                        scale, rate = struct.unpack("<II", data[at + 8 + 20:at + 8 + 28])
                        fps = round(rate / scale) if scale else 0
                    continue
                if kind == b"movi":
                    stop = f.tell() + size - 4
                    while f.tell() + 8 <= stop:
                        sid, ssize = struct.unpack("<4sI", f.read(8))
                        if sid[2:] in (b"dc", b"db"):
                            if ssize:
                                out.append((n, f.tell(), ssize))
                            n += 1
                        f.seek(ssize + (ssize & 1), 1)
                    continue
                f.seek(size - 4, 1)
            else:
                f.seek(size + (size & 1), 1)
    return fps, n, out


def sample_frames(path: str, count: int = 6, width: int = 520) -> list[tuple[float, bytes]]:
    """Fotogrammi campione distribuiti sul filmato: [(secondi dall'inizio della parte, JPEG ridotto)]."""
    from PIL import Image

    fps, _n, frames = frames_of(path)
    if not frames:
        return []
    picks = sorted({frames[round(i * (len(frames) - 1) / max(1, count - 1))] for i in range(count)})
    out = []
    with open(path, "rb") as f:
        for num, pos, size in picks:
            f.seek(pos)
            with Image.open(io.BytesIO(f.read(size))) as im:
                im = im.convert("RGB")
                if im.width > width:
                    im = im.resize((width, max(1, round(im.height * width / im.width))))
                buf = io.BytesIO()
                im.save(buf, "JPEG", quality=70)
            out.append((num / fps if fps else 0.0, buf.getvalue()))
    return out


# ---------------------------------------------------------------------------- Win32
class _Win32:
    """Le poche funzioni di Windows che servono, via ctypes (nessuna dipendenza in piu')."""

    def __init__(self) -> None:
        import ctypes
        from ctypes import wintypes as w

        self.ct, self.w = ctypes, w
        u = self.user32 = ctypes.WinDLL("user32", use_last_error=True)
        g = self.gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
        k = self.kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        try:
            self.dwm = ctypes.WinDLL("dwmapi")
            self.dwm.DwmGetWindowAttribute.argtypes = [w.HWND, w.DWORD, ctypes.c_void_p, w.DWORD]
            self.dwm.DwmGetWindowAttribute.restype = ctypes.c_long
        except OSError:
            self.dwm = None
        self.ENUMPROC = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
        u.EnumWindows.argtypes = [self.ENUMPROC, w.LPARAM]
        u.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
        u.GetWindowThreadProcessId.restype = w.DWORD
        for name in ("IsWindowVisible", "IsIconic", "IsWindow"):
            getattr(u, name).argtypes = [w.HWND]
            getattr(u, name).restype = w.BOOL
        u.GetClassNameW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
        u.GetWindowTextW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
        u.GetWindowTextLengthW.argtypes = [w.HWND]
        u.GetForegroundWindow.restype = w.HWND
        u.GetWindowRect.argtypes = [w.HWND, ctypes.POINTER(w.RECT)]
        u.GetDC.argtypes = [w.HWND]
        u.GetDC.restype = w.HDC
        u.ReleaseDC.argtypes = [w.HWND, w.HDC]
        u.PrintWindow.argtypes = [w.HWND, w.HDC, w.UINT]
        u.PrintWindow.restype = w.BOOL
        u.MonitorFromWindow.argtypes = [w.HWND, w.DWORD]
        u.MonitorFromWindow.restype = w.HMONITOR
        u.GetMonitorInfoW.argtypes = [w.HMONITOR, ctypes.c_void_p]
        g.CreateCompatibleDC.argtypes = [w.HDC]
        g.CreateCompatibleDC.restype = w.HDC
        g.CreateCompatibleBitmap.argtypes = [w.HDC, ctypes.c_int, ctypes.c_int]
        g.CreateCompatibleBitmap.restype = w.HBITMAP
        g.SelectObject.argtypes = [w.HDC, w.HGDIOBJ]
        g.SelectObject.restype = w.HGDIOBJ
        g.DeleteObject.argtypes = [w.HGDIOBJ]
        g.DeleteDC.argtypes = [w.HDC]
        g.BitBlt.argtypes = [w.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HDC, ctypes.c_int,
                             ctypes.c_int, w.DWORD]
        g.GetDIBits.argtypes = [w.HDC, w.HBITMAP, w.UINT, w.UINT, ctypes.c_void_p, ctypes.c_void_p, w.UINT]
        k.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]
        k.CreateToolhelp32Snapshot.restype = w.HANDLE
        k.CloseHandle.argtypes = [w.HANDLE]

        class PROCESSENTRY32W(ctypes.Structure):
            _fields_ = [("dwSize", w.DWORD), ("cntUsage", w.DWORD), ("th32ProcessID", w.DWORD),
                        ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", w.DWORD),
                        ("cntThreads", w.DWORD), ("th32ParentProcessID", w.DWORD), ("pcPriClassBase", w.LONG),
                        ("dwFlags", w.DWORD), ("szExeFile", w.WCHAR * 260)]

        class BITMAPINFOHEADER(ctypes.Structure):
            _fields_ = [("biSize", w.DWORD), ("biWidth", w.LONG), ("biHeight", w.LONG), ("biPlanes", w.WORD),
                        ("biBitCount", w.WORD), ("biCompression", w.DWORD), ("biSizeImage", w.DWORD),
                        ("biXPelsPerMeter", w.LONG), ("biYPelsPerMeter", w.LONG), ("biClrUsed", w.DWORD),
                        ("biClrImportant", w.DWORD)]

        class MONITORINFO(ctypes.Structure):
            _fields_ = [("cbSize", w.DWORD), ("rcMonitor", w.RECT), ("rcWork", w.RECT), ("dwFlags", w.DWORD)]

        self.PE, self.BIH, self.MI = PROCESSENTRY32W, BITMAPINFOHEADER, MONITORINFO
        k.Process32FirstW.argtypes = [w.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        k.Process32NextW.argtypes = [w.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
        try:                                    # pixel reali anche su schermi con ridimensionamento al 125-200%
            u.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
            u.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
        except (AttributeError, OSError):
            pass

    def process_tree(self, root: int) -> set[int]:
        """Il processo avviato e tutti i suoi discendenti (Firefox apre piu' processi)."""
        snap = self.kernel32.CreateToolhelp32Snapshot(0x2, 0)
        parents: dict[int, int] = {}
        if snap and snap != self.w.HANDLE(-1).value:
            pe = self.PE()
            pe.dwSize = self.ct.sizeof(self.PE)
            ok = self.kernel32.Process32FirstW(snap, self.ct.byref(pe))
            while ok:
                parents[pe.th32ProcessID] = pe.th32ParentProcessID
                ok = self.kernel32.Process32NextW(snap, self.ct.byref(pe))
            self.kernel32.CloseHandle(snap)
        tree, grew = {root}, True
        while grew:
            grew = False
            for pid, ppid in parents.items():
                if ppid in tree and pid not in tree and pid != ppid:
                    tree.add(pid)
                    grew = True
        return tree

    def windows(self, pids: set[int]) -> list[int]:
        found: list[int] = []
        buf = self.ct.create_unicode_buffer(64)

        def cb(hwnd, _lp):
            pid = self.w.DWORD()
            self.user32.GetWindowThreadProcessId(hwnd, self.ct.byref(pid))
            if pid.value in pids and self.user32.IsWindowVisible(hwnd):
                self.user32.GetClassNameW(hwnd, buf, 64)
                if buf.value == WINDOW_CLASS:
                    found.append(int(hwnd))
            return True

        self.user32.EnumWindows(self.ENUMPROC(cb), 0)
        return found

    def title(self, hwnd: int) -> str:
        n = self.user32.GetWindowTextLengthW(hwnd)
        buf = self.ct.create_unicode_buffer(n + 2)
        self.user32.GetWindowTextW(hwnd, buf, n + 1)
        return buf.value

    def rect(self, hwnd: int):
        r = self.w.RECT()
        self.user32.GetWindowRect(hwnd, self.ct.byref(r))
        return r.left, r.top, r.right, r.bottom

    def frame(self, hwnd: int):
        """Bordi visibili della finestra (senza i margini trasparenti di Windows 10/11)."""
        if self.dwm:
            r = self.w.RECT()
            if self.dwm.DwmGetWindowAttribute(hwnd, 9, self.ct.byref(r), self.ct.sizeof(r)) == 0 \
                    and r.right > r.left and r.bottom > r.top:
                return r.left, r.top, r.right, r.bottom
        return self.rect(hwnd)

    def monitor(self, hwnd: int) -> tuple[int, int]:
        mi = self.MI()
        mi.cbSize = self.ct.sizeof(self.MI)
        if self.user32.GetMonitorInfoW(self.user32.MonitorFromWindow(hwnd, 2), self.ct.byref(mi)):
            return mi.rcMonitor.right - mi.rcMonitor.left, mi.rcMonitor.bottom - mi.rcMonitor.top
        return 1920, 1080

    def grab(self, hwnd: int, method: str):
        """(byte BGRX, larghezza, altezza) della finestra, o None."""
        if method == "printwindow":
            l, t, r, b = self.rect(hwnd)
        else:
            l, t, r, b = self.frame(hwnd)
        w, h = r - l, b - t
        if w <= 0 or h <= 0 or w > 16384 or h > 16384:
            return None
        u, g = self.user32, self.gdi32
        screen = u.GetDC(None)
        mem = g.CreateCompatibleDC(screen)
        bmp = g.CreateCompatibleBitmap(screen, w, h)
        old = g.SelectObject(mem, bmp)
        try:
            if method == "printwindow":
                ok = u.PrintWindow(hwnd, mem, 2)                  # PW_RENDERFULLCONTENT
            else:
                ok = g.BitBlt(mem, 0, 0, w, h, screen, l, t, 0x00CC0020 | 0x40000000)   # SRCCOPY | CAPTUREBLT
            if not ok:
                return None
            bih = self.BIH()
            bih.biSize, bih.biWidth, bih.biHeight = self.ct.sizeof(self.BIH), w, -h      # dall'alto in basso
            bih.biPlanes, bih.biBitCount, bih.biCompression = 1, 32, 0
            data = self.ct.create_string_buffer(w * h * 4)
            # BITMAPINFO = intestazione + una voce di tavolozza (non usata a 32 bit)
            info = self.ct.create_string_buffer(self.ct.sizeof(self.BIH) + 4)
            self.ct.memmove(info, self.ct.byref(bih), self.ct.sizeof(self.BIH))
            if not g.GetDIBits(mem, bmp, 0, h, data, info, 0):
                return None
            raw = data.raw
        finally:
            g.SelectObject(mem, old)
            g.DeleteObject(bmp)
            g.DeleteDC(mem)
            u.ReleaseDC(None, screen)
        if method == "printwindow":                            # ritaglio ai bordi visibili
            fl, ft, fr, fb = self.frame(hwnd)
            crop = (max(0, fl - l), max(0, ft - t), min(w, fr - l), min(h, fb - t))
            return raw, w, h, crop
        return raw, w, h, (0, 0, w, h)


# ---------------------------------------------------------------------------- registratore
class SessionRecorder:
    """Registra in un thread le finestre del processo `pid` (e dei suoi figli) fino a stop()."""

    def __init__(self, out_dir: str, pid: int, fps, label: str, log=lambda text, kind="": None) -> None:
        self.out_dir, self.pid, self.fps, self.label, self.log = out_dir, pid, parse_fps(fps), label, log
        self.method = "printwindow"
        self.parts: list[dict] = []           # {path, frames, new_frames, start_utc, end_utc}
        self.timeline = os.path.join(out_dir, f"{NAME}-fotogrammi.csv")
        self.frames = self.new_frames = self.late = self.no_window = 0
        self.method_changes: list[dict] = []
        self.start_utc = self.end_utc = ""
        self.canvas = (0, 0)
        self.error = ""
        self._stop = threading.Event()
        self._started = threading.Event()
        self._thread: threading.Thread | None = None
        self._writer: AviWriter | None = None
        self._font = None

    @property
    def info(self) -> dict:
        return {"fps": self.fps, "encoder": encoder_label(), "capture_method": capture_label(self.method),
                "frame_size": f"{self.canvas[0]}x{self.canvas[1] + STRIP}" if self.canvas[0] else "",
                "frames": self.frames, "new_frames": self.new_frames, "repeated_frames": self.frames - self.new_frames,
                "late_frames": self.late, "frames_without_window": self.no_window,
                "start_utc": self.start_utc, "end_utc": self.end_utc,
                "duration_s": round(self.frames / self.fps, 1), "parts": len(self.parts),
                **({"method_changes": self.method_changes} if self.method_changes else {}),
                **({"error": self.error} if self.error else {})}

    def start(self, timeout: float = 15) -> None:
        """Avvia la ripresa; ritorna quando c'e' il primo fotogramma (o alza l'errore)."""
        self._thread = threading.Thread(target=self._run, daemon=True, name="filmato")
        self._thread.start()
        self._started.wait(timeout)
        if self.error and not self.frames:
            raise RuntimeError(self.error)

    def stop(self) -> list[dict]:
        self._stop.set()
        if self._thread:
            self._thread.join(30)
        return self.parts

    # -------------------------------------------------------------- interno
    def _text(self, img, text: str) -> None:
        from PIL import ImageDraw, ImageFont

        if self._font is None:
            for name in ("consola.ttf", "segoeui.ttf", "arial.ttf"):
                try:
                    self._font = ImageFont.truetype(name, 13)
                    break
                except OSError:
                    continue
            else:
                self._font = ImageFont.load_default()
        ImageDraw.Draw(img).text((8, img.height - STRIP + 5), text, fill=(235, 238, 242), font=self._font)

    def _compose(self, shot, title: str, stamp: str):
        """Fotogramma finale: finestra centrata nella tela fissa, striscia informativa sotto."""
        from PIL import Image

        cw, ch = self.canvas
        frame = Image.new("RGB", (cw, ch + STRIP), (16, 18, 22))
        if shot is not None:
            raw, w, h, crop = shot
            img = Image.frombuffer("RGB", (w, h), raw, "raw", "BGRX", 0, 1).crop(crop)
            scale = min(1.0, cw / img.width, ch / img.height)
            if scale < 1.0:
                img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.BILINEAR)
            frame.paste(img, ((cw - img.width) // 2, (ch - img.height) // 2))
        else:
            self._text_center(frame, tr("finestra del browser non visibile (ridotta a icona o chiusa)"))
        text = f"WebSnex · {self.label} · {stamp}"
        if title:
            text += f" · {title}"
        self._text(frame, text[:220])
        return frame

    def _text_center(self, img, text: str) -> None:
        from PIL import ImageDraw

        self._text(img, "")
        ImageDraw.Draw(img).text((img.width // 2 - 4 * len(text), (img.height - STRIP) // 2), text,
                                 fill=(160, 166, 175), font=self._font)

    @staticmethod
    def _black(shot) -> bool:
        from PIL import Image

        raw, w, h, crop = shot
        img = Image.frombuffer("RGB", (w, h), raw, "raw", "BGRX", 0, 1).crop(crop).resize((32, 32))
        return max(hi for _lo, hi in img.getextrema()) < 10

    def _new_part(self, now_utc: str) -> None:
        if self._writer:
            self._close_part(now_utc)
        path = os.path.join(self.out_dir, f"{NAME}-{len(self.parts) + 1:02d}.avi")
        self._writer = AviWriter(path, self.canvas[0], self.canvas[1] + STRIP, self.fps)
        self.parts.append({"path": path, "frames": 0, "new_frames": 0, "start_utc": now_utc, "end_utc": ""})

    def _close_part(self, now_utc: str) -> None:
        w, part = self._writer, self.parts[-1]
        w.close()
        part["frames"], part["end_utc"] = w.frames, now_utc
        self._writer = None

    def _run(self) -> None:
        try:
            self._loop()
        except Exception as e:  # noqa: BLE001 - il filmato si ferma, la sessione no: il registro lo dice
            self.error = f"{type(e).__name__}: {e}"
            self.log(tr("filmato della sessione interrotto: {error}", error=self.error), "err")
        finally:
            utc = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
            self.end_utc = utc
            if self._writer:
                try:
                    self._close_part(utc)
                except OSError as e:
                    self.error = self.error or str(e)
            self._started.set()

    def _loop(self) -> None:
        win = _Win32()
        pids, hwnds, hwnd, checked = set(), [], 0, 0.0
        deadline = time.monotonic() + 12           # la prima finestra di Firefox arriva dopo qualche istante
        while not hwnds:
            pids = win.process_tree(self.pid)
            hwnds = win.windows(pids)
            if hwnds or self._stop.is_set():
                break
            if time.monotonic() > deadline:
                raise RuntimeError(tr("finestra del browser non trovata"))
            time.sleep(0.3)
        if not hwnds:
            return
        hwnd = hwnds[0]
        mw, mh = win.monitor(hwnd)
        fl, ft, fr, fb = win.frame(hwnd)
        cw = min(max(mw, fr - fl), MAX_CANVAS[0])
        ch = min(max(mh, fb - ft), MAX_CANVAS[1])
        self.canvas = (cw - cw % 2, ch - ch % 2)
        os.makedirs(self.out_dir, exist_ok=True)

        tl = open(self.timeline, "w", encoding="utf-8", newline="")
        out = csv.writer(tl)
        out.writerow(["parte", "fotogramma", "secondo_nel_filmato", "utc", "ora_locale", "metodo", "larghezza",
                      "altezza", "titolo_finestra"])
        interval = 1.0 / self.fps
        t0 = time.monotonic()
        self.start_utc = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        self._new_part(self.start_utc)
        prev_key, black_run, slot = None, 0, 0
        try:
            while not self._stop.is_set():
                wait = t0 + slot * interval - time.monotonic()
                if wait > 0 and self._stop.wait(wait):
                    break
                due = int((time.monotonic() - t0) * self.fps)
                while slot < due:                    # PC in ritardo: i posti saltati ripetono l'ultima immagine
                    self._writer.write(None)
                    self.frames += 1
                    self.late += 1
                    slot += 1

                now_m = time.monotonic()
                if now_m - checked > CHECK_WINDOWS_S:
                    checked = now_m
                    pids = win.process_tree(self.pid)
                    hwnds = win.windows(pids)
                fg = int(win.user32.GetForegroundWindow() or 0)
                if fg in hwnds:
                    hwnd = fg
                elif hwnd not in hwnds or not win.user32.IsWindow(hwnd):
                    hwnd = hwnds[0] if hwnds else 0

                shot, title = None, ""
                if hwnd and not win.user32.IsIconic(hwnd):
                    title = win.title(hwnd)
                    shot = win.grab(hwnd, self.method)
                    if shot is not None and self.method == "printwindow" \
                            and (self.new_frames < 50 or slot % (self.fps * 5) == 0):
                        black_run = black_run + 1 if self._black(shot) else 0
                        if black_run >= 3:
                            self.method = "schermo"
                            utc_now = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
                            self.method_changes.append({"utc": utc_now.replace("+00:00", "Z"), "to": "schermo",
                                                        "reason": tr("PrintWindow restituisce fotogrammi neri")})
                            self.log(tr("filmato: la finestra resa da Windows esce nera, passo alla copia dello "
                                        "schermo (le finestre sovrapposte compariranno nel filmato)"), "warn")
                            shot = win.grab(hwnd, self.method)
                if shot is None:
                    self.no_window += 1

                local = datetime.now().astimezone()
                stamp = local.strftime("%d/%m/%Y %H:%M:%S ") + local.strftime("%z")[:3] + ":" + local.strftime("%z")[3:]
                key = (shot[0] if shot else None, title, stamp, self.method)
                if key == prev_key and self._writer.frames:
                    self._writer.write(None)
                else:
                    if self._writer.size() > PART_BYTES:
                        self._new_part(local.astimezone(timezone.utc).isoformat(timespec="milliseconds")
                                       .replace("+00:00", "Z"))
                    img = self._compose(shot, title, stamp)
                    buf = io.BytesIO()
                    img.save(buf, "JPEG", quality=JPEG_QUALITY, subsampling=2)
                    self._writer.write(buf.getvalue())
                    self.new_frames += 1
                    self.parts[-1]["new_frames"] += 1
                    prev_key = key
                    n = self._writer.frames - 1
                    out.writerow([len(self.parts), n, f"{n / self.fps:.3f}",
                                  local.astimezone(timezone.utc).isoformat(timespec="milliseconds")
                                  .replace("+00:00", "Z"), local.isoformat(timespec="milliseconds"),
                                  self.method if shot else tr("nessuna finestra"),
                                  (shot[3][2] - shot[3][0]) if shot else "", (shot[3][3] - shot[3][1]) if shot else "",
                                  title])
                    if self.new_frames % 50 == 0:
                        tl.flush()
                self.frames += 1
                slot += 1
                self._started.set()
        finally:
            tl.close()
