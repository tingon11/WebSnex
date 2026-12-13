# WebSnex — Tor.  Copyright (C) 2026 Andrea Cumini <andrea@osintinfo.net>
"""Tor per l'uscita "Tor" della scheda Rete.

Il Tor Expert Bundle ufficiale (solo il programma tor, senza browser) si scarica dalla scheda Componenti in
tools/tor: il pacchetto viene da dist.torproject.org e la sua impronta SHA-256 si confronta con
sha256sums-signed-build.txt pubblicato dal Tor Project. Accanto vengono conservati il file delle impronte e
la firma .asc del pacchetto, per una verifica GPG indipendente.

All'avvio di una sessione con uscita Tor: se sull'indirizzo indicato (predefinito 127.0.0.1:9050) risponde
gia' un Tor, si usa quello; altrimenti WebSnex avvia il tor.exe di tools/tor con una porta SOCKS privata e
una cartella dati temporanea, aspetta il collegamento alla rete Tor (bootstrap 100%), verifica l'uscita con
check.torproject.org e alla fine della sessione lo ferma.
"""
from __future__ import annotations

import atexit
import hashlib
import json
import os
import re
import shutil
import socket
import ssl
import struct
import subprocess
import sys
import tarfile
import threading
import time
import urllib.request
from datetime import datetime, timezone
from typing import Callable

from . import __version__
from .i18n import tr
from .paths import TOOLS_DIR, WORK_DIR

UA = {"User-Agent": f"WebSnex/{__version__}"}
DIST = "https://dist.torproject.org/torbrowser/"
TOR_DIR = os.path.join(TOOLS_DIR, "tor")
TOR_EXE = os.path.join(TOR_DIR, "tor", "tor.exe" if sys.platform == "win32" else "tor")
CARD = "websnex-tool.json"
CHECK_HOST = "check.torproject.org"
SIGNING_KEY = "EF6E286DDA85EA2A4BA7DE684E2C6E8793298290"      # Tor Browser Developers (firma dei pacchetti)
_NO_WINDOW = {"creationflags": 0x08000000} if sys.platform == "win32" else {}


def _get(url: str, timeout: float = 30.0) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


# ====================================================================== componente in tools/tor
def installed() -> dict | None:
    if not os.path.isfile(TOR_EXE):
        return None
    try:
        with open(os.path.join(TOR_DIR, CARD), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"version": "?"}


def _latest_stable() -> str:
    listing = _get(DIST).decode("utf-8", "replace")
    versions = set(re.findall(r'href="(\d+\.\d+(?:\.\d+)?)/"', listing))     # le alpha hanno una 'a': escluse
    if not versions:
        raise RuntimeError(tr("Nessuna versione del Tor Expert Bundle trovata su dist.torproject.org."))
    return sorted(versions, key=lambda v: [int(x) for x in v.split(".")])[-1]


def install(progress: Callable[[str, int, int], None]) -> dict:
    """Scarica il Tor Expert Bundle (Windows x86_64), ne verifica lo SHA-256 e lo estrae in tools/tor."""
    if sys.platform != "win32":
        raise RuntimeError(tr("Lo scaricamento automatico è disponibile su Windows."))
    progress(tr("cerco l'ultima versione di Tor"), 0, 0)
    version = _latest_stable()
    name = f"tor-expert-bundle-windows-x86_64-{version}.tar.gz"
    base = f"{DIST}{version}/"
    sums = _get(base + "sha256sums-signed-build.txt").decode("utf-8", "replace")
    expected = next((line.split()[0] for line in sums.splitlines() if line.strip().endswith(name)), "")
    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise RuntimeError(tr("Il Tor Project non pubblica l'impronta di {name}: scaricamento annullato.", name=name))
    os.makedirs(WORK_DIR, exist_ok=True)
    package = os.path.join(WORK_DIR, name)
    digest = hashlib.sha256()
    with urllib.request.urlopen(urllib.request.Request(base + name, headers=UA), timeout=60) as r, \
            open(package, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while chunk := r.read(1 << 18):
            f.write(chunk)
            digest.update(chunk)
            done += len(chunk)
            progress(tr("scarico Tor {version}", version=version), done, total)
    if digest.hexdigest() != expected:
        os.remove(package)
        raise RuntimeError(tr("L'impronta SHA-256 del file scaricato non coincide con quella pubblicata dal Tor "
                              "Project: file eliminato."))
    try:
        signature = _get(base + name + ".asc")
    except OSError:
        signature = b""
    progress(tr("estraggo i file"), 0, 0)
    staging = os.path.join(WORK_DIR, "tor-extract")
    shutil.rmtree(staging, ignore_errors=True)
    with tarfile.open(package, "r:gz") as t:
        t.extractall(staging, filter="data")
    if not os.path.isfile(os.path.join(staging, "tor", "tor.exe")):
        raise RuntimeError(tr("Il pacchetto non contiene tor.exe."))
    shutil.rmtree(TOR_DIR, ignore_errors=True)
    os.makedirs(TOOLS_DIR, exist_ok=True)
    shutil.move(staging, TOR_DIR)
    os.remove(package)
    with open(os.path.join(TOR_DIR, "sha256sums-signed-build.txt"), "w", encoding="utf-8") as f:
        f.write(sums)
    if signature:
        with open(os.path.join(TOR_DIR, name + ".asc"), "wb") as f:
            f.write(signature)
    card = {"name": "Tor Expert Bundle", "version": version, "tor_version": tor_version(), "source": base + name,
            "package_sha256": expected, "verified_against": base + "sha256sums-signed-build.txt",
            "signature": name + ".asc" if signature else "", "signing_key": SIGNING_KEY,
            "tor_exe_sha256": _sha256(TOR_EXE),
            "downloaded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "license": "BSD-3-Clause · The Tor Project"}
    with open(os.path.join(TOR_DIR, CARD), "w", encoding="utf-8") as f:
        json.dump(card, f, indent=1, ensure_ascii=False)
    progress(tr("Tor {version} pronto", version=version), 1, 1)
    return card


def remove() -> None:
    shutil.rmtree(TOR_DIR, ignore_errors=True)


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def tor_version() -> str:
    """Versione di tor.exe (es. '0.4.9.18'), '' se non disponibile."""
    if not os.path.isfile(TOR_EXE):
        return ""
    try:
        r = subprocess.run([TOR_EXE, "--version"], capture_output=True, text=True, timeout=20, **_NO_WINDOW)
        m = re.search(r"Tor version (\S+?)\.?\s", r.stdout + " ")
        return m.group(1) if m else r.stdout.strip()[:80]
    except (OSError, subprocess.SubprocessError):
        return ""


# ====================================================================== uso durante la sessione
def socks_alive(host: str, port: int, timeout: float = 2.0) -> bool:
    """Risponde un SOCKS5 su host:port? (saluto SOCKS5 senza autenticazione)."""
    try:
        with socket.create_connection((host, port), timeout=timeout) as s:
            s.sendall(b"\x05\x01\x00")
            return s.recv(2) == b"\x05\x00"
    except OSError:
        return False


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class TorProcess:
    """tor.exe avviato da WebSnex: porta SOCKS privata, cartella dati temporanea, fermato con stop()."""

    def __init__(self, log: Callable[[str], None], timeout: float = 180.0) -> None:
        if not os.path.isfile(TOR_EXE):
            raise RuntimeError(tr("Tor non trovato: scaricalo dalla scheda Componenti oppure avvia Tor sul PC."))
        self.port = _free_port()
        self.data_dir = os.path.join(WORK_DIR, f"tor-data-{os.getpid()}-{int(time.time())}")
        os.makedirs(self.data_dir)
        data = os.path.join(TOR_DIR, "data", "tor")
        args = [TOR_EXE, "--SocksPort", f"127.0.0.1:{self.port}", "--DataDirectory", self.data_dir,
                "--ClientOnly", "1", "--Log", "notice stdout", "--AvoidDiskWrites", "1"]
        for opt, fname in (("--GeoIPFile", "geoip"), ("--GeoIPv6File", "geoip6")):
            if os.path.isfile(os.path.join(data, fname)):
                args += [opt, os.path.join(data, fname)]
        self.lines: list[str] = []
        self.proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                     encoding="utf-8", errors="replace", **_NO_WINDOW)
        done = threading.Event()
        last = [-1]

        def reader():
            for line in self.proc.stdout:
                line = line.strip()
                self.lines.append(line)
                del self.lines[:-200]
                m = re.search(r"Bootstrapped (\d+)%", line)
                if m:
                    pct = int(m.group(1))
                    if pct >= last[0] + 10 or pct == 100:
                        last[0] = pct
                        log(tr("Tor: collegamento alla rete {pct}%", pct=pct))
                    if pct == 100:
                        done.set()
        threading.Thread(target=reader, daemon=True, name="tor").start()
        atexit.register(self.stop)            # WebSnex chiuso di colpo: tor non resta acceso
        end = time.monotonic() + timeout
        while not done.wait(0.5):
            if self.proc.poll() is not None or time.monotonic() > end:
                tail = " | ".join(self.lines[-3:])
                self.stop()
                raise RuntimeError(tr("Tor non si è collegato alla rete: {tail}", tail=tail or "?"))

    def stop(self) -> None:
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        shutil.rmtree(self.data_dir, ignore_errors=True)


def _recv_exact(s: socket.socket, n: int) -> bytes:
    data = b""
    while len(data) < n:
        chunk = s.recv(n - len(data))
        if not chunk:
            raise OSError("SOCKS5")
        data += chunk
    return data


def socks_connect(proxy: tuple[str, int], target: str, target_port: int, timeout: float = 30.0) -> socket.socket:
    """Connessione TCP verso target:target_port attraverso un SOCKS5 (Tor): il nome lo risolve Tor."""
    s = socket.create_connection(proxy, timeout=timeout)
    try:
        s.sendall(b"\x05\x01\x00")
        if s.recv(2) != b"\x05\x00":
            raise OSError("SOCKS5")
        name = target.encode("idna")
        s.sendall(b"\x05\x01\x00\x03" + bytes([len(name)]) + name + struct.pack("!H", target_port))
        head = _recv_exact(s, 4)
        if head[1] != 0:
            raise OSError(tr("Tor non ha aperto la connessione verso {host}", host=target))
        addr_len = {1: 4, 4: 16}.get(head[3]) or _recv_exact(s, 1)[0]
        _recv_exact(s, addr_len + 2)                          # indirizzo e porta di uscita: non servono
        return s
    except Exception:
        s.close()
        raise


def check_exit(port: int, host: str = "127.0.0.1", timeout: float = 30.0) -> dict:
    """Chiede a check.torproject.org, attraverso il SOCKS5 di Tor, se si esce da Tor e con quale IP.
    {'IsTor': bool, 'IP': '...'}; OSError se non risponde."""
    s = socks_connect((host, port), CHECK_HOST, 443, timeout)
    try:
        tls = ssl.create_default_context().wrap_socket(s, server_hostname=CHECK_HOST)
        tls.sendall(f"GET /api/ip HTTP/1.1\r\nHost: {CHECK_HOST}\r\nUser-Agent: WebSnex\r\n"
                    "Connection: close\r\n\r\n".encode())
        data = b""
        while chunk := tls.recv(65536):
            data += chunk
        tls.close()
    finally:
        s.close()
    body = data.split(b"\r\n\r\n", 1)[-1]
    m = re.search(rb"\{.*\}", body, re.S)
    if not m:
        raise OSError(tr("risposta non valida da {host}", host=CHECK_HOST))
    return json.loads(m.group(0))
