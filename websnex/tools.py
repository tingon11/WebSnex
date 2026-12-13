# WebSnex — componenti di terze parti.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Componenti di terze parti, scaricati dal pannello nella cartella tools/ del programma.

Niente viene installato nel sistema: ogni componente sta in tools/<nome>/ con la sua
scheda (websnex-tool.json: versione, origine, impronta del file scaricato, data), cosi'
la cartella di WebSnex si copia su un altro PC o su una chiavetta e funziona.

Firefox ESR: l'installer ufficiale di Mozilla viene scaricato da archive.mozilla.org,
confrontato con l'impronta SHA-512 pubblicata da Mozilla e solo estratto
(opzione /ExtractDir dell'installer: nessuna installazione, nessuna chiave di registro).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Callable

from . import __version__
from .paths import TOOLS_DIR, WORK_DIR
from .i18n import tr

UA = {"User-Agent": f"WebSnex/{__version__}"}
VERSIONS_URL = "https://product-details.mozilla.org/1.0/firefox_versions.json"
RELEASES = "https://archive.mozilla.org/pub/firefox/releases"
FIREFOX_DIR = os.path.join(TOOLS_DIR, "firefox")
FIREFOX_EXE = os.path.join(FIREFOX_DIR, "firefox.exe" if sys.platform == "win32" else "firefox")
CARD = "websnex-tool.json"

# Firefox portable resta alla versione scaricata: niente aggiornamenti ne' telemetria, per ogni profilo
POLICIES = {"policies": {
    "DisableAppUpdate": True,
    "DisableTelemetry": True,
    "DisableFirefoxStudies": True,
    "DisableDefaultBrowserAgent": True,
    "DontCheckDefaultBrowser": True,
    "DisablePocket": True,
    "DisableFirefoxAccounts": True,
    "OverrideFirstRunPage": "",
    "OverridePostUpdatePage": "",
    "NoDefaultBookmarks": True,
}}


def _get(url: str, timeout: float = 30.0) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def installed_firefox() -> dict | None:
    """La scheda del Firefox in tools/, None se non c'e'."""
    if not os.path.isfile(FIREFOX_EXE):
        return None
    try:
        with open(os.path.join(FIREFOX_DIR, CARD), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"version": "?"}


def latest_esr() -> str:
    """Ultima versione ESR pubblicata da Mozilla, es. '140.6.0esr'."""
    data = json.loads(_get(VERSIONS_URL))
    return data.get("FIREFOX_ESR_NEXT") or data["FIREFOX_ESR"]


def _no_spaces(path: str) -> str:
    """Il percorso senza spazi (nome breve 8.3 di Windows), per le opzioni degli installer che non accettano
    virgolette. Se il disco non ha i nomi brevi si ferma: meglio un errore che un'installazione nel sistema."""
    if " " not in path:
        return path
    import ctypes
    buf = ctypes.create_unicode_buffer(1024)
    n = ctypes.windll.kernel32.GetShortPathNameW(path, buf, len(buf))
    short = buf.value if 0 < n < len(buf) else ""
    if not short or " " in short:
        raise RuntimeError(tr("La cartella di WebSnex contiene spazi e il disco non ha i nomi brevi: sposta WebSnex "
                              "in una cartella senza spazi e riprova. ({path})", path=path))
    return short


def install_firefox_esr(progress: Callable[[str, int, int], None], lang: str = "it") -> dict:
    """Scarica, verifica ed estrae Firefox ESR in tools/firefox. progress(fase, fatti, totale)."""
    if sys.platform != "win32":
        raise RuntimeError(tr("Lo scaricamento automatico è disponibile su Windows: su questo sistema indica "
                           "il percorso di Firefox ESR nella scheda Browser."))
    progress(tr("cerco l'ultima versione ESR"), 0, 0)
    version = latest_esr()
    name = f"Firefox Setup {version}.exe"
    rel = f"win64/{lang}/{name}"
    url = f"{RELEASES}/{version}/{urllib.parse.quote(rel)}"
    sums = _get(f"{RELEASES}/{version}/SHA512SUMS").decode("utf-8", "replace")
    expected = next((line.split()[0] for line in sums.splitlines() if line.strip().endswith(rel)), "")
    if not expected:
        raise RuntimeError(tr("Mozilla non pubblica l'impronta di {rel}: scaricamento annullato.", rel=rel))

    os.makedirs(WORK_DIR, exist_ok=True)
    installer = os.path.join(WORK_DIR, "firefox-esr-setup.exe")
    digest = hashlib.sha512()
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r, \
            open(installer, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while chunk := r.read(1 << 18):
            f.write(chunk)
            digest.update(chunk)
            done += len(chunk)
            progress(tr("scarico Firefox {version}", version=version), done, total)
    if digest.hexdigest() != expected:
        os.remove(installer)
        raise RuntimeError(tr("L'impronta SHA-512 del file scaricato non coincide con quella pubblicata da Mozilla: "
                           "file eliminato."))

    progress(tr("estraggo i file"), 0, 0)
    staging = os.path.join(WORK_DIR, "firefox-extract")
    shutil.rmtree(staging, ignore_errors=True)
    os.makedirs(staging, exist_ok=True)
    target = _no_spaces(staging)
    # la riga di comando si scrive a mano: con un percorso tra virgolette l'installer non riconosce /ExtractDir
    # e installerebbe Firefox nel sistema invece di estrarlo
    subprocess.run(f'"{installer}" /ExtractDir={target}', check=True, timeout=600)
    core = os.path.join(staging, "core")
    if not os.path.isfile(os.path.join(core, "firefox.exe")):
        raise RuntimeError(tr("L'installer non ha estratto firefox.exe."))
    shutil.rmtree(FIREFOX_DIR, ignore_errors=True)
    os.makedirs(TOOLS_DIR, exist_ok=True)
    shutil.move(core, FIREFOX_DIR)
    shutil.rmtree(staging, ignore_errors=True)
    os.remove(installer)

    os.makedirs(os.path.join(FIREFOX_DIR, "distribution"), exist_ok=True)
    with open(os.path.join(FIREFOX_DIR, "distribution", "policies.json"), "w", encoding="utf-8") as f:
        json.dump(POLICIES, f, indent=1)
    card = {"name": "Firefox ESR", "version": version, "language": lang, "source": url,
            "installer_sha512": expected, "verified_against": f"{RELEASES}/{version}/SHA512SUMS",
            "downloaded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "license": "MPL 2.0 · Mozilla Foundation"}
    with open(os.path.join(FIREFOX_DIR, CARD), "w", encoding="utf-8") as f:
        json.dump(card, f, indent=1, ensure_ascii=False)
    progress(tr("Firefox {version} pronto", version=version), 1, 1)
    return card


def remove_firefox() -> None:
    shutil.rmtree(FIREFOX_DIR, ignore_errors=True)


# ====================================================================== Wireshark (facoltativo)
# La copia dei pacchetti la fa pktmon di Windows (capture.py): Wireshark non serve per catturare. Si puo'
# scaricare qui, estratto in tools/wireshark, per rileggere le catture (e le chiavi TLS) dentro WebSnex.
WIRESHARK_DL = "https://www.wireshark.org/download"
WIRESHARK_DIR = os.path.join(TOOLS_DIR, "wireshark")
WIRESHARK_EXE = os.path.join(WIRESHARK_DIR, "Wireshark.exe")
_NO_WINDOW = {"creationflags": 0x08000000} if sys.platform == "win32" else {}


def _download(url: str, dest: str, label: str, progress: Callable[[str, int, int], None], algo: str) -> str:
    digest = hashlib.new(algo)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r, open(dest, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while chunk := r.read(1 << 18):
            f.write(chunk)
            digest.update(chunk)
            done += len(chunk)
            progress(label, done, total)
    return digest.hexdigest()


def _versions(names) -> list[str]:
    import re

    return sorted(names, key=lambda n: [int(x) for x in re.findall(r"\d+", n)])


def installed_wireshark() -> dict | None:
    if not os.path.isfile(WIRESHARK_EXE):
        return None
    try:
        with open(os.path.join(WIRESHARK_DIR, CARD), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"version": "?"}


def install_wireshark(progress: Callable[[str, int, int], None]) -> dict:
    """Scarica il pacchetto MSI ufficiale di Wireshark (ultima versione stabile), lo verifica con lo
    SHA-256 pubblicato da Wireshark e lo ESTRAE in tools/wireshark (msiexec /a: estrazione amministrativa,
    nessuna installazione, nessuna chiave di registro). Facoltativo: serve per rileggere le catture."""
    import re

    if sys.platform != "win32":
        raise RuntimeError(tr("Lo scaricamento automatico è disponibile su Windows."))
    progress(tr("cerco l'ultima versione di Wireshark"), 0, 0)
    listing = _get(f"{WIRESHARK_DL}/win64/").decode("utf-8", "replace")
    stable = _versions(set(re.findall(r'href="(Wireshark-\d+\.\d+\.\d+-x64\.msi)"', listing)))
    if not stable:
        raise RuntimeError(tr("Nessun pacchetto di Wireshark trovato su wireshark.org."))
    name = stable[-1]
    version = re.search(r"-(\d+\.\d+\.\d+)-x64", name).group(1)
    sums = _get(f"{WIRESHARK_DL}/SIGNATURES-{version}.txt").decode("utf-8", "replace")
    m = re.search(r"SHA256\(" + re.escape(name) + r"\)=([0-9a-f]{64})", sums)
    if not m:
        raise RuntimeError(tr("Wireshark non pubblica l'impronta di {name}: scaricamento annullato.", name=name))
    url = f"{WIRESHARK_DL}/win64/{name}"
    package = os.path.join(WORK_DIR, "wireshark.msi")
    got = _download(url, package, tr("scarico Wireshark {version}", version=version), progress, "sha256")
    if got != m.group(1):
        os.remove(package)
        raise RuntimeError(tr("L'impronta SHA-256 del file scaricato non coincide con quella pubblicata da "
                           "Wireshark: file eliminato."))
    progress(tr("estraggo i file"), 0, 0)
    staging = os.path.join(WORK_DIR, "wireshark-extract")
    shutil.rmtree(staging, ignore_errors=True)
    r = subprocess.run(f'msiexec /a "{package}" /qn TARGETDIR="{staging}"', timeout=900, **_NO_WINDOW)
    root = next((d for d, _s, names in os.walk(staging) if "Wireshark.exe" in names), "")
    if r.returncode != 0 or not root:
        raise RuntimeError(tr("Estrazione del pacchetto non riuscita (msiexec {returncode}).", returncode=r.returncode))
    shutil.rmtree(WIRESHARK_DIR, ignore_errors=True)
    os.makedirs(TOOLS_DIR, exist_ok=True)
    shutil.move(root, WIRESHARK_DIR)
    shutil.rmtree(staging, ignore_errors=True)
    os.remove(package)
    card = {"name": "Wireshark", "version": version, "source": url,
            "installer_sha256": m.group(1), "verified_against": f"{WIRESHARK_DL}/SIGNATURES-{version}.txt",
            "downloaded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "license": "GPL-2.0-or-later · Wireshark Foundation"}
    with open(os.path.join(WIRESHARK_DIR, CARD), "w", encoding="utf-8") as f:
        json.dump(card, f, indent=1, ensure_ascii=False)
    progress(tr("Wireshark {version} pronto", version=version), 1, 1)
    return card


def remove_wireshark() -> None:
    shutil.rmtree(WIRESHARK_DIR, ignore_errors=True)


def find_wireshark() -> str:
    """Wireshark da usare per l'analisi: quello in tools/wireshark, altrimenti quello installato sul PC ('' se manca)."""
    if os.path.isfile(WIRESHARK_EXE):
        return WIRESHARK_EXE
    for base in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", "")):
        exe = os.path.join(base, "Wireshark", "Wireshark.exe") if base else ""
        if exe and os.path.isfile(exe):
            return exe
    return shutil.which("wireshark") or shutil.which("Wireshark") or ""


def open_in_wireshark(capture: str, keylog: str = "") -> str:
    """Apre una cattura in Wireshark; con il file delle chiavi TLS il traffico cifrato si legge in chiaro.
    Ritorna il percorso di Wireshark usato. RuntimeError se Wireshark non c'e'."""
    exe = find_wireshark()
    if not exe:
        raise RuntimeError(tr("Wireshark non trovato: scaricalo dalla scheda Componenti o installalo sul PC"))
    # i pacchetti persi in aria e ritrasmessi arrivano fuori ordine: senza riordinarli Wireshark non ricompone
    # il ClientHello (spesso in due segmenti) e non puo' abbinare le chiavi TLS
    args = [exe, "-r", capture, "-o", "tcp.reassemble_out_of_order:TRUE"]
    if keylog and os.path.isfile(keylog):
        args += ["-o", f"tls.keylog_file:{keylog}"]
    subprocess.Popen(args, close_fds=True)  # noqa: S603
    return exe
