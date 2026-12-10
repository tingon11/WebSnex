# WebSnex — cattura dei pacchetti.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Copia completa del traffico di rete della sessione in un file pcapng.

Due motori, scelti da soli:

    dumpcap   il motore di cattura di Wireshark (tools/wireshark) con il driver Npcap: lo standard.
              Non servono diritti di amministratore se Npcap e' installato con le opzioni predefinite.
    pktmon    lo strumento di Windows 10/11, quando Npcap manca: nessuna installazione, ma servono i
              diritti di amministratore; la traccia .etl viene convertita in pcapng alla chiusura.

    cap = capture.start(folder)      # None + motivo se non si puo' catturare
    files = cap.stop()               # file prodotti (pcapng), da sigillare con l'impronta
"""
from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import time

from . import tools

_NO_WINDOW = 0x08000000


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except (AttributeError, OSError):
        return False


def route_interface() -> tuple[str, str]:
    """(dispositivo Npcap, nome) della scheda da cui il PC esce in Internet (anche una VPN); ('', '') se ignota."""
    script = ("$r = Find-NetRoute -RemoteIPAddress 1.1.1.1 | Select-Object -First 1; "
              "$a = Get-NetAdapter -InterfaceIndex $r.InterfaceIndex; $a.InterfaceGuid + '|' + $a.Name")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                           capture_output=True, text=True, timeout=30, creationflags=_NO_WINDOW)
        guid, _, name = r.stdout.strip().partition("|")
        if guid.startswith("{"):
            return "\\Device\\NPF_" + guid, name
    except (OSError, subprocess.SubprocessError):
        pass
    return "", ""


def available() -> tuple[str, str]:
    """(motore, spiegazione): 'dumpcap', 'pktmon' oppure '' con il motivo per cui non si puo' catturare."""
    if sys.platform != "win32":
        return "", "la cattura dei pacchetti è disponibile su Windows"
    npcap = tools.npcap_installed()
    if npcap and os.path.isfile(tools.DUMPCAP_EXE):
        return "dumpcap", f"dumpcap con Npcap {npcap}"
    if is_admin():
        return "pktmon", "pktmon di Windows (Npcap o dumpcap mancanti)"
    if not os.path.isfile(tools.DUMPCAP_EXE):
        return "", "manca dumpcap: scaricalo dalla scheda Componenti"
    return "", "manca il driver Npcap: installalo dalla scheda Componenti (oppure avvia WebSnex come amministratore)"


class Capture:
    engine = ""
    info: dict

    def stop(self) -> list[str]:
        raise NotImplementedError


class DumpcapCapture(Capture):
    engine = "dumpcap"

    def __init__(self, folder: str) -> None:
        self.path = os.path.join(folder, "capture.pcapng")
        device, name = route_interface()
        args = [tools.DUMPCAP_EXE, "-q", "-w", self.path]
        if device:
            args += ["-i", device]
        card = tools.installed_dumpcap() or {}
        self.info = {"engine": "dumpcap", "wireshark_version": card.get("version", "?"),
                     "wireshark_sha256": card.get("installer_sha256", ""), "npcap_version": tools.npcap_installed(),
                     "interface": name or "predefinita di dumpcap", "device": device, "file": self.path}
        self.proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                                     creationflags=_NO_WINDOW)
        time.sleep(1.2)
        if self.proc.poll() is not None:
            err = (self.proc.stderr.read() or b"").decode("oem", "replace").strip()
            raise RuntimeError(f"dumpcap non è partito: {err[-300:] or 'errore sconosciuto'}")

    def stop(self) -> list[str]:
        # il browser e' gia' chiuso: un attimo perche' gli ultimi pacchetti arrivino nel file, poi si ferma dumpcap
        time.sleep(1.5)
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        if not os.path.isfile(self.path):
            return []
        self.info.update(inspect(self.path))
        return [self.path]


def inspect(path: str) -> dict:
    """Rilegge il file catturato con capinfos (Wireshark): numero di pacchetti, primo e ultimo, leggibilita'."""
    exe = os.path.join(tools.WIRESHARK_DIR, "capinfos.exe")
    if not os.path.isfile(exe):
        return {}
    try:
        r = subprocess.run([exe, "-c", "-a", "-e", "-T", "-M", "-r", path], capture_output=True, text=True,
                           timeout=300, creationflags=_NO_WINDOW)
    except (OSError, subprocess.SubprocessError) as e:
        return {"readable": False, "check_error": str(e)}
    cols = r.stdout.strip().split("\t")
    out = {"readable": r.returncode == 0 and len(cols) >= 4}
    if out["readable"]:
        out.update({"packets": cols[1], "first_packet": cols[2], "last_packet": cols[3]})
    if r.stderr.strip():
        out["check_note"] = r.stderr.strip()[-300:]
    return out


class PktmonCapture(Capture):
    engine = "pktmon"

    def __init__(self, folder: str) -> None:
        self.etl = os.path.join(folder, "capture.etl")
        self.path = os.path.join(folder, "capture.pcapng")
        self.info = {"engine": "pktmon", "file": self.path, "interface": "tutte le schede"}
        subprocess.run(["pktmon", "stop"], capture_output=True, creationflags=_NO_WINDOW)     # una traccia rimasta aperta
        r = subprocess.run(["pktmon", "start", "--capture", "--pkt-size", "0", "--file-name", self.etl],
                           capture_output=True, text=True, creationflags=_NO_WINDOW)
        if r.returncode != 0:
            raise RuntimeError(f"pktmon non è partito: {(r.stdout + r.stderr).strip()[-300:]}")

    def stop(self) -> list[str]:
        subprocess.run(["pktmon", "stop"], capture_output=True, creationflags=_NO_WINDOW, timeout=120)
        out = []
        if os.path.isfile(self.etl):
            r = subprocess.run(["pktmon", "etl2pcap", self.etl, "--out", self.path], capture_output=True,
                               creationflags=_NO_WINDOW, timeout=600)
            self.info["converted"] = r.returncode == 0
            out.append(self.etl)
            if os.path.isfile(self.path):
                out.append(self.path)
        return out


def start(folder: str) -> Capture:
    """Avvia la cattura con il motore disponibile; RuntimeError con il motivo se non si puo'."""
    engine, why = available()
    if engine == "dumpcap":
        return DumpcapCapture(folder)
    if engine == "pktmon":
        return PktmonCapture(folder)
    raise RuntimeError(why)
