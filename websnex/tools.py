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


def install_firefox_esr(progress: Callable[[str, int, int], None], lang: str = "it") -> dict:
    """Scarica, verifica ed estrae Firefox ESR in tools/firefox. progress(fase, fatti, totale)."""
    if sys.platform != "win32":
        raise RuntimeError("Lo scaricamento automatico è disponibile su Windows: su questo sistema indica "
                           "il percorso di Firefox ESR nella scheda Browser.")
    progress("cerco l'ultima versione ESR", 0, 0)
    version = latest_esr()
    name = f"Firefox Setup {version}.exe"
    rel = f"win64/{lang}/{name}"
    url = f"{RELEASES}/{version}/{urllib.parse.quote(rel)}"
    sums = _get(f"{RELEASES}/{version}/SHA512SUMS").decode("utf-8", "replace")
    expected = next((line.split()[0] for line in sums.splitlines() if line.strip().endswith(rel)), "")
    if not expected:
        raise RuntimeError(f"Mozilla non pubblica l'impronta di {rel}: scaricamento annullato.")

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
            progress(f"scarico Firefox {version}", done, total)
    if digest.hexdigest() != expected:
        os.remove(installer)
        raise RuntimeError("L'impronta SHA-512 del file scaricato non coincide con quella pubblicata da Mozilla: "
                           "file eliminato.")

    progress("estraggo i file", 0, 0)
    staging = os.path.join(WORK_DIR, "firefox-extract")
    shutil.rmtree(staging, ignore_errors=True)
    subprocess.run([installer, f"/ExtractDir={staging}"], check=True, timeout=600)
    core = os.path.join(staging, "core")
    if not os.path.isfile(os.path.join(core, "firefox.exe")):
        raise RuntimeError("L'installer non ha estratto firefox.exe.")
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
    progress(f"Firefox {version} pronto", 1, 1)
    return card


def remove_firefox() -> None:
    shutil.rmtree(FIREFOX_DIR, ignore_errors=True)


# ====================================================================== cattura dei pacchetti
# dumpcap e' il motore di cattura di Wireshark: arriva con il pacchetto di Wireshark, estratto in tools/wireshark.
# Npcap e' il driver di cattura: e' l'unico componente che Windows obbliga a installare (un driver non
# puo' stare in una cartella), quindi il pannello lo scarica e ne avvia l'installazione solo su richiesta.
WIRESHARK_DL = "https://www.wireshark.org/download"
WIRESHARK_DIR = os.path.join(TOOLS_DIR, "wireshark")
DUMPCAP_EXE = os.path.join(WIRESHARK_DIR, "dumpcap.exe")
NPCAP_DIST = "https://npcap.com/dist/"
NPCAP_SIGNERS = ("Nmap Software LLC", "Insecure.Com LLC")      # chi firma Npcap (oggi e in passato)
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


def installed_dumpcap() -> dict | None:
    if not os.path.isfile(DUMPCAP_EXE):
        return None
    try:
        with open(os.path.join(WIRESHARK_DIR, CARD), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"version": "?"}


def install_wireshark(progress: Callable[[str, int, int], None]) -> dict:
    """Scarica il pacchetto MSI ufficiale di Wireshark (ultima versione stabile), lo verifica con lo
    SHA-256 pubblicato da Wireshark e lo ESTRAE in tools/wireshark (msiexec /a: estrazione amministrativa,
    nessuna installazione, nessuna chiave di registro). Serve per dumpcap."""
    import re

    if sys.platform != "win32":
        raise RuntimeError("Lo scaricamento automatico è disponibile su Windows.")
    progress("cerco l'ultima versione di Wireshark", 0, 0)
    listing = _get(f"{WIRESHARK_DL}/win64/").decode("utf-8", "replace")
    stable = _versions(set(re.findall(r'href="(Wireshark-\d+\.\d+\.\d+-x64\.msi)"', listing)))
    if not stable:
        raise RuntimeError("Nessun pacchetto di Wireshark trovato su wireshark.org.")
    name = stable[-1]
    version = re.search(r"-(\d+\.\d+\.\d+)-x64", name).group(1)
    sums = _get(f"{WIRESHARK_DL}/SIGNATURES-{version}.txt").decode("utf-8", "replace")
    m = re.search(r"SHA256\(" + re.escape(name) + r"\)=([0-9a-f]{64})", sums)
    if not m:
        raise RuntimeError(f"Wireshark non pubblica l'impronta di {name}: scaricamento annullato.")
    url = f"{WIRESHARK_DL}/win64/{name}"
    package = os.path.join(WORK_DIR, "wireshark.msi")
    got = _download(url, package, f"scarico Wireshark {version}", progress, "sha256")
    if got != m.group(1):
        os.remove(package)
        raise RuntimeError("L'impronta SHA-256 del file scaricato non coincide con quella pubblicata da "
                           "Wireshark: file eliminato.")
    progress("estraggo i file", 0, 0)
    staging = os.path.join(WORK_DIR, "wireshark-extract")
    shutil.rmtree(staging, ignore_errors=True)
    r = subprocess.run(["msiexec", "/a", package, "/qn", f"TARGETDIR={staging}"], timeout=900, **_NO_WINDOW)
    root = next((d for d, _s, names in os.walk(staging) if "dumpcap.exe" in names), "")
    if r.returncode != 0 or not root:
        raise RuntimeError(f"Estrazione del pacchetto non riuscita (msiexec {r.returncode}).")
    shutil.rmtree(WIRESHARK_DIR, ignore_errors=True)
    os.makedirs(TOOLS_DIR, exist_ok=True)
    shutil.move(root, WIRESHARK_DIR)
    shutil.rmtree(staging, ignore_errors=True)
    os.remove(package)
    card = {"name": "Wireshark (dumpcap)", "version": version, "source": url,
            "installer_sha256": m.group(1), "verified_against": f"{WIRESHARK_DL}/SIGNATURES-{version}.txt",
            "downloaded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "license": "GPL-2.0-or-later · Wireshark Foundation"}
    with open(os.path.join(WIRESHARK_DIR, CARD), "w", encoding="utf-8") as f:
        json.dump(card, f, indent=1, ensure_ascii=False)
    progress(f"Wireshark {version} pronto", 1, 1)
    return card


def remove_wireshark() -> None:
    shutil.rmtree(WIRESHARK_DIR, ignore_errors=True)


def npcap_installed() -> str:
    """Versione di Npcap installata nel sistema ('' se manca)."""
    if sys.platform != "win32":
        return ""
    dll = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "System32", "Npcap", "Packet.dll")
    if not os.path.isfile(dll):
        return ""
    try:
        import winreg

        for view in (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                    r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\NpcapInst",
                                    0, winreg.KEY_READ | view) as k:
                    return str(winreg.QueryValueEx(k, "DisplayVersion")[0])
            except OSError:
                continue
    except ImportError:
        pass
    return "installato"


def signer_of(path: str) -> tuple[bool, str]:
    """(firma Authenticode valida, nome del firmatario) secondo Windows."""
    script = ("$s = Get-AuthenticodeSignature -LiteralPath $env:WEBSNEX_FILE; "
              "$s.Status.ToString() + '|' + $s.SignerCertificate.Subject")
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], capture_output=True,
                       text=True, timeout=60, env=dict(os.environ, WEBSNEX_FILE=path), **_NO_WINDOW)
    status, _, subject = r.stdout.strip().partition("|")
    return status == "Valid", subject


def download_npcap(progress: Callable[[str, int, int], None]) -> dict:
    """Scarica l'installer di Npcap in tools/npcap e ne controlla la firma digitale. Non lo esegue."""
    import re

    progress("cerco l'ultima versione di Npcap", 0, 0)
    listing = _get(NPCAP_DIST).decode("utf-8", "replace")
    names = _versions(set(re.findall(r'href="(npcap-\d+\.\d+\.exe)"', listing)))
    if not names:
        raise RuntimeError("Nessun installer di Npcap trovato su npcap.com.")
    name = names[-1]
    folder = os.path.join(TOOLS_DIR, "npcap")
    path = os.path.join(folder, name)
    sha = _download(NPCAP_DIST + name, path, f"scarico {name}", progress, "sha256")
    valid, subject = signer_of(path)
    if not valid or not any(f"O={s}".lower() in subject.lower() for s in NPCAP_SIGNERS):
        os.remove(path)
        raise RuntimeError(f"La firma digitale di {name} non è valida o non è di {NPCAP_SIGNERS[0]}: file eliminato.")
    card = {"name": "Npcap (installer)", "version": name[6:-4], "file": path, "source": NPCAP_DIST + name,
            "installer_sha256": sha, "signed_by": subject,
            "downloaded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "license": "Npcap License (uso gratuito, non ridistribuibile) · Nmap Software LLC"}
    with open(os.path.join(folder, CARD), "w", encoding="utf-8") as f:
        json.dump(card, f, indent=1, ensure_ascii=False)
    progress(f"{name} scaricato e verificato", 1, 1)
    return card


def run_npcap_installer(path: str) -> None:
    """Avvia l'installer di Npcap: Windows chiede la conferma dell'amministratore, poi l'utente segue i passi."""
    os.startfile(path)  # noqa: S606
