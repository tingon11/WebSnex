# WebSnex — screenshot (e video) per il manuale, in background.
"""Fa girare WebSnex fuori dallo schermo e ne cattura le finestre (PrintWindow), senza toccare il desktop.

    python manual_shots.py --lang en --home C:\\WebSnex-Demo --out shots/en [--video demo.avi]
    python annotate.py shots/en ../../docs/manual/img/en
    python build_manual.py ../.. src

Usa una cartella di lavoro dimostrativa (config.json, casi, temporanei) separata da quella del programma:
il config.json e i casi veri non vengono toccati. Ogni immagine ha accanto un .json con i riquadri dei
controlli da indicare (numerati): annotate.py ci disegna sopra frecce, numeri e cornici.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wincap  # noqa: E402

PROJECT = os.path.dirname(os.path.dirname(HERE))  # dev/manual -> cartella del progetto
REAL_TOOLS = os.path.join(PROJECT, "tools")
LOGO = os.path.join(PROJECT, "branding", "logo.png")

ap = argparse.ArgumentParser()
ap.add_argument("--lang", required=True)
ap.add_argument("--home", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--video", default="")
ap.add_argument("--url", default="https://www.bbc.com/")
args = ap.parse_args()
LANG = args.lang
HOME = args.home
OUT = args.out
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "_run.log"), "w", encoding="utf-8")


def log(*a):
    line = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a)
    print(line, flush=True)
    LOG.write(line + "\n")
    LOG.flush()


# ------------------------------------------------------------------ cartella dimostrativa
VX0, VY0, VX1, VY1 = wincap.virtual_screen()
DX = VX1 + 300                       # tutto a destra dello schermo (o degli schermi) di chi usa il PC
log("schermo virtuale", (VX0, VY0, VX1, VY1), "DX", DX)

os.makedirs(HOME, exist_ok=True)
for sub in ("branding", "work"):
    os.makedirs(os.path.join(HOME, sub), exist_ok=True)
cases_dir = os.path.join(HOME, "cases")
if os.path.isdir(cases_dir):        # casi del giro precedente: spostati, non cancellati
    keep = os.path.join(HOME, "_giri", time.strftime("%Y%m%d-%H%M%S"))
    os.makedirs(os.path.dirname(keep), exist_ok=True)
    os.rename(cases_dir, keep)
tools_link = os.path.join(HOME, "tools")
if not os.path.exists(tools_link):
    subprocess.run(["cmd", "/c", "mklink", "/J", tools_link, REAL_TOOLS], check=True, capture_output=True)
shutil.copyfile(LOGO, os.path.join(HOME, "branding", "logo.png"))

DEMO = {
    "it": dict(number="DEMO-001/2026", title="Demo: acquisizione del sito www.bbc.com per il manuale",
               authority="Esempio dimostrativo (nessun procedimento)", assignment="incarico di prova del 13.12.2026",
               party="nessuna (dati dimostrativi)", notes="caso di esempio per il manuale di WebSnex",
               operator="Operatore Demo", role="consulente tecnico", oid="DEMO-0001", agency="OSInt Info",
               contact="demo@example.com", place="Verona (demo)", attendees="nessuno"),
    "en": dict(number="DEMO-001/2026", title="Demo: capture of www.bbc.com for the manual",
               authority="Demonstration example (no proceedings)", assignment="test assignment of 13.12.2026",
               party="none (demo data)", notes="example case for the WebSnex manual",
               operator="Demo Operator", role="technical consultant", oid="DEMO-0001", agency="OSInt Info",
               contact="demo@example.com", place="Verona (demo)", attendees="none"),
    "de": dict(number="DEMO-001/2026", title="Demo: Sicherung der Website www.bbc.com für das Handbuch",
               authority="Vorführbeispiel (kein Verfahren)", assignment="Testauftrag vom 13.12.2026",
               party="keine (Demodaten)", notes="Beispielfall für das WebSnex-Handbuch",
               operator="Demo-Bediener", role="Sachverständiger", oid="DEMO-0001", agency="OSInt Info",
               contact="demo@example.com", place="Verona (Demo)", attendees="niemand"),
    "fr": dict(number="DEMO-001/2026", title="Démo : acquisition du site www.bbc.com pour le manuel",
               authority="Exemple de démonstration (aucune procédure)", assignment="mission d'essai du 13.12.2026",
               party="aucune (données de démo)", notes="cas d'exemple pour le manuel de WebSnex",
               operator="Opérateur Démo", role="expert technique", oid="DEMO-0001", agency="OSInt Info",
               contact="demo@example.com", place="Vérone (démo)", attendees="personne"),
    "es": dict(number="DEMO-001/2026", title="Demo: adquisición del sitio www.bbc.com para el manual",
               authority="Ejemplo de demostración (sin procedimiento)", assignment="encargo de prueba del 13.12.2026",
               party="ninguna (datos de demostración)", notes="caso de ejemplo para el manual de WebSnex",
               operator="Operador Demo", role="perito técnico", oid="DEMO-0001", agency="OSInt Info",
               contact="demo@example.com", place="Verona (demo)", attendees="nadie"),
    "nl": dict(number="DEMO-001/2026", title="Demo: vastlegging van de website www.bbc.com voor de handleiding",
               authority="Demonstratievoorbeeld (geen procedure)", assignment="testopdracht van 13.12.2026",
               party="geen (demogegevens)", notes="voorbeeldzaak voor de handleiding van WebSnex",
               operator="Demo-operator", role="technisch deskundige", oid="DEMO-0001", agency="OSInt Info",
               contact="demo@example.com", place="Verona (demo)", attendees="niemand"),
    "pl": dict(number="DEMO-001/2026", title="Demo: zabezpieczenie strony www.bbc.com do instrukcji",
               authority="Przykład demonstracyjny (bez postępowania)", assignment="zlecenie testowe z 13.12.2026",
               party="brak (dane demonstracyjne)", notes="przykładowa sprawa do instrukcji WebSnex",
               operator="Operator Demo", role="biegły techniczny", oid="DEMO-0001", agency="OSInt Info",
               contact="demo@example.com", place="Werona (demo)", attendees="nikt"),
    "el": dict(number="DEMO-001/2026", title="Demo: αποτύπωση του ιστότοπου www.bbc.com για το εγχειρίδιο",
               authority="Παράδειγμα επίδειξης (καμία διαδικασία)", assignment="δοκιμαστική ανάθεση 13.12.2026",
               party="καμία (δεδομένα επίδειξης)", notes="παράδειγμα υπόθεσης για το εγχειρίδιο του WebSnex",
               operator="Χειριστής Demo", role="τεχνικός σύμβουλος", oid="DEMO-0001", agency="OSInt Info",
               contact="demo@example.com", place="Βερόνα (demo)", attendees="κανείς"),
    "sq": dict(number="DEMO-001/2026", title="Demo: marrja e faqes www.bbc.com për manualin",
               authority="Shembull demonstrues (pa procedim)", assignment="detyrë prove e 13.12.2026",
               party="asnjë (të dhëna demo)", notes="rast shembull për manualin e WebSnex",
               operator="Operator Demo", role="konsulent teknik", oid="DEMO-0001", agency="OSInt Info",
               contact="demo@example.com", place="Verona (demo)", attendees="askush"),
}[LANG]

# configurazione di partenza: quella di Andrea, senza dati del caso, senza certificato, HAR e video spenti
with open(os.path.join(PROJECT, "config.json"), encoding="utf-8") as fh:
    cfg = json.load(fh)
for k in ("case_number", "case_title", "authority", "assignment", "party", "operator_name", "operator_role",
          "operator_id", "operator_contact", "agency", "place", "attendees", "case_notes", "start_url", "output_dir"):
    cfg[k] = ""
cfg.update(language=LANG, org_logo="", org_line1="", org_line2="", org_line3="", sign_enabled=True, sign_cert="",
           har_export=True, video=True, pcap=False, open_folder_at_end=False)
with open(os.path.join(HOME, "config.json"), "w", encoding="utf-8") as fh:
    json.dump(cfg, fh, indent=1, ensure_ascii=False)

# ------------------------------------------------------------------ WebSnex con i percorsi dimostrativi
sys.path.insert(0, PROJECT)
import websnex.paths as P  # noqa: E402

P.HOME_DIR = HOME
P.CONFIG_FILE = os.path.join(HOME, "config.json")
P.DEFAULT_CASES_DIR = cases_dir
P.TOOLS_DIR = tools_link
P.WORK_DIR = os.path.join(HOME, "work")
P.BRANDING_DIR = os.path.join(HOME, "branding")

import tkinter as tk  # noqa: E402
import customtkinter as ctk  # noqa: E402

from websnex import firefox, screenrec, terms  # noqa: E402
from websnex.i18n import LANGUAGES, tr  # noqa: E402

cfg["terms_accepted"] = terms.TERMS_VERSION
with open(P.CONFIG_FILE, "w", encoding="utf-8") as fh:
    json.dump(cfg, fh, indent=1, ensure_ascii=False)

# niente finestre sullo schermo di chi usa il PC: ogni posizione finisce oltre il bordo destro
import re  # noqa: E402

_wm_geometry = tk.Wm.wm_geometry
RE_GEO = re.compile(r"^(?:(\d+)x(\d+))?(?:([+-])(-?\d+)([+-])(-?\d+))?$")


def _geometry(self, newGeometry=None):
    if newGeometry is None:
        return _wm_geometry(self)
    m = RE_GEO.match(str(newGeometry))
    if m:
        w, h, sx, x, sy, y = m.groups()
        size = f"{w}x{h}" if w else ""
        if x is not None:
            x, y = int(x), int(y)
            if sx == "-":
                x = -x
            if x < DX - 50:
                x += DX
            newGeometry = f"{size}+{x}+{max(int(y), 0)}"
        elif isinstance(self, tk.Tk) and not getattr(self, "_placed", False):
            self._placed = True
            newGeometry = f"{size}+{DX + 300}+30"
    return _wm_geometry(self, newGeometry)


tk.Wm.wm_geometry = _geometry
tk.Wm.geometry = _geometry
_ctk_top_init = ctk.CTkToplevel.__init__


def _top_init(self, *a, **kw):
    _ctk_top_init(self, *a, **kw)
    _wm_geometry(self, f"+{DX + 400}+120")


ctk.CTkToplevel.__init__ = _top_init
tk.Misc.focus_force = lambda self: None          # nessun furto del fuoco della tastiera
os.startfile = lambda *a, **k: log("startfile ignorato", a)   # niente Esplora risorse o PDF aperti sul desktop
import webbrowser  # noqa: E402

webbrowser.open = lambda *a, **k: log("webbrowser ignorato", a)

# Firefox forense: preferenza per disegnare anche fuori schermo, finestra spostata appena compare
_write_profile = firefox.write_profile


def _wp(profile_dir, s, *a, **kw):
    prefs = _write_profile(profile_dir, s, *a, **kw)
    with open(os.path.join(profile_dir, "user.js"), "a", encoding="utf-8") as fh:
        fh.write('user_pref("widget.windows.window_occlusion_tracking.enabled", false);\n')
    return prefs


firefox.write_profile = _wp
W32 = screenrec._Win32()
FF = {"pids": set(), "hwnd": 0, "root": 0}
FF_X, FF_Y = DX, 0
_launch = firefox.launch


def _guard():
    while True:
        root = FF["root"]
        if root:
            try:
                pids = W32.process_tree(root)
            except Exception:  # noqa: BLE001
                pids = set()
            for pid in pids:
                for h in wincap.windows_of_pid(pid):
                    l, t, r, b = wincap.rect(h)
                    if wincap.user32.IsIconic(h) or l < DX - 50:
                        wincap.park(h, FF_X, FF_Y)
                    if wincap.class_name(h) == "MozillaWindowClass" and r - l > 600:
                        FF["hwnd"] = h
        # le finestre di WebSnex: nascono fuori schermo; appena rese invisibili (alfa 1/255, clic passanti, mai
        # attive) tornano nella loro posizione sullo schermo, dove Windows le ridisegna (fuori schermo no)
        for h in wincap.windows_of_pid(os.getpid(), owned=True):
            l, t, r, b = wincap.rect(h)
            if r - l < 20 or wincap.user32.IsIconic(h):
                continue
            ghost = wincap.is_ghost(h)
            if not ghost:
                if l < DX - 50:
                    wincap.move(h, l + DX, max(t, 0))
                wincap.make_ghost(h)
            elif l >= DX - 50:
                wincap.move(h, l - DX, t)
        time.sleep(0.01)


threading.Thread(target=_guard, daemon=True).start()


def _launch_hidden(info, profile_dir, port, s, headless=False, tls_keys=""):
    p = _launch(info, profile_dir, port, s, headless=headless, tls_keys=tls_keys)
    if not headless:
        FF["root"], FF["hwnd"] = p.pid, 0
    return p


firefox.launch = _launch_hidden
import websnex.acquisition as acqmod  # noqa: E402

acqmod.firefox.launch = _launch_hidden

# l'IP pubblico vero dell'operatore non deve finire nelle immagini del manuale: al suo posto un indirizzo
# riservato alla documentazione (RFC 5737), segnato come demo
DEMO_IP = "203.0.113.25 (demo)"
_record = acqmod.Acquisition.record


def _record_demo(self, event, text, **details):
    if event == "ip_pubblico" and "response" in details:
        details["response"] = DEMO_IP
        text = tr("IP pubblico di uscita: {t}", t=DEMO_IP)
    return _record(self, event, text, **details)


acqmod.Acquisition.record = _record_demo

from websnex.gui import app as appmod  # noqa: E402
from websnex.gui import welcome  # noqa: E402

appmod.DEFAULT_SIZE = "1320x1000"

# ------------------------------------------------------------------ cattura
SHOTS: list[dict] = []
REC = {"writer": None, "next": 0.0, "interval": 0.125, "caption": "", "cursor": None, "click": 0, "frames": 0}
VIDEO_W, VIDEO_H = 1920, 1080


def hwnd_of(win) -> int:
    return wincap.top_hwnd(win)


def box_of(widget, origin) -> list[int] | None:
    try:
        if not widget.winfo_ismapped():
            return None
        x, y = widget.winfo_rootx() - origin[0], widget.winfo_rooty() - origin[1]
        return [x, y, x + widget.winfo_width(), y + widget.winfo_height()]
    except tk.TclError:
        return None


def white_ratio(img) -> float:
    """Quota di pixel bianco puro (campionata)."""
    small = img.convert("RGB").resize((160, 120))
    px = small.load()
    n = sum(1 for x in range(160) for y in range(120) if px[x, y] == (255, 255, 255))
    return n / (160 * 120)


def shot(name: str, win, marks=(), hwnd: int = 0) -> None:
    """Immagine della finestra; marks = controlli da indicare, nell'ordine dei numeri."""
    pump(1.5 if REC["writer"] else 1.0)
    h = hwnd or hwnd_of(win)
    img, origin, ok = wincap.grab(h)
    # le finestre Tk a volte non hanno ancora ridisegnato gli sfondi (restano bianchi): l'interfaccia è scura,
    # quindi molto bianco puro vuol dire finestra non ancora dipinta -> si ridisegna e si riprova
    tries = 0
    while not name.startswith(("18", "19", "20")) and white_ratio(img) > 0.06 and tries < 8:
        tries += 1
        wincap.user32.RedrawWindow(h, None, None, 0x0001 | 0x0004 | 0x0080 | 0x0100)
        pump(0.8)
        img, origin, ok = wincap.grab(h)
    if tries:
        log("  ridisegno", name, tries, "volte, bianco", round(white_ratio(img), 3))
    path = os.path.join(OUT, name + ".png")
    img.save(path)
    boxes = []
    for i, m in enumerate(marks, 1):
        if m is None:
            continue
        b = box_of(m, origin) if not isinstance(m, (list, tuple)) else list(m)
        if b:
            boxes.append({"n": i, "box": b})
        else:
            log("  segno", i, "non visibile in", name)
    with open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8") as fh:
        json.dump({"size": img.size, "marks": boxes}, fh)
    SHOTS.append({"name": name, "marks": len(boxes)})
    log("shot", name, img.size, "segni", len(boxes))


def video_frame(force: bool = False) -> None:
    if not REC["writer"]:
        return
    now = time.time()
    if not force and now < REC["next"]:
        return
    REC["next"] = now + REC["interval"]
    from PIL import Image, ImageDraw, ImageFont
    canvas = Image.new("RGB", (VIDEO_W, VIDEO_H), (24, 28, 34))
    order = [hwnd_of(app)]
    if FF["hwnd"] and wincap.user32.IsWindow(FF["hwnd"]):
        order.append(FF["hwnd"])
    tops = [w for w in app.winfo_children() if isinstance(w, tk.Toplevel)]
    for w in tops:
        try:
            if w.winfo_viewable():
                order.append(hwnd_of(w))
        except tk.TclError:
            pass
    for h in order:
        if not wincap.user32.IsWindowVisible(h) or wincap.user32.IsIconic(h):
            continue
        try:
            img, (x, y), _ok = wincap.grab(h)
            canvas.paste(img, (x - DX if x >= DX - 50 else x, y))
        except Exception:  # noqa: BLE001
            pass
    d = ImageDraw.Draw(canvas)
    if REC["cursor"]:
        cx, cy = REC["cursor"]
        if REC["click"] > 0:
            r = 26 - REC["click"] * 4
            d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 214, 10), width=4)
            REC["click"] -= 1
        pts = [(cx, cy), (cx, cy + 26), (cx + 7, cy + 20), (cx + 12, cy + 31), (cx + 17, cy + 29),
               (cx + 12, cy + 18), (cx + 21, cy + 18)]
        d.polygon(pts, fill=(255, 255, 255), outline=(0, 0, 0))
    if REC["caption"]:
        font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 30)
        tw = d.textlength(REC["caption"], font=font)
        x0 = (VIDEO_W - tw) / 2
        d.rounded_rectangle((x0 - 24, VIDEO_H - 92, x0 + tw + 24, VIDEO_H - 36), 10, fill=(10, 13, 18))
        d.text((x0, VIDEO_H - 86), REC["caption"], font=font, fill=(255, 255, 255))
    import io
    buf = io.BytesIO()
    canvas.resize((1600, 900), Image.LANCZOS).save(buf, "JPEG", quality=68)
    REC["writer"].write(buf.getvalue())
    REC["frames"] += 1


def pump(seconds: float, fast: bool = False) -> None:
    """Fa girare l'interfaccia per un po' (e registra i fotogrammi del video)."""
    end = time.time() + seconds
    REC["interval"] = 0.6 if fast else 0.125
    while True:
        app.update()
        video_frame()
        if time.time() >= end:
            break
        time.sleep(0.01)
    REC["interval"] = 0.125


def wait(cond, timeout: float, what: str, fast: bool = True) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        pump(0.25, fast=fast)
        try:
            if cond():
                return True
        except Exception:  # noqa: BLE001
            pass
    log("  ATTESA SCADUTA:", what)
    return False


def caption(text: str) -> None:
    REC["caption"] = text


def center_of(widget):
    x = widget.winfo_rootx()
    x = (x - DX if x >= DX - 50 else x) + widget.winfo_width() // 2
    y = widget.winfo_rooty() + widget.winfo_height() // 2
    return x, y


def point(widget, steps: int = 6) -> None:
    """Porta il cursore (disegnato nel video) sul controllo."""
    if not REC["writer"] or widget is None:
        return
    try:
        tx, ty = center_of(widget)
    except (tk.TclError, AttributeError):
        return
    sx, sy = REC["cursor"] or (VIDEO_W // 2, VIDEO_H // 2)
    for i in range(1, steps + 1):
        k = i / steps
        k = k * k * (3 - 2 * k)
        REC["cursor"] = (int(sx + (tx - sx) * k), int(sy + (ty - sy) * k))
        app.update()
        video_frame(force=True)
        time.sleep(0.04)


def click(widget, action=None) -> None:
    point(widget)
    REC["click"] = 4
    pump(0.25)
    if action is not None:
        action()
    elif widget is None:
        log("  clic su un controllo mancante")
    elif isinstance(widget, ctk.CTkButton):
        widget.invoke()
    elif isinstance(widget, ctk.CTkSwitch):
        widget.toggle()
    pump(0.6)


def type_into(entry, text: str) -> None:
    point(entry, steps=5)
    entry.delete(0, "end")
    if REC["writer"]:
        for i in range(0, len(text), 2):
            entry.insert("end", text[i:i + 2])
            pump(0.05)
            video_frame(force=True)
    else:
        entry.insert(0, text)
    try:
        app._refresh_summary()
    except Exception:  # noqa: BLE001
        pass
    pump(0.2)


# ------------------------------------------------------------------ ricerca dei controlli
def walk(w):
    yield w
    for c in w.winfo_children():
        yield from walk(c)


def find_button(root, text_it: str, raw: bool = False):
    want = text_it if raw else tr(text_it)
    for w in walk(root):
        if isinstance(w, ctk.CTkButton) and w.cget("text") == want:
            return w
    log("  pulsante non trovato:", want)
    return None


def find_switch(key: str):
    var = app.vars[key]
    for w in walk(app):
        if isinstance(w, ctk.CTkSwitch) and getattr(w, "_variable", None) is var:
            return w
    log("  interruttore non trovato:", key)
    return None


def find_card(title_it: str, root=None):
    want = tr(title_it).upper()
    for w in walk(root or app):
        if w.__class__.__name__ in ("Card", "StatCard") and w.title_label.cget("text") == want:
            return w
    log("  riquadro non trovato:", want)
    return None


def find_segmented(root, contains: str):
    for w in walk(root):
        if isinstance(w, ctk.CTkSegmentedButton) and contains in w.cget("values"):
            return w
    return None


def tab(key: str):
    return app.tabbar._tabs[key]["box"]


def tops():
    return [w for w in app.winfo_children() if isinstance(w, tk.Toplevel)]


def newest_top(before):
    new = [w for w in tops() if w not in before]
    return new[-1] if new else None


def scroll_page(key: str, frac: float) -> None:
    page = app.pages[key]
    canvas = getattr(page, "_parent_canvas", None)
    if canvas is not None:
        canvas.yview_moveto(frac)
    pump(0.3)


# ------------------------------------------------------------------ il giro
VCAP = {}


def run() -> None:
    global app
    d = DEMO
    # 0) finestra iniziale: lingua e disclaimer (come alla prima apertura)
    app = appmod.App()
    pump(1.5)
    if args.video:
        REC["writer"] = screenrec.AviWriter(args.video, 1600, 900, 8)
        REC["cursor"] = (960, 540)
    before = tops()
    s0 = appmod.Settings.load(P.CONFIG_FILE)
    s0.language = ""
    wl = welcome.WelcomeWindow(app, s0, True, on_accept=lambda: None, on_reject=lambda: None)
    pump(1.2)
    caption("1 · First start: choose the language")
    pump(1.5)
    shot("01_lingua", wl)
    lang_btn = find_button(wl, LANGUAGES[LANG], raw=True)
    click(lang_btn)
    pump(1.0)
    caption("2 · Read and accept the disclaimer")
    pump(1.5)
    ok_text = terms.labels(LANG)[1]
    shot("02_disclaimer", wl, [find_button(wl, ok_text, raw=True), find_button(wl, terms.labels(LANG)[2], raw=True)])
    acc = find_button(wl, ok_text, raw=True)
    if acc is not None:
        point(acc)
        REC["click"] = 4
        pump(0.4)
    try:
        wl.destroy()
    except tk.TclError:
        pass
    pump(1.0)

    # 1) finestra principale, pagina Casi
    caption("3 · The main window: cases, current case, configuration")
    app._show_tab("cases")
    pump(1.5)
    shot("03_principale", app, [app.nav["cases"], app.nav["case"], app.nav["config"],
                                find_button(app, "Salva configurazione"), find_button(app, "Apri cartella dei casi"),
                                find_button(app, "📖  Manuale"), find_button(app, "◷  Confronta l'ora con NTP"),
                                find_button(app, "Aggiorna lo stato dei componenti"),
                                app.status_rows["GECKO"][0].master, app.case_chip.master, app.state_label,
                                app.status_label])

    # 2) Configurazione · Generale: logo e intestazione
    caption("4 · Configuration · General: logo and report header")
    click(app.nav["config"])
    app._show_tab("general")
    pump(0.6)
    click(find_button(app, "Sfoglia…"), action=lambda: None)
    app.vars["org_logo"].set(os.path.join(P.BRANDING_DIR, "logo.png"))
    app._logo_preview()
    pump(0.6)
    type_into(app.entries["org_line1"], "OSInt Info")
    app._save(quiet=True)
    pump(0.8)
    shot("04_generale", app, [tab("general"), app.entries["org_logo"], find_button(app, "Sfoglia…"),
                              app.logo_preview, app.entries["org_line1"], app.entries["org_line2"],
                              app.entries["org_line3"], find_button(app, "Rimuovi il logo"), app.lang_menu,
                              find_button(app, "Disclaimer")])

    # 3) Destinazione
    caption("5 · Destination: where the evidence goes")
    click(tab("output"), action=lambda: app._show_tab("output"))
    shot("05_destinazione", app, [tab("output"), app.entries["output_dir"],
                                  find_button(app.pages["output"], "Sfoglia…")])

    # 4) Percorso di rete
    caption("6 · Network path: exit, DNS, network snapshot, raw traffic")
    click(tab("net"), action=lambda: app._show_tab("net"))
    seg_proxy = find_segmented(app.pages["net"], tr("nessuno"))
    seg_dns = find_segmented(app.pages["net"], "Google")
    shot("06_rete", app, [tab("net"), seg_proxy, app.entries["proxy_host"], app.entries["proxy_port"],
                          find_switch("proxy_remote_dns"), app.entries["vpn_note"], seg_dns,
                          app.entries["dns_custom"], find_switch("record_public_ip"), app.entries["ip_check_url"],
                          find_switch("pre_dns"), find_switch("pre_whois"), find_switch("pre_trace"),
                          find_switch("pcap"), find_switch("tls_keys")])
    scroll_page("net", 1.0)
    shot("06b_rete_basso", app, [find_switch("pcap"), find_switch("tls_keys"), app.pcap_label])
    scroll_page("net", 0.0)

    # 5) Prove: HAR e video spenti
    caption("7 · Evidence: HAR and video switched off for this test")
    click(tab("evidence"), action=lambda: app._show_tab("evidence"))
    click(find_switch("har_export"))
    click(find_switch("video"))
    shot("07_prove", app, [tab("evidence"), find_switch("shot_visible"), find_switch("shot_full_page"),
                           find_switch("save_html"), find_switch("shot_on_load"), find_switch("html_on_load"),
                           find_switch("hash_downloads"), find_switch("network_log"), find_switch("har_export"),
                           find_switch("video"), app.entries["video_fps"]])

    # 6) Sigilli
    caption("8 · Seals: hashes, audit log and manifest")
    click(tab("seal"), action=lambda: app._show_tab("seal"))
    sha = next((w for w in walk(app.pages["seal"]) if isinstance(w, ctk.CTkSwitch)
                and w.cget("text") == tr("SHA-256  · sempre attivo")), None)
    shot("08_sigilli", app, [tab("seal"), sha, find_switch("hash_sha1"), find_switch("hash_md5"),
                             find_switch("hash_chain"), find_switch("write_manifest")])

    # 7) Tempo e firma: firma spenta, prova della TSA
    caption("9 · Time and signature: NTP, RFC 3161 timestamp, no certificate")
    click(tab("time"), action=lambda: app._show_tab("time"))
    click(find_switch("sign_enabled"))
    btn_tsa = find_button(app.pages["time"], "Prova la TSA")
    click(btn_tsa)
    wait(lambda: app.pki_label.cget("text").count("\n") >= 1 or "✘" in app.pki_label.cget("text")
         or "✔" in app.pki_label.cget("text"), 60, "prova TSA")
    pump(2.0)
    shot("09_tempo_firma", app, [tab("time"), find_switch("ntp_check"), app.entries["ntp_server"], app.ntp_label,
                                 find_switch("tsa_enabled"), app.entries["tsa_url"], app.entries["tsa_fallback"],
                                 find_switch("sign_enabled"), app.entries["sign_cert"], btn_tsa,
                                 find_button(app.pages["time"], "Prova il certificato…"), app.pki_label])

    # 8) Browser
    caption("10 · Browser: Gecko engine and isolated profile")
    click(tab("browser"), action=lambda: app._show_tab("browser"))
    shot("10_browser", app, [tab("browser"), app.entries["firefox_path"], app.ff_label,
                             find_segmented(app.pages["browser"], tr("usa e getta")), find_switch("disable_cache"),
                             app.entries["accept_language"], app.entries["window_width"],
                             app.entries["window_height"]])

    # 9) Componenti
    caption("11 · Components: portable Firefox ESR, pktmon, Wireshark, Tor")
    click(tab("tools"), action=lambda: app._show_tab("tools"))
    shot("11_componenti", app, [tab("tools"), app.tool_label, app.btn_tool,
                                find_button(app.pages["tools"], "Apri cartella tools"), app.pk_label,
                                app.ws_label, app.tor_label])
    scroll_page("tools", 1.0)
    shot("11b_componenti_basso", app, [app.tor_label, app.btn_tor, find_card("Tutto in una cartella")])
    scroll_page("tools", 0.0)

    # 10) Salva configurazione
    caption("12 · Save the configuration")
    click(find_button(app, "Salva configurazione"))
    shot("12_salvata", app, [find_button(app, "Salva configurazione"), app.status_label])

    # 11) Nuovo caso
    caption("13 · Cases · New case")
    click(app.nav["cases"])
    pump(0.5)
    cm = app.case_manager
    shot("13_casi_vuoto", app, [cm.btn_new, cm.filter and find_segmented(cm, tr("Tutti")), cm.where])
    click(cm.btn_new)
    pump(0.8)
    caption("14 · Current case: fill in the case and operator data")
    for key, val in (("case_number", d["number"]), ("case_title", d["title"]), ("authority", d["authority"]),
                     ("assignment", d["assignment"]), ("party", d["party"]), ("case_notes", d["notes"]),
                     ("operator_name", d["operator"]), ("operator_role", d["role"]), ("operator_id", d["oid"]),
                     ("agency", d["agency"]), ("operator_contact", d["contact"])):
        type_into(app.entries[key], val)
    pump(0.6)
    e = app.entries
    shot("14_caso_compilato", app, [e["case_number"], e["case_title"], e["authority"], e["assignment"], e["party"],
                                    e["case_notes"], e["operator_name"], e["operator_role"], e["operator_id"],
                                    e["agency"], e["operator_contact"], app.btn_create_case, app.btn_start,
                                    app.btn_report])
    click(app.btn_create_case)
    pump(1.2)
    shot("15_caso_creato", app, [app.btn_start, app.case_chip.master, app.status_label])

    # 12) Nuova sessione
    caption("15 · Start a new session: place, attendees, address")
    before = tops()
    click(app.btn_start)
    pump(1.0)
    dlg = newest_top(before)
    ents = [w for w in walk(dlg) if isinstance(w, ctk.CTkEntry)]
    type_into(ents[0], d["place"])
    type_into(ents[1], d["attendees"])
    type_into(ents[2], args.url)
    pump(0.5)
    open_btn = find_button(dlg, "▶  Apri il browser")
    shot("16_nuova_sessione", dlg, [ents[0], ents[1], ents[2], open_btn, find_button(dlg, "Annulla")])
    click(open_btn)
    caption("16 · The forensic browser opens with an isolated profile")
    wait(lambda: app.acq and app.acq.running, 240, "avvio sessione")
    sess = app.session
    try:
        sess.geometry("470x1030")
    except tk.TclError:
        pass
    pump(1.0)
    wait(lambda: FF["hwnd"], 30, "finestra Firefox")
    pump(10, fast=True)                      # caricamento della pagina
    shot("17_sessione_avviata", sess, [sess.state_label, sess.c_evidence, sess.c_requests, sess.c_time, sess.url,
                                       sess.btn_go, find_button(sess, "▣  Istantanea visibile"),
                                       find_button(sess, "▤  Istantanea pagina intera"),
                                       find_button(sess, "‹›  Sorgente della pagina"),
                                       find_button(sess, "✎  Annotazione"), sess.note_entry, sess.btn_video,
                                       sess.btn_stop, sess.btn_folder, sess.console])
    if FF["hwnd"]:
        shot("18_browser_bbc", app, hwnd=FF["hwnd"])
    # banner dei cookie: si rifiuta (scelta più riservata), come farebbe l'operatore nel browser
    try:
        ctx = app.acq.active_context()
        tree = app.acq.bidi.call("browsingContext.getTree", {"root": ctx})
        todo, ctxs = list(tree.get("contexts", [])), []
        while todo:
            c = todo.pop()
            ctxs.append(c["context"])
            todo += c.get("children") or []
        js = ("(()=>{const b=[...document.querySelectorAll('button')].find(x=>/^(I do not agree|Reject all)$/i"
              ".test((x.innerText||'').trim()));if(b){b.click();return b.innerText}return ''})()")
        for c in ctxs:
            try:
                r = app.acq._eval(c, js)
                if r:
                    log("  banner:", r)
            except Exception as ex:  # noqa: BLE001
                log("  contesto", c[:8], ex)
    except Exception as ex:  # noqa: BLE001
        log("  banner non chiuso:", ex)
    pump(4, fast=True)
    if FF["hwnd"]:
        shot("18b_browser_bbc_pronto", app, hwnd=FF["hwnd"])

    # 13) Istantanea della pagina intera
    caption("17 · Full-page screenshot: the page scrolls by itself")
    ev0 = app.acq.evidence
    full = find_button(sess, "▤  Istantanea pagina intera")
    click(full)
    pump(1.5)
    shot("19_pagina_intera_in_corso", sess, [full, sess.full_notice])
    wait(lambda: not app.acq.capturing and app.acq.evidence > ev0, 300, "pagina intera")
    pump(2.0)
    shot("20_pagina_intera_fatta", sess, [sess.c_evidence, sess.console])

    # 14) Chiudi e sigilla la sessione
    caption("18 · Close and seal the session")
    click(sess.btn_stop)
    wait(lambda: sess._done, 400, "sigillo sessione")
    pump(2.0)
    shot("21_sessione_sigillata", sess, [sess.state_label, sess.btn_report, sess.btn_folder, sess.console])
    pump(1.0)
    try:
        sess._on_close()
    except Exception:  # noqa: BLE001
        pass
    pump(1.0)

    # 15) Casi: dettagli, controllo dei registri, consultazione
    caption("19 · Cases: details, log check, read-only view")
    click(app.nav["cases"])
    cm.refresh()
    pump(0.5)
    if cm.shown:
        cm.table.tree.selection_set("0")
    pump(0.8)
    shot("22_casi_aperto", app, [cm.table, cm.details, cm.btn_new, cm.btn_continue, cm.btn_view, cm.btn_folder,
                                 cm.btn_logs, cm.btn_verify, cm.btn_tsa, cm.btn_archive, cm.btn_export,
                                 cm.btn_delete, cm.btn_seal])
    click(cm.btn_logs)
    wait(lambda: not cm.busy, 120, "controllo registri")
    pump(1.0)
    shot("23_registri_controllati", app, [cm.btn_logs, cm.verdict])
    before = tops()
    click(cm.btn_view)
    pump(2.0)
    viewer = newest_top(before)
    if viewer is not None:
        idx = next((i for i, it in enumerate(viewer.items) if str(it.get("path", "")).lower().endswith(".png")), None)
        if idx is not None:
            viewer.mid.tree.selection_set(str(idx))
            viewer.mid.tree.see(str(idx))
        pump(2.0)
        shot("24_consultazione", viewer, [viewer.left, viewer.mid, viewer.meta, viewer.btn_copy, viewer.btn_chain])
        viewer.destroy()
        pump(0.5)

    # 16) Chiudi e sigilla il caso
    caption("20 · Close and seal the case: final PDF reports and seal.json")
    before = tops()
    click(cm.btn_seal)
    pump(1.0)
    dlg = newest_top(before)
    seal_btn = find_button(dlg, "Sigilla il caso") if dlg else None
    if dlg:
        shot("25_conferma_sigillo", dlg, [seal_btn, find_button(dlg, "Annulla")])
    if seal_btn:
        click(seal_btn)
    pump(1.0)
    wait(lambda: not cm.busy, 600, "sigillo caso")
    pump(1.5)
    shot("26_caso_sigillato", app, [cm.table, cm.details, cm.btn_verify, cm.btn_archive, cm.status])
    before = tops()
    click(cm.btn_verify)
    wait(lambda: not cm.busy and newest_top(before) is not None, 300, "verifica sigillo")
    pump(1.0)
    info = newest_top(before)
    if info:
        shot("27_verifica_sigillo", info)
        info.destroy()
        pump(0.4)

    # 17) Archivia
    caption("21 · Archive the case: zip + SHA-256")
    before = tops()
    click(cm.btn_archive)
    pump(1.0)
    dlg = newest_top(before)
    arch_btn = find_button(dlg, "Archivia") if dlg else None
    if dlg:
        shot("28_conferma_archivio", dlg, [arch_btn, find_button(dlg, "Annulla")])
    if arch_btn:
        click(arch_btn)
    pump(1.0)
    wait(lambda: not cm.busy, 600, "archiviazione")
    pump(1.5)
    shot("29_archiviato", app, [cm.status])
    seg = find_segmented(cm, tr("Archivio"))
    click(seg, action=lambda: (cm.filter.set(tr("Archivio")), cm._fill()))
    pump(0.6)
    if cm.archived:
        cm.table.tree.selection_set("0")
    pump(0.8)
    shot("30_archivio", app, [seg, cm.table, cm.details, cm.btn_view, cm.btn_verify, cm.btn_export])
    caption("WebSnex · capture completed, sealed and archived")
    pump(3.0)


try:
    run()
except Exception:  # noqa: BLE001
    log("ERRORE\n" + traceback.format_exc())
finally:
    if REC["writer"]:
        REC["writer"].close()
        log("video", args.video, REC["frames"], "fotogrammi")
    with open(os.path.join(OUT, "_shots.json"), "w", encoding="utf-8") as fh:
        json.dump(SHOTS, fh, indent=1)
    try:
        if app.acq and app.acq.running:
            app.acq.stop("fine del giro dimostrativo")
        app.destroy()
    except Exception:  # noqa: BLE001
        pass
    log("fine")
    os._exit(0)
