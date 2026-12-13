# WebSnex — percorsi.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Dove stanno le cose.

    BUNDLE_DIR   risorse incluse (sola lettura): da sorgente la cartella del progetto
    HOME_DIR     file di lavoro: config.json, tools/ (componenti scaricati), work/ (temporanei) e,
                 se non scelta un'altra, la cartella cases/. Niente fuori da qui: il programma e' portable.
                 Da eseguibile: accanto all'exe o, se non scrivibile, in %LOCALAPPDATA%\\WebSnex
"""
from __future__ import annotations

import os
import sys

FROZEN = bool(getattr(sys, "frozen", False))
_PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUNDLE_DIR = getattr(sys, "_MEIPASS", None) or _PROJECT


def writable(d: str) -> bool:
    try:
        os.makedirs(d, exist_ok=True)
        probe = os.path.join(d, ".websnex-write-test")
        with open(probe, "w") as f:
            f.write("ok")
        os.remove(probe)
        return True
    except OSError:
        return False


def _home() -> str:
    if not FROZEN:
        return _PROJECT
    exe_dir = os.path.dirname(os.path.abspath(sys.executable))
    if writable(exe_dir):
        return exe_dir
    return os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "WebSnex")


HOME_DIR = _home()
CONFIG_FILE = os.path.join(HOME_DIR, "config.json")
DEFAULT_CASES_DIR = os.path.join(HOME_DIR, "cases")
TOOLS_DIR = os.path.join(HOME_DIR, "tools")            # componenti di terze parti scaricati dal pannello
WORK_DIR = os.path.join(HOME_DIR, "work")              # file temporanei (profili usa e getta, download)
BRANDING_DIR = os.path.join(HOME_DIR, "branding")      # logo dell'ente per i report
