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
