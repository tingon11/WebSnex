# WebSnex — cattura dei pacchetti.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Copia dei pacchetti del SOLO browser forense in un file pcapng.

Il browser esce in rete attraverso il relay di WebSnex (relay.py), che usa porte locali riservate.
dumpcap (il motore di cattura di Wireshark, in tools/wireshark, con il driver Npcap) cattura solo
quell'intervallo di porte in un file temporaneo. Alla chiusura tshark tiene soltanto i pacchetti delle
connessioni annotate dal relay (porta locale + indirizzo e porta di destinazione) e il file temporaneo
viene eliminato: nel fascicolo non entra mai un pacchetto di un altro programma.

    cap = capture.Capture(folder, device, bpf)    # RuntimeError se dumpcap non parte
    path = cap.stop(relay.flows)                  # file pcapng ripulito, da sigillare con l'impronta
"""
from __future__ import annotations

import os
import subprocess
import sys
import time

from . import tools
from .paths import WORK_DIR

_NO_WINDOW = 0x08000000


def available() -> tuple[bool, str]:
    """(si puo' catturare, spiegazione)."""
    if sys.platform != "win32":
        return False, "la copia dei pacchetti è disponibile su Windows"
    if not os.path.isfile(tools.DUMPCAP_EXE):
        return False, "manca dumpcap: scarica Wireshark dalla scheda Componenti"
    npcap = tools.npcap_installed()
    if not npcap:
        return False, "manca il driver Npcap: installalo dalla scheda Componenti"
    return True, f"dumpcap con Npcap {npcap}, solo il traffico del browser forense"


class Capture:
    def __init__(self, folder: str, device: str, bpf: str, interface: str = "") -> None:
        ok, why = available()
        if not ok:
            raise RuntimeError(why)
        self.path = os.path.join(folder, "capture.pcapng")
        # la cattura grezza (tutto l'intervallo di porte riservate) sta fra i temporanei e viene eliminata
        os.makedirs(WORK_DIR, exist_ok=True)
        self.raw = os.path.join(WORK_DIR, f"capture-raw-{os.getpid()}-{int(time.time())}.pcapng")
        args = [tools.DUMPCAP_EXE, "-q", "-w", self.raw, "-f", bpf]
        if device:
            args += ["-i", device]
        card = tools.installed_dumpcap() or {}
        self.info = {"engine": "dumpcap", "wireshark_version": card.get("version", "?"),
                     "wireshark_sha256": card.get("installer_sha256", ""), "npcap_version": tools.npcap_installed(),
                     "interface": interface or "predefinita di dumpcap", "device": device, "filter": bpf}
        self.proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                                     creationflags=_NO_WINDOW)
        time.sleep(1.2)
        if self.proc.poll() is not None:
            err = (self.proc.stderr.read() or b"").decode("oem", "replace").strip()
            raise RuntimeError(f"dumpcap non è partito: {err[-300:] or 'errore sconosciuto'}")

    def stop(self, flows: list[tuple[str, str, int, int]]) -> str:
        """Ferma dumpcap e lascia nel fascicolo solo i pacchetti delle connessioni annotate dal relay.
        flows: (tcp|udp, indirizzo remoto, porta remota, porta locale)."""
        time.sleep(1.5)        # browser e relay sono gia' chiusi: gli ultimi pacchetti arrivano nel file
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        if not os.path.isfile(self.raw):
            return ""
        try:
            raw_packets = int(inspect(self.raw).get("packets", 0) or 0)
            self._keep_only(flows)
            self.info.update(inspect(self.path))
            kept = int(self.info.get("packets", 0) or 0)
            self.info.update(flows=len(set(flows)), packets_in_port_range=raw_packets,
                             foreign_packets_discarded=raw_packets - kept)
        finally:
            for p in [self.raw] + self._parts:
                try:
                    os.remove(p)
                except OSError:
                    pass
        return self.path if os.path.isfile(self.path) else ""

    _parts: list[str] = []

    def _keep_only(self, flows) -> None:
        tshark = os.path.join(tools.WIRESHARK_DIR, "tshark.exe")
        mergecap = os.path.join(tools.WIRESHARK_DIR, "mergecap.exe")
        clauses = []
        for proto, addr, rport, lport in sorted(set(flows)):
            ip = "ipv6.addr" if ":" in addr else "ip.addr"
            clauses.append(f"({ip}=={addr} && {proto}.port=={int(rport)} && {proto}.port=={int(lport)})")
        if not clauses:
            clauses = ["frame.number==0"]                     # nessuna connessione: file vuoto ma valido
        self._parts = []
        for i in range(0, len(clauses), 120):                # a blocchi: la riga di comando ha un limite
            part = f"{self.raw}.part{i // 120}.pcapng"
            r = subprocess.run([tshark, "-r", self.raw, "-Y", " || ".join(clauses[i:i + 120]), "-w", part],
                               capture_output=True, text=True, timeout=1800, creationflags=_NO_WINDOW)
            if r.returncode != 0 or not os.path.isfile(part):
                raise RuntimeError(f"pulizia della cattura non riuscita: {r.stderr.strip()[-300:]}")
            self._parts.append(part)
        if len(self._parts) == 1:
            os.replace(self._parts[0], self.path)
        else:
            r = subprocess.run([mergecap, "-w", self.path] + self._parts, capture_output=True, text=True,
                               timeout=1800, creationflags=_NO_WINDOW)
            if r.returncode != 0:
                raise RuntimeError(f"unione della cattura non riuscita: {r.stderr.strip()[-300:]}")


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
